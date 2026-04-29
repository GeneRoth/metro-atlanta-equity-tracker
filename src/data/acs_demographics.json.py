"""
Census ACS 5-year tract-level demographic loader.
Observable Framework data loader — writes JSON to stdout.

Source: ACS 5-year estimates, 2020-2024 vintage (December 2024 release)
Coverage: 10-county metro Atlanta spanning MARTA, CobbLinc, Ride Gwinnett,
          and Xpress service areas

Optional env: CENSUS_API_KEY — improves rate-limit reliability.
  Register free at https://api.census.gov/data/key_signup.html
  Set in .env or export before running.

Cache: src/data/cache/census-acs-raw/<county>.json (gitignored)
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

# ── Configuration ──────────────────────────────────────────────────────────────

API_BASE  = "https://api.census.gov/data/2024/acs/acs5"
CACHE_DIR = Path(__file__).parent / "cache" / "census-acs-raw"
STATE     = "13"  # Georgia

USER_AGENT = (
    "metro-atlanta-equity-tracker/1.0 "
    "(transit equity research; public data loader)"
)

COUNTIES = [
    {"fips": "121", "name": "Fulton",   "operator": "MARTA"},
    {"fips": "089", "name": "DeKalb",   "operator": "MARTA"},
    {"fips": "063", "name": "Clayton",  "operator": "MARTA"},
    {"fips": "067", "name": "Cobb",     "operator": "CobbLinc"},
    {"fips": "135", "name": "Gwinnett", "operator": "Ride Gwinnett"},
    {"fips": "057", "name": "Cherokee", "operator": "Xpress"},
    {"fips": "117", "name": "Forsyth",  "operator": "Xpress"},
    {"fips": "151", "name": "Henry",    "operator": "Xpress"},
    {"fips": "247", "name": "Rockdale", "operator": "Xpress"},
    {"fips": "097", "name": "Douglas",  "operator": "Xpress"},
]

# ── ACS variables ──────────────────────────────────────────────────────────────

POP_VAR   = "B01003_001E"                    # total population

RACE_VARS = ["B03002_001E", "B03002_003E"]   # [total, white-alone-non-Hispanic]
# minority_share = 1 - (B03002_003E / B03002_001E)

LEP_DENOM = "B16005_001E"                    # population 5+
LEP_VARS  = [
    # Native-born: speak English "well", "not well", + "not at all"
    "B16005_006E", "B16005_007E", "B16005_008E",   # Spanish
    "B16005_011E", "B16005_012E", "B16005_013E",   # Other Indo-European
    "B16005_016E", "B16005_017E", "B16005_018E",   # Asian/Pacific Island
    "B16005_021E", "B16005_022E", "B16005_023E",   # Other languages
    # Foreign-born: speak English "well", "not well", + "not at all"
    "B16005_028E", "B16005_029E", "B16005_030E",   # Spanish
    "B16005_033E", "B16005_034E", "B16005_035E",   # Other Indo-European
    "B16005_038E", "B16005_039E", "B16005_040E",   # Asian/Pacific Island
    "B16005_043E", "B16005_044E", "B16005_045E",   # Other languages
]
# lep_share = sum(LEP_VARS) / B16005_001E

POV_VARS  = ["B17001_001E", "B17001_002E"]   # [poverty universe, below poverty]
# poverty_share = B17001_002E / B17001_001E

INC_VAR   = "B19013_001E"                    # median household income

ALL_VARS = [POP_VAR] + RACE_VARS + [LEP_DENOM] + LEP_VARS + POV_VARS + [INC_VAR]

SUPPRESSED = -666666666  # Census sentinel for suppressed/unavailable cells


def log(msg):
    print(f"[census_acs] {msg}", file=sys.stderr)


# ── HTTP ───────────────────────────────────────────────────────────────────────

def make_session():
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    return s


def get_county_raw(session, county_fips, county_name):
    cached = CACHE_DIR / f"{county_name.lower()}.json"
    if cached.exists():
        log(f"  cache hit: {county_name}")
        return json.loads(cached.read_text(encoding="utf-8"))

    api_key = os.environ.get("CENSUS_API_KEY", "")
    params = {
        "get": ",".join(ALL_VARS),
        "for": "tract:*",
        "in":  f"state:{STATE} county:{county_fips}",
    }
    if api_key:
        params["key"] = api_key

    log(f"  fetching: {county_name} (FIPS {county_fips})")
    resp = session.get(API_BASE, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached.write_text(json.dumps(data), encoding="utf-8")
    return data


# ── Value helpers ──────────────────────────────────────────────────────────────

def to_int(v):
    """Census API returns all values as strings. Coerce; suppress → None."""
    try:
        n = int(v)
        return None if n == SUPPRESSED else n
    except (TypeError, ValueError):
        return None


def safe_share(numerator, denominator):
    """Divide, returning None on missing data or zero denominator. Clamp [0,1]."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return max(0.0, min(1.0, numerator / denominator))


# ── Row processor ──────────────────────────────────────────────────────────────

def process_row(row_dict, county_name):
    state   = row_dict["state"]
    county  = row_dict["county"]
    tract   = row_dict["tract"]
    geoid   = state + county + tract

    total_pop = to_int(row_dict[POP_VAR])

    # Minority share
    race_total = to_int(row_dict["B03002_001E"])
    white_nh   = to_int(row_dict["B03002_003E"])
    minority_n = (race_total - white_nh) if (race_total is not None and white_nh is not None) else None
    minority_share = safe_share(minority_n, race_total)

    # LEP share — sum across all 24 nativity×language sub-cells
    lep_denom  = to_int(row_dict[LEP_DENOM])
    lep_parts  = [to_int(row_dict[v]) for v in LEP_VARS]
    if lep_denom is None:
        lep_n = None
    else:
        # Sum available parts; suppressed sub-cells treated as 0 (conservative undercount)
        lep_n = sum(p for p in lep_parts if p is not None)
    lep_share = safe_share(lep_n, lep_denom)

    # Poverty share
    pov_universe = to_int(row_dict["B17001_001E"])
    pov_below    = to_int(row_dict["B17001_002E"])
    poverty_share = safe_share(pov_below, pov_universe)

    # Median HH income — Census uses negative codes for special values; treat as null
    inc_raw = to_int(row_dict[INC_VAR])
    median_income = inc_raw if (inc_raw is not None and inc_raw > 0) else None

    return {
        "geoid":                       geoid,
        "state_fips":                  state,
        "county_fips":                 county,
        "tract_code":                  tract,
        "county_name":                 county_name,
        "total_population":            total_pop,
        "minority_share":              minority_share,
        "lep_share":                   lep_share,
        "poverty_share":               poverty_share,
        "median_household_income_usd": median_income,
    }


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    session   = make_session()
    all_tracts = []
    failed_counties = []

    if not os.environ.get("CENSUS_API_KEY"):
        log("CENSUS_API_KEY not set — proceeding without key (rate limits may apply)")

    for county in COUNTIES:
        fips = county["fips"]
        name = county["name"]
        log(f"county: {name} ({fips})")
        try:
            raw = get_county_raw(session, fips, name)
        except Exception as exc:
            log(f"  ERROR {name}: {exc}")
            failed_counties.append({"county": name, "error": str(exc)[:200]})
            continue

        headers = raw[0]
        rows    = raw[1:]
        for row in rows:
            all_tracts.append(process_row(dict(zip(headers, row)), name))
        log(f"  {len(rows)} tracts")

    # Validation
    n         = len(all_tracts)
    total_pop = sum(t["total_population"] or 0 for t in all_tracts)
    log(f"validation: {n} tracts, population {total_pop:,}")

    if n < 800:
        log(f"WARNING: {n} tracts is below expected >800 for 10-county metro Atlanta")
    if not (4_000_000 <= total_pop <= 9_000_000):
        log(f"WARNING: population {total_pop:,} outside expected range 4M-9M")

    null_counts = {
        "minority_share": sum(1 for t in all_tracts if t["minority_share"] is None),
        "lep_share":      sum(1 for t in all_tracts if t["lep_share"] is None),
        "poverty_share":  sum(1 for t in all_tracts if t["poverty_share"] is None),
        "income":         sum(1 for t in all_tracts if t["median_household_income_usd"] is None),
    }
    log(f"null counts: {null_counts}")

    bad = [
        t["geoid"] for t in all_tracts
        if any(
            s is not None and not (0.0 <= s <= 1.0)
            for s in [t["minority_share"], t["lep_share"], t["poverty_share"]]
        )
    ]
    if bad:
        log(f"WARNING: {len(bad)} tracts with shares outside [0,1]: {bad[:5]}")
    else:
        log("share range check: all shares within [0,1]")

    output = {
        "fetched_at":       datetime.now(timezone.utc).isoformat(),
        "source":           "U.S. Census Bureau, ACS 5-year estimates 2020–2024",
        "api_endpoint":     API_BASE,
        "geographic_scope": (
            "Metro Atlanta — 10 counties spanning MARTA, CobbLinc, "
            "Ride Gwinnett, and Xpress service areas"
        ),
        "lep_methodology": (
            "Speaks English less than 'very well' — includes 'well', 'not well', and 'not at all' "
            "proficiency categories. 24 source variables from B16005, summed across native-born and "
            "foreign-born populations and all four language groups. Aligns with the common Title VI "
            "LEP standard of persons who speak English less than 'very well.'"
        ),
        "tract_count": n,
        "tracts":      all_tracts,
    }

    json.dump(output, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
