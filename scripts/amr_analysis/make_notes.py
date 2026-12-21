#!/usr/bin/env python3
"""Write Obsidian literature notes from VERIFIED metadata only.

Reads verified.json (output of verify_dois.py) plus a ranking/annotation
file, and renders one note per DOI in the vault's
templates/literature-note-zotero.md shape. Fields the author must fill
himself (evidence_tier, showed, did_not_show, inhibitor_only, Notes) are
left blank or as TODO, per the project rule that those are his judgement.

Nothing is written for a DOI whose metadata was not returned by a
service: it is listed in unverified.md instead.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path


def clean(t: str) -> str:
    t = re.sub(r"<[^>]+>", "", t or "")
    t = t.replace("&lt;", "").replace("&gt;", "").replace("&amp;", "&")
    t = unicodedata.normalize("NFC", t)
    return " ".join(t.split()).rstrip(".")


def citekey(authors, year, doi) -> str:
    sur = "anon"
    if isinstance(authors, list) and authors:
        sur = authors[0].split()[0]
    elif isinstance(authors, str) and authors.strip():
        sur = authors.split(",")[0].split()[0]
    sur = re.sub(r"[^A-Za-z]", "", sur).lower() or "anon"
    return f"{sur}{year or ''}" if sur else doi.replace("/", "_")


def main(verified_path: str, meta_path: str, out_dir: str) -> int:
    ver = json.loads(Path(verified_path).read_text(encoding="utf-8"))
    meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    unverified, written = [], []
    used = set()
    for rank, item in enumerate(meta["reading_list"], start=1):
        doi = item["doi"].lower()
        v = ver.get(doi, {})
        cr, ep = v.get("crossref"), v.get("europepmc")
        src = cr if isinstance(cr, dict) else (ep if isinstance(ep, dict) else None)
        if src is None:
            unverified.append((doi, item.get("why", ""), str(cr), str(ep)))
            continue
        title = clean(src.get("title", ""))
        year = src.get("year", "")
        journal = clean(src.get("container", ""))
        if isinstance(cr, dict) and cr.get("authors"):
            authors = "; ".join(cr["authors"][:12]) + (" et al." if len(cr["authors"]) > 12 else "")
        elif isinstance(ep, dict):
            authors = clean(ep.get("authors", ""))
        else:
            authors = ""
        key = citekey(cr.get("authors") if isinstance(cr, dict) else None, year, doi)
        base = key
        n = 1
        while key in used:
            n += 1
            key = f"{base}{chr(ord('a') + n - 1)}"
        used.add(key)
        pmid = ep.get("pmid", "") if isinstance(ep, dict) else ""
        cited = ep.get("cited_by", "") if isinstance(ep, dict) else ""
        is_rev = ep.get("is_review", "") if isinstance(ep, dict) else ""
        body = f"""---
citekey: "{key}"
doi: "{doi}"
title: "{title.replace('"', "'")}"
authors: "{authors.replace('"', "'")}"
year: {year}
journal: "{journal.replace('"', "'")}"
pmid: "{pmid}"
claim_type: {item.get('claim_type', '')}
evidence_tier:        # YOU fill this in
showed: ""           # YOU fill this in
did_not_show: ""     # YOU fill this in
inhibitor_only:      # YOU fill this in (true/false)
reading_rank: {rank}
read_status: unread
section: {item.get('section', '')}
tags: [literature, efflux-prediction]
---

# {title}

> [!info] Verified {meta['verified_on']}
> DOI resolved in Crossref{' and Europe PMC' if isinstance(ep, dict) else ' only (not found in Europe PMC)'}; titles agree: {v.get('titles_agree')}.
> Europe PMC citation count at verification: {cited}. Indexed as review: {is_rev}.
> Metadata above comes from those services, not from Claude.

**Why it is on the list (rank {rank}/{len(meta['reading_list'])}):** {item.get('why', '')}

**What to check when you read it:** {item.get('check', '')}

{{% persist "notes" %}}
## Notes
- Strain / background:
- Methods (MIC standard, assay, replicates):
- Key result:

## Claims this supports or contradicts
-
{{% endpersist %}}
"""
        safe = re.sub(r"[^A-Za-z0-9 ._-]", "", f"{key} - {title}")[:110].strip()
        (out / f"{safe}.md").write_text(body, encoding="utf-8")
        written.append((rank, key, safe, doi, title))
    if unverified:
        lines = ["# DOIs that did not verify", "",
                 "Each line: DOI, why it was wanted, Crossref result, Europe PMC result.",
                 "No note was written for these; an unreachable service is not a missing paper.", ""]
        for d, why, c, e in unverified:
            lines.append(f"- `{d}` — {why}\n  - Crossref: {c[:120]}\n  - Europe PMC: {e[:120]}")
        (out / "_unverified DOIs.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(written)} notes, {len(unverified)} unverified")
    json.dump([{"rank": r, "citekey": k, "file": f, "doi": d, "title": t}
               for r, k, f, d, t in written],
              open("notes_written.json", "w"), indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
