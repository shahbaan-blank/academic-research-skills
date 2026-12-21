#!/usr/bin/env python3
"""Run a documented, reproducible Europe PMC topic search and log it.

`europepmc_client.py` answers "does this reference exist?". This script
answers the other question a review's Methods section has to report:
"what did you search, where, when, and how many records came back?".

Input is a JSON search plan:

    {
      "name": "efflux-methods-2026-12",
      "date_filter": "PUB_YEAR:[2016 TO 2026]",      # optional, ANDed to every query
      "queries": [
        {"id": "Q1", "label": "Hoechst accumulation",
         "query": "(TITLE:\\"efflux\\" OR ABSTRACT:\\"efflux\\") AND ...",
         "keep": 25, "sort": "CITED desc"}
      ]
    }

Output, written next to each other in --out-dir:

    <name>_log.md      human-readable log: run date (UTC), endpoint, every
                       query string verbatim, hit count, records kept
    <name>_records.json  every kept record (id, doi, pmid, title, abstract,
                       year, journal, citedByCount, pubType, first_seen_in)
                       keyed by query id, plus the kept and unique totals
    <name>_records.csv   one row per unique record, for import into Zotero or a
                       screening sheet; the abstract is left out of the CSV

A hit count is reported exactly as Europe PMC returned it on the run date.
Counts change as the index grows, so the log records the UTC timestamp and
a re-run is expected to differ slightly. An unreachable service is logged as
"unreachable", never as zero hits.

Usage:
    python3 scripts/europepmc_search_log.py plan.json --out-dir search_logs/
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import csv
from pathlib import Path
from typing import Any

_API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
_MIN_INTERVAL = 1.0  # seconds between requests; Europe PMC asks for paced, serial use
_TIMEOUT = 30
_RETRIES = 3
_BACKOFF = 2.0
_MAX_PAGE = 100  # Europe PMC pages hold at most 1000; 100 keeps responses small
_POLITE_EMAIL_ENV = "EUROPEPMC_POLITE_EMAIL"  # optional, as in europepmc_client.py:
# rides the `email` parameter under Europe PMC's fair use, and is never logged or
# written into an output file.
_RETRY_STATUS = (429, 500, 502, 503, 504)  # 5xx included: Europe PMC returns a real
# mid-run 503 under load, and one backoff recovers the query. Without the retry the
# whole query is logged unreachable, which is honest but loses it.


class SearchUnavailable(Exception):
    """Service unreachable or returned an unusable body: report, do not read as 0 hits."""


def _get(params: dict[str, Any]) -> dict[str, Any]:
    email = os.environ.get(_POLITE_EMAIL_ENV)
    if email:
        params = {**params, "email": email}
    url = _API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "ARS-europepmc-search-log"})
    for attempt in range(_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:  # nosec B310 fixed host
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in _RETRY_STATUS and attempt < _RETRIES:
                time.sleep(_BACKOFF * (attempt + 1))
                continue
            raise SearchUnavailable(f"HTTP {e.code}") from e
        except OSError as e:  # network error, read timeout, truncated body
            # A core-resultType page is large enough that a read timeout is a
            # transient event, not an answer. Retry it like a 503.
            if attempt < _RETRIES:
                time.sleep(_BACKOFF * (attempt + 1))
                continue
            raise SearchUnavailable(str(e)) from e
        except ValueError as e:  # body is not JSON: an error page, not a miss
            raise SearchUnavailable(str(e)) from e
        if not isinstance(data, dict) or not isinstance(data.get("resultList"), dict):
            raise SearchUnavailable("response has no resultList")
        if not isinstance(data.get("hitCount"), int):
            raise SearchUnavailable("response has no integer hitCount")
        return data
    raise SearchUnavailable("retries exhausted")


def _slim(rec: dict[str, Any]) -> dict[str, Any]:
    """Keep only the fields a reading list needs.

    `abstract` is present only under resultType=core, which is the default:
    screening on titles alone forces a second fetch per record.
    """
    pub_types = rec.get("pubTypeList", {}).get("pubType", []) if isinstance(rec.get("pubTypeList"), dict) else []
    return {
        "source": rec.get("source"),
        "id": rec.get("id"),
        "pmid": rec.get("pmid"),
        "doi": rec.get("doi"),
        "title": rec.get("title"),
        "authors": rec.get("authorString"),
        "year": rec.get("pubYear"),
        "journal": rec.get("journalTitle"),
        "cited_by": rec.get("citedByCount"),
        "pub_types": pub_types if isinstance(pub_types, list) else [pub_types],
        "abstract": rec.get("abstractText"),
    }


def _record_key(rec: dict[str, Any]) -> str:
    """Identity for cross-query deduplication.

    A DOI is the stable key where there is one; Europe PMC's own
    source:id pair is the fallback, since MEDLINE-only records often
    carry no DOI.
    """
    doi = (rec.get("doi") or "").strip().lower()
    return doi or f"{rec.get('source')}:{rec.get('id')}"


def run_query(
    query: str, keep: int, sort: str | None, result_type: str = "core",
) -> tuple[int, list[dict[str, Any]]]:
    """Return (hitCount, first `keep` records under `sort`)."""
    params: dict[str, Any] = {
        "query": query,
        "format": "json",
        "resultType": result_type,
        "pageSize": min(max(keep, 1), _MAX_PAGE),
        "cursorMark": "*",
    }
    if sort:
        params["sort"] = sort
    kept: list[dict[str, Any]] = []
    hit_count = None
    while True:
        data = _get(params)
        hit_count = data["hitCount"] if hit_count is None else hit_count
        page = data["resultList"].get("result", [])
        kept.extend(_slim(r) for r in page if isinstance(r, dict))
        nxt = data.get("nextCursorMark")
        if len(kept) >= keep or not page or not nxt or nxt == params["cursorMark"]:
            break
        params["cursorMark"] = nxt
        time.sleep(_MIN_INTERVAL)
    return hit_count, kept[:keep]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("."))
    args = ap.parse_args(argv)

    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    name = plan["name"]
    date_filter = plan.get("date_filter")
    run_at = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    result_type = plan.get("result_type", "core")
    rows, records = [], {}
    # Cross-query deduplication: `first_seen_in` names the query that first
    # returned a record, so per-query counts and the unique total are both
    # recoverable. A PRISMA identification count needs the unique total.
    first_seen: dict[str, str] = {}
    for q in plan["queries"]:
        full = f"({q['query']}) AND {date_filter}" if date_filter and not q.get("no_date_filter") else q["query"]
        try:
            hits, kept = run_query(
                full, int(q.get("keep", 20)), q.get("sort", "CITED desc"), result_type,
            )
            status = str(hits)
        except SearchUnavailable as e:
            hits, kept, status = None, [], f"unreachable ({e})"
        new_here = 0
        for rec in kept:
            key = _record_key(rec)
            if key in first_seen:
                rec["first_seen_in"] = first_seen[key]
            else:
                first_seen[key] = q["id"]
                rec["first_seen_in"] = q["id"]
                new_here += 1
        rows.append(
            (q["id"], q.get("label", ""), full, status, len(kept), new_here,
             q.get("sort", "CITED desc"))
        )
        records[q["id"]] = {"label": q.get("label", ""), "query": full, "hit_count": hits, "records": kept}
        print(f"{q['id']}: {status} hits, kept {len(kept)} ({new_here} new)", file=sys.stderr)
        time.sleep(_MIN_INTERVAL)

    total_kept = sum(r[4] for r in rows)

    lines = [
        f"# Search log: {name}",
        "",
        f"- Run: {run_at}",
        f"- Database: Europe PMC REST API (`{_API}`), resultType={result_type}",
        f"- Date filter ANDed to each query: `{date_filter or 'none'}`",
        f"- Plan file: `{args.plan.name}`",
        "- Hit counts are as returned on the run date; Europe PMC grows daily, so a re-run will differ slightly.",
        f"- Records kept across all queries: {total_kept}; unique records after cross-query "
        f"deduplication: {len(first_seen)}.",
        "",
        "| ID | Label | Hits | Kept | New | Sort | Query (verbatim) |",
        "|---|---|---|---|---|---|---|",
    ]
    for qid, label, full, status, n, new_here, sort in rows:
        escaped = full.replace("|", "\\|")  # keep the Markdown table intact
        lines.append(
            f"| {qid} | {label} | {status} | {n} | {new_here} | {sort} | `{escaped}` |"
        )
    (args.out_dir / f"{name}_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (args.out_dir / f"{name}_records.json").write_text(
        json.dumps(
            {
                "name": name,
                "run_at": run_at,
                "api": _API,
                "result_type": result_type,
                "date_filter": date_filter,
                "records_kept": total_kept,
                "unique_records": len(first_seen),
                "queries": records,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    # One row per unique record: keep it under the query that first returned it,
    # so the CSV row count equals the unique total in the log.
    unique_rows = [
        rec
        for qid, q in records.items()
        for rec in q["records"]
        if rec.get("first_seen_in") == qid
    ]
    fields = ["first_seen_in", "doi", "pmid", "source", "id", "year", "authors",
              "title", "journal", "cited_by", "pub_types"]
    with open(args.out_dir / f"{name}_records.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for rec in unique_rows:
            row = dict(rec)
            row["pub_types"] = "; ".join(str(t) for t in (row.get("pub_types") or []))
            w.writerow(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
