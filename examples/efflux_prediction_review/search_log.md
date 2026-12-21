# Search log: Efflux in genomic and ML-based AMR prediction

- Database: Europe PMC (REST API `https://www.ebi.ac.uk/europepmc/webservices/rest/search`)
- Run: 2026-12-21 17:28 UTC
- Unique records retrieved across searches: 1167

| ID | Purpose | Hits | Retrieved | Status |
|---|---|---|---|---|
| S1 | Efflux + resistance + machine learning | 62 | 62 | ok |
| S2 | Efflux + resistance + WGS-based prediction/concordance | 123 | 123 | ok |
| S3 | Efflux + resistance + GWAS / k-mer association | 27 | 27 | ok |
| S4 | Efflux + named AMR databases/tools (bare 'CARD' dropped: matches unrelated words) | 130 | 130 | ok |
| S5 | Efflux + genotype-phenotype discordance | 47 | 47 | ok |
| S6 | Gap check: reviews on efflux + prediction (2019-2026) | 16 | 16 | ok |
| S7 | Gap check: reviews of ML/genomic AMR prediction (any mechanism, 2021-2026) | 118 | 118 | ok |
| S8 | Named efflux loci in bacterial GWAS of resistance | 53 | 53 | ok |
| S9 | Reference papers for AMR databases and prediction tools | 119 | 119 | ok |
| S10 | Efflux variants with measured function (allele-level evidence) | 686 | 300 | ok |
| S11 | ML AMR prediction feature-importance studies naming efflux | 101 | 101 | ok |
| S12 | Efflux expression / regulatory variation vs genome-based prediction | 420 | 300 | ok |

## Query strings (exact, Europe PMC syntax)

**S1**

```
(TITLE_ABS:efflux OR TITLE_ABS:acrB OR TITLE_ABS:acrAB OR TITLE_ABS:mexAB OR TITLE_ABS:adeABC OR TITLE_ABS:adeB OR TITLE_ABS:mtrCDE OR TITLE_ABS:cmeABC OR TITLE_ABS:"RND transporter" OR TITLE_ABS:"multidrug transporter") AND (TITLE_ABS:"antimicrobial resistance" OR TITLE_ABS:"antibiotic resistance" OR TITLE_ABS:"drug resistance" OR TITLE_ABS:"antimicrobial susceptibility" OR TITLE_ABS:"antibiotic susceptibility" OR TITLE_ABS:MIC OR TITLE_ABS:"minimum inhibitory concentration") AND (TITLE_ABS:"machine learning" OR TITLE_ABS:"deep learning" OR TITLE_ABS:"random forest" OR TITLE_ABS:"gradient boosting" OR TITLE_ABS:XGBoost OR TITLE_ABS:"neural network" OR TITLE_ABS:"support vector machine") AND PUB_YEAR:[2000 TO 2026]
```

**S2**

```
(TITLE_ABS:efflux OR TITLE_ABS:acrB OR TITLE_ABS:acrAB OR TITLE_ABS:mexAB OR TITLE_ABS:adeABC OR TITLE_ABS:adeB OR TITLE_ABS:mtrCDE OR TITLE_ABS:cmeABC OR TITLE_ABS:"RND transporter" OR TITLE_ABS:"multidrug transporter") AND (TITLE_ABS:"antimicrobial resistance" OR TITLE_ABS:"antibiotic resistance" OR TITLE_ABS:"drug resistance" OR TITLE_ABS:"antimicrobial susceptibility" OR TITLE_ABS:"antibiotic susceptibility" OR TITLE_ABS:MIC OR TITLE_ABS:"minimum inhibitory concentration") AND (TITLE_ABS:"whole genome sequencing" OR TITLE_ABS:"whole-genome sequencing" OR TITLE_ABS:WGS OR TITLE_ABS:"genotype-phenotype" OR TITLE_ABS:"genotype to phenotype" OR TITLE_ABS:"genotypic prediction" OR TITLE_ABS:"genomic prediction") AND (TITLE_ABS:predict* OR TITLE_ABS:concordance OR TITLE_ABS:discordan*) AND PUB_YEAR:[2000 TO 2026]
```

**S3**

```
(TITLE_ABS:efflux OR TITLE_ABS:acrB OR TITLE_ABS:acrAB OR TITLE_ABS:mexAB OR TITLE_ABS:adeABC OR TITLE_ABS:adeB OR TITLE_ABS:mtrCDE OR TITLE_ABS:cmeABC OR TITLE_ABS:"RND transporter" OR TITLE_ABS:"multidrug transporter") AND (TITLE_ABS:"antimicrobial resistance" OR TITLE_ABS:"antibiotic resistance" OR TITLE_ABS:"drug resistance" OR TITLE_ABS:"antimicrobial susceptibility" OR TITLE_ABS:"antibiotic susceptibility" OR TITLE_ABS:MIC OR TITLE_ABS:"minimum inhibitory concentration") AND (TITLE_ABS:GWAS OR TITLE_ABS:"genome-wide association" OR TITLE_ABS:pyseer OR TITLE_ABS:"k-mer") AND PUB_YEAR:[2000 TO 2026]
```

**S4**

```
(TITLE_ABS:efflux OR TITLE_ABS:acrB OR TITLE_ABS:acrAB OR TITLE_ABS:mexAB OR TITLE_ABS:adeABC OR TITLE_ABS:adeB OR TITLE_ABS:mtrCDE OR TITLE_ABS:cmeABC OR TITLE_ABS:"RND transporter" OR TITLE_ABS:"multidrug transporter") AND (TITLE_ABS:"Comprehensive Antibiotic Resistance Database" OR TITLE_ABS:"CARD database" OR TITLE_ABS:AMRFinderPlus OR TITLE_ABS:AMRFinder OR TITLE_ABS:ResFinder OR TITLE_ABS:PointFinder OR TITLE_ABS:"Resistance Gene Identifier")
```

**S5**

```
(TITLE_ABS:efflux OR TITLE_ABS:acrB OR TITLE_ABS:acrAB OR TITLE_ABS:mexAB OR TITLE_ABS:adeABC OR TITLE_ABS:adeB OR TITLE_ABS:mtrCDE OR TITLE_ABS:cmeABC OR TITLE_ABS:"RND transporter" OR TITLE_ABS:"multidrug transporter") AND (TITLE_ABS:discordan* OR TITLE_ABS:"unexplained resistance" OR TITLE_ABS:"very major error*" OR TITLE_ABS:"false susceptib*" OR TITLE_ABS:"no known resistance") AND (TITLE_ABS:sequencing OR TITLE_ABS:genom*) AND PUB_YEAR:[2000 TO 2026]
```

**S6**

```
(TITLE_ABS:efflux OR TITLE_ABS:acrB OR TITLE_ABS:acrAB OR TITLE_ABS:mexAB OR TITLE_ABS:adeABC OR TITLE_ABS:adeB OR TITLE_ABS:mtrCDE OR TITLE_ABS:cmeABC OR TITLE_ABS:"RND transporter" OR TITLE_ABS:"multidrug transporter") AND (TITLE_ABS:"antimicrobial resistance" OR TITLE_ABS:"antibiotic resistance" OR TITLE_ABS:"drug resistance" OR TITLE_ABS:"antimicrobial susceptibility" OR TITLE_ABS:"antibiotic susceptibility" OR TITLE_ABS:MIC OR TITLE_ABS:"minimum inhibitory concentration") AND ((TITLE_ABS:"machine learning" OR TITLE_ABS:"deep learning" OR TITLE_ABS:"random forest" OR TITLE_ABS:"gradient boosting" OR TITLE_ABS:XGBoost OR TITLE_ABS:"neural network" OR TITLE_ABS:"support vector machine") OR (TITLE_ABS:GWAS OR TITLE_ABS:"genome-wide association" OR TITLE_ABS:pyseer OR TITLE_ABS:"k-mer") OR ((TITLE_ABS:"whole genome sequencing" OR TITLE_ABS:"whole-genome sequencing" OR TITLE_ABS:WGS OR TITLE_ABS:"genotype-phenotype" OR TITLE_ABS:"genotype to phenotype" OR TITLE_ABS:"genotypic prediction" OR TITLE_ABS:"genomic prediction") AND (TITLE_ABS:predict* OR TITLE_ABS:concordance OR TITLE_ABS:discordan*))) AND PUB_TYPE:review AND PUB_YEAR:[2019 TO 2026]
```

**S7**

```
(TITLE_ABS:"machine learning" OR TITLE_ABS:"deep learning" OR TITLE_ABS:"random forest" OR TITLE_ABS:"gradient boosting" OR TITLE_ABS:XGBoost OR TITLE_ABS:"neural network" OR TITLE_ABS:"support vector machine") AND (TITLE_ABS:"antimicrobial resistance" OR TITLE_ABS:"antibiotic resistance" OR TITLE_ABS:"drug resistance" OR TITLE_ABS:"antimicrobial susceptibility" OR TITLE_ABS:"antibiotic susceptibility" OR TITLE_ABS:MIC OR TITLE_ABS:"minimum inhibitory concentration") AND (TITLE_ABS:sequencing OR TITLE_ABS:genom*) AND (TITLE_ABS:predict* OR TITLE_ABS:concordance OR TITLE_ABS:discordan*) AND PUB_TYPE:review AND PUB_YEAR:[2021 TO 2026]
```

**S8**

```
(TITLE_ABS:"genome-wide association" OR TITLE_ABS:pyseer OR TITLE_ABS:"k-mer") AND (TITLE_ABS:mtr* OR TITLE_ABS:acrB OR TITLE_ABS:adeB OR TITLE_ABS:mexB OR TITLE_ABS:cmeB OR TITLE_ABS:"efflux") AND (TITLE_ABS:resistance OR TITLE_ABS:susceptibility)
```

**S9**

```
(TITLE:"Comprehensive Antibiotic Resistance Database" OR TITLE:CARD OR TITLE:AMRFinderPlus OR TITLE:ResFinder OR TITLE:"Resistance Gene Identifier" OR TITLE:pyseer OR TITLE:PATRIC OR TITLE:BV-BRC) AND (TITLE_ABS:resistance OR TITLE_ABS:antimicrobial)
```

**S10**

```
(TITLE_ABS:acrB OR TITLE_ABS:adeB OR TITLE_ABS:mexB OR TITLE_ABS:mtrD OR TITLE_ABS:mtrR OR TITLE_ABS:cmeB OR TITLE_ABS:ramR OR TITLE_ABS:marR) AND (TITLE_ABS:variant* OR TITLE_ABS:allele* OR TITLE_ABS:mutation* OR TITLE_ABS:polymorphism* OR TITLE_ABS:mosaic) AND (TITLE_ABS:resistance OR TITLE_ABS:susceptibility) AND PUB_YEAR:[2015 TO 2026]
```

**S11**

```
(TITLE_ABS:"machine learning" OR TITLE_ABS:"random forest" OR TITLE_ABS:"gradient boosting" OR TITLE_ABS:"feature importance" OR TITLE_ABS:interpretab*) AND TITLE_ABS:efflux AND (TITLE_ABS:resistance OR TITLE_ABS:MIC) AND PUB_YEAR:[2015 TO 2026]
```

**S12**

```
(TITLE_ABS:efflux) AND (TITLE_ABS:overexpress* OR TITLE_ABS:"expression" OR TITLE_ABS:promoter OR TITLE_ABS:regulator*) AND (TITLE_ABS:"whole genome sequencing" OR TITLE_ABS:"genome-based" OR TITLE_ABS:genotypic) AND (TITLE_ABS:resistance OR TITLE_ABS:susceptibility) AND PUB_YEAR:[2015 TO 2026]
```
