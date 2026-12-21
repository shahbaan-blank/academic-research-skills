# Worked example: efflux in genomic and ML-based AMR prediction

The search plan, search log, verified reading list and database audit counts
produced for a review on multidrug efflux as a blind spot in genome-based
antimicrobial resistance prediction (21 December 2026). Kept here so the review's
search strategy and original counts are reproducible, which MDPI and Frontiers can
both ask for at submission.

| File | What it is |
|---|---|
| `search_plan.json` | The 12 Europe PMC queries, exactly as run |
| `search_log.md` | Hit counts, records retrieved and status per query |
| `reading_list.json` | 39 DOIs, each verified in Crossref and Europe PMC, with why each is on the list |
| `card_counts.json` | CARD 4.0.2 efflux entries by detection-model type |
| `amrfinder_counts.json` | AMRFinderPlus 2026-10-29.1 efflux entries, allele vs gene-family |

Re-run (the search-log runner itself lands in PR #3, which is the shared copy of
that script; this PR no longer carries its own):

```bash
python3 scripts/europepmc_search_log.py examples/efflux_prediction_review/search_plan.json --out OUT
python3 scripts/amr_analysis/analyse_card.py <card-data-dir>
python3 scripts/amr_analysis/analyse_amrfinder.py <ReferenceGeneCatalog.txt>
```

Database releases move, so the counts will change; the scripts record which release
they read.
