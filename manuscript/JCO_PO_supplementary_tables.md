# Supplementary Tables

## Supplementary Table S1. Data sources, analysis roles, and cancer-group composition

| Cohort | Analysis role | Total | Prostate | Bladder | Kidney |
| --- | --- | --- | --- | --- | --- |
| SEER | Population benchmark | 1,491,758 | 927,730 (62.2) | 286,897 (19.2) | 277,131 (18.6) |
| TCGA | Primary research genomic comparator | 1,765 | 494 (28.0) | 411 (23.3) | 860 (48.7) |
| MSK-IMPACT 50K | Primary clinical sequencing comparator | 6,049 | 2,895 (47.9) | 2,080 (34.4) | 1,074 (17.8) |
| MSK-MetTropism | Descriptive sensitivity cohort | 3,751 | 2,173 (57.9) | 1,173 (31.3) | 405 (10.8) |
| MSK public all | Aggregated descriptive sensitivity view | 14,039 | 8,601 (61.3) | 3,959 (28.2) | 1,479 (10.5) |


Note: Values are n (%). MSK public all is an aggregate descriptive view and should not be interpreted as a de-duplicated population cohort.

## Supplementary Table S2. Gene classes used for alteration prevalence analyses

| Cancer | Alteration class | Genes | Rationale |
| --- | --- | --- | --- |
| Prostate | HRR | BRCA1, BRCA2, ATM, PALB2, CHEK2, RAD51B, RAD51C, RAD51D | Common DNA repair alteration in advanced prostate cancer; DNA repair alteration with prostate cancer relevance; Homologous recombination repair pathway; PARP inhibitor and hereditary risk relevance |
| Prostate | CDK12 | CDK12 | Potentially distinct clinical and immunogenomic subtype |
| Prostate | MMR | MLH1, MSH2, MSH6, PMS2 | Microsatellite instability pathway |
| Bladder | FGFR | FGFR2, FGFR3 | Actionable FGFR pathway in urothelial carcinoma |
| Bladder | ERBB | ERBB2 | Potentially actionable alteration |
| Bladder | DDR | BRCA1, BRCA2, ATM, ERCC2 | DNA damage repair alteration; DNA damage repair alteration associated with platinum response literature |
| Bladder | MMR | MLH1, MSH2, MSH6, PMS2 | Microsatellite instability pathway |
| Kidney | RCC core | VHL, PBRM1, BAP1, SETD2 | Canonical RCC driver with prognostic relevance; Canonical clear cell RCC driver |
| Kidney | Papillary RCC | MET | Actionable and papillary RCC-relevant alteration |
| Kidney | Hereditary RCC | FH, SDHA, SDHB, SDHC, SDHD | Hereditary RCC pathway; Hereditary and aggressive RCC relevance |


Note: Genes were prespecified from the project gene configuration file. Class assignment was cancer-specific.

## Supplementary Table S3. Molecular denominators for primary alteration-class analyses

| Cancer | Alteration class | TCGA molecular N | MSK-IMPACT 50K molecular N | Variant types included |
| --- | --- | --- | --- | --- |
| Prostate | CDK12 | 489 | 3,326 | Nonsynonymous mutation; high-level copy-number alteration |
| Prostate | HRR | 489 | 3,326 | Nonsynonymous mutation; high-level copy-number alteration |
| Prostate | MMR | 489 | 3,326 | Nonsynonymous mutation; high-level copy-number alteration |
| Bladder | DDR | 408 | 2,563 | Nonsynonymous mutation; high-level copy-number alteration |
| Bladder | ERBB | 408 | 2,563 | Nonsynonymous mutation; high-level copy-number alteration |
| Bladder | FGFR | 408 | 2,563 | Nonsynonymous mutation; high-level copy-number alteration |
| Bladder | MMR | 408 | 2,563 | Nonsynonymous mutation; high-level copy-number alteration |
| Kidney | Hereditary RCC | 857 | 1,171 | Nonsynonymous mutation; high-level copy-number alteration |
| Kidney | Papillary RCC | 857 | 1,171 | Nonsynonymous mutation; high-level copy-number alteration |
| Kidney | RCC core | 857 | 1,171 | Nonsynonymous mutation; high-level copy-number alteration |


Note: Denominators are samples with evaluable mutation and copy-number data for the relevant cancer group and alteration class. Structural variants, fusions, and germline-only findings were not included in the primary alteration definition.

## Supplementary Table S4. Available-data denominators for race and stage variables in primary cohorts

| Cohort | Cancer | Variable | Available/total | Available (%) | Missing/unknown (%) |
| --- | --- | --- | --- | --- | --- |
| SEER | Prostate | Race | 898,147/927,730 | 96.8 | 3.2 |
| SEER | Prostate | Stage | 846,293/927,730 | 91.2 | 8.8 |
| SEER | Bladder | Race | 283,116/286,897 | 98.7 | 1.3 |
| SEER | Bladder | Stage | 274,273/286,897 | 95.6 | 4.4 |
| SEER | Kidney | Race | 273,790/277,131 | 98.8 | 1.2 |
| SEER | Kidney | Stage | 264,795/277,131 | 95.5 | 4.5 |
| TCGA | Prostate | Race | 156/494 | 31.6 | 68.4 |
| TCGA | Prostate | Stage | 0/494 | 0.0 | 100.0 |
| TCGA | Bladder | Race | 393/411 | 95.6 | 4.4 |
| TCGA | Bladder | Stage | 411/411 | 100.0 | 0.0 |
| TCGA | Kidney | Race | 836/860 | 97.2 | 2.8 |
| TCGA | Kidney | Stage | 853/860 | 99.2 | 0.8 |
| MSK-IMPACT 50K | Prostate | Race | 0/2,895 | 0.0 | 100.0 |
| MSK-IMPACT 50K | Prostate | Stage | 0/2,895 | 0.0 | 100.0 |
| MSK-IMPACT 50K | Bladder | Race | 0/2,080 | 0.0 | 100.0 |
| MSK-IMPACT 50K | Bladder | Stage | 0/2,080 | 0.0 | 100.0 |
| MSK-IMPACT 50K | Kidney | Race | 0/1,074 | 0.0 | 100.0 |
| MSK-IMPACT 50K | Kidney | Stage | 0/1,074 | 0.0 | 100.0 |


Note: Race was interpreted only when registry or self-reported race categories were available and comparable. Stage was not compared for MSK-IMPACT 50K because harmonized stage was unavailable.
