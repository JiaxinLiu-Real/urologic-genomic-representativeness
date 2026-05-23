#!/usr/bin/env python3
"""Summarize downloaded files and key row counts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from common import ROOT, write_csv


def safe_count(path: Path) -> int:
    if not path.exists():
        return 0
    try:
        return len(pd.read_csv(path))
    except Exception:
        return -1


def main() -> None:
    rows: list[dict[str, object]] = []

    gdc_cases = ROOT / "data" / "raw" / "gdc" / "tcga_urologic_cases.csv"
    rows.append({"source": "gdc", "dataset": "tcga_urologic_cases", "path": str(gdc_cases), "rows": safe_count(gdc_cases)})

    cbio_root = ROOT / "data" / "raw" / "cbioportal"
    for study_dir in sorted([p for p in cbio_root.glob("*") if p.is_dir()]):
        for filename in [
            "patients.csv",
            "samples.csv",
            "patient_clinical_wide.csv",
            "sample_clinical_wide.csv",
            "selected_gene_mutations.csv",
            "selected_gene_cna.csv",
        ]:
            path = study_dir / filename
            rows.append(
                {
                    "source": "cbioportal",
                    "dataset": f"{study_dir.name}/{filename}",
                    "path": str(path),
                    "rows": safe_count(path),
                }
            )

    out = ROOT / "logs" / "download_validation.csv"
    write_csv(out, rows)
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
