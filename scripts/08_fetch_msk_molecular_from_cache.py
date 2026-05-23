#!/usr/bin/env python3
"""Fetch selected-gene mutation/CNA data for cached MSK urologic samples."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from common import ROOT, add_query, http_json, write_csv
from importlib.machinery import SourceFileLoader


CBIO = SourceFileLoader("cbio_public", str(ROOT / "scripts" / "02_fetch_cbioportal_public.py")).load_module()
MSK = SourceFileLoader("msk_replacement", str(ROOT / "scripts" / "06_fetch_msk_replacement_cohorts.py")).load_module()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--indir", default=str(ROOT / "data" / "raw" / "cbioportal_msk"))
    parser.add_argument("--genes", default=str(ROOT / "config" / "genes_of_interest.csv"))
    parser.add_argument("--base-url", default="https://www.cbioportal.org/api")
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--study-id", action="append")
    return parser.parse_args()


def chunks(values: list[str], size: int) -> list[list[str]]:
    return [values[index : index + size] for index in range(0, len(values), size)]


def normalize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return CBIO.normalize_json_rows(rows)


def choose_profile(profiles: pd.DataFrame, alteration_type: str, datatype: str | None = None) -> str:
    rows = profiles.to_dict(orient="records")
    return CBIO.choose_profile(rows, alteration_type, datatype) or ""


def fetch_mutations(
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
    for index, batch in enumerate(chunks(sample_ids, batch_size), start=1):
        print(f"  mutation batch {index} ({len(batch)} samples)...", flush=True)
        rows.extend(
            http_json(
                url,
                method="POST",
                payload={"entrezGeneIds": entrez_ids, "sampleIds": batch},
                timeout=240,
            )
        )
    return rows


def fetch_cna(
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
    for index, batch in enumerate(chunks(sample_ids, batch_size), start=1):
        print(f"  CNA batch {index} ({len(batch)} samples)...", flush=True)
        rows.extend(
            http_json(
                url,
                method="POST",
                payload={"entrezGeneIds": entrez_ids, "sampleIds": batch},
                timeout=240,
            )
        )
    return rows


def main() -> None:
    args = parse_args()
    indir = Path(args.indir)
    genes = pd.read_csv(args.genes)
    entrez_ids, selected_gene_table = MSK.gene_manifest(genes)
    manifest_rows: list[dict[str, Any]] = []

    study_dirs = sorted(path for path in indir.glob("*") if path.is_dir())
    if args.study_id:
        keep = set(args.study_id)
        study_dirs = [path for path in study_dirs if path.name in keep]

    for study_dir in study_dirs:
        study_id = study_dir.name
        urologic_samples_path = study_dir / "urologic_samples.csv"
        profiles_path = study_dir / "molecular_profiles.csv"
        if not urologic_samples_path.exists() or not profiles_path.exists():
            continue
        samples = pd.read_csv(urologic_samples_path, dtype=str, keep_default_na=False, na_values=[])
        profiles = pd.read_csv(profiles_path, dtype=str, keep_default_na=False, na_values=[])
        sample_ids = samples["sampleId"].dropna().drop_duplicates().tolist()
        selected_gene_table.to_csv(study_dir / "selected_gene_manifest.csv", index=False)

        mut_profile = choose_profile(profiles, "MUTATION_EXTENDED", "MAF")
        cna_profile = choose_profile(profiles, "COPY_NUMBER_ALTERATION", "DISCRETE")
        mutations: list[dict[str, Any]] = []
        cna: list[dict[str, Any]] = []
        print(f"Fetching molecular data for {study_id}: {len(sample_ids)} urologic samples", flush=True)
        if mut_profile:
            mutations = fetch_mutations(args.base_url, mut_profile, sample_ids, entrez_ids, args.batch_size)
            write_csv(study_dir / "urologic_selected_gene_mutations.csv", normalize_rows(mutations))
        if cna_profile:
            cna = fetch_cna(args.base_url, cna_profile, sample_ids, entrez_ids, args.batch_size)
            write_csv(study_dir / "urologic_selected_gene_cna.csv", normalize_rows(cna))
        manifest_rows.append(
            {
                "study_id": study_id,
                "n_urologic_samples": len(sample_ids),
                "mutation_profile": mut_profile,
                "n_selected_gene_mutations": len(mutations),
                "cna_profile": cna_profile,
                "n_selected_gene_cna_rows": len(cna),
            }
        )

    out = indir / "molecular_manifest.csv"
    write_csv(out, manifest_rows)
    print(pd.DataFrame(manifest_rows).to_string(index=False))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
