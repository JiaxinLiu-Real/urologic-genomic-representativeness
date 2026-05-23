#!/usr/bin/env python3
"""Check online data source reachability before acquisition."""

from __future__ import annotations

import urllib.error
import urllib.request
from pathlib import Path

from common import ROOT, add_query, http_json, write_csv


def head_status(url: str) -> int:
    request = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main() -> None:
    rows: list[dict[str, str | int]] = []

    gdc_status = http_json("https://api.gdc.cancer.gov/status")
    rows.append(
        {
            "source": "GDC",
            "url": "https://api.gdc.cancer.gov/status",
            "status": "ok",
            "detail": str(gdc_status.get("status", gdc_status))[:200],
        }
    )

    cbio_url = add_query(
        "https://www.cbioportal.org/api/studies",
        {"projection": "SUMMARY", "pageSize": 1, "pageNumber": 0},
    )
    cbio = http_json(cbio_url)
    rows.append(
        {
            "source": "cBioPortal public",
            "url": cbio_url,
            "status": "ok",
            "detail": f"{len(cbio)} study row returned in test page",
        }
    )

    genie_url = add_query(
        "https://genie.cbioportal.org/api/studies",
        {"projection": "SUMMARY", "pageSize": 1, "pageNumber": 0},
    )
    genie_status = head_status(genie_url)
    rows.append(
        {
            "source": "GENIE cBioPortal",
            "url": genie_url,
            "status": "needs_auth" if genie_status in {401, 403} else "check",
            "detail": f"HTTP {genie_status}; account-based access expected for GENIE public release",
        }
    )

    seer_status = head_status("https://seer.cancer.gov/data/access.html")
    rows.append(
        {
            "source": "SEER Research Plus",
            "url": "https://seer.cancer.gov/data/access.html",
            "status": "manual_auth_required",
            "detail": f"HTTP {seer_status}; SEER Research Plus requires eRA/HHS authentication",
        }
    )

    out = ROOT / "logs" / "source_check.csv"
    write_csv(out, rows)
    for row in rows:
        print(f"{row['source']}: {row['status']} ({row['detail']})")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
