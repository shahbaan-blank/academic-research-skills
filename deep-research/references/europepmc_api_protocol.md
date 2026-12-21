# Europe PMC API Lookup Protocol

**Status**: added 2026-12 as an ADDITIONAL biomedical lookup channel. NOT part of the four-index contamination triangulation contract.
**Used by**: agents doing life-sciences literature discovery and reference-existence checks (`bibliography_agent`, `literature_strategist_agent`, `source_verification_agent`) when the field is biomedical.
**API base**: `https://www.ebi.ac.uk/europepmc/webservices/rest`
**Rate limit**: Europe PMC publishes no numeric per-second ceiling; its guidance is serial, paced requests under fair use. The client paces at 1 request/second and retries a 429 three times with a 2 s backoff.
**Contact email env var**: `EUROPEPMC_POLITE_EMAIL` (optional; rides the `email` parameter, never appears in log or exception text)

---

## Purpose

Europe PMC indexes MEDLINE/PubMed, PubMed Central, preprint servers, patents and theses in one surface, so it covers the biomedical literature the four triangulation indexes under-cover: MEDLINE-only records with no Crossref-registered DOI, older microbiology journals, and clinical or veterinary titles outside Semantic Scholar's corpus. For antimicrobial-resistance and membrane-transporter work this is the index most likely to hold the cited paper.

It also carries full-text search for open-access articles, which matters for a review that must check whether a cited paper actually reports a claim rather than merely mentioning the topic.

## Scope boundary (read before wiring)

Europe PMC is **not** a fifth triangulation index and this protocol does **not** create a fifth `contamination_signals.*_unmatched` field or a fifth `resolver_outcomes` key. That object is `additionalProperties: false` with exactly four required resolvers (`shared/contracts/passport/citation_verification_summary.schema.json`), and the k=0..4 advisory matrix in the finalizer is pinned to those four. Adding a fifth would change the gate's contract, its lints and its migration path, and is out of scope here.

What this protocol does: it gives an agent a verified-existence lookup for a biomedical reference, reported **in prose** in that agent's own output ("found in Europe PMC as PMID 21908773" / "not found in Europe PMC"). It never mints a schema field, a `lookup_verified` value, an advisory suffix or a gate verdict.

Consequences an agent must respect:

- A Europe PMC hit does **not** promote a reference the four-index gate called `unresolvable`. It is additional reading for the human, not a verdict.
- A Europe PMC miss is **not** evidence of fabrication. Say "not found in Europe PMC", never "does not exist".
- An outage (`EuropePmcUnavailable`) is reported as unreachable. It is never reported as a miss.

## Response format

One endpoint serves every query: `GET /search` with `query` (Europe PMC query syntax), `format=json`, `resultType=core`, `pageSize`. A miss is a **200 with `hitCount: 0` and an empty `resultList.result`**, not a 404. Per-record fields the client reads:

- `title` — a plain string (unlike Crossref's list of language variants). A null or non-string title is treated as missing and never coerced.
- `doi`, `pmid`, `pmcid`, `source` — identifiers. `source` is the namespace (`MED` for MEDLINE, `PMC`, `PPR` for preprints).
- `pubYear` — a **string** in the JSON (`"2011"`); the client accepts a string of digits or an int.
- `journalInfo.journal.title` — journal name.

A 200 whose body is not an object, carries no `resultList`, or whose `resultList.result` is not a list of objects raises `EuropePmcUnavailable`. A malformed body must never reduce to "no such paper".

## Query patterns

### Pattern 1: DOI lookup with title cross-check

```
GET /search?query=DOI:"{doi}"&format=json&resultType=core&pageSize=5
```

### Pattern 2: PMID lookup with title cross-check

```
GET /search?query=EXT_ID:{pmid} AND SRC:MED&format=json&resultType=core&pageSize=5
```

`SRC:MED` scopes the external id to the MEDLINE namespace, so a PMID is not matched against a same-numbered PMC or preprint record. A PMID that is not a run of digits is refused before any request is sent: it is not a PMID, and it must not reach the service as query syntax.

**Matching rule for both ID patterns**: the resolved record's title must clear the 0.70 `_similarity` score **and** be an exact normalized title match under `exact_normalized_title` (`scripts/_text_similarity.py`), per #1146. A near title — a correction, a Part II, a same-ratio companion paper — is refused, not accepted. If either title normalizes to empty, nothing was cross-checked and the lookup returns no match (#1163).

### Pattern 3: Title search (fallback when no identifier resolves)

```
GET /search?query=TITLE:"{title}"&format=json&resultType=core&pageSize=5
```

**Matching rule**: exact-or-bust, as in the four sibling protocols (#431). A candidate matches only if it clears 0.70 **and** is an exact normalized title match. A non-exact high-ratio first hit does not end the search, so a correct exact second hit is reachable. On this path no identifier can corroborate, so a generic title (`Editorial`, `Introduction`, `Book Review`) is refused outright and sends no request. Year is not a pass condition; an equal year adds 0.05 to the score only to break ties among candidates that already match exactly. A null or punctuation-only reference title sends no request (#1177).

## Query-injection handling

A reference title can contain a double quote, which would close the quoted phrase early and let the remainder be read as query syntax (`AND`, `OR`, `SRC:`). Europe PMC's quoted-phrase grammar has no documented escape sequence, so the client replaces `"` and `\` with a space before building the query. The record's own title is re-checked against the reference title afterwards, so dropping those characters cannot create a false match.

## Degradation handling

| Condition | Client behaviour | Agent must report |
|---|---|---|
| 200, `hitCount: 0` | returns no match | "not found in Europe PMC" |
| 200, malformed body (no `resultList`, wrong types, HTML error page) | raises `EuropePmcUnavailable` | unreachable |
| 429 | 2 s backoff, 3 retries, then raises | unreachable if exhausted |
| 404 / 5xx | raises `EuropePmcUnavailable` | unreachable |
| network error, truncated body (`IncompleteRead`) | raises `EuropePmcUnavailable` | unreachable |

`IncompleteRead` inherits `http.client.HTTPException`, not `OSError`, and is caught explicitly — a truncated body is the canonical mid-stream drop and must not be read as a miss.

## Client implementation

`scripts/europepmc_client.py` — `EuropePmcClient.doi_lookup_with_title_check`, `.pmid_lookup_with_title_check`, `.title_search`; `EuropePmcUnavailable`. Tests: `scripts/test_europepmc_client.py` (mocked transport; no live call).

Requests are fenced to host `www.ebi.ac.uk` **and** path prefix `/europepmc/webservices/rest/`. The host alone is not enough: that host serves many unrelated EBI services, so a mangled path must not silently query one of those.

## Topic search and search logging

`europepmc_client.py` answers "does this reference exist?". A review's Methods section has to answer a different question: what was searched, where, when, and how many records came back. `scripts/europepmc_search_log.py` covers that second question and nothing else.

It takes a JSON search plan (`name`, an optional `date_filter` ANDed to every query, and a list of `{id, label, query, keep, sort}` entries) and writes two files side by side:

- `<name>_log.md` — run timestamp in UTC, endpoint, and one row per query with the query string **verbatim**, the hit count Europe PMC returned, how many records were kept and the sort used.
- `<name>_records.json` — every kept record (source, id, PMID, DOI, title, authors, year, journal, citation count, publication types), so a reading list can be rebuilt from the same data without re-querying.

Rules this script keeps, which matter if its output is quoted in a manuscript:

- A hit count is what the index returned for that string on that date. It is **not** a count of eligible studies; no screening is applied here. Europe PMC grows daily, so a re-run will differ, and the log says so in its own text.
- An unreachable service is logged as `unreachable (<reason>)` in the Hits column, never as `0`. A 503 on one query does not become "no literature on this topic".
- Pacing is 1 request/second with a 2 s backoff and 3 retries on 429, matching the client.
- Example plan: `scripts/search_plans/efflux_methods_2026-12-21.json` (efflux measurement methods, 2016-2026).

It does not screen, rank, deduplicate or verify DOIs. DOI verification stays with the four-index resolvers and `europepmc_client.py`.

## Cross-references

- Sibling protocols: `crossref_api_protocol.md`, `openalex_api_protocol.md`, `semantic_scholar_api_protocol.md`, `arxiv_api_protocol.md`
- Shared matching helpers: `scripts/_text_similarity.py`
- Gate contract this protocol stays outside of: `shared/contracts/passport/citation_verification_summary.schema.json`
- Domain guidance that calls it: `shared/references/amr_efflux_evidence_profile.md`
