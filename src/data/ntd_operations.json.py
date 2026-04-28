#!/usr/bin/env python3
"""
NTD data loader — Metro Atlanta Transit Equity Tracker

Source: FTA National Transit Database via data.transportation.gov (Socrata API)
Datasets:
  npsm-38gk  Service Data and Operating Expenses by Mode (Time Series 2.1)
  9ivb-8ae9  Major Safety Events (incident-level)

Agencies:
  40022  MARTA
  40078  CobbLinc (Cobb County DOT Authority)
  40138  Ride Gwinnett (Gwinnett County Board of Commissioners)
  40135  GRTA Xpress [FY2015–FY2017 only; GRTA ceased reporting after FY2017]
  42000  ATL Xpress  [FY2021–FY2024; ATL took over Xpress service July 2020]

Outputs JSON to stdout for Observable Framework FileAttachment.
Logs progress to stderr.
Caches raw API responses to src/data/cache/ntd-raw/ (gitignored).
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request as _urllib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests  # kept for future MARTA scraper (beautifulsoup4 companion)


# ── Configuration ─────────────────────────────────────────────────────────────

YEAR_START = 2015
YEAR_END   = 2024
FETCH_LIMIT = 50_000
REQUEST_DELAY = 1.0  # seconds between live HTTP requests

BASE_URL       = "https://data.transportation.gov/resource"
SERVICE_DATASET = "npsm-38gk"
SAFETY_DATASET  = "9ivb-8ae9"

USER_AGENT = (
    "metro-atlanta-transit-equity-tracker/1.0 "
    "(academic portfolio project; github.com)"
)

# Three agencies with single NTD IDs across the full date range
AGENCIES = [
    {
        "ntd_id": "40022", "id": "marta",
        "short_name": "MARTA",
        "name": "Metropolitan Atlanta Rapid Transit Authority",
        "city": "Atlanta", "state": "GA",
    },
    {
        "ntd_id": "40078", "id": "cobb",
        "short_name": "CobbLinc",
        "name": "Cobb County Department of Transportation Authority",
        "city": "Marietta", "state": "GA",
    },
    {
        "ntd_id": "40138", "id": "gwinnett",
        "short_name": "Ride Gwinnett",
        "name": "Gwinnett County Board of Commissioners",
        "city": "Lawrenceville", "state": "GA",
    },
]

# Xpress commuter service spans two NTD entities due to the GRTA → ATL transition
XPRESS_GRTA_ID = "40135"   # Georgia Regional Transportation Authority (FY2015–FY2017)
XPRESS_ATL_ID  = "42000"   # Atlanta-Region Transit Link Authority (FY2021–FY2024)
XPRESS_TRANSITION_NOTE = (
    "Transition period: GRTA's transit operations transferred to the "
    "Atlanta-region Transit Link Authority (the ATL) in July 2020. "
    "NTD reporting under the new entity began FY2021."
)

# All NTD mode codes that may appear in the data (self-documenting reference)
MODE_CODES = {
    "AR": "Alaska Railroad",
    "CB": "Commuter Bus",
    "CR": "Commuter Rail",
    "DR": "Demand Response",
    "FB": "Ferryboat",
    "HR": "Heavy Rail",
    "IP": "Inclined Plane",
    "JT": "Jitney",
    "LR": "Light Rail",
    "MB": "Motor Bus",
    "MG": "Monorail / Automated Guideway",
    "OR": "Other Rail",
    "PB": "Publico",
    "RB": "Bus Rapid Transit",
    "SR": "Streetcar Rail",
    "TB": "Trolleybus",
    "TR": "Aerial Tramway",
    "VP": "Vanpool",
    "YR": "Hybrid Rail",
}

# NTD 'field' column value → output JSON key
SERVICE_FIELDS = {
    "Unlinked Passenger Trips":             "unlinked_passenger_trips",
    "Vehicle Revenue Miles":                "vehicle_revenue_miles",
    "Vehicle Revenue Hours":                "vehicle_revenue_hours",
    "Passenger Miles Traveled":             "passenger_miles",
    "Operating Expenses":                   "operating_expenses_usd",
    "Fares":                                "fares_usd",
    "Vehicles Operated in Maximum Service": "voms",
}


# ── Caching ───────────────────────────────────────────────────────────────────

def _cache_dir() -> Path:
    d = Path(__file__).parent / "cache" / "ntd-raw"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _socrata_url(dataset: str, **kwargs) -> str:
    """
    Build a Socrata SoQL URL.

    requests.get(params=dict) runs the URL through requote_uri(), which
    encodes characters like > and < that must stay literal in SoQL WHERE
    expressions. urllib.request does not re-encode URLs, so we build the
    query string here and pass the full URL to _raw_get().

    Characters kept unencoded: SoQL operators (=, >=, <=, !=), grouping
    parens, string-literal quotes, spaces, and comma-separated order cols.
    """
    SAFE = "='()<>!,*"  # spaces encode to %20; everything else SoQL needs stays literal
    qs = "&".join(f"${k}={quote(str(v), safe=SAFE)}" for k, v in kwargs.items())
    return f"{BASE_URL}/{dataset}.json?{qs}"


def _raw_get(url: str) -> list:
    """
    HTTP GET via urllib.request (stdlib). Does NOT re-encode the URL.
    requests.Session.get() rewrites URLs through prepare_url / requote_uri,
    which encodes > as %3E and breaks Socrata SoQL comparisons.
    """
    req = _urllib.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        with _urllib.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from Socrata: {body[:800]}") from exc


def cached_get(url: str, key: str) -> list:
    """File-cached wrapper around _raw_get. Key identifies the cache file."""
    path = _cache_dir() / f"{key}.json"
    if path.exists():
        print(f"[ntd] cache  {key}", file=sys.stderr)
        return json.loads(path.read_text(encoding="utf-8"))
    print(f"[ntd] fetch  {url}", file=sys.stderr)
    time.sleep(REQUEST_DELAY)
    data = _raw_get(url)
    path.write_text(json.dumps(data), encoding="utf-8")
    print(f"[ntd]        → {len(data)} rows cached to {path.name}", file=sys.stderr)
    return data


# ── API calls ─────────────────────────────────────────────────────────────────

def fetch_service(ntd_ids: list) -> list:
    """Pull service + expense rows for all agencies from npsm-38gk."""
    id_filter = " OR ".join(f"ntd_id='{nid}'" for nid in ntd_ids)
    url = _socrata_url(
        SERVICE_DATASET,
        where=f"({id_filter}) AND report_year >= '{YEAR_START}'",
        limit=FETCH_LIMIT,
        order="ntd_id,report_year,mode",
    )
    cache_key = f"service_{'_'.join(ntd_ids)}_{YEAR_START}_{YEAR_END}"
    rows = cached_get(url, cache_key)
    if len(rows) >= FETCH_LIMIT:
        print(f"[ntd] WARNING: service rows hit limit {FETCH_LIMIT}; data may be truncated", file=sys.stderr)
    return rows


def fetch_safety(ntd_ids: list) -> list:
    """Pull safety event rows for all agencies from 9ivb-8ae9. Non-fatal on failure."""
    id_filter = " OR ".join(f"_5_digit_ntd_id='{nid}'" for nid in ntd_ids)
    url = _socrata_url(SAFETY_DATASET, where=f"({id_filter})", limit=FETCH_LIMIT)
    cache_key = f"safety_{'_'.join(ntd_ids)}"
    try:
        rows = cached_get(url, cache_key)
        if len(rows) >= FETCH_LIMIT:
            print(f"[ntd] WARNING: safety rows hit limit {FETCH_LIMIT}", file=sys.stderr)
        return rows
    except Exception as exc:
        print(f"[ntd] WARNING: safety fetch failed ({exc}); safety metrics will be null", file=sys.stderr)
        return []


# ── Data processing ───────────────────────────────────────────────────────────

def pivot_service(rows: list) -> dict:
    """
    Long format → nested dict: {ntd_id: {year: {mode: {field_key: float}}}}.
    Sums across type_of_service (DO + PT) within each mode so each mode
    has a single set of totals regardless of operating arrangement.
    """
    out: dict = {}
    for row in rows:
        field = row.get("field", "")
        if field not in SERVICE_FIELDS:
            continue
        try:
            val = float(row["value"])
        except (KeyError, TypeError, ValueError):
            continue
        nid  = row["ntd_id"]
        yr   = int(row["report_year"])
        mode = row["mode"]
        key  = SERVICE_FIELDS[field]
        bucket = out.setdefault(nid, {}).setdefault(yr, {}).setdefault(mode, {})
        bucket[key] = bucket.get(key, 0.0) + val
    return out


def _clean_mode_metrics(metrics: dict) -> dict:
    """Round floats and replace zeros with None (zero means unreported, not zero service)."""
    return {k: (int(round(v)) if v > 0 else None) for k, v in metrics.items()}


def _compute_totals(by_mode: dict) -> dict:
    """
    Sum all modes together. VOMS (vehicles operated in maximum service) is
    excluded from the agency-level sum because it is not additive across modes.
    """
    totals: dict = {}
    for field_key in SERVICE_FIELDS.values():
        if field_key == "voms":
            continue
        agg = None
        for mode_data in by_mode.values():
            v = mode_data.get(field_key)
            if v is not None:
                agg = (agg or 0) + v
        totals[field_key] = agg
    return totals


def aggregate_safety(rows: list, ntd_ids: set) -> dict:
    """
    Aggregate incident-level safety rows by agency and year.
    Returns {ntd_id: {year: {collisions, fatalities, injuries}}}.
    Collision count = number of events whose event_type_group contains 'collision'.
    """
    out: dict = {}
    for row in rows:
        nid = row.get("_5_digit_ntd_id", "")
        if nid not in ntd_ids:
            continue
        try:
            # Primary: 'year' field; fallback: parse incident_date
            yr = int(row.get("year") or str(row.get("incident_date", ""))[:4])
        except (ValueError, TypeError):
            continue

        bucket = out.setdefault(nid, {}).setdefault(yr, {
            "collisions": 0, "fatalities": 0, "injuries": 0,
        })
        if "collision" in (row.get("event_type_group") or "").lower():
            bucket["collisions"] += 1
        try:
            bucket["fatalities"] += int(row.get("total_fatalities") or 0)
            bucket["injuries"]   += int(row.get("total_injuries")   or 0)
        except (ValueError, TypeError):
            pass
    return out


def build_year_entry(ntd_id: str, year: int, pivoted: dict, safety_agg: dict) -> dict:
    """Build one fiscal-year record for a single NTD ID."""
    year_data = pivoted.get(ntd_id, {}).get(year)
    if not year_data:
        return {
            "fiscal_year": year,
            "by_mode": None,
            "totals": None,
            "data_note": f"No NTD data reported for FY{year}",
        }
    by_mode = {mode: _clean_mode_metrics(metrics) for mode, metrics in year_data.items()}
    totals  = _compute_totals(by_mode)
    s = safety_agg.get(ntd_id, {}).get(year)
    if s:
        totals["collisions_total"] = s["collisions"]
        totals["fatalities_total"] = s["fatalities"]
        totals["injuries_total"]   = s["injuries"]
    return {"fiscal_year": year, "by_mode": by_mode, "totals": totals}


def build_agency_annual(agency: dict, pivoted: dict, safety_agg: dict, years: range) -> list:
    """Build the annual_data list for a single-ID agency."""
    return [build_year_entry(agency["ntd_id"], yr, pivoted, safety_agg) for yr in years]


def build_xpress_annual(pivoted: dict, safety_agg: dict, years: range) -> list:
    """
    Build the annual_data list for Xpress, stitching together GRTA (FY2015–FY2017)
    and ATL (FY2021–FY2024) records with explicit gap entries for FY2018–FY2020.
    """
    annual = []
    for yr in years:
        if YEAR_START <= yr <= 2017:
            entry = build_year_entry(XPRESS_GRTA_ID, yr, pivoted, safety_agg)
            entry["ntd_id_used"] = XPRESS_GRTA_ID
        elif 2018 <= yr <= 2020:
            entry = {
                "fiscal_year": yr,
                "by_mode": None,
                "totals": None,
                "data_note": XPRESS_TRANSITION_NOTE,
            }
        elif 2021 <= yr <= YEAR_END:
            entry = build_year_entry(XPRESS_ATL_ID, yr, pivoted, safety_agg)
            entry["ntd_id_used"] = XPRESS_ATL_ID
        else:
            entry = {"fiscal_year": yr, "by_mode": None, "totals": None}
        annual.append(entry)
    return annual


# ── Output assembly ───────────────────────────────────────────────────────────

def build_coverage_summary(agency_entries: list) -> dict:
    all_years: set = set()
    gaps = []
    for entry in agency_entries:
        annual = entry.get("annual_data", [])
        for r in annual:
            all_years.add(r["fiscal_year"])
        gap_years = [r["fiscal_year"] for r in annual if r.get("totals") is None]
        if gap_years:
            gaps.append({
                "agency": entry.get("short_name", "?"),
                "years":  gap_years,
                "reason": entry.get("_gap_reason", "No NTD data reported"),
            })
    yr_str = f"FY{min(all_years)}–FY{max(all_years)}" if all_years else "unknown"
    return {"agencies": len(agency_entries), "fiscal_years": yr_str, "gaps": gaps}


# ── Validation ────────────────────────────────────────────────────────────────

def validate(agencies: list):
    print("[ntd] === VALIDATION ===", file=sys.stderr)
    for entry in agencies:
        name   = entry.get("short_name", "?")
        annual = entry.get("annual_data", [])
        n_data = sum(1 for r in annual if r.get("totals") is not None)
        n_gap  = len(annual) - n_data
        print(f"[ntd]   {name}: {n_data}/{len(annual)} years with data"
              + (f"  ({n_gap} gaps)" if n_gap else ""), file=sys.stderr)

        for row in annual:
            if not row.get("totals"):
                continue
            t    = row["totals"]
            yr   = row["fiscal_year"]
            upt  = t.get("unlinked_passenger_trips")
            vrm  = t.get("vehicle_revenue_miles")
            opex = t.get("operating_expenses_usd")

            if upt is not None and upt < 0:
                print(f"[ntd]   WARN  {name} FY{yr}: negative UPT ({upt})", file=sys.stderr)
            if upt and vrm and upt / vrm > 100:
                print(f"[ntd]   WARN  {name} FY{yr}: implausible UPT/VRM ratio {upt/vrm:.1f}", file=sys.stderr)
            if upt and opex and opex / upt > 500:
                print(f"[ntd]   WARN  {name} FY{yr}: high cost-per-trip ${opex/upt:.2f}", file=sys.stderr)


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    print("[ntd] Starting NTD data loader", file=sys.stderr)
    fetched_at = datetime.now(timezone.utc).isoformat()

    all_ids = [a["ntd_id"] for a in AGENCIES] + [XPRESS_GRTA_ID, XPRESS_ATL_ID]
    years   = range(YEAR_START, YEAR_END + 1)

    # ── Fetch ──────────────────────────────────────────────────────────────────
    service_rows = fetch_service(all_ids)
    safety_rows  = fetch_safety(all_ids)
    print(f"[ntd] {len(service_rows)} service rows, {len(safety_rows)} safety events", file=sys.stderr)

    # ── Process ────────────────────────────────────────────────────────────────
    pivoted     = pivot_service(service_rows)
    safety_agg  = aggregate_safety(safety_rows, set(all_ids))

    # ── Build agency entries ───────────────────────────────────────────────────
    agency_entries = []

    for agency in AGENCIES:
        annual = build_agency_annual(agency, pivoted, safety_agg, years)
        agency_entries.append({
            "ntd_id":      agency["ntd_id"],
            "id":          agency["id"],
            "short_name":  agency["short_name"],
            "name":        agency["name"],
            "city":        agency["city"],
            "state":       agency["state"],
            "annual_data": annual,
        })

    xpress_annual = build_xpress_annual(pivoted, safety_agg, years)
    agency_entries.append({
        "ntd_ids":         [XPRESS_GRTA_ID, XPRESS_ATL_ID],
        "id":              "xpress",
        "short_name":      "Xpress",
        "name":            "ATL Xpress (formerly GRTA Xpress)",
        "city":            "Atlanta",
        "state":           "GA",
        "transition_note": XPRESS_TRANSITION_NOTE,
        "annual_data":     xpress_annual,
        # _gap_reason is stripped from output; used only for coverage_summary
        "_gap_reason":     "NTD reporting gap during GRTA→ATL transition (FY2018–FY2020)",
    })

    # ── Assemble and validate output ───────────────────────────────────────────
    coverage = build_coverage_summary(agency_entries)
    validate(agency_entries)

    output = {
        "fetched_at": fetched_at,
        "source":     "FTA National Transit Database",
        "datasets": {
            "service_expenses": f"https://data.transportation.gov/d/{SERVICE_DATASET}",
            "safety_events":    f"https://data.transportation.gov/d/{SAFETY_DATASET}",
        },
        "mode_codes":       MODE_CODES,
        "coverage_summary": coverage,
        "agencies": [
            {k: v for k, v in e.items() if not k.startswith("_")}
            for e in agency_entries
        ],
    }

    print("[ntd] Writing JSON output ...", file=sys.stderr)
    json.dump(output, sys.stdout, indent=2)
    print(
        f"\n[ntd] Done. {len(service_rows)} service rows, {len(safety_rows)} safety events.",
        file=sys.stderr,
    )


main()
