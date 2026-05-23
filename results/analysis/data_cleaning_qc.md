# Data Cleaning and Harmonization QC

Generated on 2026-05-22.

## Harmonized Participant Table

Output: `data/processed/cohort_participants.csv`

Rows:

| Source | Source type | Rows |
|---|---|---:|
| SEER | population_registry | 1,491,758 |
| TCGA | research_genomic | 1,765 |
| MSK | clinical_sequencing | 14,039 |
| Combined | - | 1,507,562 |

Cancer group counts:

| Source | Prostate | Bladder | Kidney |
|---|---:|---:|---:|
| SEER | 927,730 | 286,897 | 277,131 |
| TCGA | 494 | 411 | 860 |
| MSK | 8,601 | 3,959 | 1,479 |

Core field QC:

| Field | Missing rows |
|---|---:|
| source | 0 |
| source_type | 0 |
| study_id | 0 |
| cancer_group | 0 |

Harmonized demographic fields:

- `age_group`: `<50`, `50-64`, `65-74`, `75+`, `Unknown`
- `sex`: `Male`, `Female`, `Unknown`
- `race_standard`: `White`, `Black`, `Asian or Pacific Islander`, `American Indian/Alaska Native`, `Unknown`
- `ethnicity_standard`: `Hispanic`, `Not Hispanic`, `Unknown`
- `race_ethnicity_standard`: SEER-style combined race/ethnicity where available; race-only categories retained for MSK rows without ethnicity.
- `demographic_basis`: `registry_race_ethnicity`, `self_reported_race_ethnicity`, `race_ethnicity`, `race_only`, `genetic_ancestry`

Important harmonization note:

- SEER `Kidney and Renal Pelvis` is mapped to `kidney` for the population benchmark. SEER `Urinary Bladder` is mapped to `bladder`.
- MSK-IMPACT 50K rows that only have `ANCESTRY_LABEL` are marked as `genetic_ancestry`; they should not be interpreted as self-reported race/ethnicity.

## Harmonized Alteration Tables

Outputs:

- `data/processed/selected_gene_mutation_events.csv`
- `data/processed/selected_gene_cna_status.csv`
- `data/processed/sample_gene_alteration_status.csv`

Rows:

| Table | Rows |
|---|---:|
| selected_gene_mutation_events | 10,154 |
| selected_gene_cna_status | 200,291 |
| sample_gene_alteration_status | 200,291 |

Sample-gene status rows by source and cancer group:

| Source | Source type | Cancer group | Rows |
|---|---|---|---:|
| MSK | clinical_sequencing | bladder | 49,099 |
| MSK | clinical_sequencing | kidney | 15,760 |
| MSK | clinical_sequencing | prostate | 116,017 |
| TCGA | research_genomic | bladder | 4,488 |
| TCGA | research_genomic | kidney | 8,570 |
| TCGA | research_genomic | prostate | 6,357 |

Gene set restriction:

| Cancer group | Target genes retained |
|---|---:|
| Prostate | 13 |
| Bladder | 11 |
| Kidney | 10 |

Core field QC for alteration status:

| Field | Missing rows |
|---|---:|
| source | 0 |
| source_type | 0 |
| study_id | 0 |
| cancer_group | 0 |
| gene_symbol | 0 |
| alteration_class | 0 |

## Analysis-Ready Tables

Use `cohort_participants.csv` for representation analyses against SEER.

Use `sample_gene_alteration_status.csv` for alteration prevalence analyses, preferably stratified by `source`, `source_type`, `cancer_group`, `gene_symbol`, and `alteration_class`.
