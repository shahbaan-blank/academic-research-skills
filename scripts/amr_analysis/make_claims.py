#!/usr/bin/env python3
"""Write claim notes whose supports[] wikilinks point at real note files.

A claim is written only with citekeys that exist in notes_written.json, so
no wikilink is broken and no paper is cited that was not verified.
"""
import json
import re
import sys
from pathlib import Path

CLAIMS = [
    {
        "id": "Genome-based prediction underperforms for efflux-dominated drugs",
        "claim": "Genome-based prediction of antimicrobial susceptibility performs worse for drug-organism pairs in which efflux is a leading resistance mechanism than for pairs dominated by acquired enzymes.",
        "claim_type": "bioinformatic",
        "section": "2. How well does genome-based prediction actually work?",
        "supports": ["hu2024", "samuelsen2026", "nguyen2018", "davis2016"],
        "contradicts": [],
        "status": "draft",
        "wording": "Needs a per-drug performance table assembled from the benchmark and the EUCAST update before it can be written as a claim. Until the numbers are extracted this is a hypothesis, not a finding.",
        "gap": "No source yet stratifies prediction performance BY resistance mechanism. Extracting per-drug figures and grouping them by mechanism would be the review's own analysis, and that grouping is a judgement call that must be stated as such.",
    },
    {
        "id": "Efflux resistance can be allelic, not only regulatory",
        "claim": "Single-nucleotide changes within efflux structural genes, not only changes in their expression, can raise resistance to clinically used antibiotics.",
        "claim_type": "mechanistic",
        "section": "4. Allele-level efflux variation: the evidence",
        "supports": ["dai2024", "wadsworth2018", "yao2026", "gervasoni2023"],
        "contradicts": [],
        "status": "draft",
        "wording": "Direct: two independent systems (RE-CmeABC in Campylobacter, mosaic mtr in Neisseria gonorrhoeae) show point or mosaic changes in the pump genes themselves altering the resistance phenotype.",
        "gap": "Both best-evidenced examples are outside the Enterobacteriaceae. An equally well-validated acrB or adeB allele has not yet been located in this search; if none exists, say so rather than implying the pattern is general.",
    },
    {
        "id": "Mosaic mtr is a population-level determinant of azithromycin resistance",
        "claim": "The mosaic mtr locus accounts for a substantial share of azithromycin resistance in sequenced gonococcal populations.",
        "claim_type": "epidemiological",
        "section": "4. Allele-level efflux variation: the evidence",
        "supports": ["wadsworth2018", "banhart2021", "snchezserrano2026", "reimche2023"],
        "contradicts": ["ma2020"],
        "status": "draft",
        "wording": "Quantify from the surveillance papers; cite the share, not the adjective.",
        "gap": "The contradicting entry is not a contradiction of the mechanism but of its direction: mtr changes under host adaptation can raise susceptibility. Present both.",
    },
    {
        "id": "Pump genes are not independent predictors",
        "claim": "Expression of one RND pump depends on the state of another, so treating pump genes as independent features misrepresents the biology.",
        "claim_type": "mechanistic",
        "section": "3. Why efflux breaks the gene-presence model",
        "supports": ["blair2014", "zgurskaya2015"],
        "contradicts": [],
        "status": "draft",
        "wording": "A mechanistic statement with isogenic evidence; keep it to the homologue dependency shown, not a general claim about all pumps.",
        "gap": "Fewer than three supporting papers so far. The cross-membrane coupling argument overlaps Tham's unpublished MATE/RND synergy work: cite Zgurskaya for coupling only and do not extend it.",
    },
    {
        "id": "Prediction tools assume genes are independent features",
        "claim": "Current machine-learning approaches to AMR prediction treat resistance genes as independent predictors and are not designed to handle new variants of known genes.",
        "claim_type": "bioinformatic",
        "section": "3. Why efflux breaks the gene-presence model",
        "supports": ["kim2022", "elseifi2026", "lees2018"],
        "contradicts": ["kavvas2020"],
        "status": "draft",
        "wording": "Stated directly by Kim et al.; the contradicting entry shows interpretable, structure-aware alternatives exist, so write this as 'typical practice', not 'impossible in principle'.",
        "gap": "",
    },
    {
        "id": "Efflux determinants are annotated at gene level, not allele level",
        "claim": "In the two reference AMR databases, efflux determinants are predominantly represented as gene presence rather than as specific resistance-conferring alleles.",
        "claim_type": "bioinformatic",
        "section": "5. What the databases actually encode",
        "supports": ["alcock2022", "feldgarden2021", "bortolaia2020"],
        "contradicts": [],
        "status": "draft",
        "wording": "Supported by this project's own count of CARD 4.0.2 and the AMRFinderPlus Reference Gene Catalog (2026-10-29.1). The counts are in project/Database annotation audit.md; the database papers are cited for what each model type and node type means, not for the counts.",
        "gap": "The counts are a snapshot of two databases on one date, with a keyword-based definition of 'efflux entry'. They describe annotation practice, not biology, and the review must say so. Reproduce before submission: the script and date are recorded.",
    },
    {
        "id": "Efflux variation is invisible to presence-absence callers",
        "claim": "A resistance-conferring efflux allele is reported by a presence/absence caller as the wild-type gene, so the prediction is unchanged by it.",
        "claim_type": "bioinformatic",
        "section": "5. What the databases actually encode",
        "supports": ["dai2024", "wadsworth2018", "alcock2022", "feldgarden2021"],
        "contradicts": [],
        "status": "draft",
        "wording": "This is the review's central claim. It follows from the annotation audit plus the two validated alleles, but the inference is the review's own: state it as inference unless a paper demonstrates the miss directly.",
        "gap": "A direct demonstration — running a caller on isolates carrying a validated efflux allele and showing the call is identical to wild type — has not been found in this search. Doing it would be a strong original addition; without it the claim stays an inference.",
    },
    {
        "id": "Recent reviews frame efflux resistance as overexpression",
        "claim": "Reviews of efflux-mediated resistance published in 2024-2025 frame the problem as overexpression or inhibitor discovery, not as allelic variation or genomic prediction.",
        "claim_type": "bioinformatic",
        "section": "1. Framing and what this review adds",
        "supports": ["klenotic2024", "wilhelm2024", "rouvier2025", "gaurav2023"],
        "contradicts": ["cornejobez2026", "gomes2026"],
        "status": "contested",
        "wording": "True for the structural and inhibitor reviews, but two 2026 reviews now make adjacent arguments: one for M. tuberculosis efflux variants specifically, one for representational limits of genotype-to-phenotype prediction generally. The framing must acknowledge both.",
        "gap": "This claim weakened between the 21 Dec gap scan and this search. Check each of the two 2026 reviews before writing the introduction.",
    },
    {
        "id": "Expression state is not recoverable from the genome",
        "claim": "Resistance that depends on efflux expression level cannot be inferred from genome sequence alone with current methods.",
        "claim_type": "bioinformatic",
        "section": "3. Why efflux breaks the gene-presence model",
        "supports": ["gomes2026", "rupp2022", "blair2016", "samuelsen2026"],
        "contradicts": [],
        "status": "draft",
        "wording": "Hedge appropriately: regulatory mutations in known repressors ARE recoverable; what is not recoverable is expression state in general.",
        "gap": "Distinguish carefully between (a) known loss-of-function mutations in repressors such as mtrR, ramR, acrR, which genome analysis can catch, and (b) expression differences with no sequence signature. Conflating these would overstate the claim.",
    },
    {
        "id": "Training data lack the metadata efflux phenotypes need",
        "claim": "The genomic datasets used to train AMR prediction models record susceptibility phenotypes without the assay metadata that efflux-dependent phenotypes are sensitive to.",
        "claim_type": "bioinformatic",
        "section": "2. How well does genome-based prediction actually work?",
        "supports": ["vanoeffelen2021", "blair2016"],
        "contradicts": [],
        "status": "draft",
        "wording": "Write only after checking what metadata the resource actually carries; do not assume.",
        "gap": "Fewer than three supporting papers. Verify directly against the data resource rather than from its paper's description.",
    },
]


def main(notes_json: str, out_dir: str) -> int:
    notes = json.loads(Path(notes_json).read_text(encoding="utf-8"))
    by_key = {n["citekey"]: n["file"] for n in notes}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for c in CLAIMS:
        missing = [k for k in c["supports"] + c["contradicts"] if k not in by_key]
        sup = [f'"[[{by_key[k]}]]"' for k in c["supports"] if k in by_key]
        con = [f'"[[{by_key[k]}]]"' for k in c["contradicts"] if k in by_key]
        body = f"""---
claim: "{c['claim'].replace('"', "'")}"
claim_type: {c['claim_type']}
supports: [{', '.join(sup)}]
contradicts: [{', '.join(con)}]
status: {c['status']}
section: {c['section']}
tags: [claim]
---

# {c['id']}

## Wording for the draft

{c['wording']}

## Strength of the evidence
- Best tier among supporting papers: (fill in once the literature notes have tiers)
- What none of the supporting papers shows: {c['gap'] or 'to assess on reading'}

## Notes
{'- Citekeys not found in the literature folder: ' + ', '.join(missing) if missing else ''}
"""
        safe = re.sub(r"[^A-Za-z0-9 ._-]", "", c["id"])[:100]
        (out / f"{safe}.md").write_text(body, encoding="utf-8")
    print(f"wrote {len(CLAIMS)} claim notes")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
