#!/usr/bin/env python3
"""Fetch TCGA/GDC urologic case-level clinical metadata."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from common import ROOT, add_query, flatten_value, http_json, read_csv_dicts, write_csv, write_json


GDC_FIELDS = [
    "case_id",
    "submitter_id",
    "project.project_id",
    "project.name",
    "demographic.gender",
    "demographic.race",
    "demographic.ethnicity",
    "demographic.vital_status",
    "demographic.days_to_birth",
    "demographic.days_to_death",
    "diagnoses.age_at_diagnosis",
    "diagnoses.year_of_diagnosis",
    "diagnoses.primary_diagnosis",
    "diagnoses.morphology",
    "diagnoses.tissue_or_organ_of_origin",
    "diagnoses.site_of_resection_or_biopsy",
    "diagnoses.classification_of_tumor",
    "diagnoses.tumor_stage",
    "diagnoses.ajcc_pathologic_stage",
    "diagnoses.ajcc_clinical_stage",
    "diagnoses.prior_malignancy",
    "diagnoses.synchronous_malignancy",
    "diagnoses.days_to_last_follow_up",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--studies", default=str(ROOT / "config" / "studies.csv"))
    parser.add_argument("--outdir", default=str(ROOT / "data" / "raw" / "gdc"))
    parser.add_argument("--size", type=int, default=2000)
    return parser.parse_args()


def gdc_filter(project_ids: list[str]) -> dict[str, Any]:
    return {
        "op": "in",
        "content": {
            "field": "project.project_id",
            "value": project_ids,
        },
    }


def first_diagnosis(case: dict[str, Any]) -> dict[str, Any]:
    diagnoses = case.get("diagnoses") or []
    if not diagnoses:
        return {}
    return sorted(diagnoses, key=lambda row: row.get("age_at_diagnosis") or 10**12)[0]


def flatten_case(case: dict[str, Any]) -> dict[str, Any]:
    demo = case.get("demographic") or {}
    project = case.get("project") or {}
    dx = first_diagnosis(case)
    return {
        "case_id": case.get("case_id"),
        "submitter_id": case.get("submitter_id"),
        "project_id": project.get("project_id"),
        "project_name": project.get("name"),
        "gender": demo.get("gender"),
        "race": demo.get("race"),
        "ethnicity": demo.get("ethnicity"),
        "vital_status": demo.get("vital_status"),
        "days_to_birth": demo.get("days_to_birth"),
        "days_to_death": demo.get("days_to_death"),
        "age_at_diagnosis_days": dx.get("age_at_diagnosis"),
        "age_at_diagnosis_years": round(dx["age_at_diagnosis"] / 365.25, 2)
        if isinstance(dx.get("age_at_diagnosis"), (int, float))
        else "",
        "year_of_diagnosis": dx.get("year_of_diagnosis"),
        "primary_diagnosis": dx.get("primary_diagnosis"),
        "morphology": dx.get("morphology"),
        "tissue_or_organ_of_origin": dx.get("tissue_or_organ_of_origin"),
        "site_of_resection_or_biopsy": dx.get("site_of_resection_or_biopsy"),
        "classification_of_tumor": dx.get("classification_of_tumor"),
        "tumor_stage": dx.get("tumor_stage"),
        "ajcc_pathologic_stage": dx.get("ajcc_pathologic_stage"),
        "ajcc_clinical_stage": dx.get("ajcc_clinical_stage"),
        "prior_malignancy": dx.get("prior_malignancy"),
        "synchronous_malignancy": dx.get("synchronous_malignancy"),
        "days_to_last_follow_up": dx.get("days_to_last_follow_up"),
        "diagnosis_count": len(case.get("diagnoses") or []),
    }


def main() -> None:
    args = parse_args()
    studies = read_csv_dicts(Path(args.studies))
    project_ids = [
        row["study_id"]
        for row in studies
        if row["source"] == "gdc" and row["include_by_default"].lower() == "true"
    ]
    if not project_ids:
        raise SystemExit("No default GDC projects found in config/studies.csv")

    params = {
        "filters": __import__("json").dumps(gdc_filter(project_ids)),
        "fields": ",".join(GDC_FIELDS),
        "format": "JSON",
        "size": args.size,
        "pretty": "false",
    }
    url = add_query("https://api.gdc.cancer.gov/cases", params)
    payload = http_json(url)
    cases = payload["data"]["hits"]

    outdir = Path(args.outdir)
    write_json(outdir / "tcga_urologic_cases_raw.json", payload)
    rows = [flatten_case(case) for case in cases]
    for row in rows:
        for key, value in list(row.items()):
            row[key] = flatten_value(value)
    write_csv(outdir / "tcga_urologic_cases.csv", rows)

    summary = (
        pd.DataFrame(rows)
        .groupby("project_id", dropna=False)
        .size()
        .reset_index(name="n_cases")
        .sort_values("project_id")
    )
    summary.to_csv(outdir / "tcga_urologic_case_counts.csv", index=False)
    print(summary.to_string(index=False))
    print(f"Wrote {outdir / 'tcga_urologic_cases.csv'}")


if __name__ == "__main__":
    main()
