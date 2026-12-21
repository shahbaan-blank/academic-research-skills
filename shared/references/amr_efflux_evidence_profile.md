# AMR / Efflux-Transporter Evidence Profile

> **Advisory only.** This file is domain reading guidance for antimicrobial-resistance work on bacterial multidrug efflux transporters. It does **not** add a value to the `Domain Evidence Profile` enum in `academic-paper/references/domain_evidence_profiles.md` — `wet_lab` stays reserved there, and a run that selects it still falls back to `unknown_user_defined`. Nothing here changes an Overall Grade, blocks a manuscript, or creates a gate verdict. It changes what a reviewer or writer is told to look for in a source and what a claim must state about its own evidence.

**Scope**: efflux-mediated multidrug resistance in bacteria, principally Gram-negative RND tripartite systems (AcrAB-TolC, MexAB-OprM, MtrCDE, CmeABC), and the MATE, MFS, SMR and ABC families alongside them.

---

## 1. Why this field needs its own profile

The suite's default evidence pyramid is built for clinical and social-science literature, where a meta-analysis outranks a cohort study. Efflux-transporter work is mechanistic bench science, and that ranking does not transfer:

- A single well-controlled isogenic-knockout experiment is stronger evidence for a mechanism than a meta-analysis of clinical isolates, because the isolate survey cannot separate efflux from the other resistance determinants the isolates carry.
- A meta-analysis is the stronger evidence for a clinical outcome, and for prevalence of a pump genotype in a population.

So the ranking is claim-relative. Two pyramids run side by side and a claim must be placed in the right one before it is graded.

## 2. Evidence ranking, by claim type

### 2a. Mechanistic claims ("pump X transports substrate Y", "X and Y act together")

| Tier | Evidence | Note |
|---|---|---|
| M1 | Reconstituted transport in proteoliposomes or whole-cell transport with purified, defined components; structural evidence (cryo-EM, X-ray) of substrate-bound states | Direct demonstration of transport |
| M2 | Isogenic deletion and complementation in the native organism, with substrate accumulation measured (fluorescent probe, LC-MS) | The field's working standard |
| M3 | Heterologous expression in a hypersusceptible, efflux-deleted host (e.g. an *E. coli* ΔacrAB background) | Shows sufficiency, not native role |
| M4 | MIC shifts on deletion or overexpression alone | Indirect; a pump deletion changes membrane physiology too |
| M5 | Chemical inhibitor potentiation alone (PAβN, CCCP, NMP, reserpine) | Weakest; see §3 |
| M6 | Transcriptional correlation (qRT-PCR of pump genes vs resistance phenotype) | Association, not mechanism |

### 2b. Epidemiological or clinical claims ("pump X drives resistance in population Y")

Standard pyramid applies: systematic review / meta-analysis > prospective surveillance with defined sampling > retrospective isolate collection > convenience sample of isolates > case report.

A claim built on a convenience collection of isolates from one hospital is Level IV-V evidence however many isolates it has, and must say so.

### 2c. Bioinformatic or predictive claims ("this clade is a new MATE family", "this residue is the substrate-binding site")

| Tier | Evidence | Note |
|---|---|---|
| B1 | Prediction with experimental validation in the same paper | |
| B2 | Prediction with an independent held-out test set and a stated null/baseline | |
| B3 | Phylogenetic or HMM-based classification with explicit outgroups, bootstrap or posterior support, and a stated sequence-database version | |
| B4 | Homology or AlphaFold model with no functional validation | Structure prediction is a hypothesis, not a finding |
| B5 | Annotation transfer from a database label alone | Database annotation is frequently propagated error |

A claim of novelty at any tier requires a documented search: the database, the version, the date, the query and the thresholds. Without those a novelty claim is unbounded and must be written in the bounded form (see `shared/references/claim_strength_ladder.md`).

## 3. Chemical efflux-pump inhibitors: the standing caveat

An MIC drop in the presence of an efflux-pump inhibitor is **not** by itself evidence of efflux inhibition. The two reagents the literature leans on hardest both have well-documented off-target action:

- **PAβN** (phenylalanine-arginine β-naphthylamide) permeabilises the Gram-negative outer membrane in a concentration-dependent way, at concentrations below those used in typical combination studies. Lamers, Cavallari & Burrows (2013) found supernatant AmpC release from *P. aeruginosa* starting at 10 µg/mL, ANS uptake up 23-35% in wild type at 25-50 µg/mL, and vancomycin MIC falling to 32 µg/mL at 50 µg/mL PAβN — an effect abolished by 1 mM MgSO₄. The authors conclude the β-lactam MIC drops are "not due entirely to efflux inhibition" and that this "should be considered when using PAβN as a control for efflux studies." (*PLoS ONE* 8(3):e60666, DOI 10.1371/journal.pone.0060666, PMID 23544160.)
- **CCCP** (carbonyl cyanide m-chlorophenylhydrazone) collapses the proton motive force. RND and MATE transport is PMF- or Na⁺-gradient-driven, so CCCP does stop it — but it also stops every other PMF-dependent process in the cell, including the gradient that drives uptake of the probe being measured. A CCCP effect is consistent with efflux and is not specific to it.

**What a paper must show before an inhibitor result supports an efflux claim**: an isogenic pump-deletion control in which the inhibitor gives no further potentiation; an outer-membrane-permeabilisation control (a probe such as NPN or ANS, or the Mg²⁺ rescue); and a growth or viability control at the inhibitor concentration used.

**What a review must do with a paper that lacks those controls**: cite the result, state that it rests on inhibitor potentiation without a deletion control, and do not restate it as a mechanism. This is a per-source method weakness in the sense of `shared/references/per_source_method_weaknesses.md`, not a reason to exclude the source.

## 4. Reporting checklist for an efflux claim

A claim about efflux in a draft the suite writes or reviews should let a reader answer all of these from the text. Anything unanswerable is a gap to flag, not to fill by inference.

**Strain and genetics**
1. Full strain designation and background, including parent strain and any pre-existing efflux or porin lesions.
2. For a deletion: clean deletion or insertional disruption; polar effects addressed; complementation in single copy at native-like expression, not a high-copy plasmid.
3. For overexpression: promoter, induction conditions, and whether expression level was measured rather than assumed.

**Susceptibility testing**
4. Method and standard named: CLSI or EUCAST broth microdilution, and which edition. MIC by a non-standard method is comparable only within the paper.
5. Inoculum, medium and cation adjustment stated (CAMHB with adjusted Mg²⁺/Ca²⁺ changes aminoglycoside and tetracycline MICs).
6. Replicates: biological, not just technical, with the number given. A two-fold MIC difference is within the method's own error and is not a result on its own.

**Accumulation and transport assays**
7. Probe named (Hoechst 33342, ethidium, Nile red, berberine) with its own caveats acknowledged; probe concentration and whether it is sub-inhibitory.
8. Normalisation stated: per OD, per cell count or per mg protein. An accumulation curve not normalised to biomass is uninterpretable.
9. Energisation state controlled: de-energised baseline, glucose re-energisation, and a PMF-collapsed control.

**Synergy and interaction claims**
10. FICI computed and reported, with the interpretation band stated. The practical convention is synergy at FICI ≤ 0.5 and antagonism at FICI ≥ 4, with the range between read as no interaction; a reader must not be left to infer which band the authors used. Odds, *JAC* 52(1):1, 2003, DOI 10.1093/jac/dkg301, is the usual source for the caution that the chequerboard's middle ground is not "additivity".
11. For a claimed interaction between two transporters (for example a MATE pump and an RND pump), the double mutant and both single mutants in the same background and the same assay. A synergy claim without the double mutant is a hypothesis.
12. Whether the interaction is a genetic interaction (gene dosage), a physiological one (shared PMF, shared periplasmic adaptor), or a pharmacological one (shared substrate). These are different claims and the paper usually tests only one.

**Sequence and structure claims**
13. Accession numbers for every sequence, with the database and version.
14. Alignment and tree method, model selection, support values, and the outgroup.
15. For a structural model: method, template or predictor version, and confidence metric (pLDDT, PAE) rather than a picture alone.

## 5. Terms this field uses loosely

Flag these when they appear without a definition, in a source or in a draft under review:

- **"Multidrug resistant"** — not a mechanism. State the determinants, or say "resistant to agents in N classes" with the classes named.
- **"Efflux-mediated resistance"** — often used where only "efflux-associated" is supported.
- **"Overexpression"** — relative to what baseline, measured how.
- **"Synergy"** — see §4.10; frequently used for any combined effect.
- **"Novel family" / "new clade"** — requires the §2c search bound.
- **"Homolog" / "ortholog" / "paralog"** — ortholog implies a speciation event and is not interchangeable with homolog.
- **"Substrate"** — a compound whose accumulation changes in a pump mutant is a candidate substrate; a substrate is one that has been shown to be transported.

## 6. Literature lookup for this field

Europe PMC covers this literature better than the four triangulation indexes, which under-cover MEDLINE-only microbiology records. See `deep-research/references/europepmc_api_protocol.md`. Primary sequence, structure and resistance-gene records are looked up through `shared/references/transporter_source_registry.md` — a database record is a primary source for what the record says, and not for the function it annotates.

## 7. Cross-references

- `academic-paper/references/domain_evidence_profiles.md` — the enum this file does not change
- `deep-research/references/source_quality_hierarchy.md` — the default pyramid
- `shared/references/per_source_method_weaknesses.md` — where a §3 weakness is recorded
- `shared/references/claim_strength_ladder.md` — bounded novelty and claim-strength wording
- `shared/references/transporter_source_registry.md` — sequence, structure and resistance-gene sources
- `deep-research/references/europepmc_api_protocol.md` — biomedical lookup channel
