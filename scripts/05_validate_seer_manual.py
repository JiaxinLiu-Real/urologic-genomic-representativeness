#!/usr/bin/env python3
"""Validate manually exported SEER*Stat case-listing files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from common import ROOT, write_csv


SEER_DIR = ROOT / "data" / "manual" / "seer"
EXPECTED_SITES = {"Prostate", "Urinary Bladder", "Kidney and Renal Pelvis"}
EXPECTED_YEARS = {str(year) for year in range(2015, 2024)}
REQUIRED_COLUMNS = [
    "Year of diagnosis",
    "Sex",
    "Race and origin recode (NHW, NHB, NHAIAN, NHAPI, Hispanic)",
    "Age recode with <1 year olds",
    "Race recode (W, B, AI, API)",
    "Origin recode NHIA (Hispanic, Non-Hisp)",
    "Site recode ICD-O-3/WHO 2008",
    "Primary Site - labeled",
    "Histologic Type ICD-O-3",
    "ICD-O-3 Hist/behav, malignant",
    "Behavior recode for analysis",
]


def read_case_listing(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, sep="\t", dtype=str, quotechar='"', keep_default_na=False, na_values=[])


def main() -> None:
    rows: list[dict[str, object]] = []
    text_files = sorted(
        path
        for path in SEER_DIR.glob("*.txt")
        if not path.name.startswith(".") and path.name.lower() != "readme.txt"
    )
    if not text_files:
        raise SystemExit(f"No SEER .txt exports found in {SEER_DIR}")

    for path in text_files:
        df = read_case_listing(path)
        columns = set(df.columns)
        missing_columns = [column for column in REQUIRED_COLUMNS if column not in columns]
        years = set(df["Year of diagnosis"].astype(str)) if "Year of diagnosis" in columns else set()
        sites = set(df["Site recode ICD-O-3/WHO 2008"].astype(str)) if "Site recode ICD-O-3/WHO 2008" in columns else set()
        behavior_values = (
            set(df["Behavior recode for analysis"].astype(str)) if "Behavior recode for analysis" in columns else set()
        )

        rows.append(
            {
                "file": str(path),
                "n_rows": len(df),
                "n_columns": len(df.columns),
                "missing_required_columns": "|".join(missing_columns),
                "year_min": min(years) if years else "",
                "year_max": max(years) if years else "",
                "unexpected_years": "|".join(sorted(years - EXPECTED_YEARS)),
                "missing_expected_years": "|".join(sorted(EXPECTED_YEARS - years)),
                "sites": "|".join(sorted(sites)),
                "unexpected_sites": "|".join(sorted(sites - EXPECTED_SITES)),
                "behavior_values": "|".join(sorted(behavior_values)),
                "race_ethnicity_levels": "|".join(
                    sorted(df["Race and origin recode (NHW, NHB, NHAIAN, NHAPI, Hispanic)"].unique())
                )
                if "Race and origin recode (NHW, NHB, NHAIAN, NHAPI, Hispanic)" in columns
                else "",
            }
        )

        site_counts = (
            df["Site recode ICD-O-3/WHO 2008"].value_counts().rename_axis("site").reset_index(name="n")
            if "Site recode ICD-O-3/WHO 2008" in columns
            else pd.DataFrame()
        )
        if not site_counts.empty:
            site_counts.insert(0, "file", path.name)
            site_counts.to_csv(ROOT / "logs" / f"seer_site_counts_{path.stem}.csv", index=False)

        year_counts = (
            df["Year of diagnosis"].value_counts().sort_index().rename_axis("year").reset_index(name="n")
            if "Year of diagnosis" in columns
            else pd.DataFrame()
        )
        if not year_counts.empty:
            year_counts.insert(0, "file", path.name)
            year_counts.to_csv(ROOT / "logs" / f"seer_year_counts_{path.stem}.csv", index=False)

    out = ROOT / "logs" / "seer_manual_validation.csv"
    write_csv(out, rows)
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
