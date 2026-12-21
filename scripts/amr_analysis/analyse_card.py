#!/usr/bin/env python3
"""Count how CARD annotates efflux determinants: by detection-model type, and
whether resistance is tied to a specific allele/variant or to gene presence.

CARD's model types encode this directly:
  protein homolog model        -> presence/absence of the gene (gene-level)
  protein variant model        -> a named resistance variant (allele-level)
  rRNA gene variant model      -> a named rRNA variant (allele-level)
  protein overexpression model -> presence plus named regulator variants
  protein knockout model       -> loss of the gene
Efflux entries are those whose Resistance Mechanism names efflux.
"""
import csv, json, collections, sys, re

def main(card_dir):
    idx = list(csv.DictReader(open(f"{card_dir}/aro_index.tsv", encoding="utf-8",
                                   errors="replace"), delimiter="\t"))
    card = json.load(open(f"{card_dir}/card.json", encoding="utf-8", errors="replace"))
    # model type per model id, from card.json
    mtype = {}
    for k, v in card.items():
        if isinstance(v, dict) and "model_id" in v:
            mtype[str(v["model_id"])] = v.get("model_type", "")
    out = {"aro_index_rows": len(idx), "card_version": card.get("_version", "")}
    eff = [r for r in idx if "efflux" in (r.get("Resistance Mechanism") or "").lower()]
    def types(rs):
        return collections.Counter(mtype.get(str(r.get("Model ID")), "unknown") for r in rs)
    out["all_model_types"] = dict(types(idx))
    out["efflux_rows"] = len(eff)
    out["efflux_model_types"] = dict(types(eff))
    out["efflux_mechanism_labels"] = collections.Counter(
        r.get("Resistance Mechanism") for r in eff).most_common()
    fam = collections.Counter(r.get("AMR Gene Family") for r in eff)
    out["efflux_families_n"] = len(fam)
    out["efflux_top_families"] = fam.most_common(15)
    # snps.txt: which efflux entries have curated resistance mutations
    snp_acc = set()
    for r in csv.DictReader(open(f"{card_dir}/snps.txt", encoding="utf-8",
                                 errors="replace"), delimiter="\t"):
        snp_acc.add((r.get("Accession") or "").strip())
    out["snps_rows_total"] = len(snp_acc)
    eff_acc = {(r.get("ARO Accession") or "").replace("ARO:", "").strip() for r in eff}
    out["efflux_entries_with_curated_snps"] = len(eff_acc & snp_acc)
    json.dump(out, open("card_counts.json", "w"), indent=2)
    for k, v in out.items():
        if k not in ("efflux_top_families", "efflux_mechanism_labels"):
            print(k, v)
    print("top families:", out["efflux_top_families"][:8])
    print("mechanism labels:", out["efflux_mechanism_labels"])

if __name__ == "__main__":
    main(sys.argv[1])
