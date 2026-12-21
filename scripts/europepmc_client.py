#!/usr/bin/env python3
"""Minimal Europe PMC API client wrapper (biomedical index).

Implements the lookup contract documented at
`deep-research/references/europepmc_api_protocol.md`. ID-first (DOI or
PMID) with an exact-normalized-title cross-check, then an
exact-title-or-bust title search; 429 -> 2s backoff x 3 retries;
network / malformed-body failures raise `EuropePmcUnavailable` so one
transient outage degrades this resolver only. Mirrors the structure of
`crossref_client.py` / `openalex_client.py`.

SCOPE (read this before wiring it anywhere):
Europe PMC is NOT one of the four indexes of the v3.9.0 cross-index
contamination triangulation matrix (Semantic Scholar, OpenAlex,
Crossref, arXiv), and this client does NOT add a fifth
`contamination_signals.*_unmatched` field or a fifth
`resolver_outcomes` key — that object is `additionalProperties: false`
with exactly four required resolvers
(`shared/contracts/passport/citation_verification_summary.schema.json`).
This client is an ADDITIONAL biomedical lookup channel for the
life-sciences literature the four indexes under-cover (MEDLINE-only
records, PubMed-indexed microbiology journals, preprint servers mirrored
into Europe PMC). Its outcome is reported in prose by the agent that
calls it; it never mints a schema field or a gate verdict on its own.

Europe PMC specifics:
  * One endpoint for everything: GET /europepmc/webservices/rest/search
    with a `query` in Europe PMC query syntax, `format=json`,
    `resultType=core`, `pageSize`, `cursorMark`.
  * Field queries used here: `DOI:"<doi>"`, `EXT_ID:<pmid> AND SRC:MED`,
    `TITLE:"<title>"`.
  * No API key. An optional contact email rides the `email` parameter
    (Europe PMC fair use); it is never put in a raised message or log.
  * A miss is a 200 with `hitCount: 0` and an empty
    `resultList.result`, not a 404.
  * Per-record fields read here: `title`, `doi`, `pubYear`, `pmid`,
    `pmcid`, `source`, `journalInfo.journal.title`.
"""
from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Mapping

# Dual-path import: see openalex_client.py comment.
try:
    from _text_similarity import (
        _BACKOFF_SECONDS,
        _MAX_RETRIES,
        _TITLE_SIMILARITY_THRESHOLD,
        _normalize_title,
        _similarity,
        exact_normalized_title,
        generic_title,
    )
except ImportError:
    from scripts._text_similarity import (
        _BACKOFF_SECONDS,
        _MAX_RETRIES,
        _TITLE_SIMILARITY_THRESHOLD,
        _normalize_title,
        _similarity,
        exact_normalized_title,
        generic_title,
    )


_API_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
_API_HOST = "www.ebi.ac.uk"
_API_PATH_PREFIX = "/europepmc/webservices/rest/"
_POLITE_EMAIL_ENV = "EUROPEPMC_POLITE_EMAIL"

# Europe PMC publishes no numeric per-second limit; its fair-use guidance
# asks for serial, paced requests. 1 req/s is the pacing the community
# clients settle on, so that is the floor here (slower than the Crossref
# polite pool on purpose — this is an unmetered public service).
_MIN_INTERVAL = 1.0

# resultType=core carries abstractText and full journal info; lite would
# drop the fields the title cross-check and the year tie-break read.
_RESULT_TYPE = "core"
_PAGE_SIZE = "5"


def _require_api_url(url: str) -> None:
    """Fence every request to the Europe PMC REST host AND path prefix.

    The host alone is not enough: www.ebi.ac.uk serves many unrelated EBI
    services, so a mangled path must not silently query one of those.
    The query is stripped from the message — it can carry the fair-use
    contact email, which must never land in logs or exception text
    (mirrors crossref_client.py / openalex_client.py, #495).
    """
    parsed = urllib.parse.urlsplit(url)
    redacted = urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, "", "")
    )
    if parsed.scheme != "https" or parsed.netloc != _API_HOST:
        raise EuropePmcUnavailable(f"Refusing non-Europe-PMC URL: {redacted}")
    if not parsed.path.startswith(_API_PATH_PREFIX):
        raise EuropePmcUnavailable(
            f"Refusing non-Europe-PMC path: {redacted}"
        )


def _extract_title(result: Mapping[str, Any]) -> str:
    """`title` is a plain string here (unlike Crossref's list).

    A null or non-string title is a missing title, never coerced.
    """
    title = result.get("title")
    if not isinstance(title, str):
        return ""
    return title


def _extract_year(result: Mapping[str, Any]) -> int | None:
    """`pubYear` is a string in the JSON (`"2011"`), sometimes absent."""
    raw = result.get("pubYear")
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.strip().isdigit():
        return int(raw.strip())
    return None


def _escape_query_value(value: str) -> str:
    """Neutralise the two characters that break a quoted Europe PMC field query.

    A double quote would close the phrase early and let the rest of a
    title be read as query syntax (`AND`, `OR`, a field prefix); a
    backslash would escape the closing quote. Both are dropped rather
    than escaped, because Europe PMC's quoted-phrase grammar has no
    documented escape sequence, and a title's meaning survives losing
    them (the exact-title gate re-checks the record's own title anyway).
    """
    return value.replace("\\", " ").replace('"', " ")


class EuropePmcUnavailable(Exception):
    """Europe PMC API degraded -- caller MUST report 'unreachable', not 'unmatched'."""


class EuropePmcClient:
    """Lookup-by-(DOI | PMID | exact title) client for Europe PMC.

    Concurrency note: rate-limit pacing is per-instance.
    """

    def __init__(self, polite_email: str | None = None):
        self._polite_email = polite_email or os.environ.get(_POLITE_EMAIL_ENV)
        self._min_interval = _MIN_INTERVAL
        self._last_request_at: float | None = None
        self._user_agent = "ARS-europepmc-client"

    def _throttle(self) -> None:
        if self._last_request_at is None:
            return
        # time.monotonic for elapsed measurement: NTP / manual clock
        # adjustments can make time.time go backward, producing negative
        # elapsed and either a huge sleep or none. Aligns with the
        # sibling clients.
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)

    def _search(self, query: str) -> list[dict[str, Any]]:
        """Run one search and return the result records (possibly empty).

        Raises EuropePmcUnavailable on transport failure or on a 200 whose
        body is not a usable search response — an empty list means
        'queried fine, no hit', so a malformed body must never reduce to
        one.
        """
        params = {
            "query": query,
            "format": "json",
            "resultType": _RESULT_TYPE,
            "pageSize": _PAGE_SIZE,
        }
        if self._polite_email:
            params["email"] = self._polite_email
        url = f"{_API_BASE}/search?" + urllib.parse.urlencode(params)
        _require_api_url(url)
        req = urllib.request.Request(url, headers={"User-Agent": self._user_agent})

        self._throttle()
        self._last_request_at = time.monotonic()

        for attempt in range(_MAX_RETRIES + 1):
            try:
                # URL is fixed-host, fixed-path HTTPS after _require_api_url().
                with urllib.request.urlopen(req, timeout=30) as resp:  # nosec B310
                    # Narrow except: a mid-stream socket drop, a garbled
                    # body, or an HTML error page served with status 200
                    # surfaces as EuropePmcUnavailable, so one transient
                    # failure degrades this resolver instead of being read
                    # as 'no such paper'.
                    try:
                        body = resp.read()
                        data = json.loads(body.decode("utf-8"))
                    except (
                        OSError,
                        http.client.HTTPException,
                        UnicodeDecodeError,
                        json.JSONDecodeError,
                    ) as e:
                        # http.client.HTTPException covers IncompleteRead
                        # (truncated body), which does not inherit OSError.
                        raise EuropePmcUnavailable(
                            f"Europe PMC response read/parse failed: {e}"
                        ) from e
                    if not isinstance(data, dict):
                        raise EuropePmcUnavailable(
                            f"Europe PMC response is a JSON {type(data).__name__}, "
                            "not an object"
                        )
                    result_list = data.get("resultList")
                    if result_list is None:
                        # A well-formed search response always carries
                        # resultList, even at hitCount 0. Its absence means
                        # an error envelope, not a miss.
                        raise EuropePmcUnavailable(
                            "Europe PMC response has no resultList"
                        )
                    if not isinstance(result_list, dict):
                        raise EuropePmcUnavailable(
                            "Europe PMC resultList is not an object"
                        )
                    results = result_list.get("result", [])
                    if not isinstance(results, list):
                        raise EuropePmcUnavailable(
                            "Europe PMC resultList.result is not a list"
                        )
                    if not all(isinstance(r, dict) for r in results):
                        raise EuropePmcUnavailable(
                            "Europe PMC resultList.result holds a non-object entry"
                        )
                    return results
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < _MAX_RETRIES:
                    time.sleep(_BACKOFF_SECONDS)
                    # Refresh the throttle anchor after backoff so the next
                    # _search paces against actual wake time.
                    self._last_request_at = time.monotonic()
                    continue
                raise EuropePmcUnavailable(
                    f"Europe PMC HTTP {e.code}: {e.reason}"
                ) from e
            except (OSError, http.client.HTTPException) as e:
                raise EuropePmcUnavailable(
                    f"Europe PMC network error: {e}"
                ) from e

        raise EuropePmcUnavailable("Europe PMC rate limit exhausted after retries")

    def _id_lookup_with_title_check(
        self, query: str, expected_title: str | None,
    ) -> dict[str, Any] | None:
        """Shared ID-lookup body: one hit, then the exact-title gate.

        Returns the record on a match; None on no hit, on a blank title on
        either side (nothing was cross-checked), or on an ID_MISMATCH.
        """
        results = self._search(query)
        if not results:
            return None
        record = results[0]
        title = _extract_title(record)
        reference_title = expected_title or ""
        # Two empty strings score 1.0, so require text on both sides before
        # scoring (#1163): a record with no title, or a null reference
        # title, was not cross-checked and cannot confirm the identifier.
        if not _normalize_title(title) or not _normalize_title(reference_title):
            return None
        if _similarity(title, reference_title) < _TITLE_SIMILARITY_THRESHOLD:
            return None  # ID_MISMATCH
        # #1146: an identifier hit is accepted only on an exact normalized
        # title, so a correction, a Part II, or a same-ratio companion
        # cannot be read as the cited work.
        if not exact_normalized_title(reference_title, title):
            return None
        return record

    def doi_lookup_with_title_check(
        self, doi: str, expected_title: str | None,
    ) -> dict[str, Any] | None:
        """DOI lookup with a mandatory exact-normalized-title cross-check."""
        if not doi or not doi.strip():
            return None
        return self._id_lookup_with_title_check(
            f'DOI:"{_escape_query_value(doi.strip())}"', expected_title,
        )

    def pmid_lookup_with_title_check(
        self, pmid: str | int, expected_title: str | None,
    ) -> dict[str, Any] | None:
        """PMID lookup with a mandatory exact-normalized-title cross-check.

        `SRC:MED` scopes the external id to the MEDLINE namespace, so a
        PMID is not matched against a same-numbered PMC or preprint id.
        """
        pmid_str = str(pmid).strip()
        # A PMID is digits. Anything else is not one, and must not be sent
        # as query syntax.
        if not pmid_str.isdigit():
            return None
        return self._id_lookup_with_title_check(
            f"EXT_ID:{pmid_str} AND SRC:MED", expected_title,
        )

    def title_search(
        self, title: str | None, year: int | None = None,
    ) -> dict[str, Any] | None:
        """Title search under the #431 exact-title-or-bust gate.

        A candidate matches iff it clears the 0.70 ratio AND its title is
        an exact normalized match. On this path no identifier can
        corroborate, so a generic title is not promoted either. Returns
        the best exact candidate, or None — a title-keyed miss is
        `unresolvable`, never a positive match.
        """
        # A null or punctuation-only title matches a missing hit at
        # similarity 1.0. Do not send that search (#1177).
        if title is None or not _normalize_title(title):
            return None
        if generic_title(title):
            return None
        results = self._search(f'TITLE:"{_escape_query_value(title)}"')
        scored = []
        for cand in results:
            cand_title = _extract_title(cand)
            sim = _similarity(cand_title, title)
            if sim < _TITLE_SIMILARITY_THRESHOLD:
                continue
            if not exact_normalized_title(title, cand_title):
                continue
            year_match = year is not None and _extract_year(cand) == year
            score = sim + (0.05 if year_match else 0.0)
            scored.append((cand, score))
        if not scored:
            return None
        scored.sort(key=lambda cand_score: (-cand_score[1],))
        return scored[0][0]
