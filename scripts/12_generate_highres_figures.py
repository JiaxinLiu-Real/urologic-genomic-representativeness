#!/usr/bin/env python3
"""Export manuscript figures as high-resolution PNG files."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from common import ROOT


TABLE_DIR = ROOT / "results" / "analysis" / "tables"
OUT_DIR = ROOT / "manuscript" / "figures_highres_png"

PRIMARY_COHORTS = ["TCGA", "MSK-IMPACT 50K"]
MAIN_COMPOSITION_COHORTS = ["SEER", "TCGA", "MSK-IMPACT 50K"]
SENSITIVITY_COHORTS = ["MSK-MetTropism", "MSK public all"]
CANCER_ORDER = ["prostate", "bladder", "kidney"]
CLASS_ORDER = [
    ("prostate", "CDK12"),
    ("prostate", "HRR"),
    ("prostate", "MMR"),
    ("bladder", "DDR"),
    ("bladder", "ERBB"),
    ("bladder", "FGFR"),
    ("bladder", "MMR"),
    ("kidney", "HEREDITARY_RCC"),
    ("kidney", "PAPILLARY_RCC"),
    ("kidney", "RCC_CORE"),
]

CLASS_LABELS = {
    "CDK12": "CDK12",
    "HRR": "HRR",
    "MMR": "MMR",
    "DDR": "DDR",
    "ERBB": "ERBB",
    "FGFR": "FGFR",
    "HEREDITARY_RCC": "Hereditary RCC",
    "PAPILLARY_RCC": "Papillary RCC",
    "RCC_CORE": "RCC core",
}


def setup_style() -> None:
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.0)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
            "pdf.fonttype": 42,
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )


def export_cancer_mix() -> None:
    cancer_mix = pd.read_csv(TABLE_DIR / "cohort_cancer_mix.csv")
    plot_df = cancer_mix.loc[cancer_mix["analysis_cohort"].isin(MAIN_COMPOSITION_COHORTS)].copy()
    plot_df["analysis_cohort"] = pd.Categorical(
        plot_df["analysis_cohort"],
        categories=MAIN_COMPOSITION_COHORTS,
        ordered=True,
    )
    plot_df["cancer_group"] = pd.Categorical(plot_df["cancer_group"], categories=CANCER_ORDER, ordered=True)

    palette = {"prostate": "#4C78A8", "bladder": "#F58518", "kidney": "#54A24B"}
    pivot = (
        plot_df.pivot_table(index="analysis_cohort", columns="cancer_group", values="proportion", aggfunc="first")
        .reindex(index=MAIN_COMPOSITION_COHORTS, columns=CANCER_ORDER)
        .fillna(0)
    )

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    bottom = np.zeros(len(pivot))
    x = np.arange(len(pivot))
    for cancer in CANCER_ORDER:
        values = pivot[cancer].to_numpy()
        ax.bar(x, values, bottom=bottom, color=palette[cancer], width=0.62, label=cancer.capitalize())
        for idx, value in enumerate(values):
            if value >= 0.08:
                ax.text(
                    idx,
                    bottom[idx] + value / 2,
                    f"{value * 100:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="white",
                    fontweight="bold",
                )
        bottom += values
    ax.set_xlabel("")
    ax.set_ylabel("Within-cohort cancer-group proportion")
    ax.set_xticks(x)
    ax.set_xticklabels(MAIN_COMPOSITION_COHORTS)
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(lambda x, _: f"{x * 100:.0f}%")
    ax.legend(title="Cancer group", frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.13))
    fig.tight_layout()
    fig.savefig(OUT_DIR / "Figure_1_cancer_mix_600dpi.png", dpi=600, bbox_inches="tight")
    plt.close(fig)


def _gap_label(row: pd.Series) -> str:
    variable_label = {
        "age_group": "Age",
        "race_standard": "Race",
        "stage_group": "Stage",
        "sex": "Sex",
    }.get(row["variable"], row["variable"].replace("_", " ").title())
    category = str(row["category"]).replace("75+", "75+ years").replace("<50", "<50 years")
    return f"{row['analysis_cohort']} | {row['cancer_group'].capitalize()} | {variable_label}: {category}"


def _fmt_ratio(value: float) -> str:
    if value < 0.01:
        return "<0.01"
    return f"{value:.2f}"


def export_representation_top_gaps() -> None:
    gaps = pd.read_csv(TABLE_DIR / "top_representation_gaps.csv").head(10).copy()
    gaps = gaps.iloc[::-1].reset_index(drop=True)
    gaps["label"] = gaps.apply(_gap_label, axis=1)
    gaps["log2_rr"] = np.log2(gaps["representation_ratio"].clip(lower=1e-6))
    gaps["log2_low"] = np.log2(gaps["rr_ci_low"].clip(lower=1e-6))
    gaps["log2_high"] = np.log2(gaps["rr_ci_high"].clip(lower=1e-6))

    fig, ax = plt.subplots(figsize=(8.4, 5.8))
    y = np.arange(len(gaps))
    xmin, xmax = -9.2, 3.6
    low = gaps["log2_low"].clip(lower=xmin)
    high = gaps["log2_high"].clip(upper=xmax)
    ax.hlines(y, low, high, color="#9AA3AA", lw=1.4, zorder=1)
    colors = np.where(gaps["representation_ratio"] >= 1, "#C44E52", "#4C78A8")
    ax.scatter(gaps["log2_rr"].clip(lower=xmin, upper=xmax), y, s=42, color=colors, zorder=2)
    ax.axvline(0, color="#333333", lw=1.0, linestyle="--")

    for idx, row in gaps.iterrows():
        value_text = f"RR {_fmt_ratio(row.representation_ratio)} ({_fmt_ratio(row.rr_ci_low)}-{_fmt_ratio(row.rr_ci_high)})"
        ax.text(xmax + 0.12, idx, value_text, va="center", ha="left", fontsize=7.8)
        if row.log2_low < xmin:
            ax.annotate("", xy=(xmin, idx), xytext=(xmin + 0.35, idx), arrowprops={"arrowstyle": "<-", "lw": 0.8, "color": "#9AA3AA"})

    rr_ticks = np.array([0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10])
    log_ticks = np.log2(rr_ticks)
    keep = (log_ticks >= xmin) & (log_ticks <= xmax)
    ax.set_xticks(log_ticks[keep])
    ax.set_xticklabels([f"{tick:g}" for tick in rr_ticks[keep]])
    ax.set_xlim(xmin, xmax + 2.7)
    ax.set_yticks(y)
    ax.set_yticklabels(gaps["label"], fontsize=8)
    ax.set_xlabel("Representation ratio relative to SEER (log scale)")
    ax.set_ylabel("")
    ax.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax.grid(axis="y", visible=False)
    ax.text(xmax + 0.12, len(gaps) - 0.15, "Point estimate (95% CI)", ha="left", va="bottom", fontsize=8, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "Figure_2_top_representation_gaps_600dpi.png", dpi=600, bbox_inches="tight")
    plt.close(fig)


def export_representation_heatmap_supplementary() -> None:
    representation = pd.read_csv(TABLE_DIR / "representation_ratios.csv")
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
    pivot = pivot.reindex(columns=PRIMARY_COHORTS).clip(-2.5, 2.5)

    fig, ax = plt.subplots(figsize=(7.6, max(8, 0.24 * len(pivot))))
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
    fig.savefig(OUT_DIR / "Supplementary_Figure_1_representation_ratio_heatmap_600dpi.png", dpi=600, bbox_inches="tight")
    plt.close(fig)


def export_alteration_prevalence_and_ratio() -> None:
    class_prev = pd.read_csv(TABLE_DIR / "table3_alteration_class_summary.csv")
    ratio = pd.read_csv(TABLE_DIR / "alteration_prevalence_msk_impact_vs_tcga.csv")
    ratio = ratio.loc[ratio["level"].eq("class")].copy()

    rows = []
    for cancer, alteration_class in CLASS_ORDER:
        tcga = class_prev[
            class_prev["analysis_cohort"].eq("TCGA")
            & class_prev["cancer_group"].eq(cancer)
            & class_prev["alteration_class"].eq(alteration_class)
        ].iloc[0]
        msk = class_prev[
            class_prev["analysis_cohort"].eq("MSK-IMPACT 50K")
            & class_prev["cancer_group"].eq(cancer)
            & class_prev["alteration_class"].eq(alteration_class)
        ].iloc[0]
        rr = ratio[ratio["cancer_group"].eq(cancer) & ratio["alteration_class"].eq(alteration_class)].iloc[0]
        label = f"{cancer.capitalize()} | {CLASS_LABELS.get(alteration_class, alteration_class.replace('_', ' '))}"
        rows.append({"label": label, "cohort": "TCGA", "prev": tcga.any_alteration_prevalence, "low": tcga.any_alteration_ci_low, "high": tcga.any_alteration_ci_high})
        rows.append({"label": label, "cohort": "MSK-IMPACT 50K", "prev": msk.any_alteration_prevalence, "low": msk.any_alteration_ci_low, "high": msk.any_alteration_ci_high})
        rows[-2]["pr"] = rr.prevalence_ratio_msk_vs_tcga
        rows[-2]["pr_low"] = rr.pr_ci_low
        rows[-2]["pr_high"] = rr.pr_ci_high

    prev_df = pd.DataFrame(rows)
    labels = [f"{c.capitalize()} | {CLASS_LABELS.get(a, a.replace('_', ' '))}" for c, a in CLASS_ORDER][::-1]
    prev_df["label"] = pd.Categorical(prev_df["label"], categories=labels, ordered=True)
    pr_df = prev_df.dropna(subset=["pr"]).copy()
    pr_df["label"] = pd.Categorical(pr_df["label"], categories=labels, ordered=True)

    palette = {"TCGA": "#4C78A8", "MSK-IMPACT 50K": "#F58518"}
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 5.4), gridspec_kw={"width_ratios": [1.15, 0.85], "wspace": 0.08})
    ax_prev, ax_pr = axes
    y_positions = {label: idx for idx, label in enumerate(labels)}
    offsets = {"TCGA": -0.12, "MSK-IMPACT 50K": 0.12}

    for cohort in PRIMARY_COHORTS:
        sub = prev_df[prev_df["cohort"].eq(cohort)].copy()
        y = sub["label"].map(y_positions).astype(float) + offsets[cohort]
        x = sub["prev"] * 100
        xerr = np.vstack([(sub["prev"] - sub["low"]) * 100, (sub["high"] - sub["prev"]) * 100])
        ax_prev.errorbar(x, y, xerr=xerr, fmt="o", ms=4.5, lw=1.0, capsize=2.5, color=palette[cohort], label=cohort)

    ax_prev.set_yticks(np.arange(len(labels)))
    ax_prev.set_yticklabels(labels, fontsize=8)
    ax_prev.set_xlabel("Altered samples (%)")
    ax_prev.set_xlim(0, 72)
    ax_prev.legend(frameon=False, loc="lower right")
    ax_prev.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax_prev.grid(axis="y", visible=False)
    ax_prev.set_title("A  Prevalence by cohort", loc="left", fontweight="bold")

    pr_df = pr_df.sort_values("label")
    y = pr_df["label"].map(y_positions).astype(float)
    pr_x = np.log2(pr_df["pr"])
    pr_low = np.log2(pr_df["pr_low"])
    pr_high = np.log2(pr_df["pr_high"])
    ax_pr.hlines(y, pr_low, pr_high, color="#9AA3AA", lw=1.4)
    ax_pr.scatter(pr_x, y, color="#333333", s=35, zorder=2)
    ax_pr.axvline(0, color="#333333", lw=1.0, linestyle="--")
    rr_ticks = np.array([0.5, 0.75, 1, 1.5, 2, 3, 4])
    ax_pr.set_xticks(np.log2(rr_ticks))
    ax_pr.set_xticklabels([f"{tick:g}" for tick in rr_ticks])
    ax_pr.set_xlim(np.log2(0.42), np.log2(4.2))
    ax_pr.set_yticks(np.arange(len(labels)))
    ax_pr.set_yticklabels([])
    ax_pr.set_xlabel("Prevalence ratio, MSK vs TCGA")
    ax_pr.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax_pr.grid(axis="y", visible=False)
    ax_pr.set_title("B  MSK vs TCGA", loc="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "Figure_3_alteration_prevalence_and_ratio_600dpi.png", dpi=600, bbox_inches="tight")
    plt.close(fig)


def export_alteration_heatmap_supplementary() -> None:
    class_prev = pd.read_csv(TABLE_DIR / "alteration_class_prevalence.csv")
    plot_df = class_prev.loc[class_prev["analysis_cohort"].isin(["TCGA", "MSK-IMPACT 50K", "MSK-MetTropism"])].copy()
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
    fig.savefig(OUT_DIR / "Supplementary_Figure_2_alteration_heatmap_including_msk_mettropism_600dpi.png", dpi=600, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    setup_style()
    export_cancer_mix()
    export_representation_top_gaps()
    export_representation_heatmap_supplementary()
    export_alteration_prevalence_and_ratio()
    export_alteration_heatmap_supplementary()


if __name__ == "__main__":
    main()
