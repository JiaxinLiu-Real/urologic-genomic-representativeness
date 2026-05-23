# Urologic Genomic Cohort Representativeness

This repository contains analysis code, configuration files, derived nonrestricted summary tables, and figure outputs for the manuscript:

**Population Representativeness of Public Genomic Cohorts in Urologic Precision Oncology: A Cross-Database Analysis of SEER, TCGA, and MSK-IMPACT**

The study compares public urologic cancer genomic cohorts with a SEER population benchmark and evaluates how cohort composition aligns with selected alteration-class prevalence estimates in prostate, bladder, and kidney cancers.

## Repository Contents

- `scripts/`: Python scripts for source checks, data acquisition from public APIs, validation, harmonization, analysis, figure generation, and manuscript table generation.
- `config/`: study definitions, selected gene classes, expected SEER columns, and MSK replacement cohort definitions.
- `results/analysis/tables/`: derived nonrestricted summary tables used for the manuscript.
- `results/analysis/figures/`: analysis figures in PNG/PDF format.
- `manuscript/figures_highres_png/`: high-resolution PNG figures prepared for submission.
- `manuscript/JCO_PO_figure_legends.md`: figure legends.
- `manuscript/JCO_PO_main_tables.md`: manuscript-ready main table text.
- `manuscript/JCO_PO_supplementary_tables.md`: supplementary table text.
- `docs/DATA_AVAILABILITY.md`: source-data access notes and restrictions.
- `docs/REPRODUCIBILITY.md`: reproducibility workflow and expected inputs.
- `docs/FILE_MANIFEST.csv`: file-level manifest for the public upload package.

## What Is Not Included

This repository intentionally excludes source data that cannot be redistributed or that may contain case-level/sample-level records:

- SEER case-level export files from SEER*Stat.
- Raw GDC/cBioPortal downloaded clinical or molecular files.
- Processed participant-level or sample-level harmonized files.
- EndNote libraries, Word submission files, and journal submission-package files.

Users who wish to fully rerun data acquisition must obtain database access where required and follow the source-specific terms of use.

## Environment

The analysis was run with Python 3.14.2. Package versions are listed in `requirements.txt`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Analysis Workflow

After placing source data in the expected locations described in `docs/REPRODUCIBILITY.md`, the workflow is:

```bash
python3 scripts/00_check_sources.py
python3 scripts/01_fetch_gdc_cases.py
python3 scripts/02_fetch_cbioportal_public.py
python3 scripts/03_discover_cbioportal_urologic_studies.py
python3 scripts/04_validate_downloads.py
python3 scripts/05_validate_seer_manual.py
python3 scripts/06_fetch_msk_replacement_cohorts.py
python3 scripts/08_fetch_msk_molecular_from_cache.py
python3 scripts/07_validate_msk_replacement.py
python3 scripts/09_harmonize_participants.py
python3 scripts/10_harmonize_alterations.py
python3 scripts/11_calculate_analysis.py
python3 scripts/12_generate_highres_figures.py
```

The repository includes the derived aggregate summary tables and figures generated for the manuscript so that reviewers can inspect the reported results without access to restricted case-level files.

## Data Sources

- SEER Research Limited-Field Data, 21 registries, November 2025 submission, accessed under the SEER data-use agreement.
- National Cancer Institute Genomic Data Commons.
- cBioPortal public studies, including TCGA PanCancer Atlas studies.
- Public MSK clinical sequencing cohorts available through cBioPortal and MSK-IMPACT 50K Zenodo/cBioPortal records.

## Citation

If this repository receives a Zenodo DOI, cite the archived release DOI. Until then, cite the GitHub repository URL and the manuscript.

