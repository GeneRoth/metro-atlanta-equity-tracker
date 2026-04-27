"""
Data loader: NTD (National Transit Database) operating reports

Source: Federal Transit Administration — NTD Annual Database
  - URL: https://www.transit.dot.gov/ntd/ntd-data
  - Most recent full year: 2023 (2024 data typically released ~late 2025)
  - Download: "Agency Profile" + "Service" data spreadsheets for the four operators

Operators and NTD IDs (verify in Phase 2 against current NTD agency list):
  - MARTA:         NTD ID 40022
  - CobbLinc:      NTD ID 40028 (Cobb County DOT)
  - Ride Gwinnett: NTD ID 40029 (Gwinnett County Transit)
  - Xpress (ATL):  NTD ID 40019 (GRTA / ATL Transit Link)

Fields to extract per operator:
  - Agency name, NTD ID, primary UZA
  - Vehicle revenue miles (VRM), vehicle revenue hours (VRH)
  - Unlinked passenger trips (UPT) — annual and monthly if available
  - Operating expense total, per-trip, per-mile
  - ADA complementary paratransit: VRM, VRH, UPT (where reported separately)
  - Percent of fleet ADA accessible (where available)

Fetch approach (Phase 2):
  1. Download the NTD Excel spreadsheets (or use NTD's direct data API if available)
  2. Filter to the four operator NTD IDs
  3. Extract multi-year series (2019–2023 for trend context)
  4. Normalize to per-trip and per-mile metrics
  5. Write JSON to stdout

Required packages: pandas, openpyxl (for Excel parsing)

Output JSON schema:
{
  "data_year": 2023,
  "fetched_at": "ISO-8601 timestamp",
  "operators": [
    {
      "id": "marta | cobb | gwinnett | xpress",
      "name": "string",
      "ntd_id": "string",
      "annual": {
        "vrm": number,
        "vrh": number,
        "upt": number,
        "operating_expense_total": number,
        "cost_per_trip": number,
        "cost_per_mile": number
      },
      "paratransit": {
        "vrm": number | null,
        "vrh": number | null,
        "upt": number | null
      },
      "trend": [
        { "year": 2019, "upt": number, "vrm": number },
        { "year": 2020, "upt": number, "vrm": number },
        // ... through 2023
      ]
    }
  ]
}

NOTE: Phase 1 — stub only. Live NTD download in Phase 2.
"""

import json
import sys
from datetime import datetime, timezone

PLACEHOLDER = {
    "data_year": 2023,
    "fetched_at": datetime.now(timezone.utc).isoformat(),
    "note": "PLACEHOLDER — no live NTD data download in Phase 1. Implement in Phase 2.",
    "operators": [
        {
            "id": "marta",
            "name": "MARTA",
            "ntd_id": "40022",
            "annual": {"vrm": None, "vrh": None, "upt": None, "operating_expense_total": None, "cost_per_trip": None, "cost_per_mile": None},
            "paratransit": {"vrm": None, "vrh": None, "upt": None},
            "trend": [],
        },
        {
            "id": "cobb",
            "name": "CobbLinc",
            "ntd_id": "40028",
            "annual": {"vrm": None, "vrh": None, "upt": None, "operating_expense_total": None, "cost_per_trip": None, "cost_per_mile": None},
            "paratransit": {"vrm": None, "vrh": None, "upt": None},
            "trend": [],
        },
        {
            "id": "gwinnett",
            "name": "Ride Gwinnett",
            "ntd_id": "40029",
            "annual": {"vrm": None, "vrh": None, "upt": None, "operating_expense_total": None, "cost_per_trip": None, "cost_per_mile": None},
            "paratransit": {"vrm": None, "vrh": None, "upt": None},
            "trend": [],
        },
        {
            "id": "xpress",
            "name": "Xpress",
            "ntd_id": "40019",
            "annual": {"vrm": None, "vrh": None, "upt": None, "operating_expense_total": None, "cost_per_trip": None, "cost_per_mile": None},
            "paratransit": {"vrm": None, "vrh": None, "upt": None},
            "trend": [],
        },
    ],
}

json.dump(PLACEHOLDER, sys.stdout, indent=2)
