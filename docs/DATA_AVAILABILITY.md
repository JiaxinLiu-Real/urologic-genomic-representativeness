# Data Availability Notes

This public upload package contains analysis scripts and derived nonrestricted summary tables. It does not redistribute restricted or case-level source data.

## Reused Data Sources

### SEER

SEER case-level data are available from the National Cancer Institute SEER Program under the applicable SEER data-use agreement. SEER case-level export files are not redistributed in this repository.

Users must obtain SEER access and export the required urologic cancer case listing independently.

### TCGA / GDC

TCGA clinical metadata used in this project are publicly available through the National Cancer Institute Genomic Data Commons.

### cBioPortal and Public MSK Cohorts

Public cBioPortal data used in this project are available through cBioPortal. MSK-IMPACT 50K data are available through the public cBioPortal record and associated Zenodo record cited in the manuscript.

## Included Data

The directory `results/analysis/tables/` contains derived aggregate summary tables used in the manuscript. These files are intended to support inspection of the reported summary results.

## Excluded Data

The following files are intentionally excluded:

- `data/manual/seer/*.txt`
- `data/manual/seer/*.dic`
- `data/raw/**`
- `data/processed/cohort_participants.csv`
- `data/processed/sample_gene_alteration_status.csv`
- `data/processed/selected_gene_mutation_events.csv`
- `data/processed/selected_gene_cna_status.csv`

These exclusions prevent redistribution of restricted or case-level/sample-level records.

## Manuscript Data Availability Statement

Suggested wording after the GitHub repository is public:

```text
SEER case-level data are available from the National Cancer Institute SEER Program under the applicable SEER data-use agreement and cannot be redistributed by the authors. TCGA data are available through the National Cancer Institute Genomic Data Commons and cBioPortal. Public MSK genomic and clinical data used in this study are available through cBioPortal and the MSK-IMPACT 50K Zenodo record cited in the reference list. Analysis scripts and derived, nonrestricted summary tables generated for this study are available at https://github.com/JiaxinLiu-Real/urologic-genomic-representativeness.
```

If a Zenodo DOI is created for the GitHub release, add:

```text
The archived release is available at https://doi.org/[ZENODO DOI].
```
