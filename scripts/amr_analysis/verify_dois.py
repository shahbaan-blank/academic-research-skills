#!/usr/bin/env python3
"""Verify a reading list's DOIs against Crossref and Europe PMC.

Input: a text file, one DOI per line, optional "<doi>\t<expected title>".
Output: JSON with, per DOI, the metadata each service returns (title,
container, year, authors, type) and whether the two agree on the title.
A service failure is reported as "unreachable", never as "not found".
No metadata is taken from memory: a note is written only from what a
service returned.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "ARS-reading-list-check"


def _get(url: str, tries: int = 4):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if a == tries - 1:
                raise
        except OSError:
            if a == tries - 1:
                raise
        time.sleep(3 * (a + 1))
    return None


def crossref(doi: str) -> dict | str:
    try:
        d = _get("https://api.crossref.org/works/" + urllib.parse.quote(doi))
    except Exception as e:
        return f"unreachable: {e}"
    if d is None:
        return "not_found"
    m = d.get("message", {})
    auth = m.get("author", []) or []
    return {
        "title": (m.get("title") or [""])[0],
        "container": (m.get("container-title") or [""])[0],
        "year": ((m.get("issued") or {}).get("date-parts") or [[None]])[0][0],
        "authors": [f"{a.get('family','')} {a.get('given','')}".strip() for a in auth],
        "type": m.get("type", ""),
        "volume": m.get("volume", ""), "page": m.get("page", ""),
    }


def epmc(doi: str) -> dict | str:
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": f'DOI:"{doi}"', "format": "json", "resultType": "core", "pageSize": 1})
    try:
        d = _get(url)
    except Exception as e:
        return f"unreachable: {e}"
    res = ((d or {}).get("resultList") or {}).get("result") or []
    if not res:
        return "not_found"
    r = res[0]
    return {
        "title": r.get("title", ""),
        "container": ((r.get("journalInfo") or {}).get("journal") or {}).get("title", ""),
        "year": r.get("pubYear", ""), "pmid": r.get("pmid", ""),
        "authors": r.get("authorString", ""),
        "cited_by": r.get("citedByCount", 0),
        "is_review": "review" in str((r.get("pubTypeList") or {}).get("pubType", "")).lower(),
    }


def norm(t: str) -> str:
    t = t.lower()
    for a, b in [("&lt;", "<"), ("&gt;", ">")]:
        t = t.replace(a, b)
    out, skip = [], False
    for ch in t:
        if ch == "<":
            skip = True
        elif ch == ">":
            skip = False
        elif not skip:
            out.append(ch if ch.isalnum() else " ")
    return " ".join("".join(out).split())


def main() -> int:
    lines = [l.strip() for l in Path(sys.argv[1]).read_text().splitlines() if l.strip()
             and not l.startswith("#")]
    out = {}
    for line in lines:
        doi = line.split("\t")[0].strip().lower()
        c, e = crossref(doi), epmc(doi)
        agree = None
        if isinstance(c, dict) and isinstance(e, dict):
            agree = norm(c["title"]) == norm(e["title"])
        out[doi] = {"crossref": c, "europepmc": e, "titles_agree": agree}
        tag = "OK " if agree else ("?? " if agree is None else "MISMATCH ")
        name = c["title"][:70] if isinstance(c, dict) else str(c)[:70]
        print(f"{tag}{doi}  {name}")
        time.sleep(1.1)
    Path(sys.argv[2]).write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
