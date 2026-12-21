# Campylobacter efflux review - search record

Reproducible search behind the review of Campylobacter efflux since Shen et al. 2018
(`10.1128/microbiolspec.arba-0013-2017`). Run 21 December 2026.

```
python3 scripts/europepmc_search_log.py projects/campylobacter-efflux/searches.json \
    --out-dir projects/campylobacter-efflux/search_output
```

`searches.json` holds the five query strings with their purposes. `search_output/` holds the
search log (queries, database, date, hit counts) and the deduplicated record list. The raw
JSON dump is not committed; re-running the command regenerates it.

Hit counts on 21 December 2026: Q1 175, Q2 15, Q3 5, Q4 7, Q5 147; 311 unique records after
deduplication on DOI, then PMID, then Europe PMC id.

Additional hand-run queries, citation chasing and the DOI verification pass are recorded in the
author's notes, not here.
