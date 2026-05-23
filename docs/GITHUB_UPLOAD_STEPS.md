# GitHub Upload Steps

This repository package contains analysis code, configuration files, derived summary results, figures, and manuscript-supporting tables for:

**Population Representativeness of Public Genomic Cohorts in Urologic Precision Oncology: A Cross-Database Analysis of SEER, TCGA, and MSK-IMPACT**

It intentionally excludes raw SEER files, restricted-access or case-level data, EndNote libraries, Word submission files, and journal submission package files.

## Recommended Method: Terminal Upload

1. Create an empty GitHub repository:
   - Go to https://github.com/new
   - Repository name: `urologic-genomic-representativeness`
   - Visibility: Public
   - Do not initialize with README, .gitignore, or license because these files are already included in this package.
   - Click **Create repository**.

2. Open Terminal and run:

   ```bash
   cd "/path/to/urologic-genomic-representativeness"
   git init
   git add .
   git commit -m "Initial public release for manuscript submission"
   git branch -M main
   git remote add origin https://github.com/JiaxinLiu-Real/urologic-genomic-representativeness.git
   git push -u origin main
   ```

3. If needed, replace `JiaxinLiu-Real` with the active GitHub username for the account used to create the repository.

4. After upload, open:

   ```text
   https://github.com/JiaxinLiu-Real/urologic-genomic-representativeness
   ```

   Confirm that `README.md`, `docs/DATA_AVAILABILITY.md`, `docs/REPRODUCIBILITY.md`, `scripts/`, `config/`, and `results/` are visible.

## Alternative Method: GitHub Desktop

1. Open GitHub Desktop.
2. Choose **File > Add Local Repository**.
3. Select:

   ```text
   /path/to/urologic-genomic-representativeness
   ```

4. If prompted, choose **Create a repository** from this folder.
5. Commit all files with the message:

   ```text
   Initial public release for manuscript submission
   ```

6. Click **Publish repository**.
7. Set visibility to **Public**.

## After GitHub Upload

After the repository URL is available, update the following placeholders:

1. In `README.md`, replace:

   ```text
   https://github.com/JiaxinLiu-Real/urologic-genomic-representativeness
   ```

   with the final GitHub URL.

2. In `CITATION.cff`, replace the `repository-code` URL with the final GitHub URL.

3. In the manuscript Data and Code Availability statement, use:

   ```text
   Analysis scripts, configuration files, and derived nonrestricted summary outputs generated for this study are available at https://github.com/JiaxinLiu-Real/urologic-genomic-representativeness. Raw SEER data are available from the National Cancer Institute SEER Program after execution of the SEER Research Data Agreement and are not redistributed. TCGA data are available through the Genomic Data Commons. MSK-IMPACT public cohort data are available through cBioPortal. Users must comply with the applicable database terms of use.
   ```

## Optional: Create a Zenodo DOI

A GitHub URL is usually acceptable for code availability, but a Zenodo DOI is stronger for long-term citation.

1. Log in to Zenodo.
2. Connect Zenodo to GitHub.
3. Enable archiving for the uploaded repository.
4. On GitHub, create a release such as `v1.0.0`.
5. Zenodo will archive the release and issue a DOI.
6. Add the DOI to the Data and Code Availability statement if available before submission.

Official references:

- GitHub: https://docs.github.com/en/github/importing-your-projects-to-github/adding-an-existing-project-to-github-using-the-command-line
- GitHub repository quickstart: https://docs.github.com/en/repositories/creating-and-managing-repositories/quickstart-for-repositories
- Zenodo GitHub integration: https://help.zenodo.org/docs/github/

## Final Safety Check Before Upload

Before making the repository public, confirm that none of the following are included:

- Raw SEER export files, including `.txt` or `.dic` case-listing files.
- Any file containing individual-level patient rows.
- Any file from `data/raw/`, `data/processed/`, or `data/manual/` except README placeholder files.
- EndNote libraries or citation database files.
- Journal submission Word files, cover letter files, or editable submission package materials.
- Local absolute paths, passwords, tokens, or API keys.
