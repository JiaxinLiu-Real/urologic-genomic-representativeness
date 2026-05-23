# Statistical Appendix

## Methods

- Representation ratio was calculated as genomic cohort proportion divided by SEER proportion.
- Approximate 95% confidence intervals for representation ratios used a log-risk-ratio standard error with continuity correction when needed.
- Distribution-level comparisons used chi-square goodness-of-fit tests, with SEER category proportions as expected probabilities.
- Goodness-of-fit effect size was reported as Cohen's w.
- Multiple distribution tests were adjusted with Benjamini-Hochberg false discovery rate.
- Alteration prevalence confidence intervals used Wilson intervals.
- Age-sex standardization used SEER age-sex stratum weights within each cancer group and was normalized to covered strata.

## Key Tables

- `cohort_cancer_mix.csv`
- `representation_ratios.csv`
- `distribution_tests.csv`
- `table1_cohort_characteristics_long.csv`
- `table2_primary_representation_ratios.csv`
- `table3_alteration_class_summary.csv`
- `alteration_gene_prevalence.csv`
- `alteration_class_prevalence.csv`
- `alteration_class_age_sex_standardized_prevalence.csv`
- `cohort_cancer_mix_seer_invasive_sensitivity.csv`
- `representation_ratios_seer_invasive_sensitivity.csv`
- `distribution_tests_seer_invasive_sensitivity.csv`
- `top_representation_gaps_seer_invasive_sensitivity.csv`

## Limitations

- MSK-IMPACT 50K ancestry labels are genetic ancestry, not self-reported race/ethnicity.
- Race-only MSK cohorts are not directly equivalent to SEER's race/ethnicity recodes.
- Stage is not available in the harmonized MSK public cohorts and should not be compared against SEER stage.
- Aggregated `MSK public all` is a sensitivity view across public studies, not a de-duplicated population cohort.
