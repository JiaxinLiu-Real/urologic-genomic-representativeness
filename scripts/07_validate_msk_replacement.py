#!/usr/bin/env python3
"""Validate downloaded public MSK replacement cohorts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from common import ROOT, write_csv


MSK_DIR = ROOT / "data" / "raw" / "cbioportal_msk"


def safe_read(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])


def main() -> None:
    rows: list[dict[str, object]] = []
    for study_dir in sorted(path for path in MSK_DIR.glob("*") if path.is_dir()):
        samples = safe_read(study_dir / "urologic_samples.csv")
        patients = safe_read(study_dir / "urologic_patients.csv")
        mutations = safe_read(study_dir / "urologic_selected_gene_mutations.csv")
        cna = safe_read(study_dir / "urologic_selected_gene_cna.csv")
        row: dict[str, object] = {
            "study_id": study_dir.name,
            "n_urologic_samples": len(samples),
            "n_urologic_patient_groups": len(patients),
            "n_mutation_rows": len(mutations),
            "n_cna_rows": len(cna),
        }
        if not patients.empty and "cancer_group" in patients:
            for group, count in patients["cancer_group"].value_counts().items():
                row[f"n_{group}_patient_groups"] = count
        for attr in ["SEX", "RACE", "ETHNICITY", "ANCESTRY_LABEL", "AGE_AT_DX", "AGE_AT_SEQUENCING"]:
            if attr in patients:
                row[f"{attr}_nonmissing"] = int(patients[attr].ne("").sum())
        rows.append(row)

    out = ROOT / "logs" / "msk_replacement_validation.csv"
    write_csv(out, rows)
    print(pd.DataFrame(rows).fillna("").to_string(index=False))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
