# Data Directory

This public repository does not include restricted or case-level source data.

To rerun the full workflow, create the expected local directories and place authorized source files there:

```text
data/raw/gdc/
data/raw/cbioportal/
data/raw/cbioportal_msk/
data/manual/seer/
data/processed/
logs/
```

Do not commit source-data files from these directories to GitHub. The `.gitignore` file is configured to exclude them.

The public derived summary tables are available under:

```text
results/analysis/tables/
```

