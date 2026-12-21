#!/usr/bin/env python3
"""Count allele-level vs gene-level entries in the AMRFinderPlus Reference Gene Catalog,
for efflux-related entries and overall.

An entry is allele-level when its `allele` column is non-empty (the node names a
specific allele); otherwise it is gene-family-level. Entries with subtype POINT
are point-mutation nodes, counted separately.
Efflux entries are those whose product_name or gene_family matches an efflux
vocabulary; the matched strings are written out so the classification is auditable.
"""
import csv, re, sys, json, collections

EFFLUX = re.compile(
    r"efflux|multidrug transport|RND|MFS transporter|MATE |SMR |ABC transporter.*resist"
    r"|acr[ABDEFRSZ]?\b|mex[A-Z]|ade[A-Z]|mtr[CDEFR]|cme[ABCR]|oqx[AB]|tet\(?[ABCDEKLMZ]\)?"
    r"|mdt[A-Z]|emr[ABDKY]|mac[AB]|nor[ABCM]|mef\(|msr\(|qac|smeD|smeE|tmex|toprJ|far[AB]|lde|cdeA",
    re.I)

def main(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8", errors="replace"), delimiter="\t"))
    out = {"catalog_rows": len(rows)}
    def bucket(rs):
        c = collections.Counter()
        for r in rs:
            allele = (r.get("allele") or "").strip()
            sub = (r.get("subtype") or "").strip()
            if sub == "POINT":
                c["point_mutation_node"] += 1
            elif allele:
                c["allele_level"] += 1
            else:
                c["gene_family_level"] += 1
        return dict(c)
    amr = [r for r in rows if (r.get("type") or "").strip() == "AMR"]
    efflux = [r for r in amr if EFFLUX.search((r.get("product_name") or "") + " " + (r.get("gene_family") or ""))]
    out["all_rows"] = bucket(rows)
    out["type_AMR_rows"] = {"n": len(amr), **bucket(amr)}
    out["type_AMR_efflux_rows"] = {"n": len(efflux), **bucket(efflux)}
    out["efflux_gene_families"] = sorted({(r.get("gene_family") or "").strip() for r in efflux})
    # resistance-class spread of the efflux subset
    out["efflux_classes"] = collections.Counter((r.get("class") or "") for r in efflux).most_common(12)
    json.dump(out, open("amrfinder_counts.json", "w"), indent=2)
    for k in ["catalog_rows", "all_rows", "type_AMR_rows", "type_AMR_efflux_rows"]:
        print(k, out[k])
    print("efflux families:", len(out["efflux_gene_families"]))
    print(out["efflux_classes"])

if __name__ == "__main__":
    main(sys.argv[1])
