#!/usr/bin/env python3
"""Run a documented Europe PMC literature search and write a search log.

Reproducible-search companion to `europepmc_client.py` (which only does
ID / exact-title lookups). Given a JSON query plan, this script runs each
query against the Europe PMC REST `search` endpoint, records the exact
query string, the run date (UTC), the database, and the hit count, and
saves every returned record so the screening step can be audited later.

Query plan format (JSON):
    {
      "name": "allelic-efflux-2026-12",
      "queries": [
        {"id": "Q1", "label": "CmeABC variants",
         "query": "(cmeB OR CmeABC) AND (variant OR mosaic)",
         "max_records": 500}
      ]
    }

Output (in --out directory):
    search_log.md    human-readable table: id, label, query, hits, retrieved
    records.jsonl    one line per (query id, record), fields below
    run.json         machine-readable run metadata

Usage:
    python3 scripts/europepmc_search_log.py plan.json --out runs/2026-12-21

Notes:
  * Europe PMC asks for serial, paced requests; one request per second.
  * Records are deduplicated across queries in `records.jsonl` by keeping
    every (query, record) pair but marking `first_seen_in` so counts per
    query stay honest and the union is easy to compute.
  * No API key is needed. Nothing personal is sent.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
MIN_INTERVAL = 1.0  # seconds between requests (fair use)
PAGE_SIZE = 1000    # Europe PMC maximum for resultType=core

KEEP_FIELDS = (
    "id", "source", "pmid", "pmcid", "doi", "title", "authorString",
    "pubYear", "pubType", "citedByCount", "isOpenAccess",
)


def _get(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "ARS-europepmc-search-log"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310 fixed host
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            # 429 = rate limit; 5xx = transient server error. Back off and retry.
            if (e.code == 429 or 500 <= e.code < 600) and attempt < 3:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def _flatten(rec: dict) -> dict:
    out = {k: rec.get(k) for k in KEEP_FIELDS}
    ji = (rec.get("journalInfo") or {}).get("journal") or {}
    out["journal"] = ji.get("title")
    pt = rec.get("pubTypeList") or {}
    out["pubTypes"] = pt.get("pubType") if isinstance(pt, dict) else None
    out["abstract"] = rec.get("abstractText")
    return out


def run_query(query: str, max_records: int) -> tuple[int, list[dict]]:
    """Return (hitCount, records) for one query, paging with cursorMark."""
    cursor = "*"
    records: list[dict] = []
    hit_count = 0
    while True:
        data = _get({
            "query": query, "format": "json", "resultType": "core",
            "pageSize": min(PAGE_SIZE, max_records), "cursorMark": cursor,
        })
        hit_count = int(data.get("hitCount", 0))
        page = (data.get("resultList") or {}).get("result") or []
        records.extend(_flatten(r) for r in page)
        nxt = data.get("nextCursorMark")
        time.sleep(MIN_INTERVAL)
        if not page or not nxt or nxt == cursor or len(records) >= max_records:
            break
        cursor = nxt
    return hit_count, records[:max_records]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    started = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")

    seen: dict[str, str] = {}
    rows = []
    with (args.out / "records.jsonl").open("w", encoding="utf-8") as fh:
        for q in plan["queries"]:
            hits, recs = run_query(q["query"], int(q.get("max_records", 500)))
            for r in recs:
                key = (r.get("doi") or "").lower() or f"{r.get('source')}:{r.get('id')}"
                r["query_id"] = q["id"]
                r["first_seen_in"] = seen.setdefault(key, q["id"])
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            rows.append({**q, "hits": hits, "retrieved": len(recs)})
            print(f"{q['id']}: {hits} hits, {len(recs)} retrieved")

    meta = {"plan": plan.get("name"), "database": "Europe PMC REST search (core)",
            "endpoint": API, "run_utc": started, "unique_records": len(seen),
            "queries": rows}
    (args.out / "run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    lines = [f"# Search log: {plan.get('name')}", "",
             f"- Database: Europe PMC (REST `search`, resultType=core)",
             f"- Run (UTC): {started}",
             f"- Unique records across queries: {len(seen)}", "",
             "| ID | Label | Query | Hits | Retrieved |", "|---|---|---|---|---|"]
    for r in rows:
        qtxt = r["query"].replace("|", "\\|")
        lines.append(f"| {r['id']} | {r['label']} | `{qtxt}` | {r['hits']} | {r['retrieved']} |")
    (args.out / "search_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
