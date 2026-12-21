# AMR evidence-base helpers

Small, single-purpose scripts used to build the evidence base for a review. None
of them writes prose and none infers metadata: every field in an output note comes
from a service response or from a database file.

- `verify_dois.py` — checks a list of DOIs against Crossref and Europe PMC and
  records what each returned. An unreachable service is reported as unreachable,
  never as a missing paper.
- `make_notes.py` — writes Obsidian literature notes from `verify_dois.py` output,
  leaving the author's own judgement fields (evidence tier, what the paper showed
  and did not show) blank.
- `make_claims.py` — writes claim notes whose `supports[]` wikilinks point only at
  notes that exist, so no claim cites a paper that was not verified.
- `analyse_card.py` — counts CARD entries by detection-model type, for efflux
  determinants and overall.
- `analyse_amrfinder.py` — counts AMRFinderPlus Reference Gene Catalog entries as
  allele-level, gene-family-level or point-mutation nodes, for efflux and overall.

The two database scripts report more than one definition of "efflux entry", and
both definitions are in the code rather than chosen after seeing the result.
