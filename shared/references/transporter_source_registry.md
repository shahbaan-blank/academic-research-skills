# Transporter Source Registry

> **Advisory only.** A registry of the primary record sources a bacterial transporter / AMR review leans on, and of what each one is and is not evidence for. It creates no schema field, no resolver outcome and no gate verdict. Where a lookup is needed and no client ships, the agent says so rather than asserting an unlooked-up value.

**Standing rule for every source below**: a database record is a primary source for **what the record says**, and is not evidence for the function it annotates. An annotation is a claim with its own provenance — often transferred from a homolog, sometimes transferred from a homolog whose own annotation was transferred. A review cites the experimental paper for a function and the database record for the identifier.

---

## 1. Sequence and classification

| Source | URL | What it is authoritative for | What it is not |
|---|---|---|---|
| **UniProtKB / Swiss-Prot** | https://www.uniprot.org | Accession, sequence, length, organism, cross-references; in Swiss-Prot, a curated and literature-cited function | A TrEMBL entry is unreviewed and its function line is computational. Always say which section an entry is from |
| **TCDB** (Transporter Classification Database) | https://www.tcdb.org | The TC assignment of a transport system, and family membership as TCDB defines it | Not a neutral taxonomy — the TC system is a curated classification, so "belongs to family X" means "TCDB places it in X" |
| **NCBI Protein / RefSeq** | https://www.ncbi.nlm.nih.gov/protein | Accession and versioned sequence | RefSeq protein names are largely automated annotation |
| **Pfam / InterPro** | https://www.ebi.ac.uk/interpro | Domain architecture and the HMM that produced the match, with the E-value | A domain match is not a function |

**TC number format**: five dot-separated components, `N.L.N2.N3.N4` — class, subclass (a letter), family, subfamily or phylogenetic cluster, individual transport system (Saier et al., *Nucleic Acids Res*, PMC4702804). Cite a TC number at the depth you actually checked: `2.A.6` (RND) names a family, and `2.A.6.2.2` names one transport system within it. The MOP superfamily, which contains MATE, is listed with representative family ID `2.A.66` in the same source; that source gives no separate superfamily ID and does not state a MATE-specific TC number, so do not write one without checking TCDB directly.

## 2. Structure

| Source | URL | Authoritative for | Not |
|---|---|---|---|
| **RCSB PDB / PDBe** | https://www.rcsb.org · https://www.ebi.ac.uk/pdbe | PDB ID, method, resolution, deposited coordinates, ligands modelled | A deposited structure is a model fitted to data. Cite resolution, and for cryo-EM the local resolution at the site being discussed |
| **EMDB** | https://www.ebi.ac.uk/emdb | Map accession and reported resolution | — |
| **AlphaFold DB** | https://alphafold.ebi.ac.uk | The predicted model and its pLDDT / PAE | **A prediction, not a structure.** Never cite it as evidence of a conformation, an interface or a substrate-binding mode. Report pLDDT for the region discussed, not for the chain |

A claim about tripartite-assembly stoichiometry or about a periplasmic adaptor interface needs experimental structure or crosslinking evidence. A predicted model cannot establish a stoichiometry.

## 3. Resistance genotype and phenotype

| Source | URL | Authoritative for | Not |
|---|---|---|---|
| **CARD** (Comprehensive Antibiotic Resistance Database) | https://card.mcmaster.ca | ARO term and the curated gene-to-resistance mapping; RGI is the tool that calls genes against it | An RGI hit is a sequence match to a curated model, not a measured phenotype. Perfect / Strict / Loose cut-offs must be reported with the hit |
| **NCBI Pathogen Detection / AMRFinderPlus** | https://www.ncbi.nlm.nih.gov/pathogens | Reference Gene Catalog accessions; isolate metadata as submitted | Isolate metadata is submitter-supplied and uneven. Not a sampling frame for a prevalence claim |
| **ResFinder** | https://cge.food.dtu.dk/services/ResFinder | Acquired-resistance-gene calls with identity and coverage thresholds | Weak for efflux: chromosomal efflux systems and regulatory mutations are largely out of its scope |
| **EUCAST / CLSI breakpoint tables** | https://www.eucast.org | Clinical breakpoints and ECOFFs, by version and year | A breakpoint is version-dated. Cite the edition. An ECOFF is not a clinical breakpoint |
| **BacDive** | https://bacdive.dsmz.de | Strain metadata and culture-collection identity | — |

## 4. Genome and strain identity

| Source | URL | Authoritative for |
|---|---|---|
| **NCBI Assembly / GenBank** | https://www.ncbi.nlm.nih.gov/datasets | Assembly accession with version, assembly level, submitter |
| **PubMLST / Enterobase** | https://pubmlst.org · https://enterobase.warwick.ac.uk | Sequence type and scheme version |
| **Culture collections (ATCC, NCTC, DSMZ)** | — | Strain designation and provenance; the only unambiguous way to name a reference strain |

A strain named only as "clinical isolate 14" is not traceable. Where a review compares results across papers, it must note when two papers used differently-provenanced strains of the same species.

## 5. Checks before a sequence or structure claim ships

1. Every accession written with its version suffix where the database has one (`P0AE06.1`, `GCF_000005845.2`), because an unversioned accession is not reproducible.
2. The database and its release or access date recorded, for any claim about what is or is not in it.
3. Any claim of absence ("no homolog in X") bounded by the search: tool, version, database, thresholds, date. Absence from a search is not absence in nature.
4. An annotation-derived statement attributed to the annotation, not to the organism.
5. A prediction labelled as a prediction, in the sentence that makes the claim, not only in the methods.

## 6. Lookup tooling status

No client in `scripts/` queries any source in this file. The four citation resolvers plus `scripts/europepmc_client.py` cover the **literature**; sequence, structure and resistance-gene records are looked up by hand or by the agent's own web access, and the identifier is recorded in prose. An agent that cannot reach a source says the identifier is unverified rather than asserting it.

## 7. Cross-references

- `shared/references/amr_efflux_evidence_profile.md` — the evidence ranking that reads this registry
- `deep-research/references/europepmc_api_protocol.md` — biomedical literature lookup
- `deep-research/references/source_quality_hierarchy.md` — default evidence pyramid
