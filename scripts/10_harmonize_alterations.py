#!/usr/bin/env python3
"""Harmonize selected-gene mutation and CNA outputs."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Any

import pandas as pd

from common import ROOT, write_csv


PROCESSED_DIR = ROOT / "data" / "processed"
TCGA_DIR = ROOT / "data" / "raw" / "cbioportal"
MSK_DIR = ROOT / "data" / "raw" / "cbioportal_msk"
GENES_FILE = ROOT / "config" / "genes_of_interest.csv"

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
    if text.lower() in {"", "nan", "na", "n/a", "none"}:
        return ""
    return text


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


def cna_label(value: Any) -> str:
    text = clean_str(value)
    if text == "-2":
        return "deep_deletion"
    if text == "-1":
        return "shallow_deletion"
    if text == "0":
        return "neutral"
    if text == "1":
        return "gain"
    if text == "2":
        return "amplification"
    return text or "unknown"


def source_type_for_dir(root: Path, study_id: str) -> tuple[str, str]:
    if root == TCGA_DIR:
        return "TCGA", "research_genomic"
    return "MSK", "clinical_sequencing"


def read_optional(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])
        except TimeoutError as error:
            last_error = error
            time.sleep(2 * (attempt + 1))
    if last_error:
        raise last_error
    return pd.DataFrame()


def read_gene_set() -> pd.DataFrame:
    genes = pd.read_csv(GENES_FILE, dtype=str, keep_default_na=False, na_values=[])
    genes["cancer_group"] = genes["cancer_group"].str.strip()
    genes["gene_symbol"] = genes["gene_symbol"].str.strip().str.upper()
    return genes[["cancer_group", "gene_symbol", "alteration_class"]].drop_duplicates()


def restrict_to_gene_set(df: pd.DataFrame, gene_set: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    out["gene_symbol"] = out["gene_symbol"].str.strip().str.upper()
    out = out.merge(gene_set, on=["cancer_group", "gene_symbol"], how="inner")
    ordered = [
        "source",
        "source_type",
        "study_id",
        "participant_id",
        "sample_id",
        "cancer_group",
        "gene_symbol",
        "entrez_id",
        "alteration_class",
        "alteration_type",
        "alteration_subtype",
        "alteration_value",
        "protein_change",
        "variant_type",
        "mutation_status",
        "raw_value",
        "source_file",
    ]
    return out[[column for column in ordered if column in out.columns]]


def sample_group_map(study_dir: Path, root: Path) -> pd.DataFrame:
    if root == MSK_DIR:
        path = study_dir / "urologic_samples.csv"
        if not path.exists():
            return pd.DataFrame(columns=["studyId", "sampleId", "patientId", "cancer_group"])
        df = read_optional(path)
        return df[[col for col in ["studyId", "sampleId", "patientId", "cancer_group"] if col in df.columns]].drop_duplicates()

    sample_path = study_dir / "sample_clinical_wide.csv"
    if not sample_path.exists():
        return pd.DataFrame(columns=["studyId", "sampleId", "patientId", "cancer_group"])
    df = read_optional(sample_path)
    df["cancer_group"] = cancer_group_from_study(study_dir.name)
    return df[[col for col in ["studyId", "sampleId", "patientId", "cancer_group"] if col in df.columns]].drop_duplicates()


def harmonize_mutations(root: Path, mutation_filename: str) -> pd.DataFrame:
    rows: list[pd.DataFrame] = []
    for study_dir in sorted(path for path in root.glob("*") if path.is_dir()):
        path = study_dir / mutation_filename
        if not path.exists():
            continue
        df = read_optional(path)
        if df.empty:
            continue
        source, source_type = source_type_for_dir(root, study_dir.name)
        mapping = sample_group_map(study_dir, root)
        merged = df.merge(mapping, on=["studyId", "sampleId", "patientId"], how="left", suffixes=("", "_map"))
        out = pd.DataFrame(index=merged.index)
        out["source"] = source
        out["source_type"] = source_type
        out["study_id"] = merged["studyId"]
        out["participant_id"] = merged["patientId"]
        out["sample_id"] = merged["sampleId"]
        out["cancer_group"] = merged.get("cancer_group", "").fillna("")
        out["gene_symbol"] = merged.get("hugoGeneSymbol", "")
        out["entrez_id"] = merged.get("entrezGeneId", "")
        out["alteration_type"] = "mutation"
        out["alteration_subtype"] = merged.get("mutationType", "")
        out["alteration_value"] = "mutated"
        out["protein_change"] = merged.get("proteinChange", "")
        out["variant_type"] = merged.get("variantType", "")
        out["mutation_status"] = merged.get("mutationStatus", "")
        out["raw_value"] = ""
        out["source_file"] = str(path.relative_to(ROOT))
        rows.append(out)
    if rows:
        return pd.concat(rows, ignore_index=True)
    return pd.DataFrame()


def harmonize_cna(root: Path, cna_filename: str) -> pd.DataFrame:
    rows: list[pd.DataFrame] = []
    for study_dir in sorted(path for path in root.glob("*") if path.is_dir()):
        path = study_dir / cna_filename
        if not path.exists():
            continue
        df = read_optional(path)
        if df.empty:
            continue
        source, source_type = source_type_for_dir(root, study_dir.name)
        mapping = sample_group_map(study_dir, root)
        merged = df.merge(mapping, on=["studyId", "sampleId", "patientId"], how="left", suffixes=("", "_map"))
        out = pd.DataFrame(index=merged.index)
        out["source"] = source
        out["source_type"] = source_type
        out["study_id"] = merged["studyId"]
        out["participant_id"] = merged["patientId"]
        out["sample_id"] = merged["sampleId"]
        out["cancer_group"] = merged.get("cancer_group", "").fillna("")
        out["gene_symbol"] = merged.get("hugoGeneSymbol", "")
        out["entrez_id"] = merged.get("entrezGeneId", "")
        out["alteration_type"] = "cna"
        out["alteration_subtype"] = merged.get("value", "").map(cna_label)
        out["alteration_value"] = merged.get("value", "")
        out["protein_change"] = ""
        out["variant_type"] = ""
        out["mutation_status"] = ""
        out["raw_value"] = merged.get("value", "")
        out["source_file"] = str(path.relative_to(ROOT))
        rows.append(out)
    if rows:
        return pd.concat(rows, ignore_index=True)
    return pd.DataFrame()


def build_sample_gene_status(mutations: pd.DataFrame, cna: pd.DataFrame) -> pd.DataFrame:
    base_cols = [
        "source",
        "source_type",
        "study_id",
        "participant_id",
        "sample_id",
        "cancer_group",
        "gene_symbol",
        "entrez_id",
        "alteration_class",
    ]
    if cna.empty:
        return pd.DataFrame()
    status = cna[base_cols + ["alteration_value", "alteration_subtype"]].copy()
    status = status.rename(columns={"alteration_value": "cna_value", "alteration_subtype": "cna_status"})
    if mutations.empty:
        status["has_selected_mutation"] = False
        status["mutation_count"] = 0
        status["mutation_types"] = ""
        return status
    mut_summary = (
        mutations.groupby(base_cols, dropna=False)
        .agg(
            mutation_count=("alteration_type", "size"),
            mutation_types=("alteration_subtype", lambda values: "|".join(sorted(set(map(str, values))))),
        )
        .reset_index()
    )
    status = status.merge(mut_summary, on=base_cols, how="left")
    status["mutation_count"] = status["mutation_count"].fillna(0).astype(int)
    status["has_selected_mutation"] = status["mutation_count"].gt(0)
    status["mutation_types"] = status["mutation_types"].fillna("")
    return status


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    gene_set = read_gene_set()
    tcga_mut = harmonize_mutations(TCGA_DIR, "selected_gene_mutations.csv")
    msk_mut = harmonize_mutations(MSK_DIR, "urologic_selected_gene_mutations.csv")
    mutations = restrict_to_gene_set(pd.concat([tcga_mut, msk_mut], ignore_index=True), gene_set)
    tcga_cna = harmonize_cna(TCGA_DIR, "selected_gene_cna.csv")
    msk_cna = harmonize_cna(MSK_DIR, "urologic_selected_gene_cna.csv")
    cna = restrict_to_gene_set(pd.concat([tcga_cna, msk_cna], ignore_index=True), gene_set)
    status = build_sample_gene_status(mutations, cna)

    mutations.to_csv(PROCESSED_DIR / "selected_gene_mutation_events.csv", index=False)
    cna.to_csv(PROCESSED_DIR / "selected_gene_cna_status.csv", index=False)
    status.to_csv(PROCESSED_DIR / "sample_gene_alteration_status.csv", index=False)
    write_csv(
        PROCESSED_DIR / "alteration_manifest.csv",
        [
            {"table": "selected_gene_mutation_events", "n_rows": len(mutations)},
            {"table": "selected_gene_cna_status", "n_rows": len(cna)},
            {"table": "sample_gene_alteration_status", "n_rows": len(status)},
        ],
    )
    print(pd.read_csv(PROCESSED_DIR / "alteration_manifest.csv").to_string(index=False))
    print(f"Wrote {PROCESSED_DIR / 'sample_gene_alteration_status.csv'}")


if __name__ == "__main__":
    main()
