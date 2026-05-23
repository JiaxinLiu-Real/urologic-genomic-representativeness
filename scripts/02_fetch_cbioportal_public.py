#!/usr/bin/env python3
"""Fetch public cBioPortal clinical and selected alteration data."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from common import ROOT, add_query, flatten_value, http_json, paginate, read_csv_dicts, write_csv, write_json


DEFAULT_BASE_URL = "https://www.cbioportal.org/api"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--studies", default=str(ROOT / "config" / "studies.csv"))
    parser.add_argument("--genes", default=str(ROOT / "config" / "genes_of_interest.csv"))
    parser.add_argument("--outdir", default=str(ROOT / "data" / "raw" / "cbioportal"))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--include-optional", action="store_true")
    return parser.parse_args()


def fetch_paginated(base_url: str, path: str, **params: Any) -> list[dict[str, Any]]:
    url = add_query(f"{base_url.rstrip('/')}/{path.lstrip('/')}", params)
    return paginate(url, page_size=int(params.pop("pageSize", 1000)))


def pivot_clinical(rows: list[dict[str, Any]], id_col: str) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    thin = [
        {
            id_col: row.get(id_col),
            "patientId": row.get("patientId"),
            "sampleId": row.get("sampleId"),
            "studyId": row.get("studyId"),
            "clinicalAttributeId": row.get("clinicalAttributeId"),
            "value": row.get("value"),
        }
        for row in rows
    ]
    df = pd.DataFrame(thin)
    if id_col == "patientId":
        index_cols = ["studyId", "patientId"]
    elif id_col == "sampleId":
        index_cols = ["studyId", "patientId", "sampleId"]
    else:
        index_cols = [col for col in ["studyId", "patientId", "sampleId", id_col] if col in df.columns]
    wide = (
        df.pivot_table(
            index=index_cols,
            columns="clinicalAttributeId",
            values="value",
            aggfunc=lambda values: "|".join(sorted(set(map(str, values)))),
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )
    return wide


def choose_profile(profiles: list[dict[str, Any]], alteration_type: str, datatype: str | None = None) -> str | None:
    candidates = [
        profile
        for profile in profiles
        if profile.get("molecularAlterationType") == alteration_type
        and (datatype is None or profile.get("datatype") == datatype)
    ]
    if not candidates:
        return None
    preferred = [
        profile
        for profile in candidates
        if any(token in profile.get("molecularProfileId", "").lower() for token in ["mutation", "gistic"])
    ]
    return (preferred or candidates)[0]["molecularProfileId"]


def choose_sample_list(sample_lists: list[dict[str, Any]], purpose: str) -> str | None:
    priorities = {
        "mutation": ["all_cases_with_mutation_data", "sequenced", "mutation"],
        "cna": ["all_cases_with_cna_data", "_cna", "cna"],
    }.get(purpose, [purpose])
    indexed = [
        {
            "sampleListId": row.get("sampleListId") or "",
            "category": row.get("category") or "",
            "name": row.get("name") or "",
        }
        for row in sample_lists
    ]
    for token in priorities:
        token = token.lower()
        for row in indexed:
            haystack = " ".join([row["sampleListId"], row["category"], row["name"]]).lower()
            if token in haystack:
                return row["sampleListId"]
    return None


def fetch_mutations(base_url: str, profile_id: str, sample_list_id: str, entrez_ids: list[int]) -> list[dict[str, Any]]:
    url = add_query(
        f"{base_url.rstrip('/')}/molecular-profiles/{profile_id}/mutations/fetch",
        {"projection": "DETAILED"},
    )
    return http_json(
        url,
        method="POST",
        payload={"entrezGeneIds": entrez_ids, "sampleListId": sample_list_id},
        timeout=180,
    )


def fetch_cna(base_url: str, profile_id: str, sample_list_id: str, entrez_ids: list[int]) -> list[dict[str, Any]]:
    url = add_query(
        f"{base_url.rstrip('/')}/molecular-profiles/{profile_id}/molecular-data/fetch",
        {"projection": "DETAILED"},
    )
    return http_json(
        url,
        method="POST",
        payload={"entrezGeneIds": entrez_ids, "sampleListId": sample_list_id},
        timeout=180,
    )


def normalize_json_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for row in rows:
        out: dict[str, Any] = {}
        for key, value in row.items():
            if key == "gene" and isinstance(value, dict):
                out["entrezGeneId"] = value.get("entrezGeneId", row.get("entrezGeneId"))
                out["hugoGeneSymbol"] = value.get("hugoGeneSymbol")
                out["geneType"] = value.get("type")
            else:
                out[key] = flatten_value(value)
        normalized.append(out)
    return normalized


def main() -> None:
    args = parse_args()
    outdir = Path(args.outdir)
    studies = read_csv_dicts(Path(args.studies))
    genes = pd.read_csv(args.genes)

    selected = [
        row
        for row in studies
        if row["source"] == "cbioportal"
        and (args.include_optional or row["include_by_default"].lower() == "true")
    ]
    manifest: list[dict[str, Any]] = []

    for study in selected:
        study_id = study["study_id"]
        cancer_group = study["cancer_group"]
        study_dir = outdir / study_id
        print(f"Fetching {study_id}...")

        study_meta = http_json(f"{args.base_url.rstrip('/')}/studies/{study_id}")
        patients = fetch_paginated(args.base_url, f"studies/{study_id}/patients", projection="SUMMARY")
        samples = fetch_paginated(args.base_url, f"studies/{study_id}/samples", projection="SUMMARY")
        attributes = fetch_paginated(args.base_url, f"studies/{study_id}/clinical-attributes", projection="SUMMARY")
        patient_clin = fetch_paginated(
            args.base_url,
            f"studies/{study_id}/clinical-data",
            clinicalDataType="PATIENT",
            projection="DETAILED",
        )
        sample_clin = fetch_paginated(
            args.base_url,
            f"studies/{study_id}/clinical-data",
            clinicalDataType="SAMPLE",
            projection="DETAILED",
        )
        profiles = fetch_paginated(args.base_url, f"studies/{study_id}/molecular-profiles", projection="SUMMARY")
        sample_lists = fetch_paginated(args.base_url, f"studies/{study_id}/sample-lists", projection="SUMMARY")

        write_json(study_dir / "study.json", study_meta)
        write_csv(study_dir / "patients.csv", normalize_json_rows(patients))
        write_csv(study_dir / "samples.csv", normalize_json_rows(samples))
        write_csv(study_dir / "clinical_attributes.csv", normalize_json_rows(attributes))
        pivot_clinical(patient_clin, "patientId").to_csv(study_dir / "patient_clinical_wide.csv", index=False)
        pivot_clinical(sample_clin, "sampleId").to_csv(study_dir / "sample_clinical_wide.csv", index=False)
        write_csv(study_dir / "molecular_profiles.csv", normalize_json_rows(profiles))
        write_csv(study_dir / "sample_lists.csv", normalize_json_rows(sample_lists))

        entrez_ids = (
            genes.loc[genes["cancer_group"].eq(cancer_group), "entrez_id"].dropna().astype(int).drop_duplicates().tolist()
        )
        mut_profile = choose_profile(profiles, "MUTATION_EXTENDED", "MAF")
        mut_list = choose_sample_list(sample_lists, "mutation")
        mutations: list[dict[str, Any]] = []
        if mut_profile and mut_list and entrez_ids:
            mutations = fetch_mutations(args.base_url, mut_profile, mut_list, entrez_ids)
            write_csv(study_dir / "selected_gene_mutations.csv", normalize_json_rows(mutations))

        cna_profile = choose_profile(profiles, "COPY_NUMBER_ALTERATION", "DISCRETE")
        cna_list = choose_sample_list(sample_lists, "cna")
        cna: list[dict[str, Any]] = []
        if cna_profile and cna_list and entrez_ids:
            cna = fetch_cna(args.base_url, cna_profile, cna_list, entrez_ids)
            write_csv(study_dir / "selected_gene_cna.csv", normalize_json_rows(cna))

        manifest.append(
            {
                "study_id": study_id,
                "cancer_group": cancer_group,
                "n_patients": len(patients),
                "n_samples": len(samples),
                "n_patient_clinical_rows": len(patient_clin),
                "n_sample_clinical_rows": len(sample_clin),
                "mutation_profile": mut_profile or "",
                "mutation_sample_list": mut_list or "",
                "n_selected_gene_mutations": len(mutations),
                "cna_profile": cna_profile or "",
                "cna_sample_list": cna_list or "",
                "n_selected_gene_cna_rows": len(cna),
            }
        )

    write_csv(outdir / "manifest.csv", manifest)
    print(pd.DataFrame(manifest).to_string(index=False))
    print(f"Wrote {outdir / 'manifest.csv'}")


if __name__ == "__main__":
    main()
