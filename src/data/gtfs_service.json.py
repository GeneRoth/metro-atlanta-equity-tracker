"""
Data loader: GTFS feeds — service frequency and stop-level analysis

Sources (one feed per operator, April 2026 snapshot):
  - MARTA:        https://www.itsmarta.com/google-transit-data/google_transit.zip
  - CobbLinc:     https://www.cobblinc.com/gtfs/google_transit.zip (verify URL in Phase 2)
  - Ride Gwinnett: https://www.gwinnettcounty.com/gtfs/ (verify URL in Phase 2)
  - Xpress (ATL): https://www.xpressga.com/gtfs/ (verify URL in Phase 2)

Parsing approach (Phase 2):
  1. Download each GTFS zip (cache locally — these change infrequently)
  2. Parse: routes.txt, trips.txt, stop_times.txt, stops.txt, calendar.txt / calendar_dates.txt
  3. For each stop, calculate:
     - Average weekday peak headway (6–9am + 4–7pm)
     - Average weekend headway
     - Number of routes serving the stop
  4. For each census tract (using acs_demographics.json):
     - Find all stops within 0.5 miles
     - Calculate weighted average headway (weight by stop boarding volume if available,
       otherwise unweighted)
     - Flag tracts with NO stops within 0.5 miles as "transit deserts"
  5. Aggregate headway by income quartile and minority-share quartile (joins with ACS data)
  6. Write JSON to stdout

Required packages: pandas, gtfs-kit (or partridge), shapely, pyproj

Output JSON schema:
{
  "snapshot_date": "YYYY-MM-DD",
  "fetched_at": "ISO-8601 timestamp",
  "systems": [
    {
      "id": "marta | cobb | gwinnett | xpress",
      "name": "string",
      "route_count": number,
      "stop_count": number,
      "route_miles": number,
      "avg_weekday_boardings": number | null
    }
  ],
  "frequency_by_income_quartile": [
    {
      "quartile": 1 | 2 | 3 | 4,
      "label": "string (e.g. 'Lowest-income tracts (Q1)')",
      "n_tracts": number,
      "avg_weekday_headway_min": number,
      "avg_weekend_headway_min": number,
      "pct_no_transit": number   // tracts with zero stops within 0.5 mi
    }
  ],
  "frequency_by_minority_quartile": [
    // same shape as frequency_by_income_quartile, keyed by minority share quartile
  ],
  "rail_stations": [
    // MARTA heavy-rail stations with lat/lon, lines served, and
    // elevator/escalator status (if available in GTFS or supplemental feed)
    {
      "id": "string",
      "name": "string",
      "lat": number,
      "lon": number,
      "lines": ["red", "gold", ...],
      "elevator_status": "ok | partial | out | unknown",
      "escalator_status": "ok | partial | out | unknown"
    }
  ]
}

NOTE: Phase 1 — stub only. Outputs schema comment. Live GTFS parsing in Phase 2.
"""

import json
import sys
from datetime import datetime, timezone

PLACEHOLDER = {
    "snapshot_date": "2026-04-01",
    "fetched_at": datetime.now(timezone.utc).isoformat(),
    "note": "PLACEHOLDER — no live GTFS downloads in Phase 1. Implement in Phase 2.",
    "systems": [
        {"id": "marta",    "name": "MARTA",        "route_count": 0, "stop_count": 0, "route_miles": 1342, "avg_weekday_boardings": 152400},
        {"id": "cobb",     "name": "CobbLinc",     "route_count": 0, "stop_count": 0, "route_miles": 286,  "avg_weekday_boardings": 9100},
        {"id": "gwinnett", "name": "Ride Gwinnett","route_count": 0, "stop_count": 0, "route_miles": 312,  "avg_weekday_boardings": 6700},
        {"id": "xpress",   "name": "Xpress",       "route_count": 0, "stop_count": 0, "route_miles": 528,  "avg_weekday_boardings": 4200},
    ],
    "frequency_by_income_quartile": [],
    "frequency_by_minority_quartile": [],
    "rail_stations": [],
}

json.dump(PLACEHOLDER, sys.stdout, indent=2)
