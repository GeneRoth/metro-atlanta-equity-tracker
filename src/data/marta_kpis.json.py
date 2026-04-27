"""
Data loader: MARTA monthly Key Performance Indicators

Source: itsmarta.com KPI report pages (public, no auth required)
  - URL pattern: https://www.itsmarta.com/kpi.aspx (or equivalent monthly report pages)
  - MARTA publishes ~27 KPIs across 8 categories each month

Scraping approach (Phase 2):
  1. Fetch the KPI landing page to find the current monthly report link
  2. Parse the HTML table(s) — the page uses a standard tabular layout
  3. Extract each KPI: category, label, month, value, unit, target (if published)
  4. Build a 12-month rolling window from the most recent data available
  5. Write JSON to stdout

Required packages: requests, beautifulsoup4, lxml

Output JSON schema:
{
  "fetched_at": "ISO-8601 timestamp",
  "through_period": "YYYY-MM (last month represented)",
  "categories": [
    {
      "id": "string — snake_case",
      "label": "string — human display name",
      "kpis": [
        {
          "id": "string — snake_case within category",
          "label": "string",
          "unit": "string (e.g. '%', 'min', 'per 1k boardings')",
          "direction": "higher | lower  (which direction is improvement)",
          "target": number | null,
          "series": [
            { "period": "YYYY-MM", "value": number }
            // ... 12 months
          ],
          "current": number,
          "meets_target": boolean | null
        }
      ]
    }
  ],
  "paratransit_kpis": [
    // Subset of KPIs relevant to MARTA Mobility (paratransit) — used by Accessibility tab
    // Same schema as above kpi objects
  ]
}

NOTE: Phase 1 — this loader is a stub. It outputs a placeholder JSON with
the correct schema but illustrative data matching the design mockup values.
Replace with live scraping logic in Phase 2.
"""

import json
import sys
from datetime import datetime, timezone

PLACEHOLDER = {
    "fetched_at": datetime.now(timezone.utc).isoformat(),
    "through_period": "2026-03",
    "note": "PLACEHOLDER — illustrative data matching design mockup. Replace with live scrape in Phase 2.",
    "categories": [
        {
            "id": "service_delivery",
            "label": "Service Delivery",
            "kpis": [
                {
                    "id": "elevator_availability",
                    "label": "Elevator availability",
                    "unit": "%",
                    "direction": "higher",
                    "target": 96.0,
                    "series": [
                        {"period": "2025-04", "value": 94.8},
                        {"period": "2025-05", "value": 95.1},
                        {"period": "2025-06", "value": 94.6},
                        {"period": "2025-07", "value": 94.9},
                        {"period": "2025-08", "value": 95.2},
                        {"period": "2025-09", "value": 95.0},
                        {"period": "2025-10", "value": 94.7},
                        {"period": "2025-11", "value": 94.4},
                        {"period": "2025-12", "value": 94.3},
                        {"period": "2026-01", "value": 94.5},
                        {"period": "2026-02", "value": 94.0},
                        {"period": "2026-03", "value": 94.2},
                    ],
                    "current": 94.2,
                    "meets_target": False,
                }
            ],
        }
    ],
    "paratransit_kpis": [
        {
            "id": "otp",
            "label": "Paratransit on-time performance",
            "unit": "%",
            "direction": "higher",
            "target": 92.0,
            "series": [
                {"period": "2025-04", "value": 88.1},
                {"period": "2025-05", "value": 87.6},
                {"period": "2025-06", "value": 88.4},
                {"period": "2025-07", "value": 89.0},
                {"period": "2025-08", "value": 89.3},
                {"period": "2025-09", "value": 88.9},
                {"period": "2025-10", "value": 88.2},
                {"period": "2025-11", "value": 87.8},
                {"period": "2025-12", "value": 88.5},
                {"period": "2026-01", "value": 89.1},
                {"period": "2026-02", "value": 89.6},
                {"period": "2026-03", "value": 89.4},
            ],
            "current": 89.4,
            "meets_target": False,
        },
        {
            "id": "missed_trips",
            "label": "Missed-trip rate",
            "unit": "%",
            "direction": "lower",
            "target": 0.5,
            "series": [
                {"period": "2025-04", "value": 0.71},
                {"period": "2025-05", "value": 0.74},
                {"period": "2025-06", "value": 0.69},
                {"period": "2025-07", "value": 0.66},
                {"period": "2025-08", "value": 0.62},
                {"period": "2025-09", "value": 0.65},
                {"period": "2025-10", "value": 0.68},
                {"period": "2025-11", "value": 0.71},
                {"period": "2025-12", "value": 0.69},
                {"period": "2026-01", "value": 0.66},
                {"period": "2026-02", "value": 0.61},
                {"period": "2026-03", "value": 0.58},
            ],
            "current": 0.58,
            "meets_target": False,
        },
        {
            "id": "reservation_wait",
            "label": "Reservation call wait time",
            "unit": "min",
            "direction": "lower",
            "target": 2.0,
            "series": [
                {"period": "2025-04", "value": 3.9},
                {"period": "2025-05", "value": 4.1},
                {"period": "2025-06", "value": 3.7},
                {"period": "2025-07", "value": 3.3},
                {"period": "2025-08", "value": 3.0},
                {"period": "2025-09", "value": 2.8},
                {"period": "2025-10", "value": 2.9},
                {"period": "2025-11", "value": 3.1},
                {"period": "2025-12", "value": 2.8},
                {"period": "2026-01", "value": 2.6},
                {"period": "2026-02", "value": 2.4},
                {"period": "2026-03", "value": 2.3},
            ],
            "current": 2.3,
            "meets_target": False,
        },
        {
            "id": "complaints_per_1k",
            "label": "Complaints per 1,000 boardings",
            "unit": "",
            "direction": "lower",
            "target": 1.5,
            "series": [
                {"period": "2025-04", "value": 2.4},
                {"period": "2025-05", "value": 2.3},
                {"period": "2025-06", "value": 2.2},
                {"period": "2025-07", "value": 2.1},
                {"period": "2025-08", "value": 2.0},
                {"period": "2025-09", "value": 2.1},
                {"period": "2025-10", "value": 2.2},
                {"period": "2025-11", "value": 2.0},
                {"period": "2025-12", "value": 1.9},
                {"period": "2026-01", "value": 1.8},
                {"period": "2026-02", "value": 1.7},
                {"period": "2026-03", "value": 1.7},
            ],
            "current": 1.7,
            "meets_target": False,
        },
    ],
}

json.dump(PLACEHOLDER, sys.stdout, indent=2)
