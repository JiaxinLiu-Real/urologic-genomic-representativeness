# Reproducibility Workflow

This document describes how to reproduce the analysis workflow from source data. The public repository contains derived summary outputs, but it does not include restricted or case-level source files.

## Expected Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The manuscript analysis used Python 3.14.2 with the package versions listed in `requirements.txt`.

## Expected Directory Layout for Source Data

The scripts expect the following directories:

```text
data/raw/gdc/
data/raw/cbioportal/
data/raw/cbioportal_msk/
data/manual/seer/
data/processed/
logs/
```

These source-data directories are not included in this upload package. They will be created by scripts where possible, or should be created manually before placing SEER exports.

## SEER Manual Export

SEER data must be downloaded/exported by an authorized user under the SEER data-use agreement. Place the SEER*Stat case-listing export files in:

```text
data/manual/seer/
```

Required export filenames used in this project:

```text
seer_urologic_2015_2023.txt
seer_urologic_2015_2023.dic
```

These files must not be committed to GitHub.

## Public API Data Acquisition

Run:

```bash
python3 scripts/00_check_sources.py
python3 scripts/01_fetch_gdc_cases.py
python3 scripts/02_fetch_cbioportal_public.py
python3 scripts/03_discover_cbioportal_urologic_studies.py
python3 scripts/06_fetch_msk_replacement_cohorts.py
python3 scripts/08_fetch_msk_molecular_from_cache.py
```

Then validate:

```bash
python3 scripts/04_validate_downloads.py
python3 scripts/05_validate_seer_manual.py
python3 scripts/07_validate_msk_replacement.py
```

## Harmonization and Analysis

Run:

```bash
python3 scripts/09_harmonize_participants.py
python3 scripts/10_harmonize_alterations.py
python3 scripts/11_calculate_analysis.py
python3 scripts/12_generate_highres_figures.py
```

The analysis summary tables are written to:

```text
results/analysis/tables/
```

Figures are written to:

```text
results/analysis/figures/
manuscript/figures_highres_png/
```

## Verification

After rerunning the analysis, compare generated aggregate tables with the included files under `results/analysis/tables/`. Minor formatting differences may occur, but denominators, percentages, representation ratios, confidence intervals, and alteration-prevalence estimates should match the manuscript.

