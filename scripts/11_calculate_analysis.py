#!/usr/bin/env python3
"""Calculate representation and alteration analyses."""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, log, sqrt
from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import chisquare
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

from common import ROOT


PROCESSED_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results" / "analysis"
TABLE_DIR = RESULTS_DIR / "tables"
FIGURE_DIR = RESULTS_DIR / "figures"

PARTICIPANT_FILE = PROCESSED_DIR / "cohort_participants.csv"
ALTERATION_FILE = PROCESSED_DIR / "sample_gene_alteration_status.csv"

PRIMARY_COHORTS = ["TCGA", "MSK-IMPACT 50K"]
ANALYSIS_COHORTS = ["TCGA", "MSK-IMPACT 50K", "MSK-MetTropism", "MSK public all"]
CANCER_ORDER = ["prostate", "bladder", "kidney"]

VARIABLE_SPECS = {
    "age_group": ["<50", "50-64", "65-74", "75+"],
    "sex": ["Male", "Female"],
    "race_standard": ["White", "Black", "Asian or Pacific Islander", "American Indian/Alaska Native"],
    "stage_group": ["In situ", "Localized", "Regional", "Distant"],
}


@dataclass(frozen=True)
class RatioEstimate:
    ratio: float
    ci_low: float
    ci_high: float


def ensure_dirs() -> None:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)


def cohort_label(source: str, study_id: str) -> str:
    if source == "SEER":
        return "SEER"
    if source == "TCGA":
        return "TCGA"
    if study_id == "msk_impact_50k_2026":
        return "MSK-IMPACT 50K"
    if study_id == "msk_met_2021":
        return "MSK-MetTropism"
    if source == "MSK":
        return "MSK disease-specific"
    return source


def add_analysis_cohorts(df: pd.DataFrame) -> pd.DataFrame:
    base = df.copy()
    base["analysis_cohort"] = [
        cohort_label(source, study_id) for source, study_id in zip(base["source"], base["study_id"])
    ]
    msk_all = base.loc[base["source"].eq("MSK")].copy()
    msk_all["analysis_cohort"] = "MSK public all"
    return pd.concat([base, msk_all], ignore_index=True)


def read_participants() -> pd.DataFrame:
    columns = [
        "source",
        "source_type",
        "study_id",
        "cohort_role",
        "participant_id",
        "sample_id",
        "cancer_group",
        "age_group",
        "sex",
        "race_standard",
        "ethnicity_standard",
        "race_ethnicity_standard",
        "ancestry_label",
        "demographic_basis",
        "stage_group",
        "sample_type_group",
    ]
    df = pd.read_csv(PARTICIPANT_FILE, usecols=columns, dtype=str, keep_default_na=False)
    return add_analysis_cohorts(df)


def read_alterations() -> pd.DataFrame:
    df = pd.read_csv(ALTERATION_FILE, dtype=str, keep_default_na=False)
    df["has_selected_mutation"] = df["has_selected_mutation"].astype(str).str.lower().eq("true")
    df["mutation_count"] = pd.to_numeric(df["mutation_count"], errors="coerce").fillna(0).astype(int)
    df["has_high_level_cna"] = df["cna_status"].isin(["deep_deletion", "amplification"])
    df["has_any_cna"] = ~df["cna_status"].isin(["neutral", "unknown", ""])
    df["has_any_alteration"] = df["has_selected_mutation"] | df["has_high_level_cna"]
    df["sample_key"] = (
        df["source"]
        + "|"
        + df["study_id"]
        + "|"
        + df["participant_id"]
        + "|"
        + df["sample_id"]
    )
    return add_analysis_cohorts(df)


def safe_ratio(a: int, n1: int, b: int, n0: int) -> RatioEstimate:
    if n1 <= 0 or n0 <= 0:
        return RatioEstimate(np.nan, np.nan, np.nan)
    if b <= 0:
        return RatioEstimate(np.nan, np.nan, np.nan)
    aa = float(a)
    bb = float(b)
    nn1 = float(n1)
    nn0 = float(n0)
    if aa == 0 or bb == 0:
        aa += 0.5
        bb += 0.5
        nn1 += 1.0
        nn0 += 1.0
    p1 = aa / nn1
    p0 = bb / nn0
    ratio = p1 / p0 if p0 else np.nan
    if not np.isfinite(ratio) or ratio <= 0:
        return RatioEstimate(ratio, np.nan, np.nan)
    se = sqrt(max((1 / aa) - (1 / nn1) + (1 / bb) - (1 / nn0), 0))
    return RatioEstimate(ratio, exp(log(ratio) - 1.96 * se), exp(log(ratio) + 1.96 * se))


def wilson_ci(count: int, denominator: int) -> tuple[float, float]:
    if denominator <= 0:
        return np.nan, np.nan
    low, high = proportion_confint(count, denominator, alpha=0.05, method="wilson")
    return float(low), float(high)


def calculate_cancer_mix(participants: pd.DataFrame) -> pd.DataFrame:
    keep = participants["analysis_cohort"].isin(["SEER"] + ANALYSIS_COHORTS)
    df = participants.loc[keep].copy()
    counts = (
        df.groupby(["analysis_cohort", "cancer_group"], dropna=False)
        .size()
        .reset_index(name="n")
    )
    totals = counts.groupby("analysis_cohort")["n"].sum().reset_index(name="denominator")
    out = counts.merge(totals, on="analysis_cohort", how="left")
    out["proportion"] = out["n"] / out["denominator"]

    ref = out.loc[out["analysis_cohort"].eq("SEER"), ["cancer_group", "n", "denominator", "proportion"]]
    ref = ref.rename(columns={"n": "seer_n", "denominator": "seer_denominator", "proportion": "seer_proportion"})
    out = out.merge(ref, on="cancer_group", how="left")
    estimates = [
        safe_ratio(row.n, row.denominator, row.seer_n, row.seer_denominator)
        if row.analysis_cohort != "SEER"
        else RatioEstimate(1.0, 1.0, 1.0)
        for row in out.itertuples(index=False)
    ]
    out["representation_ratio"] = [item.ratio for item in estimates]
    out["rr_ci_low"] = [item.ci_low for item in estimates]
    out["rr_ci_high"] = [item.ci_high for item in estimates]
    out["absolute_difference"] = out["proportion"] - out["seer_proportion"]
    out["percent"] = out["proportion"] * 100
    out["seer_percent"] = out["seer_proportion"] * 100
    return out.sort_values(["analysis_cohort", "cancer_group"])


def calculate_representation_ratios(participants: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    keep = participants["analysis_cohort"].isin(["SEER"] + ANALYSIS_COHORTS)
    df = participants.loc[keep].copy()
    for variable, categories in VARIABLE_SPECS.items():
        for cancer_group in CANCER_ORDER:
            ref_base = df.loc[
                df["analysis_cohort"].eq("SEER")
                & df["cancer_group"].eq(cancer_group)
                & df[variable].isin(categories)
            ]
            ref_denominator = len(ref_base)
            ref_counts = ref_base[variable].value_counts().to_dict()
            for cohort in ANALYSIS_COHORTS:
                comp_base = df.loc[
                    df["analysis_cohort"].eq(cohort)
                    & df["cancer_group"].eq(cancer_group)
                    & df[variable].isin(categories)
                ]
                comp_denominator = len(comp_base)
                comp_counts = comp_base[variable].value_counts().to_dict()
                for category in categories:
                    ref_n = int(ref_counts.get(category, 0))
                    comp_n = int(comp_counts.get(category, 0))
                    ref_prop = ref_n / ref_denominator if ref_denominator else np.nan
                    comp_prop = comp_n / comp_denominator if comp_denominator else np.nan
                    estimate = safe_ratio(comp_n, comp_denominator, ref_n, ref_denominator)
                    rows.append(
                        {
                            "analysis_cohort": cohort,
                            "cancer_group": cancer_group,
                            "variable": variable,
                            "category": category,
                            "n": comp_n,
                            "denominator": comp_denominator,
                            "proportion": comp_prop,
                            "seer_n": ref_n,
                            "seer_denominator": ref_denominator,
                            "seer_proportion": ref_prop,
                            "absolute_difference": comp_prop - ref_prop
                            if np.isfinite(comp_prop) and np.isfinite(ref_prop)
                            else np.nan,
                            "representation_ratio": estimate.ratio,
                            "rr_ci_low": estimate.ci_low,
                            "rr_ci_high": estimate.ci_high,
                        }
                    )
    return pd.DataFrame(rows)


def calculate_distribution_tests(representation: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for (cohort, cancer_group, variable), df in representation.groupby(["analysis_cohort", "cancer_group", "variable"]):
        df = df.dropna(subset=["proportion", "seer_proportion"])
        if df.empty:
            continue
        observed = df["n"].astype(float).to_numpy()
        n = int(observed.sum())
        seer_probs = df["seer_proportion"].astype(float).to_numpy()
        if n <= 0 or seer_probs.sum() <= 0:
            continue
        expected = n * seer_probs / seer_probs.sum()
        if np.any(expected <= 0):
            continue
        stat, pvalue = chisquare(observed, expected)
        k = len(observed)
        cohens_w = sqrt(stat / n) if n > 0 else np.nan
        rows.append(
            {
                "analysis_cohort": cohort,
                "cancer_group": cancer_group,
                "variable": variable,
                "n": n,
                "categories": "|".join(df["category"]),
                "chi_square": stat,
                "df": k - 1,
                "p_value": pvalue,
                "cohens_w": cohens_w,
                "max_abs_percentage_point_difference": df["absolute_difference"].abs().max() * 100,
            }
        )
    out = pd.DataFrame(rows)
    if not out.empty:
        out["q_value_bh"] = multipletests(out["p_value"], method="fdr_bh")[1]
    return out


def calculate_missingness(participants: pd.DataFrame) -> pd.DataFrame:
    variables = {
        "age_group": {"Unknown", ""},
        "sex": {"Unknown", ""},
        "race_standard": {"Unknown", ""},
        "ethnicity_standard": {"Unknown", ""},
        "race_ethnicity_standard": {"Unknown", ""},
        "stage_group": {"Unknown", ""},
        "sample_type_group": {"Unknown", ""},
        "ancestry_label": {"Unknown", ""},
    }
    rows: list[dict[str, object]] = []
    keep = participants["analysis_cohort"].isin(["SEER"] + ANALYSIS_COHORTS)
    df = participants.loc[keep].copy()
    for (cohort, cancer_group), group in df.groupby(["analysis_cohort", "cancer_group"]):
        for variable, missing_values in variables.items():
            missing = group[variable].isin(missing_values)
            rows.append(
                {
                    "analysis_cohort": cohort,
                    "cancer_group": cancer_group,
                    "variable": variable,
                    "n_missing_or_unknown": int(missing.sum()),
                    "denominator": len(group),
                    "missing_or_unknown_proportion": float(missing.mean()) if len(group) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def calculate_table1_characteristics(participants: pd.DataFrame) -> pd.DataFrame:
    df = participants.loc[participants["analysis_cohort"].isin(["SEER"] + PRIMARY_COHORTS)].copy()
    rows: list[dict[str, object]] = []

    total_by_cohort = df.groupby("analysis_cohort").size().to_dict()
    for (cohort, cancer_group), group in df.groupby(["analysis_cohort", "cancer_group"], dropna=False):
        rows.append(
            {
                "analysis_cohort": cohort,
                "cancer_group": "all",
                "variable": "cancer_group",
                "category": cancer_group,
                "n": len(group),
                "denominator": total_by_cohort.get(cohort, len(group)),
                "percent": len(group) / total_by_cohort.get(cohort, len(group)) * 100,
            }
        )

    variable_categories = {
        "age_group": ["<50", "50-64", "65-74", "75+", "Unknown"],
        "sex": ["Male", "Female", "Unknown"],
        "race_standard": [
            "White",
            "Black",
            "Asian or Pacific Islander",
            "American Indian/Alaska Native",
            "Unknown",
        ],
        "ethnicity_standard": ["Hispanic", "Not Hispanic", "Unknown"],
        "stage_group": ["In situ", "Localized", "Regional", "Distant", "Unknown", "Not available"],
        "sample_type_group": ["Primary", "Metastatic", "Recurrent", "Tumor", "Unknown", "Not available"],
    }
    for variable, categories in variable_categories.items():
        work = df.copy()
        work[variable] = work[variable].replace({"": "Not available"})
        for (cohort, cancer_group), group in work.groupby(["analysis_cohort", "cancer_group"], dropna=False):
            denominator = len(group)
            counts = group[variable].value_counts().to_dict()
            for category in categories:
                n = int(counts.get(category, 0))
                if n == 0 and category not in {"Unknown", "Not available"}:
                    continue
                rows.append(
                    {
                        "analysis_cohort": cohort,
                        "cancer_group": cancer_group,
                        "variable": variable,
                        "category": category,
                        "n": n,
                        "denominator": denominator,
                        "percent": n / denominator * 100 if denominator else np.nan,
                    }
                )
    return pd.DataFrame(rows)


def primary_representation_table(representation: pd.DataFrame) -> pd.DataFrame:
    keep = representation["analysis_cohort"].isin(PRIMARY_COHORTS)
    keep &= representation["denominator"].fillna(0).gt(0)
    keep &= representation["seer_proportion"].fillna(0).gt(0)
    out = representation.loc[keep].copy()
    out["cohort_percent"] = out["proportion"] * 100
    out["seer_percent"] = out["seer_proportion"] * 100
    out = out.sort_values(["cancer_group", "variable", "analysis_cohort", "category"])
    return out[
        [
            "analysis_cohort",
            "cancer_group",
            "variable",
            "category",
            "n",
            "denominator",
            "cohort_percent",
            "seer_n",
            "seer_denominator",
            "seer_percent",
            "absolute_difference",
            "representation_ratio",
            "rr_ci_low",
            "rr_ci_high",
        ]
    ]


def alteration_class_summary_table(class_prev: pd.DataFrame, standardized_prev: pd.DataFrame) -> pd.DataFrame:
    out = class_prev.loc[class_prev["analysis_cohort"].isin(PRIMARY_COHORTS)].copy()
    out = out.merge(
        standardized_prev[
            [
                "analysis_cohort",
                "cancer_group",
                "alteration_class",
                "observed_prevalence_known_age_sex",
                "seer_age_sex_standardized_prevalence",
                "seer_weight_coverage",
                "absolute_change_after_standardization",
            ]
        ],
        on=["analysis_cohort", "cancer_group", "alteration_class"],
        how="left",
    )
    out["any_alteration_percent"] = out["any_alteration_prevalence"] * 100
    out["standardized_percent"] = out["seer_age_sex_standardized_prevalence"] * 100
    out["standardization_change_percentage_points"] = out["absolute_change_after_standardization"] * 100
    return out.sort_values(["cancer_group", "alteration_class", "analysis_cohort"])


def alteration_prevalence(alterations: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    keep = alterations["analysis_cohort"].isin(ANALYSIS_COHORTS)
    df = alterations.loc[keep].copy()

    gene_rows: list[dict[str, object]] = []
    group_cols = ["analysis_cohort", "source", "source_type", "cancer_group", "gene_symbol", "alteration_class"]
    for keys, group in df.groupby(group_cols, dropna=False):
        denominator = len(group)
        n_mut = int(group["has_selected_mutation"].sum())
        n_high_cna = int(group["has_high_level_cna"].sum())
        n_any_cna = int(group["has_any_cna"].sum())
        n_any = int(group["has_any_alteration"].sum())
        mut_low, mut_high = wilson_ci(n_mut, denominator)
        any_low, any_high = wilson_ci(n_any, denominator)
        gene_rows.append(
            {
                **dict(zip(group_cols, keys)),
                "n_sample_gene_rows": denominator,
                "n_mutated": n_mut,
                "mutation_prevalence": n_mut / denominator if denominator else np.nan,
                "mutation_ci_low": mut_low,
                "mutation_ci_high": mut_high,
                "n_high_level_cna": n_high_cna,
                "high_level_cna_prevalence": n_high_cna / denominator if denominator else np.nan,
                "n_any_cna": n_any_cna,
                "any_cna_prevalence": n_any_cna / denominator if denominator else np.nan,
                "n_any_altered": n_any,
                "any_alteration_prevalence": n_any / denominator if denominator else np.nan,
                "any_alteration_ci_low": any_low,
                "any_alteration_ci_high": any_high,
            }
        )
    gene_prev = pd.DataFrame(gene_rows)

    sample_class = (
        df.groupby(
            [
                "analysis_cohort",
                "source",
                "source_type",
                "cancer_group",
                "sample_key",
                "alteration_class",
            ],
            dropna=False,
        )
        .agg(
            has_mutation=("has_selected_mutation", "max"),
            has_high_level_cna=("has_high_level_cna", "max"),
            has_any_cna=("has_any_cna", "max"),
            has_any_alteration=("has_any_alteration", "max"),
        )
        .reset_index()
    )

    class_rows: list[dict[str, object]] = []
    class_cols = ["analysis_cohort", "source", "source_type", "cancer_group", "alteration_class"]
    for keys, group in sample_class.groupby(class_cols, dropna=False):
        denominator = len(group)
        n_any = int(group["has_any_alteration"].sum())
        n_mut = int(group["has_mutation"].sum())
        low, high = wilson_ci(n_any, denominator)
        class_rows.append(
            {
                **dict(zip(class_cols, keys)),
                "n_samples": denominator,
                "n_any_altered": n_any,
                "any_alteration_prevalence": n_any / denominator if denominator else np.nan,
                "any_alteration_ci_low": low,
                "any_alteration_ci_high": high,
                "n_mutated": n_mut,
                "mutation_prevalence": n_mut / denominator if denominator else np.nan,
                "n_high_level_cna": int(group["has_high_level_cna"].sum()),
                "high_level_cna_prevalence": group["has_high_level_cna"].mean() if denominator else np.nan,
            }
        )
    class_prev = pd.DataFrame(class_rows)

    comparison_rows: list[dict[str, object]] = []
    for cancer_group in CANCER_ORDER:
        for level, table, id_cols in [
            ("gene", gene_prev, ["gene_symbol", "alteration_class"]),
            ("class", class_prev, ["alteration_class"]),
        ]:
            base = table.loc[
                table["cancer_group"].eq(cancer_group)
                & table["analysis_cohort"].isin(["TCGA", "MSK-IMPACT 50K"])
            ].copy()
            if base.empty:
                continue
            for keys, pair in base.groupby(id_cols, dropna=False):
                if not isinstance(keys, tuple):
                    keys = (keys,)
                wide = pair.set_index("analysis_cohort")
                if "TCGA" not in wide.index or "MSK-IMPACT 50K" not in wide.index:
                    continue
                tcga = wide.loc["TCGA"]
                msk = wide.loc["MSK-IMPACT 50K"]
                estimate = safe_ratio(
                    int(msk["n_any_altered"]),
                    int(msk["n_sample_gene_rows"] if level == "gene" else msk["n_samples"]),
                    int(tcga["n_any_altered"]),
                    int(tcga["n_sample_gene_rows"] if level == "gene" else tcga["n_samples"]),
                )
                row = {
                    "level": level,
                    "cancer_group": cancer_group,
                    "msk_impact_prevalence": msk["any_alteration_prevalence"],
                    "tcga_prevalence": tcga["any_alteration_prevalence"],
                    "absolute_difference": msk["any_alteration_prevalence"] - tcga["any_alteration_prevalence"],
                    "prevalence_ratio_msk_vs_tcga": estimate.ratio,
                    "pr_ci_low": estimate.ci_low,
                    "pr_ci_high": estimate.ci_high,
                }
                for col, value in zip(id_cols, keys):
                    row[col] = value
                comparison_rows.append(row)
    comparison = pd.DataFrame(comparison_rows)
    return gene_prev, class_prev, comparison


def standardized_class_prevalence(participants: pd.DataFrame, alterations: pd.DataFrame) -> pd.DataFrame:
    participant_cols = [
        "source",
        "study_id",
        "participant_id",
        "sample_id",
        "cancer_group",
        "age_group",
        "sex",
        "analysis_cohort",
    ]
    demo = participants.loc[
        participants["analysis_cohort"].isin(["SEER", "TCGA", "MSK-IMPACT 50K"]),
        participant_cols,
    ].drop_duplicates()
    demo["sample_key"] = (
        demo["source"] + "|" + demo["study_id"] + "|" + demo["participant_id"] + "|" + demo["sample_id"]
    )
    valid_age = VARIABLE_SPECS["age_group"]
    valid_sex = VARIABLE_SPECS["sex"]

    seer_weights = demo.loc[
        demo["analysis_cohort"].eq("SEER")
        & demo["age_group"].isin(valid_age)
        & demo["sex"].isin(valid_sex)
    ]
    seer_weights = (
        seer_weights.groupby(["cancer_group", "age_group", "sex"])
        .size()
        .reset_index(name="seer_n")
    )
    seer_weights["seer_denominator"] = seer_weights.groupby("cancer_group")["seer_n"].transform("sum")
    seer_weights["seer_weight"] = seer_weights["seer_n"] / seer_weights["seer_denominator"]

    raw = alterations.loc[alterations["analysis_cohort"].isin(["TCGA", "MSK-IMPACT 50K"])].copy()
    sample_class = (
        raw.groupby(["analysis_cohort", "source", "study_id", "sample_key", "cancer_group", "alteration_class"])
        .agg(has_any_alteration=("has_any_alteration", "max"))
        .reset_index()
    )
    sample_class = sample_class.merge(
        demo[["sample_key", "age_group", "sex"]].drop_duplicates(),
        on="sample_key",
        how="left",
    )
    sample_class = sample_class.loc[
        sample_class["age_group"].isin(valid_age) & sample_class["sex"].isin(valid_sex)
    ]

    rows: list[dict[str, object]] = []
    for keys, group in sample_class.groupby(["analysis_cohort", "cancer_group", "alteration_class"], dropna=False):
        cohort, cancer_group, alteration_class = keys
        strata = (
            group.groupby(["age_group", "sex"])
            .agg(stratum_n=("has_any_alteration", "size"), stratum_prev=("has_any_alteration", "mean"))
            .reset_index()
        )
        merged = strata.merge(
            seer_weights.loc[seer_weights["cancer_group"].eq(cancer_group)],
            on=["age_group", "sex"],
            how="left",
        )
        merged["seer_weight"] = merged["seer_weight"].fillna(0)
        covered_weight = merged["seer_weight"].sum()
        observed_prev = group["has_any_alteration"].mean()
        standardized_prev = (
            (merged["stratum_prev"] * merged["seer_weight"]).sum() / covered_weight
            if covered_weight > 0
            else np.nan
        )
        rows.append(
            {
                "analysis_cohort": cohort,
                "cancer_group": cancer_group,
                "alteration_class": alteration_class,
                "n_samples_with_known_age_sex": len(group),
                "observed_prevalence_known_age_sex": observed_prev,
                "seer_age_sex_standardized_prevalence": standardized_prev,
                "seer_weight_coverage": covered_weight,
                "absolute_change_after_standardization": standardized_prev - observed_prev
                if np.isfinite(standardized_prev)
                else np.nan,
            }
        )
    return pd.DataFrame(rows)


def top_representation_gaps(representation: pd.DataFrame) -> pd.DataFrame:
    out = representation.copy()
    out = out.loc[out["analysis_cohort"].isin(PRIMARY_COHORTS)]
    out = out.loc[out["denominator"].fillna(0).gt(0)]
    out = out.loc[out["seer_proportion"].fillna(0).ge(0.01)]
    out["abs_log2_rr"] = np.abs(np.log2(out["representation_ratio"].replace({0: np.nan})))
    return out.sort_values(["abs_log2_rr", "denominator"], ascending=[False, False]).head(30)


def exclude_seer_in_situ(participants: pd.DataFrame) -> pd.DataFrame:
    """Use a sensitivity benchmark that removes SEER in situ-stage cases only."""
    return participants.loc[
        ~(
            participants["analysis_cohort"].eq("SEER")
            & participants["stage_group"].eq("In situ")
        )
    ].copy()


def save_tables(tables: dict[str, pd.DataFrame]) -> None:
    for name, table in tables.items():
        table.to_csv(TABLE_DIR / f"{name}.csv", index=False)


def format_percent(value: float) -> str:
    if not np.isfinite(value):
        return "NA"
    return f"{value * 100:.1f}%"


def plot_cancer_mix(cancer_mix: pd.DataFrame) -> None:
    plot_df = cancer_mix.loc[cancer_mix["analysis_cohort"].isin(["SEER"] + ANALYSIS_COHORTS)].copy()
    plot_df["analysis_cohort"] = pd.Categorical(
        plot_df["analysis_cohort"],
        categories=["SEER"] + ANALYSIS_COHORTS,
        ordered=True,
    )
    plot_df["cancer_group"] = pd.Categorical(plot_df["cancer_group"], categories=CANCER_ORDER, ordered=True)
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.0)
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    sns.barplot(data=plot_df, x="analysis_cohort", y="proportion", hue="cancer_group", ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("Cancer group proportion")
    ax.set_ylim(0, max(0.7, plot_df["proportion"].max() * 1.15))
    ax.yaxis.set_major_formatter(lambda x, _: f"{x * 100:.0f}%")
    ax.legend(title="Cancer group", frameon=False, ncol=3, loc="upper right")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    for ext in ["png", "pdf"]:
        fig.savefig(FIGURE_DIR / f"figure_01_cancer_mix.{ext}", dpi=300)
    plt.close(fig)


def plot_representation_heatmap(representation: pd.DataFrame) -> None:
    keep_variables = ["age_group", "sex", "race_standard", "stage_group"]
    plot_df = representation.loc[
        representation["analysis_cohort"].isin(PRIMARY_COHORTS)
        & representation["variable"].isin(keep_variables)
        & representation["denominator"].fillna(0).gt(0)
    ].copy()
    plot_df["row_label"] = (
        plot_df["cancer_group"].str.capitalize()
        + " | "
        + plot_df["variable"].str.replace("_", " ")
        + " | "
        + plot_df["category"]
    )
    plot_df["log2_rr"] = np.log2(plot_df["representation_ratio"].replace({0: np.nan}))
    pivot = plot_df.pivot_table(index="row_label", columns="analysis_cohort", values="log2_rr", aggfunc="first")
    if pivot.empty:
        return
    pivot = pivot.reindex(columns=PRIMARY_COHORTS)
    pivot = pivot.clip(-2.5, 2.5)
    height = max(8, 0.24 * len(pivot))
    fig, ax = plt.subplots(figsize=(7.6, height))
    sns.heatmap(
        pivot,
        cmap="vlag",
        center=0,
        vmin=-2.5,
        vmax=2.5,
        linewidths=0.2,
        linecolor="white",
        cbar_kws={"label": "log2 representation ratio"},
        ax=ax,
    )
    ax.set_xlabel("")
    ax.set_ylabel("")
    fig.tight_layout()
    for ext in ["png", "pdf"]:
        fig.savefig(FIGURE_DIR / f"figure_02_representation_rr_heatmap.{ext}", dpi=300)
    plt.close(fig)


def plot_alteration_class_heatmap(class_prev: pd.DataFrame) -> None:
    plot_df = class_prev.loc[class_prev["analysis_cohort"].isin(["TCGA", "MSK-IMPACT 50K", "MSK-MetTropism"])].copy()
    if plot_df.empty:
        return
    plot_df["row_label"] = plot_df["cancer_group"].str.capitalize() + " | " + plot_df["alteration_class"]
    pivot = plot_df.pivot_table(
        index="row_label",
        columns="analysis_cohort",
        values="any_alteration_prevalence",
        aggfunc="first",
    )
    pivot = pivot.reindex(columns=["TCGA", "MSK-IMPACT 50K", "MSK-MetTropism"])
    fig, ax = plt.subplots(figsize=(7.8, max(5.5, 0.38 * len(pivot))))
    sns.heatmap(
        pivot * 100,
        cmap="rocket_r",
        annot=True,
        fmt=".1f",
        linewidths=0.3,
        linecolor="white",
        cbar_kws={"label": "Any alteration prevalence (%)"},
        ax=ax,
    )
    ax.set_xlabel("")
    ax.set_ylabel("")
    fig.tight_layout()
    for ext in ["png", "pdf"]:
        fig.savefig(FIGURE_DIR / f"figure_03_alteration_class_prevalence.{ext}", dpi=300)
    plt.close(fig)


def write_reports(tables: dict[str, pd.DataFrame]) -> None:
    cancer_mix = tables["cohort_cancer_mix"]
    top_gaps = tables["top_representation_gaps"]
    tests = tables["distribution_tests"]
    class_prev = tables["alteration_class_prevalence"]
    std_prev = tables["alteration_class_age_sex_standardized_prevalence"]
    cancer_mix_invasive = tables["cohort_cancer_mix_seer_invasive_sensitivity"]
    top_gaps_invasive = tables["top_representation_gaps_seer_invasive_sensitivity"]

    seer_mix = cancer_mix.loc[cancer_mix["analysis_cohort"].eq("SEER")]
    tcga_mix = cancer_mix.loc[cancer_mix["analysis_cohort"].eq("TCGA")]
    impact_mix = cancer_mix.loc[cancer_mix["analysis_cohort"].eq("MSK-IMPACT 50K")]

    def mix_sentence(df: pd.DataFrame, label: str) -> str:
        values = {
            row.cancer_group: row.proportion
            for row in df.itertuples(index=False)
        }
        return (
            f"- {label}: prostate {format_percent(values.get('prostate', np.nan))}, "
            f"bladder {format_percent(values.get('bladder', np.nan))}, "
            f"kidney {format_percent(values.get('kidney', np.nan))}"
        )

    strong_tests = tests.loc[tests["q_value_bh"].lt(0.05)].copy() if not tests.empty else pd.DataFrame()
    strong_tests = strong_tests.sort_values("cohens_w", ascending=False).head(10)

    top_class = class_prev.loc[class_prev["analysis_cohort"].isin(PRIMARY_COHORTS)].copy()
    top_class = top_class.sort_values("any_alteration_prevalence", ascending=False).head(12)

    lines = [
        "# Analysis Report",
        "",
        "## Primary Comparison Questions",
        "",
        "1. How do TCGA and the public MSK-IMPACT 50K clinical sequencing cohort differ from the SEER urologic cancer population benchmark?",
        "2. Which demographic and clinical strata show the largest representation ratios compared with SEER?",
        "3. What selected gene and pathway-level alteration prevalences are observed in TCGA and public MSK cohorts?",
        "",
        "## Cohort Composition",
        "",
        mix_sentence(seer_mix, "SEER benchmark"),
        mix_sentence(tcga_mix, "TCGA"),
        mix_sentence(impact_mix, "MSK-IMPACT 50K"),
        "",
        "## Largest Primary Representation Gaps",
        "",
    ]
    if top_gaps.empty:
        lines.append("No representation gaps were available after filtering.")
    else:
        for row in top_gaps.head(12).itertuples(index=False):
            lines.append(
                f"- {row.analysis_cohort}, {row.cancer_group}, {row.variable}={row.category}: "
                f"RR {row.representation_ratio:.2f} "
                f"({row.rr_ci_low:.2f}-{row.rr_ci_high:.2f}); "
                f"{format_percent(row.proportion)} vs SEER {format_percent(row.seer_proportion)}."
            )

    lines.extend(["", "## SEER Invasive-Benchmark Sensitivity", ""])
    invasive_seer_mix = cancer_mix_invasive.loc[cancer_mix_invasive["analysis_cohort"].eq("SEER")]
    lines.append(mix_sentence(invasive_seer_mix, "SEER excluding in situ stage"))
    if top_gaps_invasive.empty:
        lines.append("- No sensitivity gaps were available after filtering.")
    else:
        for row in top_gaps_invasive.head(8).itertuples(index=False):
            lines.append(
                f"- {row.analysis_cohort}, {row.cancer_group}, {row.variable}={row.category}: "
                f"RR {row.representation_ratio:.2f}; "
                f"{format_percent(row.proportion)} vs invasive-benchmark SEER {format_percent(row.seer_proportion)}."
            )

    lines.extend(["", "## Distribution Tests", ""])
    if strong_tests.empty:
        lines.append("No BH-adjusted distribution test reached q<0.05.")
    else:
        for row in strong_tests.itertuples(index=False):
            lines.append(
                f"- {row.analysis_cohort}, {row.cancer_group}, {row.variable}: "
                f"chi-square={row.chi_square:.1f}, q={row.q_value_bh:.2e}, "
                f"Cohen's w={row.cohens_w:.3f}."
            )

    lines.extend(["", "## Highest Alteration-Class Prevalences", ""])
    if top_class.empty:
        lines.append("No alteration-class prevalence estimates were available.")
    else:
        for row in top_class.itertuples(index=False):
            lines.append(
                f"- {row.analysis_cohort}, {row.cancer_group}, {row.alteration_class}: "
                f"{format_percent(row.any_alteration_prevalence)} "
                f"({int(row.n_any_altered)}/{int(row.n_samples)} samples)."
            )

    lines.extend(
        [
            "",
            "## Standardization Note",
            "",
            "Age-sex standardized alteration prevalence is provided for TCGA and MSK-IMPACT 50K at alteration-class level. "
            "The standardized estimates are normalized to SEER age-sex strata covered by each genomic cohort; use the `seer_weight_coverage` column to judge reliability.",
            "",
            "## Claim Candidates",
            "",
            "- Claim:",
            "  - Source evidence: `cohort_cancer_mix.csv`, `representation_ratios.csv`, and `distribution_tests.csv`.",
            "  - Allowed wording: Public genomic cohorts differ materially from the SEER urologic cancer benchmark in cancer mix and several demographic or stage strata.",
            "  - Forbidden stronger wording: These cohorts estimate US population alteration prevalence without adjustment.",
            "  - Uncertainty: SEER is registry-based, TCGA is research-based, and MSK-IMPACT is clinical sequencing; data-generation mechanisms differ.",
            "  - Next check: Build final Table 1 and adjusted/sensitivity analyses.",
            "  - Decision: keep",
            "",
            "- Claim:",
            "  - Source evidence: `alteration_class_prevalence.csv` and `alteration_prevalence_msk_impact_vs_tcga.csv`.",
            "  - Allowed wording: Selected alteration prevalence differs between TCGA and MSK-IMPACT, consistent with differences in cohort composition and clinical sequencing context.",
            "  - Forbidden stronger wording: Differences are causal or solely attributable to ancestry, age, or stage.",
            "  - Uncertainty: Public MSK cohorts are not population samples and may include referral/indication bias.",
            "  - Next check: Compare observed and SEER age-sex-standardized estimates.",
            "  - Decision: keep with caveat",
        ]
    )
    (RESULTS_DIR / "analysis_report.md").write_text("\n".join(lines) + "\n")

    stats_lines = [
        "# Statistical Appendix",
        "",
        "## Methods",
        "",
        "- Representation ratio was calculated as genomic cohort proportion divided by SEER proportion.",
        "- Approximate 95% confidence intervals for representation ratios used a log-risk-ratio standard error with continuity correction when needed.",
        "- Distribution-level comparisons used chi-square goodness-of-fit tests, with SEER category proportions as expected probabilities.",
        "- Goodness-of-fit effect size was reported as Cohen's w.",
        "- Multiple distribution tests were adjusted with Benjamini-Hochberg false discovery rate.",
        "- Alteration prevalence confidence intervals used Wilson intervals.",
        "- Age-sex standardization used SEER age-sex stratum weights within each cancer group and was normalized to covered strata.",
        "",
        "## Key Tables",
        "",
        "- `cohort_cancer_mix.csv`",
        "- `representation_ratios.csv`",
        "- `distribution_tests.csv`",
        "- `table1_cohort_characteristics_long.csv`",
        "- `table2_primary_representation_ratios.csv`",
        "- `table3_alteration_class_summary.csv`",
        "- `alteration_gene_prevalence.csv`",
        "- `alteration_class_prevalence.csv`",
        "- `alteration_class_age_sex_standardized_prevalence.csv`",
        "- `cohort_cancer_mix_seer_invasive_sensitivity.csv`",
        "- `representation_ratios_seer_invasive_sensitivity.csv`",
        "- `distribution_tests_seer_invasive_sensitivity.csv`",
        "- `top_representation_gaps_seer_invasive_sensitivity.csv`",
        "",
        "## Limitations",
        "",
        "- MSK-IMPACT 50K ancestry labels are genetic ancestry, not self-reported race/ethnicity.",
        "- Race-only MSK cohorts are not directly equivalent to SEER's race/ethnicity recodes.",
        "- Stage is not available in the harmonized MSK public cohorts and should not be compared against SEER stage.",
        "- Aggregated `MSK public all` is a sensitivity view across public studies, not a de-duplicated population cohort.",
    ]
    (RESULTS_DIR / "stats_appendix.md").write_text("\n".join(stats_lines) + "\n")

    figure_lines = [
        "# Figure Catalog",
        "",
        "## Figure 1",
        "",
        "- File: `figures/figure_01_cancer_mix.png` and `.pdf`",
        "- Purpose: Compare cancer-group composition across SEER, TCGA, and MSK public cohorts.",
        "- Key observation: Shows whether a genomic cohort over- or under-represents prostate, bladder, or kidney cancer relative to SEER.",
        "- Caveat: Cancer mix is affected by study design and data availability.",
        "",
        "## Figure 2",
        "",
        "- File: `figures/figure_02_representation_rr_heatmap.png` and `.pdf`",
        "- Purpose: Summarize log2 representation ratios for primary cohorts across demographic and stage categories.",
        "- Key observation: Values above zero indicate overrepresentation relative to SEER; values below zero indicate underrepresentation.",
        "- Caveat: MSK-IMPACT race and stage values are largely unavailable or not comparable, so blank cells are expected.",
        "",
        "## Figure 3",
        "",
        "- File: `figures/figure_03_alteration_class_prevalence.png` and `.pdf`",
        "- Purpose: Show selected alteration-class prevalence across TCGA and MSK clinical sequencing cohorts.",
        "- Key observation: Identifies classes with high observed alteration prevalence for follow-up analysis.",
        "- Caveat: These prevalences are not population estimates without standardization and sensitivity analyses.",
    ]
    (RESULTS_DIR / "figure_catalog.md").write_text("\n".join(figure_lines) + "\n")


def main() -> None:
    ensure_dirs()
    participants = read_participants()
    alterations = read_alterations()

    cancer_mix = calculate_cancer_mix(participants)
    representation = calculate_representation_ratios(participants)
    tests = calculate_distribution_tests(representation)
    missingness = calculate_missingness(participants)
    participants_invasive = exclude_seer_in_situ(participants)
    cancer_mix_invasive = calculate_cancer_mix(participants_invasive)
    representation_invasive = calculate_representation_ratios(participants_invasive)
    tests_invasive = calculate_distribution_tests(representation_invasive)
    top_gaps_invasive = top_representation_gaps(representation_invasive)
    gene_prev, class_prev, alteration_comparison = alteration_prevalence(alterations)
    standardized_prev = standardized_class_prevalence(participants, alterations)
    table1 = calculate_table1_characteristics(participants)
    primary_representation = primary_representation_table(representation)
    alteration_class_summary = alteration_class_summary_table(class_prev, standardized_prev)
    top_gaps = top_representation_gaps(representation)

    tables = {
        "cohort_cancer_mix": cancer_mix,
        "representation_ratios": representation,
        "distribution_tests": tests,
        "missingness_by_cohort_variable": missingness,
        "table1_cohort_characteristics_long": table1,
        "table2_primary_representation_ratios": primary_representation,
        "cohort_cancer_mix_seer_invasive_sensitivity": cancer_mix_invasive,
        "representation_ratios_seer_invasive_sensitivity": representation_invasive,
        "distribution_tests_seer_invasive_sensitivity": tests_invasive,
        "top_representation_gaps_seer_invasive_sensitivity": top_gaps_invasive,
        "alteration_gene_prevalence": gene_prev,
        "alteration_class_prevalence": class_prev,
        "table3_alteration_class_summary": alteration_class_summary,
        "alteration_prevalence_msk_impact_vs_tcga": alteration_comparison,
        "alteration_class_age_sex_standardized_prevalence": standardized_prev,
        "top_representation_gaps": top_gaps,
    }
    save_tables(tables)
    plot_cancer_mix(cancer_mix)
    plot_representation_heatmap(representation)
    plot_alteration_class_heatmap(class_prev)
    write_reports(tables)

    print(f"Wrote analysis tables to {TABLE_DIR}")
    print(f"Wrote figures to {FIGURE_DIR}")
    print(f"Wrote report to {RESULTS_DIR / 'analysis_report.md'}")
    print("\nCohort cancer mix:")
    print(
        cancer_mix.loc[cancer_mix["analysis_cohort"].isin(["SEER"] + PRIMARY_COHORTS)][
            ["analysis_cohort", "cancer_group", "n", "denominator", "percent", "representation_ratio"]
        ].to_string(index=False)
    )
    print("\nTop representation gaps:")
    print(
        top_gaps[
            [
                "analysis_cohort",
                "cancer_group",
                "variable",
                "category",
                "n",
                "denominator",
                "proportion",
                "seer_proportion",
                "representation_ratio",
            ]
        ]
        .head(15)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
