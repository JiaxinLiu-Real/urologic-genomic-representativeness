#!/usr/bin/env python3
"""Harmonize SEER, TCGA/cBioPortal, and MSK replacement cohort participants."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

from common import ROOT, read_csv_dicts, write_csv


SEER_FILE = ROOT / "data" / "manual" / "seer" / "seer_urologic_2015_2023.txt"
TCGA_DIR = ROOT / "data" / "raw" / "cbioportal"
MSK_DIR = ROOT / "data" / "raw" / "cbioportal_msk"
PROCESSED_DIR = ROOT / "data" / "processed"

COMMON_COLUMNS = [
    "source",
    "source_type",
    "study_id",
    "cohort_role",
    "participant_id",
    "sample_id",
    "case_id",
    "cancer_group",
    "cancer_type",
    "cancer_type_detailed",
    "oncotree_code",
    "primary_site",
    "histology_code",
    "histology_label",
    "diagnosis_year",
    "age",
    "age_group",
    "sex",
    "race_standard",
    "ethnicity_standard",
    "race_ethnicity_standard",
    "ancestry_label",
    "demographic_basis",
    "stage_raw",
    "stage_group",
    "sample_type_raw",
    "sample_type_group",
    "metastatic_site",
    "gene_panel",
    "sample_coverage",
    "n_samples_for_patient_group",
    "source_file",
]


TCGA_STUDY_GROUP = {
    "prad_tcga_pan_can_atlas_2018": "prostate",
    "blca_tcga_pan_can_atlas_2018": "bladder",
    "kirc_tcga_pan_can_atlas_2018": "kidney",
    "kirp_tcga_pan_can_atlas_2018": "kidney",
    "kich_tcga_pan_can_atlas_2018": "kidney",
}


def clean_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    text = str(value).strip()
    if text.lower() in {"", "nan", "na", "n/a", "none", "not reported", "not available", "[not available]"}:
        return ""
    return text


def first_nonempty(row: pd.Series, columns: list[str]) -> str:
    for column in columns:
        if column in row:
            value = clean_str(row[column])
            if value:
                return value
    return ""


def col(df: pd.DataFrame, name: str, default: str = "") -> pd.Series:
    if name in df.columns:
        return df[name]
    return pd.Series([default] * len(df), index=df.index)


def parse_age(value: Any) -> float | None:
    text = clean_str(value)
    if not text:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def age_group(age: Any) -> str:
    parsed = parse_age(age)
    if parsed is None:
        return "Unknown"
    if parsed < 50:
        return "<50"
    if parsed < 65:
        return "50-64"
    if parsed < 75:
        return "65-74"
    return "75+"


def standard_sex(value: Any) -> str:
    text = clean_str(value).lower()
    if text in {"male", "m"}:
        return "Male"
    if text in {"female", "f"}:
        return "Female"
    return "Unknown"


def standard_race(value: Any) -> str:
    text = clean_str(value).lower()
    if not text:
        return "Unknown"
    if any(token in text for token in ["unknown", "not", "other", "refused", "declined", "no value"]):
        return "Unknown"
    if "hispanic" in text or "latino" in text:
        return "Unknown"
    if "white" in text or text == "caucasian":
        return "White"
    if "black" in text or "african" in text:
        return "Black"
    if "asian" in text or "pacific" in text or text in {"api"}:
        return "Asian or Pacific Islander"
    if "american indian" in text or "alaska" in text or "ai/an" in text:
        return "American Indian/Alaska Native"
    return clean_str(value)


def standard_ethnicity(value: Any) -> str:
    text = clean_str(value).lower()
    if not text:
        return "Unknown"
    if "not hispanic" in text or "non-hispanic" in text or "non-spanish" in text:
        return "Not Hispanic"
    if any(token in text for token in ["unknown", "refused", "declined", "no value"]):
        return "Unknown"
    if "hispanic" in text and not text.startswith("non") and "non-spanish" not in text:
        return "Hispanic"
    if "latino" in text and "not" not in text and "non" not in text:
        return "Hispanic"
    if "unknown" in text or "not" in text:
        return "Unknown"
    return clean_str(value)


def race_ethnicity_from_race_ethnicity(value: Any) -> str:
    text = clean_str(value)
    low = text.lower()
    if not text:
        return "Unknown"
    if "hispanic" in low and "non-hispanic" not in low:
        return "Hispanic"
    if "non-hispanic white" in low:
        return "Non-Hispanic White"
    if "non-hispanic black" in low:
        return "Non-Hispanic Black"
    if "asian" in low or "pacific" in low:
        return "Non-Hispanic Asian or Pacific Islander"
    if "american indian" in low or "alaska" in low:
        return "Non-Hispanic American Indian/Alaska Native"
    if "unknown" in low:
        return "Unknown"
    return text


def combine_race_ethnicity(race: str, ethnicity: str, *, allow_race_only: bool) -> tuple[str, str]:
    raw_race = clean_str(race).lower()
    race = standard_race(race)
    ethnicity = standard_ethnicity(ethnicity)
    if ethnicity == "Hispanic":
        return race, "Hispanic"
    if ethnicity == "Unknown" and ("hispanic" in raw_race or "latino" in raw_race):
        return race, "Hispanic"
    if ethnicity == "Not Hispanic" and race != "Unknown":
        return race, f"Non-Hispanic {race}"
    if allow_race_only and race != "Unknown":
        return race, race
    return race, "Unknown"


def cancer_group_from_site(value: Any) -> str:
    text = clean_str(value).lower()
    if "kidney and renal pelvis" in text:
        return "kidney"
    if "prostate" in text:
        return "prostate"
    if "bladder" in text or "urothelial" in text or "renal pelvis" in text or "ureter" in text:
        return "bladder"
    if "kidney" in text or "renal cell" in text:
        return "kidney"
    return ""


def cancer_group_from_study(study_id: str) -> str:
    if study_id in TCGA_STUDY_GROUP:
        return TCGA_STUDY_GROUP[study_id]
    if "prad" in study_id or "prostate" in study_id:
        return "prostate"
    if "blca" in study_id or "bladder" in study_id or "utuc" in study_id:
        return "bladder"
    if "kirc" in study_id or "kirp" in study_id or "kich" in study_id or "rcc" in study_id:
        return "kidney"
    return ""


def stage_group(value: Any) -> str:
    text = clean_str(value).lower()
    if not text:
        return "Unknown"
    if "in situ" in text:
        return "In situ"
    if "localized" in text or "stage i" == text:
        return "Localized"
    if "regional" in text or "stage ii" in text or "stage iii" in text:
        return "Regional"
    if "distant" in text or "metast" in text or "stage iv" in text:
        return "Distant"
    if "unknown" in text or "unstaged" in text or "unspecified" in text:
        return "Unknown"
    return clean_str(value)


def sample_type_group(value: Any) -> str:
    text = clean_str(value).lower()
    if not text:
        return "Unknown"
    if "metast" in text:
        return "Metastatic"
    if "primary" in text:
        return "Primary"
    if "recurrence" in text or "recurrent" in text:
        return "Recurrent"
    if "tumor" in text:
        return "Tumor"
    return clean_str(value)


def add_missing_columns(df: pd.DataFrame) -> pd.DataFrame:
    for column in COMMON_COLUMNS:
        if column not in df.columns:
            df[column] = ""
    return df[COMMON_COLUMNS]


def harmonize_seer() -> pd.DataFrame:
    df = pd.read_csv(SEER_FILE, sep="\t", dtype=str, quotechar='"', keep_default_na=False, na_values=[])
    out = pd.DataFrame(index=df.index)
    out["source"] = "SEER"
    out["source_type"] = "population_registry"
    out["study_id"] = "seer_21reg_2015_2023"
    out["cohort_role"] = "population_benchmark"
    out["participant_id"] = df.get("Patient ID", "")
    out["sample_id"] = ""
    out["case_id"] = df.index.astype(str)
    out["cancer_group"] = df["Site recode ICD-O-3/WHO 2008"].map(cancer_group_from_site)
    out["cancer_type"] = df["Site recode ICD-O-3/WHO 2008"]
    out["cancer_type_detailed"] = df["Primary Site - labeled"]
    out["oncotree_code"] = ""
    out["primary_site"] = df["Primary Site - labeled"]
    out["histology_code"] = df["Histologic Type ICD-O-3"]
    out["histology_label"] = df["ICD-O-3 Hist/behav, malignant"]
    out["diagnosis_year"] = df["Year of diagnosis"]
    out["age"] = df["Age recode with <1 year olds"].map(lambda value: "" if parse_age(value) is None else int(parse_age(value)))
    out["age_group"] = df["Age recode with <1 year olds"].map(age_group)
    out["sex"] = df["Sex"].map(standard_sex)
    out["race_standard"] = df["Race recode (W, B, AI, API)"].map(standard_race)
    out["ethnicity_standard"] = df["Origin recode NHIA (Hispanic, Non-Hisp)"].map(standard_ethnicity)
    out["race_ethnicity_standard"] = df[
        "Race and origin recode (NHW, NHB, NHAIAN, NHAPI, Hispanic)"
    ].map(race_ethnicity_from_race_ethnicity)
    out["ancestry_label"] = ""
    out["demographic_basis"] = "registry_race_ethnicity"
    out["stage_raw"] = df["Combined Summary Stage with Expanded Regional Codes (2004+)"]
    out["stage_group"] = df["Combined Summary Stage with Expanded Regional Codes (2004+)"].map(stage_group)
    out["sample_type_raw"] = ""
    out["sample_type_group"] = ""
    out["metastatic_site"] = ""
    out["gene_panel"] = ""
    out["sample_coverage"] = ""
    out["n_samples_for_patient_group"] = ""
    out["source_file"] = str(SEER_FILE.relative_to(ROOT))
    return add_missing_columns(out)


def harmonize_tcga() -> pd.DataFrame:
    rows: list[pd.DataFrame] = []
    for study_id, cancer_group in TCGA_STUDY_GROUP.items():
        study_dir = TCGA_DIR / study_id
        patient_path = study_dir / "patient_clinical_wide.csv"
        sample_path = study_dir / "sample_clinical_wide.csv"
        if not patient_path.exists() or not sample_path.exists():
            continue
        patients = pd.read_csv(patient_path, dtype=str, keep_default_na=False, na_values=[])
        samples = pd.read_csv(sample_path, dtype=str, keep_default_na=False, na_values=[])
        sample_cols = [
            column
            for column in [
                "studyId",
                "patientId",
                "sampleId",
                "CANCER_TYPE",
                "CANCER_TYPE_DETAILED",
                "ONCOTREE_CODE",
                "SAMPLE_TYPE",
                "TUMOR_TISSUE_SITE",
                "TUMOR_TYPE",
            ]
            if column in samples.columns
        ]
        sample_one = samples[sample_cols].sort_values(["patientId", "sampleId"]).groupby("patientId", as_index=False).first()
        merged = patients.merge(sample_one, on=["studyId", "patientId"], how="left", suffixes=("", "_sample"))
        out = pd.DataFrame(index=merged.index)
        out["source"] = "TCGA"
        out["source_type"] = "research_genomic"
        out["study_id"] = study_id
        out["cohort_role"] = "research_genomic_tcga"
        out["participant_id"] = merged["patientId"]
        out["sample_id"] = merged.get("sampleId", "")
        out["case_id"] = ""
        out["cancer_group"] = cancer_group
        out["cancer_type"] = merged.get("CANCER_TYPE", "")
        out["cancer_type_detailed"] = merged.get("CANCER_TYPE_DETAILED", "")
        out["oncotree_code"] = merged.get("ONCOTREE_CODE", "")
        out["primary_site"] = merged.apply(
            lambda row: first_nonempty(row, ["TUMOR_TISSUE_SITE", "ICD_O_3_SITE", "ICD_10"]), axis=1
        )
        out["histology_code"] = merged.get("ICD_O_3_HISTOLOGY", "")
        out["histology_label"] = merged.get("TUMOR_TYPE", "")
        out["diagnosis_year"] = ""
        out["age"] = col(merged, "AGE").map(lambda value: "" if parse_age(value) is None else parse_age(value))
        out["age_group"] = col(merged, "AGE").map(age_group)
        out["sex"] = col(merged, "SEX").map(standard_sex)
        race_eth = merged.apply(
            lambda row: combine_race_ethnicity(row.get("RACE", ""), row.get("ETHNICITY", ""), allow_race_only=False),
            axis=1,
        )
        out["race_standard"] = [item[0] for item in race_eth]
        out["ethnicity_standard"] = col(merged, "ETHNICITY").map(standard_ethnicity)
        out["race_ethnicity_standard"] = [item[1] for item in race_eth]
        out["ancestry_label"] = col(merged, "GENETIC_ANCESTRY_LABEL")
        out["demographic_basis"] = "self_reported_race_ethnicity"
        out["stage_raw"] = merged.apply(
            lambda row: first_nonempty(row, ["AJCC_PATHOLOGIC_TUMOR_STAGE", "AJCC_PATHOLOGIC_STAGE", "PATH_M_STAGE"]),
            axis=1,
        )
        out["stage_group"] = out["stage_raw"].map(stage_group)
        out["sample_type_raw"] = col(merged, "SAMPLE_TYPE")
        out["sample_type_group"] = col(merged, "SAMPLE_TYPE").map(sample_type_group)
        out["metastatic_site"] = ""
        out["gene_panel"] = ""
        out["sample_coverage"] = ""
        out["n_samples_for_patient_group"] = col(merged, "SAMPLE_COUNT")
        out["source_file"] = str(patient_path.relative_to(ROOT))
        rows.append(add_missing_columns(out))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=COMMON_COLUMNS)


def read_msk_roles() -> dict[str, str]:
    path = ROOT / "config" / "msk_replacement_studies.csv"
    if not path.exists():
        return {}
    return {row["study_id"]: row["role"] for row in read_csv_dicts(path)}


def harmonize_msk() -> pd.DataFrame:
    roles = read_msk_roles()
    rows: list[pd.DataFrame] = []
    for study_dir in sorted(path for path in MSK_DIR.glob("*") if path.is_dir()):
        path = study_dir / "urologic_patients.csv"
        if not path.exists():
            continue
        df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])
        out = pd.DataFrame(index=df.index)
        out["source"] = "MSK"
        out["source_type"] = "clinical_sequencing"
        out["study_id"] = study_dir.name
        out["cohort_role"] = roles.get(study_dir.name, "")
        out["participant_id"] = df["patientId"]
        out["sample_id"] = df.get("sampleId", "")
        out["case_id"] = ""
        out["cancer_group"] = df["cancer_group"]
        out["cancer_type"] = df.get("CANCER_TYPE", "")
        out["cancer_type_detailed"] = df.get("CANCER_TYPE_DETAILED", "")
        out["oncotree_code"] = df.get("ONCOTREE_CODE", "")
        out["primary_site"] = df.get("PRIMARY_SITE", "")
        out["histology_code"] = ""
        out["histology_label"] = ""
        out["diagnosis_year"] = ""
        age_series = df.apply(
            lambda row: first_nonempty(
                row, ["AGE_AT_DX", "AGE_AT_DIAGNOSIS", "AGE_AT_SEQUENCING", "AGE_AT_SURGERY", "AGE"]
            ),
            axis=1,
        )
        out["age"] = age_series.map(lambda value: "" if parse_age(value) is None else parse_age(value))
        out["age_group"] = age_series.map(age_group)
        out["sex"] = col(df, "SEX").map(standard_sex)
        race_source = col(df, "RACE")
        ethnicity_source = col(df, "ETHNICITY")
        race_eth = [
            combine_race_ethnicity(race, ethnicity, allow_race_only=True)
            for race, ethnicity in zip(race_source, ethnicity_source)
        ]
        out["race_standard"] = [item[0] for item in race_eth]
        out["ethnicity_standard"] = ethnicity_source.map(standard_ethnicity)
        out["race_ethnicity_standard"] = [item[1] for item in race_eth]
        out["ancestry_label"] = col(df, "ANCESTRY_LABEL")
        out["demographic_basis"] = out.apply(
            lambda row: "genetic_ancestry"
            if clean_str(row.get("ancestry_label")) and clean_str(row.get("race_ethnicity_standard")) == "Unknown"
            else ("race_ethnicity" if clean_str(row.get("ethnicity_standard")) != "Unknown" else "race_only"),
            axis=1,
        )
        out["stage_raw"] = ""
        out["stage_group"] = ""
        out["sample_type_raw"] = col(df, "SAMPLE_TYPE")
        out["sample_type_group"] = col(df, "SAMPLE_TYPE").map(sample_type_group)
        out["metastatic_site"] = col(df, "METASTATIC_SITE")
        out["gene_panel"] = col(df, "GENE_PANEL")
        out["sample_coverage"] = col(df, "SAMPLE_COVERAGE")
        out["n_samples_for_patient_group"] = col(df, "n_samples_for_patient_group", "").where(
            col(df, "n_samples_for_patient_group", "").ne(""), col(df, "SAMPLE_COUNT")
        )
        out["source_file"] = str(path.relative_to(ROOT))
        rows.append(add_missing_columns(out))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=COMMON_COLUMNS)


def distribution_summary(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = [
        "source_type",
        "study_id",
        "cohort_role",
        "cancer_group",
        "age_group",
        "sex",
        "race_ethnicity_standard",
        "ancestry_label",
        "stage_group",
        "sample_type_group",
    ]
    summary = df.groupby(group_cols, dropna=False).size().reset_index(name="n")
    totals = (
        df.groupby(["source_type", "study_id", "cancer_group"], dropna=False)
        .size()
        .reset_index(name="denominator")
    )
    summary = summary.merge(totals, on=["source_type", "study_id", "cancer_group"], how="left")
    summary["proportion"] = summary["n"] / summary["denominator"]
    return summary


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    seer = harmonize_seer()
    tcga = harmonize_tcga()
    msk = harmonize_msk()
    combined = pd.concat([seer, tcga, msk], ignore_index=True)
    combined.to_csv(PROCESSED_DIR / "cohort_participants.csv", index=False)

    write_csv(
        PROCESSED_DIR / "cohort_participants_manifest.csv",
        [
            {"source": "SEER", "n_rows": len(seer)},
            {"source": "TCGA", "n_rows": len(tcga)},
            {"source": "MSK", "n_rows": len(msk)},
            {"source": "combined", "n_rows": len(combined)},
        ],
    )
    distribution_summary(combined).to_csv(PROCESSED_DIR / "cohort_distribution_summary.csv", index=False)

    print(pd.read_csv(PROCESSED_DIR / "cohort_participants_manifest.csv").to_string(index=False))
    print(f"Wrote {PROCESSED_DIR / 'cohort_participants.csv'}")
    print(f"Wrote {PROCESSED_DIR / 'cohort_distribution_summary.csv'}")


if __name__ == "__main__":
    main()
