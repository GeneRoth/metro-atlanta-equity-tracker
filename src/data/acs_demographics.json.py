"""
Data loader: U.S. Census ACS 5-year estimates — tract-level demographics

Source: U.S. Census Bureau American Community Survey
  - Vintage: 2019–2023 5-year estimates (most recent available as of Q1 2026)
  - Geography: census tracts within Fulton, DeKalb, Clayton, Cobb, Gwinnett,
    Henry, Rockdale, Douglas, Cherokee, Forsyth, Hall, Barrow, Newton counties
    (13-county metro Atlanta CMSA, consistent with GRTA Xpress service area)

Recommended package: cenpy (wraps Census API), or requests + Census API directly.
  Census API key: set CENSUS_API_KEY environment variable (register free at api.census.gov)

Variables to pull per tract:
  - B01003_001E: total population
  - B02001_003E: Black/African-American alone
  - B03002_012E: Hispanic or Latino (any race)
  - B02011_001E: Asian alone
  - B16004_001E + B16004_*: language spoken at home / English proficiency (for LEP calc)
  - B17001_002E: population below poverty line
  - B17001_001E: population for whom poverty status is determined
  - B19013_001E: median household income

Fetch approach (Phase 2):
  1. Pull all tracts for the 13 counties via Census API
  2. Calculate derived fields: pct_minority, pct_lep, pct_poverty
  3. Assign income quartiles region-wide (ranked by median HH income)
  4. Assign minority-share quartiles region-wide
  5. Return one record per tract with centroid (lat/lon) for map positioning

Output JSON schema:
{
  "vintage": "2019-2023",
  "fetched_at": "ISO-8601 timestamp",
  "tracts": [
    {
      "geoid": "11-digit FIPS (state+county+tract)",
      "county_fips": "string",
      "county_name": "string",
      "population": number,
      "pct_minority": number,   // 0.0–1.0
      "pct_lep": number,        // 0.0–1.0
      "pct_poverty": number,    // 0.0–1.0
      "median_hh_income": number | null,
      "income_quartile": 1 | 2 | 3 | 4,    // 1 = lowest
      "minority_quartile": 1 | 2 | 3 | 4,  // 1 = lowest share
      "centroid_lat": number,
      "centroid_lon": number
    }
  ],
  "region_summary": {
    "total_tracts": number,
    "total_population": number,
    "pct_minority_median": number,
    "pct_lep_median": number,
    "pct_poverty_median": number
  }
}

NOTE: Phase 1 — this loader is a stub. Outputs placeholder with schema comment only.
Replace with live Census API pull in Phase 2.
"""

import json
import sys
from datetime import datetime, timezone

PLACEHOLDER = {
    "vintage": "2019-2023",
    "fetched_at": datetime.now(timezone.utc).isoformat(),
    "note": "PLACEHOLDER — no live Census API calls in Phase 1. Implement in Phase 2 using cenpy or requests + Census API key.",
    "tracts": [],
    "region_summary": {
        "total_tracts": 0,
        "total_population": 0,
        "pct_minority_median": None,
        "pct_lep_median": None,
        "pct_poverty_median": None,
    },
}

json.dump(PLACEHOLDER, sys.stdout, indent=2)
