# Search log: campylobacter-efflux-2017-2026

- Database: Europe PMC REST API (https://www.ebi.ac.uk/europepmc/webservices/rest/search), which indexes PubMed/MEDLINE, PubMed Central, Agricola and preprint servers
- Run at (UTC): 2026-12-21 17:14
- Tool: scripts/europepmc_search_log.py (resultType=lite, cursorMark paging)
- Unique records after DOI/PMID deduplication: 311

| ID | Purpose | Query | Hits |
|---|---|---|---|
| Q1 | Core: Campylobacter plus any efflux term or named Campylobacter efflux gene | `TITLE_ABS:"campylobacter" AND (TITLE_ABS:"efflux" OR TITLE_ABS:"cmeabc" OR TITLE_ABS:"cmeb" OR TITLE_ABS:"cmedef" OR TITLE_ABS:"cmer" OR TITLE_ABS:"cmeg" OR TITLE_ABS:"cmef" OR TITLE_ABS:"fexa") AND PUB_YEAR:[2017 TO 2026]` | 175 |
| Q2 | RE-CmeABC variant, all years (discovery paper predates the window) | `TITLE_ABS:"campylobacter" AND (TITLE_ABS:"RE-cmeABC" OR TITLE_ABS:"resistance-enhancing" OR TITLE_ABS:"cmeB variant" OR TITLE_ABS:"variant cmeB")` | 15 |
| Q3 | Transporter families other than RND (MATE, MFS, ABC, SMR); supervisor-overlap check | `TITLE_ABS:"campylobacter" AND (TITLE_ABS:"MATE" OR TITLE_ABS:"multidrug and toxic compound extrusion" OR TITLE_ABS:"major facilitator" OR TITLE_ABS:"small multidrug resistance" OR TITLE_ABS:"multidrug transporter" OR TITLE_ABS:"drug transporter") AND PUB_YEAR:[2017 TO 2026]` | 5 |
| Q4 | Pumps described without the word efflux | `TITLE_ABS:"campylobacter" AND (TITLE_ABS:"multidrug resistance pump" OR TITLE_ABS:"transport system" OR TITLE_ABS:"tripartite" OR TITLE_ABS:"outer membrane factor" OR TITLE_ABS:"TolC") AND (TITLE_ABS:"antibiotic" OR TITLE_ABS:"antimicrobial" OR TITLE_ABS:"bile") AND PUB_YEAR:[2017 TO 2026]` | 7 |
| Q5 | Recent reviews of Campylobacter antimicrobial resistance (gap check) | `TITLE_ABS:"campylobacter" AND (TITLE_ABS:"antimicrobial resistance" OR TITLE_ABS:"antibiotic resistance" OR TITLE_ABS:"efflux") AND PUB_TYPE:"review" AND PUB_YEAR:[2019 TO 2026]` | 147 |

Screening is a separate, human step; hit counts are not relevance counts.
