#!/usr/bin/env python3
"""Run a documented, reproducible Europe PMC literature search and log it.

Built on `europepmc_client.py` (same host/path fence, same 1 req/s pacing,
same 429 back-off, same "outage is unreachable, never a miss" rule). The
lookup client answers "does this one paper exist?"; this script answers
"what did this query return, on which date, with how many hits?", which
is what a review's search-strategy statement needs (MDPI and Frontiers
both ask for it).

Input: a JSON search plan
    {
      "title": "...",
      "searches": [
        {"id": "S1", "purpose": "...", "query": "<Europe PMC syntax>",
         "max_records": 300}
      ]
    }

Output (in --out DIR):
    search_log.md     human-readable log: date, database, query, hit count
    search_log.json   the same, machine-readable
    records.csv       every retrieved record, de-duplicated across searches,
                      with the search ids that found it

Usage:
    python scripts/europepmc_search_log.py PLAN.json --out OUTDIR

No randomness is involved; re-running the plan on another date gives the
index as it stands on that date, so the log records the date and the
Europe PMC API version reported in each response.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import http.client
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    from europepmc_client import (
        _API_BASE,
        EuropePmcClient,
        EuropePmcUnavailable,
        _require_api_url,
    )
    from _text_similarity import _BACKOFF_SECONDS, _MAX_RETRIES
except ImportError:  # imported as scripts.europepmc_search_log
    from scripts.europepmc_client import (
        _API_BASE,
        EuropePmcClient,
        EuropePmcUnavailable,
        _require_api_url,
    )
    from scripts._text_similarity import _BACKOFF_SECONDS, _MAX_RETRIES

# Europe PMC allows up to 1000 per page; 100 keeps each response small.
_PAGE_SIZE = 100


class EuropePmcSearchClient(EuropePmcClient):
    """Adds a paged search that also returns hitCount and the API version."""

    def search_page(
        self, query: str, cursor: str = "*", page_size: int = _PAGE_SIZE,
    ) -> dict[str, Any]:
        """One page of results.

        Returns {"hitCount": int, "version": str, "results": [...],
        "nextCursorMark": str | None}. Raises EuropePmcUnavailable on any
        transport or body failure, so a failed search is never logged as
        zero hits.
        """
        params = {
            "query": query,
            "format": "json",
            "resultType": "core",
            "pageSize": str(page_size),
            "cursorMark": cursor,
        }
        if self._polite_email:
            params["email"] = self._polite_email
        url = f"{_API_BASE}/search?" + urllib.parse.urlencode(params)
        _require_api_url(url)
        req = urllib.request.Request(url, headers={"User-Agent": self._user_agent})

        for attempt in range(_MAX_RETRIES + 1):
            self._throttle()
            self._last_request_at = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310
                    try:
                        data = json.loads(resp.read().decode("utf-8"))
                    except (OSError, http.client.HTTPException,
                            UnicodeDecodeError, json.JSONDecodeError) as e:
                        raise EuropePmcUnavailable(
                            f"Europe PMC response read/parse failed: {e}") from e
                break
            except urllib.error.HTTPError as e:
                # 429 and transient 5xx (Europe PMC returns 503 under load)
                # are retried; anything else is an outage for this search.
                if (e.code == 429 or 500 <= e.code < 600) and attempt < _MAX_RETRIES:
                    time.sleep(_BACKOFF_SECONDS * (attempt + 1))
                    continue
                raise EuropePmcUnavailable(f"Europe PMC HTTP {e.code}") from e
            except (OSError, http.client.HTTPException) as e:
                raise EuropePmcUnavailable(f"Europe PMC network error: {e}") from e
        else:
            raise EuropePmcUnavailable("Europe PMC rate limit exhausted")

        # Same body checks as the lookup client: a malformed body must not
        # turn into "0 hits".
        if not isinstance(data, dict) or not isinstance(data.get("resultList"), dict):
            raise EuropePmcUnavailable("Europe PMC response has no resultList object")
        results = data["resultList"].get("result", [])
        hit_count = data.get("hitCount")
        if not isinstance(results, list) or not isinstance(hit_count, int):
            raise EuropePmcUnavailable("Europe PMC response missing hitCount/result list")
        return {
            "hitCount": hit_count,
            "version": str(data.get("version", "")),
            "results": [r for r in results if isinstance(r, dict)],
            "nextCursorMark": data.get("nextCursorMark"),
        }

    def search_all(self, query: str, max_records: int) -> dict[str, Any]:
        """Page through a query until max_records or the end of the hits."""
        cursor, records = "*", []
        first = None
        while len(records) < max_records:
            page = self.search_page(query, cursor,
                                    min(_PAGE_SIZE, max_records - len(records)))
            first = first or page
            records.extend(page["results"])
            nxt = page["nextCursorMark"]
            if not page["results"] or not nxt or nxt == cursor:
                break
            cursor = nxt
        return {"hitCount": first["hitCount"], "version": first["version"],
                "records": records}


def _record_row(r: dict[str, Any]) -> dict[str, Any]:
    """Flatten the fields a screener needs."""
    journal = ((r.get("journalInfo") or {}).get("journal") or {}).get("title", "")
    pub_types = (r.get("pubTypeList") or {}).get("pubType", [])
    return {
        "id": f"{r.get('source', '')}:{r.get('id', '')}",
        "doi": (r.get("doi") or "").lower(),
        "pmid": r.get("pmid", ""),
        "year": r.get("pubYear", ""),
        "title": r.get("title", ""),
        "authors": r.get("authorString", ""),
        "journal": journal or r.get("bookOrReportDetails", {}).get("publisher", ""),
        "pub_types": "; ".join(pub_types) if isinstance(pub_types, list) else str(pub_types),
        "cited_by": r.get("citedByCount", 0),
        "abstract": (r.get("abstractText") or "").replace("\n", " "),
    }


def run(plan_path: Path, out_dir: Path) -> int:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    client = EuropePmcSearchClient()
    run_date = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    log, rows = [], {}
    for s in plan["searches"]:
        try:
            res = client.search_all(s["query"], int(s.get("max_records", 200)))
        except EuropePmcUnavailable as e:
            # Logged as unreachable, never as zero hits.
            log.append({**s, "status": "unreachable", "error": str(e)})
            continue
        for r in res["records"]:
            row = _record_row(r)
            key = row["doi"] or row["id"]
            if key in rows:
                rows[key]["found_by"] += f";{s['id']}"
            else:
                rows[key] = {**row, "found_by": s["id"]}
        log.append({**s, "status": "ok", "hit_count": res["hitCount"],
                    "retrieved": len(res["records"]), "api_version": res["version"]})

    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {"title": plan.get("title", ""), "database": "Europe PMC REST API",
            "endpoint": f"{_API_BASE}/search", "run_date": run_date,
            "unique_records": len(rows), "searches": log}
    (out_dir / "search_log.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    lines = [f"# Search log: {meta['title']}", "",
             f"- Database: Europe PMC (REST API `{meta['endpoint']}`)",
             f"- Run: {run_date}",
             f"- Unique records retrieved across searches: {len(rows)}", "",
             "| ID | Purpose | Hits | Retrieved | Status |",
             "|---|---|---|---|---|"]
    for e in log:
        lines.append(f"| {e['id']} | {e.get('purpose', '')} | {e.get('hit_count', '-')} "
                     f"| {e.get('retrieved', '-')} | {e['status']} |")
    lines += ["", "## Query strings (exact, Europe PMC syntax)", ""]
    for e in log:
        lines += [f"**{e['id']}**", "", "```", e["query"], "```", ""]
    (out_dir / "search_log.md").write_text("\n".join(lines), encoding="utf-8")

    fields = ["found_by", "id", "doi", "pmid", "year", "title", "authors",
              "journal", "pub_types", "cited_by", "abstract"]
    with open(out_dir / "records.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for row in sorted(rows.values(), key=lambda x: -int(x["cited_by"] or 0)):
            w.writerow(row)
    print("\n".join(lines[:8 + len(log)]))
    return 0 if all(e["status"] == "ok" for e in log) else 2


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    return run(a.plan, a.out)


if __name__ == "__main__":
    sys.exit(main())
