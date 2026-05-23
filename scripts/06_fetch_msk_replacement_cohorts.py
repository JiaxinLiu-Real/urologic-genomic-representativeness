#!/usr/bin/env python3
"""Fetch public MSK cBioPortal cohorts as GENIE replacements."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

import pandas as pd

from common import ROOT, add_query, flatten_value, http_json, paginate, read_csv_dicts, write_csv, write_json
from importlib.machinery import SourceFileLoader


DEFAULT_BASE_URL = "https://www.cbioportal.org/api"
CBIO = SourceFileLoader("cbio_public", str(ROOT / "scripts" / "02_fetch_cbioportal_public.py")).load_module()

SAMPLE_ATTRS = [
    "CANCER_TYPE",
    "CANCER_TYPE_DETAILED",
    "ONCOTREE_CODE",
    "PRIMARY_SITE",
    "SAMPLE_TYPE",
    "METASTATIC_SITE",
    "SAMPLE_COVERAGE",
    "GENE_PANEL",
]

FILTER_SAMPLE_ATTRS = ["CANCER_TYPE"]

PATIENT_ATTRS = [
    "AGE",
    "AGE_AT_DX",
    "AGE_AT_DIAGNOSIS",
    "AGE_AT_SEQUENCING",
    "AGE_AT_SURGERY",
    "SEX",
    "RACE",
    "ETHNICITY",
    "ANCESTRY_LABEL",
    "SAMPLE_COUNT",
]

PROSTATE_CODES = {
    "PRAD",
    "PRNE",
    "NEPC",
    "PRSC",
}

UROTHELIAL_CODES = {
    "BLCA",
    "BLSC",
    "BLAD",
    "UBUC",
    "UTUC",
    "UCA",
    "UCU",
    "UCP",
}

KIDNEY_CODES = {
    "RCC",
    "CCRCC",
    "PRCC",
    "CHRCC",
    "NCCRCC",
    "MTSCC",
    "CDC",
    "RMC",
    "URCC",
    "SRCCR",
    "THRCC",
    "WT",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--studies", default=str(ROOT / "config" / "msk_replacement_studies.csv"))
    parser.add_argument("--genes", default=str(ROOT / "config" / "genes_of_interest.csv"))
    parser.add_argument("--outdir", default=str(ROOT / "data" / "raw" / "cbioportal_msk"))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--include-optional", action="store_true")
    parser.add_argument("--skip-molecular", action="store_true")
    parser.add_argument("--study-id", action="append", help="Fetch only the specified study id; can be repeated.")
    parser.add_argument("--batch-size", type=int, default=1000)
    return parser.parse_args()


def fetch_paginated(base_url: str, path: str, **params: Any) -> list[dict[str, Any]]:
    page_size = int(params.pop("pageSize", 5000))
    url = add_query(f"{base_url.rstrip('/')}/{path.lstrip('/')}", params)
    return paginate(url, page_size=page_size)


def chunks(values: list[str], size: int) -> list[list[str]]:
    return [values[index : index + size] for index in range(0, len(values), size)]


def fetch_clinical_batch(
    base_url: str,
    study_id: str,
    ids: list[str],
    attr_ids: list[str],
    clinical_data_type: str,
    batch_size: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not ids or not attr_ids:
        return rows
    url = add_query(
        f"{base_url.rstrip('/')}/studies/{study_id}/clinical-data/fetch",
        {"clinicalDataType": clinical_data_type, "projection": "SUMMARY"},
    )
    batches = chunks(ids, batch_size)
    for index, batch in enumerate(batches, start=1):
        if index == 1 or index == len(batches) or index % 5 == 0:
            print(
                f"  {clinical_data_type.lower()} clinical batch {index}/{len(batches)} "
                f"({len(batch)} ids, {len(attr_ids)} attrs)...",
                flush=True,
            )
        payload = {"ids": batch, "attributeIds": attr_ids}
        rows.extend(http_json(url, method="POST", payload=payload, timeout=180))
    return rows


def pivot_clinical(rows: list[dict[str, Any]], id_col: str) -> pd.DataFrame:
    return CBIO.pivot_clinical(rows, id_col)


def available_attrs(attributes: list[dict[str, Any]], wanted: list[str], patient: bool) -> list[str]:
    by_id = {
        row.get("clinicalAttributeId"): row
        for row in attributes
        if bool(row.get("patientAttribute")) == patient
    }
    return [attr for attr in wanted if attr in by_id]


def cancer_group_for_row(row: pd.Series) -> str:
    code = str(row.get("ONCOTREE_CODE", "") or "").upper()
    text = " ".join(
        str(row.get(col, "") or "")
        for col in ["CANCER_TYPE", "CANCER_TYPE_DETAILED", "PRIMARY_SITE", "ONCOTREE_CODE"]
    ).lower()

    if code in PROSTATE_CODES or "prostate" in text:
        return "prostate"
    if (
        code in UROTHELIAL_CODES
        or "urothelial" in text
        or "bladder" in text
        or "ureter" in text
        or "renal pelvis" in text
        or "upper tract" in text
    ):
        return "bladder"
    if code in KIDNEY_CODES or "renal cell" in text or "kidney" in text:
        return "kidney"
    return ""


def normalize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return CBIO.normalize_json_rows(rows)


def fetch_mutations_by_samples(
    base_url: str,
    profile_id: str,
    sample_ids: list[str],
    entrez_ids: list[int],
    batch_size: int,
) -> list[dict[str, Any]]:
    url = add_query(
        f"{base_url.rstrip('/')}/molecular-profiles/{profile_id}/mutations/fetch",
        {"projection": "DETAILED"},
    )
    rows: list[dict[str, Any]] = []
    batches = chunks(sample_ids, batch_size)
    for index, batch in enumerate(batches, start=1):
        if index == 1 or index == len(batches) or index % 5 == 0:
            print(f"  mutation batch {index}/{len(batches)} ({len(batch)} samples)...", flush=True)
        rows.extend(
            http_json(
                url,
                method="POST",
                payload={"entrezGeneIds": entrez_ids, "sampleIds": batch},
                timeout=240,
            )
        )
    return rows


def fetch_cna_by_samples(
    base_url: str,
    profile_id: str,
    sample_ids: list[str],
    entrez_ids: list[int],
    batch_size: int,
) -> list[dict[str, Any]]:
    url = add_query(
        f"{base_url.rstrip('/')}/molecular-profiles/{profile_id}/molecular-data/fetch",
        {"projection": "DETAILED"},
    )
    rows: list[dict[str, Any]] = []
    batches = chunks(sample_ids, batch_size)
    for index, batch in enumerate(batches, start=1):
        if index == 1 or index == len(batches) or index % 5 == 0:
            print(f"  cna batch {index}/{len(batches)} ({len(batch)} samples)...", flush=True)
        rows.extend(
            http_json(
                url,
                method="POST",
                payload={"entrezGeneIds": entrez_ids, "sampleIds": batch},
                timeout=240,
            )
        )
    return rows


def choose_profile(profiles: list[dict[str, Any]], alteration_type: str, datatype: str | None = None) -> str | None:
    return CBIO.choose_profile(profiles, alteration_type, datatype)


def representative_patients(urologic_samples: pd.DataFrame, patient_clinical: pd.DataFrame) -> pd.DataFrame:
    if urologic_samples.empty:
        return pd.DataFrame()
    sort_cols = ["patientId", "cancer_group", "sampleId"]
    reps = (
        urologic_samples.sort_values(sort_cols)
        .groupby(["studyId", "patientId", "cancer_group"], as_index=False)
        .first()
    )
    counts = (
        urologic_samples.groupby(["studyId", "patientId", "cancer_group"], as_index=False)
        .size()
        .rename(columns={"size": "n_samples_for_patient_group"})
    )
    reps = reps.merge(counts, on=["studyId", "patientId", "cancer_group"], how="left")
    if not patient_clinical.empty:
        reps = reps.merge(patient_clinical, on=["studyId", "patientId"], how="left", suffixes=("", "_patient"))
    return reps


def gene_manifest(genes: pd.DataFrame) -> tuple[list[int], pd.DataFrame]:
    selected = genes.loc[genes["cancer_group"].isin(["prostate", "bladder", "kidney"])].copy()
    entrez_ids = selected["entrez_id"].dropna().astype(int).drop_duplicates().tolist()
    return entrez_ids, selected


def main() -> None:
    args = parse_args()
    studies = read_csv_dicts(Path(args.studies))
    genes = pd.read_csv(args.genes)
    entrez_ids, selected_gene_table = gene_manifest(genes)
    outdir = Path(args.outdir)

    selected_studies = [
        row
        for row in studies
        if (args.include_optional or row["include_by_default"].lower() == "true")
        and (not args.study_id or row["study_id"] in set(args.study_id))
    ]
    manifest: list[dict[str, Any]] = []

    for study in selected_studies:
        study_id = study["study_id"]
        study_dir = outdir / study_id
        print(f"Fetching {study_id}...")
        started = time.time()

        print("  fetching study metadata...", flush=True)
        study_meta = http_json(f"{args.base_url.rstrip('/')}/studies/{study_id}")
        print("  fetching patients...", flush=True)
        patients = fetch_paginated(args.base_url, f"studies/{study_id}/patients", projection="SUMMARY")
        print("  fetching samples...", flush=True)
        samples = fetch_paginated(args.base_url, f"studies/{study_id}/samples", projection="SUMMARY")
        print("  fetching clinical attributes...", flush=True)
        attributes = fetch_paginated(args.base_url, f"studies/{study_id}/clinical-attributes", projection="SUMMARY")
        print("  fetching molecular profiles...", flush=True)
        profiles = fetch_paginated(args.base_url, f"studies/{study_id}/molecular-profiles", projection="SUMMARY")
        print("  fetching sample lists...", flush=True)
        sample_lists = fetch_paginated(args.base_url, f"studies/{study_id}/sample-lists", projection="SUMMARY")
        print(
            f"  metadata: {len(patients)} patients, {len(samples)} samples, "
            f"{len(attributes)} clinical attrs",
            flush=True,
        )

        sample_ids = [row["sampleId"] for row in samples]
        patient_ids = sorted({row["patientId"] for row in samples if row.get("patientId")})
        filter_sample_attrs = available_attrs(attributes, FILTER_SAMPLE_ATTRS, patient=False)
        sample_attrs = available_attrs(attributes, SAMPLE_ATTRS, patient=False)
        patient_attrs = available_attrs(attributes, PATIENT_ATTRS, patient=True)

        filter_sample_rows = fetch_clinical_batch(
            args.base_url, study_id, sample_ids, filter_sample_attrs, "SAMPLE", args.batch_size
        )
        filter_sample_wide = pivot_clinical(filter_sample_rows, "sampleId")
        if not filter_sample_wide.empty:
            filter_sample_wide["cancer_group"] = filter_sample_wide.apply(cancer_group_for_row, axis=1)
        urologic_sample_ids = (
            filter_sample_wide.loc[filter_sample_wide["cancer_group"].ne(""), "sampleId"]
            .dropna()
            .drop_duplicates()
            .tolist()
            if not filter_sample_wide.empty
            else []
        )
        print(f"  first-pass urologic samples by cancer type: {len(urologic_sample_ids)}", flush=True)

        sample_clin_rows = fetch_clinical_batch(
            args.base_url, study_id, urologic_sample_ids, sample_attrs, "SAMPLE", args.batch_size
        )
        sample_wide = pivot_clinical(sample_clin_rows, "sampleId")
        if not sample_wide.empty:
            sample_wide["cancer_group"] = sample_wide.apply(cancer_group_for_row, axis=1)
        urologic_samples = sample_wide.loc[sample_wide["cancer_group"].ne("")].copy() if not sample_wide.empty else pd.DataFrame()
        urologic_patient_ids = (
            sorted(urologic_samples["patientId"].dropna().drop_duplicates().tolist())
            if not urologic_samples.empty
            else []
        )
        patient_clin_rows = fetch_clinical_batch(
            args.base_url, study_id, urologic_patient_ids, patient_attrs, "PATIENT", args.batch_size
        )
        print(
            f"  clinical rows: {len(sample_clin_rows)} sample-level, "
            f"{len(patient_clin_rows)} patient-level",
            flush=True,
        )

        patient_wide = pivot_clinical(patient_clin_rows, "patientId")
        urologic_patients = representative_patients(urologic_samples, patient_wide)
        urologic_sample_ids = urologic_samples["sampleId"].dropna().drop_duplicates().tolist() if not urologic_samples.empty else []
        print(
            f"  urologic subset: {len(urologic_samples)} samples, "
            f"{len(urologic_patients)} patient-cancer groups",
            flush=True,
        )

        write_json(study_dir / "study.json", study_meta)
        write_csv(study_dir / "patients.csv", normalize_rows(patients))
        write_csv(study_dir / "samples.csv", normalize_rows(samples))
        write_csv(study_dir / "clinical_attributes.csv", normalize_rows(attributes))
        write_csv(study_dir / "molecular_profiles.csv", normalize_rows(profiles))
        write_csv(study_dir / "sample_lists.csv", normalize_rows(sample_lists))
        sample_wide.to_csv(study_dir / "selected_sample_clinical_wide.csv", index=False)
        patient_wide.to_csv(study_dir / "selected_patient_clinical_wide.csv", index=False)
        urologic_samples.to_csv(study_dir / "urologic_samples.csv", index=False)
        urologic_patients.to_csv(study_dir / "urologic_patients.csv", index=False)
        selected_gene_table.to_csv(study_dir / "selected_gene_manifest.csv", index=False)

        mutations: list[dict[str, Any]] = []
        cna: list[dict[str, Any]] = []
        mut_profile = choose_profile(profiles, "MUTATION_EXTENDED", "MAF")
        cna_profile = choose_profile(profiles, "COPY_NUMBER_ALTERATION", "DISCRETE")
        if not args.skip_molecular and urologic_sample_ids and entrez_ids:
            if mut_profile:
                print(f"  Fetching selected mutations for {len(urologic_sample_ids)} urologic samples...")
                mutations = fetch_mutations_by_samples(
                    args.base_url, mut_profile, urologic_sample_ids, entrez_ids, args.batch_size
                )
                write_csv(study_dir / "urologic_selected_gene_mutations.csv", normalize_rows(mutations))
            if cna_profile:
                print(f"  Fetching selected CNA for {len(urologic_sample_ids)} urologic samples...")
                cna = fetch_cna_by_samples(
                    args.base_url, cna_profile, urologic_sample_ids, entrez_ids, args.batch_size
                )
                write_csv(study_dir / "urologic_selected_gene_cna.csv", normalize_rows(cna))

        counts_by_group = (
            urologic_patients["cancer_group"].value_counts().to_dict() if not urologic_patients.empty else {}
        )
        manifest.append(
            {
                "study_id": study_id,
                "role": study["role"],
                "n_patients_all": len(patients),
                "n_samples_all": len(samples),
                "n_urologic_samples": len(urologic_samples),
                "n_urologic_patient_groups": len(urologic_patients),
                "n_prostate_patient_groups": counts_by_group.get("prostate", 0),
                "n_bladder_patient_groups": counts_by_group.get("bladder", 0),
                "n_kidney_patient_groups": counts_by_group.get("kidney", 0),
                "sample_attrs": "|".join(sample_attrs),
                "patient_attrs": "|".join(patient_attrs),
                "mutation_profile": mut_profile or "",
                "n_selected_gene_mutations": len(mutations),
                "cna_profile": cna_profile or "",
                "n_selected_gene_cna_rows": len(cna),
                "elapsed_seconds": round(time.time() - started, 1),
            }
        )

    write_csv(outdir / "manifest.csv", manifest)
    print(pd.DataFrame(manifest).to_string(index=False))
    print(f"Wrote {outdir / 'manifest.csv'}")


if __name__ == "__main__":
    main()
