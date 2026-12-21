#!/usr/bin/env python3
"""Run a documented, reproducible topical search against Europe PMC.

`europepmc_client.py` is a *lookup* client (one DOI / PMID / exact title
-> one record). A review also needs a *search* record: the exact query
strings, the database, the date run, and the hit count each returned,
so the search section of the review can be reproduced and so MDPI /
Frontiers provenance requests can be answered. This script produces that.

Input: a JSON file listing the searches, for example

    {
      "label": "campylobacter-efflux-2017-2026",
      "searches": [
        {"id": "Q1", "purpose": "core efflux terms",
         "query": "TITLE_ABS:\\"campylobacter\\" AND TITLE_ABS:\\"efflux\\""}
      ]
    }

Output (in --out-dir):
  * <label>_search_log.md   human-readable log (query, date, hit count)
  * <label>_records.csv     one row per unique record, with the query ids
                            that found it (deduplicated on DOI, else PMID,
                            else Europe PMC id)
  * <label>_raw.json        the run metadata and every record as returned

Nothing here decides relevance. Screening is a human step.

Network: only https://www.ebi.ac.uk/europepmc/webservices/rest/ is
contacted (same fence as europepmc_client.py). A failed request stops
the run with an error rather than logging a partial hit count as real.

Usage:
    python3 scripts/europepmc_search_log.py searches.json --out-dir out/
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterable

try:
    from europepmc_client import (
        _API_BASE,
        EuropePmcUnavailable,
        _require_api_url,
    )
except ImportError:  # pragma: no cover - package-style import
    from scripts.europepmc_client import (
        _API_BASE,
        EuropePmcUnavailable,
        _require_api_url,
    )

_PAGE_SIZE = 1000          # Europe PMC maximum for cursorMark paging
_MIN_INTERVAL = 1.0        # fair-use pacing, matches europepmc_client.py
_MAX_RECORDS = 5000        # hard stop so a typo cannot page the whole index
_USER_AGENT = "ARS-europepmc-search-log"


def _fetch_page(query: str, cursor: str, email: str | None) -> dict[str, Any]:
    """One paged search request. Raises EuropePmcUnavailable on any failure."""
    params = {
        "query": query,
        "format": "json",
        "resultType": "lite",   # title, authors, journal, year, ids
        "pageSize": str(_PAGE_SIZE),
        "cursorMark": cursor,
    }
    if email:
        params["email"] = email
    url = f"{_API_BASE}/search?" + urllib.parse.urlencode(params)
    _require_api_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise EuropePmcUnavailable(f"Europe PMC search failed: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("resultList"), dict):
        raise EuropePmcUnavailable("Europe PMC returned no resultList")
    return data


def run_search(query: str, email: str | None = None,
               fetch=_fetch_page) -> tuple[int, list[dict[str, Any]]]:
    """Return (hitCount, all records) for one query, paging with cursorMark."""
    cursor = "*"
    records: list[dict[str, Any]] = []
    hit_count: int | None = None
    while True:
        data = fetch(query, cursor, email)
        if hit_count is None:
            hit_count = int(data.get("hitCount", 0))
            if hit_count > _MAX_RECORDS:
                raise EuropePmcUnavailable(
                    f"{hit_count} hits exceeds the {_MAX_RECORDS} cap; narrow the query"
                )
        page = data["resultList"].get("result", [])
        records.extend(page)
        nxt = data.get("nextCursorMark")
        if not page or not nxt or nxt == cursor or len(records) >= hit_count:
            break
        cursor = nxt
        time.sleep(_MIN_INTERVAL)
    return hit_count or 0, records


def dedup_key(rec: dict[str, Any]) -> str:
    """DOI (lower-cased) first, then PMID, then Europe PMC source:id."""
    doi = (rec.get("doi") or "").strip().lower()
    if doi:
        return f"doi:{doi}"
    if rec.get("pmid"):
        return f"pmid:{rec['pmid']}"
    return f"{rec.get('source', '')}:{rec.get('id', '')}"


def merge(results: Iterable[tuple[str, list[dict[str, Any]]]]) -> list[dict[str, Any]]:
    """Merge per-query record lists into unique rows that remember which queries hit."""
    rows: dict[str, dict[str, Any]] = {}
    for qid, recs in results:
        for r in recs:
            k = dedup_key(r)
            row = rows.setdefault(k, {
                "key": k,
                "doi": r.get("doi", ""),
                "pmid": r.get("pmid", ""),
                "pmcid": r.get("pmcid", ""),
                "year": r.get("pubYear", ""),
                "title": r.get("title", ""),
                "authors": r.get("authorString", ""),
                "journal": r.get("journalTitle", ""),
                "pub_type": r.get("pubType", ""),
                "source": r.get("source", ""),
                "queries": [],
            })
            if qid not in row["queries"]:
                row["queries"].append(qid)
    out = list(rows.values())
    # Newest first, then title, so the CSV order is stable between runs.
    out.sort(key=lambda x: (-int(x["year"] or 0), x["title"].lower()))
    return out


def write_outputs(spec: dict[str, Any], per_query: list[dict[str, Any]],
                  rows: list[dict[str, Any]], out_dir: Path, run_at: str) -> None:
    label = spec["label"]
    out_dir.mkdir(parents=True, exist_ok=True)
    md = [
        f"# Search log: {label}",
        "",
        f"- Database: Europe PMC REST API ({_API_BASE}/search), which indexes "
        "PubMed/MEDLINE, PubMed Central, Agricola and preprint servers",
        f"- Run at (UTC): {run_at}",
        f"- Tool: scripts/europepmc_search_log.py (resultType=lite, cursorMark paging)",
        f"- Unique records after DOI/PMID deduplication: {len(rows)}",
        "",
        "| ID | Purpose | Query | Hits |",
        "|---|---|---|---|",
    ]
    for q in per_query:
        qtext = q["query"].replace("|", "\\|")
        md.append(f"| {q['id']} | {q.get('purpose', '')} | `{qtext}` | {q['hit_count']} |")
    md += ["", "Screening is a separate, human step; hit counts are not relevance counts.", ""]
    (out_dir / f"{label}_search_log.md").write_text("\n".join(md), encoding="utf-8")

    with open(out_dir / f"{label}_records.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols = ["key", "doi", "pmid", "pmcid", "year", "title", "authors",
                "journal", "pub_type", "source", "queries"]
        w.writerow(cols)
        for r in rows:
            w.writerow([";".join(r[c]) if c == "queries" else r[c] for c in cols])

    raw = {"label": label, "run_at_utc": run_at, "api": _API_BASE,
           "searches": per_query, "records": rows}
    (out_dir / f"{label}_raw.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec", type=Path, help="JSON file with label + searches")
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args(argv)

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    email = os.environ.get("EUROPEPMC_POLITE_EMAIL")
    run_at = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    per_query, results = [], []
    for s in spec["searches"]:
        try:
            hits, recs = run_search(s["query"], email)
        except EuropePmcUnavailable as e:
            print(f"{s['id']}: Europe PMC unreachable or refused: {e}", file=sys.stderr)
            return 2
        per_query.append({**s, "hit_count": hits, "retrieved": len(recs)})
        results.append((s["id"], recs))
        print(f"{s['id']}: {hits} hits", file=sys.stderr)
        time.sleep(_MIN_INTERVAL)
    rows = merge(results)
    write_outputs(spec, per_query, rows, args.out_dir, run_at)
    print(f"{len(rows)} unique records -> {args.out_dir}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
