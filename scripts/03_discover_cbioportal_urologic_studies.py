#!/usr/bin/env python3
"""Discover public cBioPortal studies that look urologic."""

from __future__ import annotations

from common import ROOT, add_query, http_json, write_csv


TERMS = ("prostate", "bladder", "urothelial", "kidney", "renal", "rcc")


def main() -> None:
    url = add_query(
        "https://www.cbioportal.org/api/studies",
        {"projection": "SUMMARY", "pageSize": 100000, "pageNumber": 0},
    )
    studies = http_json(url, timeout=180)
    rows = []
    for study in studies:
        text = " ".join(
            str(study.get(key, "")) for key in ["studyId", "name", "description", "cancerTypeId"]
        ).lower()
        if any(term in text for term in TERMS):
            rows.append(
                {
                    "study_id": study.get("studyId"),
                    "name": study.get("name"),
                    "cancer_type_id": study.get("cancerTypeId"),
                    "public_study": study.get("publicStudy"),
                    "reference_genome": study.get("referenceGenome"),
                    "citation": study.get("citation"),
                    "pmid": study.get("pmid"),
                    "description": study.get("description"),
                }
            )
    out = ROOT / "data" / "raw" / "cbioportal" / "urologic_study_inventory.csv"
    write_csv(out, rows)
    print(f"Found {len(rows)} candidate public cBioPortal urologic studies")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
