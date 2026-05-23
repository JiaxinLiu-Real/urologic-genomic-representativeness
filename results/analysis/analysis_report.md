# Analysis Report

## Primary Comparison Questions

1. How do TCGA and the public MSK-IMPACT 50K clinical sequencing cohort differ from the SEER urologic cancer population benchmark?
2. Which demographic and clinical strata show the largest representation ratios compared with SEER?
3. What selected gene and pathway-level alteration prevalences are observed in TCGA and public MSK cohorts?

## Cohort Composition

- SEER benchmark: prostate 62.2%, bladder 19.2%, kidney 18.6%
- TCGA: prostate 28.0%, bladder 23.3%, kidney 48.7%
- MSK-IMPACT 50K: prostate 47.9%, bladder 34.4%, kidney 17.8%

## Largest Primary Representation Gaps

- TCGA, bladder, stage_group=In situ: RR 0.00 (0.00-0.04); 0.0% vs SEER 49.9%.
- TCGA, bladder, stage_group=Localized: RR 0.01 (0.00-0.05); 0.5% vs SEER 37.2%.
- TCGA, prostate, age_group=75+: RR 0.07 (0.03-0.14); 1.4% vs SEER 21.2%.
- TCGA, bladder, stage_group=Regional: RR 9.36 (8.72-10.05); 66.1% vs SEER 7.1%.
- TCGA, bladder, stage_group=Distant: RR 5.75 (5.01-6.60); 33.4% vs SEER 5.8%.
- MSK-IMPACT 50K, kidney, age_group=75+: RR 0.20 (0.15-0.26); 4.3% vs SEER 21.8%.
- MSK-IMPACT 50K, prostate, age_group=<50: RR 5.02 (4.44-5.68); 8.3% vs SEER 1.7%.
- TCGA, prostate, race_standard=Black: RR 0.26 (0.12-0.53); 4.5% vs SEER 17.4%.
- MSK-IMPACT 50K, bladder, age_group=<50: RR 3.88 (3.45-4.36); 12.5% vs SEER 3.2%.
- TCGA, prostate, race_standard=Asian or Pacific Islander: RR 0.27 (0.07-1.07); 1.3% vs SEER 4.8%.
- TCGA, prostate, age_group=<50: RR 3.32 (2.30-4.79); 5.5% vs SEER 1.7%.
- MSK-IMPACT 50K, bladder, age_group=75+: RR 0.37 (0.33-0.41); 16.2% vs SEER 44.0%.

## SEER Invasive-Benchmark Sensitivity

- SEER excluding in situ stage: prostate 68.5%, bladder 11.1%, kidney 20.5%
- TCGA, bladder, stage_group=Localized: RR 0.01; 0.5% vs invasive-benchmark SEER 74.3%.
- TCGA, prostate, age_group=75+: RR 0.07; 1.4% vs invasive-benchmark SEER 21.2%.
- MSK-IMPACT 50K, kidney, age_group=75+: RR 0.20; 4.3% vs invasive-benchmark SEER 21.8%.
- MSK-IMPACT 50K, bladder, age_group=<50: RR 5.06; 12.5% vs invasive-benchmark SEER 2.5%.
- MSK-IMPACT 50K, prostate, age_group=<50: RR 5.02; 8.3% vs invasive-benchmark SEER 1.7%.
- TCGA, bladder, stage_group=Regional: RR 4.68; 66.1% vs invasive-benchmark SEER 14.1%.
- TCGA, prostate, race_standard=Black: RR 0.26; 4.5% vs invasive-benchmark SEER 17.4%.
- TCGA, prostate, race_standard=Asian or Pacific Islander: RR 0.27; 1.3% vs invasive-benchmark SEER 4.8%.

## Distribution Tests

- TCGA, bladder, stage_group: chi-square=2892.3, q=0.00e+00, Cohen's w=2.666.
- MSK-IMPACT 50K, bladder, age_group: chi-square=1179.4, q=1.34e-254, Cohen's w=0.766.
- TCGA, prostate, age_group: chi-square=242.7, q=8.50e-52, Cohen's w=0.702.
- MSK-IMPACT 50K, kidney, age_group: chi-square=453.8, q=2.20e-97, Cohen's w=0.665.
- MSK-IMPACT 50K, prostate, age_group: chi-square=1237.3, q=4.63e-267, Cohen's w=0.661.
- MSK public all, bladder, age_group: chi-square=1243.9, q=2.24e-268, Cohen's w=0.617.
- MSK public all, kidney, age_group: chi-square=493.6, q=5.87e-106, Cohen's w=0.587.
- MSK public all, prostate, age_group: chi-square=2064.4, q=0.00e+00, Cohen's w=0.497.
- TCGA, kidney, stage_group: chi-square=192.6, q=5.12e-41, Cohen's w=0.482.
- MSK-MetTropism, kidney, age_group: chi-square=79.3, q=9.48e-17, Cohen's w=0.443.

## Highest Alteration-Class Prevalences

- MSK-IMPACT 50K, kidney, RCC_CORE: 60.1% (704/1171 samples).
- TCGA, kidney, RCC_CORE: 35.2% (302/857 samples).
- TCGA, bladder, DDR: 33.3% (136/408 samples).
- MSK-IMPACT 50K, bladder, DDR: 27.6% (708/2563 samples).
- MSK-IMPACT 50K, bladder, FGFR: 24.9% (637/2563 samples).
- TCGA, bladder, FGFR: 20.8% (85/408 samples).
- MSK-IMPACT 50K, bladder, ERBB: 18.8% (481/2563 samples).
- TCGA, prostate, HRR: 17.2% (84/489 samples).
- TCGA, bladder, ERBB: 16.7% (68/408 samples).
- TCGA, bladder, MMR: 15.9% (65/408 samples).
- MSK-IMPACT 50K, prostate, HRR: 13.7% (455/3326 samples).
- MSK-IMPACT 50K, bladder, MMR: 9.0% (230/2563 samples).

## Standardization Note

Age-sex standardized alteration prevalence is provided for TCGA and MSK-IMPACT 50K at alteration-class level. The standardized estimates are normalized to SEER age-sex strata covered by each genomic cohort; use the `seer_weight_coverage` column to judge reliability.

## Claim Candidates

- Claim:
  - Source evidence: `cohort_cancer_mix.csv`, `representation_ratios.csv`, and `distribution_tests.csv`.
  - Allowed wording: Public genomic cohorts differ materially from the SEER urologic cancer benchmark in cancer mix and several demographic or stage strata.
  - Forbidden stronger wording: These cohorts estimate US population alteration prevalence without adjustment.
  - Uncertainty: SEER is registry-based, TCGA is research-based, and MSK-IMPACT is clinical sequencing; data-generation mechanisms differ.
  - Next check: Build final Table 1 and adjusted/sensitivity analyses.
  - Decision: keep

- Claim:
  - Source evidence: `alteration_class_prevalence.csv` and `alteration_prevalence_msk_impact_vs_tcga.csv`.
  - Allowed wording: Selected alteration prevalence differs between TCGA and MSK-IMPACT, consistent with differences in cohort composition and clinical sequencing context.
  - Forbidden stronger wording: Differences are causal or solely attributable to ancestry, age, or stage.
  - Uncertainty: Public MSK cohorts are not population samples and may include referral/indication bias.
  - Next check: Compare observed and SEER age-sex-standardized estimates.
  - Decision: keep with caveat
