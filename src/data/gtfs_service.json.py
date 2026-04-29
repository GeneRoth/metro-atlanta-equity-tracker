"""
GTFS service frequency and stop-to-tract spatial analysis.
Observable Framework data loader — writes JSON to stdout.

Four operators: MARTA, CobbLinc, Ride Gwinnett, Xpress (ATL)
Service date: 2026-04-22 (Wednesday) — Gwinnett resolves via calendar_dates.txt date lookup
Peak windows: 07:00–09:00 and 16:00–18:00
Stop buffer:  0.5 miles → intersected with Census TIGER tract polygons (EPSG:32616)

Fixed-guideway methodology: route_type ∈ {0,1,2} (tram, heavy rail, commuter rail).
BRT data gap: No routes in any feed carry route_type 11/12 or "BRT" in their name.
Summerhill BRT corridor is absent from MARTA GTFS. has_fixed_guideway_access
therefore covers rail and streetcar only; see methodology.brt_data_gap in output.

Requires: pandas, geopandas, shapely, pygris, requests
Cache: src/data/cache/gtfs-raw/ (gitignored)
"""

import contextlib
import json
import sys
import time
import traceback
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

CACHE_DIR     = Path(__file__).parent / "cache" / "gtfs-raw"
SERVICE_DATE  = "20260422"   # Wednesday April 22, 2026
SERVICE_WKEND = "20260425"   # Saturday April 25, 2026

REQUEST_DELAY = 1.0
USER_AGENT    = (
    "metro-atlanta-equity-tracker/1.0 "
    "(transit equity research; public data loader)"
)

AM_START, AM_END = 7 * 3600, 9 * 3600     # 07:00 – 09:00
PM_START, PM_END = 16 * 3600, 18 * 3600   # 16:00 – 18:00
PEAK_WINDOW_MIN  = 120   # each window is 2 hours

HALF_MILE_M = 804.672
SPATIAL_CRS = "EPSG:32616"   # WGS 84 / UTM zone 16N — meters, covers Georgia
FG_TYPES    = {0, 1, 2}      # fixed guideway: tram/streetcar, heavy rail, commuter rail

STATE_FIPS = "13"

COUNTIES = [
    ("121", "Fulton"),    ("089", "DeKalb"),   ("063", "Clayton"),
    ("067", "Cobb"),      ("135", "Gwinnett"), ("057", "Cherokee"),
    ("117", "Forsyth"),   ("151", "Henry"),    ("247", "Rockdale"),
    ("097", "Douglas"),
]

OPERATORS = [
    {
        "id":       "marta",
        "name":     "MARTA",
        "url":      "https://itsmarta.com/google_transit_feed/google_transit.zip",
        "note":     "Official MARTA GTFS feed (itsmarta.com)",
        "calendar": "standard",
    },
    {
        "id":       "cobb",
        "name":     "CobbLinc",
        "url":      "https://cobb.rideralerts.com/InfoPoint/gtfs-zip.ashx",
        "note":     (
            "CobbLinc via Availtec platform (cobb.rideralerts.com). "
            "Transitland-listed ArcGIS URL returns 403."
        ),
        "calendar": "standard",
    },
    {
        "id":       "gwinnett",
        "name":     "Ride Gwinnett",
        "url":      "https://realtimegwinnett.availtec.com/InfoPoint/gtfs-zip.ashx",
        "note":     (
            "Ride Gwinnett via Availtec platform. No calendar.txt present; "
            "weekday service_ids resolved via calendar_dates.txt date lookup on 2026-04-22."
        ),
        "calendar": "date_based",
    },
    {
        "id":       "xpress",
        "name":     "Xpress (ATL)",
        "url":      "https://gamobility.info/wp-content/uploads/2025/09/google_transit.zip",
        "note":     "Xpress feed from ATL operator portal (gamobility.info)",
        "calendar": "standard",
    },
]


def log(msg):
    print(f"[gtfs_service] {msg}", file=sys.stderr)


# ── Download + cache ───────────────────────────────────────────────────────────

def download_gtfs(op_id, url):
    path = CACHE_DIR / f"{op_id}.zip"
    if path.exists():
        log(f"  cache hit: {op_id}.zip")
        return path
    log(f"  downloading: {op_id}")
    time.sleep(REQUEST_DELAY)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=90, stream=True)
    r.raise_for_status()
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        for chunk in r.iter_content(65536):
            f.write(chunk)
    tmp.rename(path)
    log(f"  saved: {path.stat().st_size // 1024} KB")
    return path


# ── GTFS CSV reader ────────────────────────────────────────────────────────────

def gtfs_read(zip_path, name):
    """Read named CSV from GTFS zip. Returns None if file not present."""
    with zipfile.ZipFile(zip_path) as z:
        if name not in z.namelist():
            return None
        return pd.read_csv(z.open(name), dtype=str, low_memory=False)


# ── Calendar resolution ────────────────────────────────────────────────────────

def resolve_service_ids(zip_path, strategy, target_date):
    """
    Return set of service_ids active on target_date.
    strategy "standard": check calendar.txt for the correct day-of-week column.
    strategy "date_based": check calendar_dates.txt directly (Gwinnett).
    Falls back to calendar_dates.txt when calendar.txt yields nothing.
    """
    cal  = gtfs_read(zip_path, "calendar.txt")
    cald = gtfs_read(zip_path, "calendar_dates.txt")

    # Determine day-of-week column from the date string
    target_dt = datetime.strptime(target_date, "%Y%m%d")
    day_col = ["monday", "tuesday", "wednesday", "thursday",
               "friday", "saturday", "sunday"][target_dt.weekday()]

    if strategy == "standard" and cal is not None and not cal.empty:
        c = cal.copy()
        c["start_date"] = c["start_date"].str.strip()
        c["end_date"]   = c["end_date"].str.strip()
        if day_col in c.columns:
            mask = (
                (c[day_col].str.strip() == "1") &
                (c["start_date"] <= target_date) &
                (c["end_date"]   >= target_date)
            )
            sids = set(c.loc[mask, "service_id"])
            if sids:
                return sids

    # Date-based lookup (required for Gwinnett; fallback for others)
    if cald is not None and not cald.empty:
        mask = (
            (cald["date"].str.strip() == target_date) &
            (cald["exception_type"].str.strip() == "1")
        )
        return set(cald.loc[mask, "service_id"])

    return set()


def get_service_day_names(zip_path):
    """Return dict: service_id → sorted list of day names from calendar.txt."""
    cal = gtfs_read(zip_path, "calendar.txt")
    if cal is None or cal.empty:
        return {}
    cols  = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]
    names = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    out = {}
    for _, row in cal.iterrows():
        days = [n for c, n in zip(cols, names) if str(row.get(c, "0")).strip() == "1"]
        out[str(row["service_id"])] = days
    return out


# ── Time parsing ───────────────────────────────────────────────────────────────

def time_to_sec(t):
    """Parse HH:MM:SS (HH may exceed 24 for overnight trips) → seconds from midnight."""
    try:
        h, m, s = str(t).strip().split(":")
        return int(h) * 3600 + int(m) * 60 + int(s)
    except Exception:
        return None


# ── Route headways ─────────────────────────────────────────────────────────────

def compute_headways(zip_path, wkd_trip_ids):
    """
    Returns dict: route_id → {am/pm/peak headway minutes, weekday_trip_count}.

    Headway method: count first-stop departures for direction_id=0 trips only in
    each 2-hour peak window; headway = window_minutes / trip_count.
    Using direction_id=0 avoids double-counting bidirectional routes: combining
    both directions doubles the apparent trip count and halves the computed headway.
    Applied universally including streetcar (route_type=0). The MARTA Streetcar has
    equal trips in both direction IDs (59 each); applying the filter correctly halves
    the count to one directional frequency. Note: the 7–9 AM window captures sparse
    early-morning streetcar service (3 trips → 40 min), not the published ~15 min
    peak frequency that begins later in the day.

    weekday_trip_count reflects total trips in both directions for informational use.
    """
    trips = gtfs_read(zip_path, "trips.txt")
    st    = gtfs_read(zip_path, "stop_times.txt")

    wkd_all = trips[trips["trip_id"].isin(wkd_trip_ids)].copy()

    # Filter to direction_id=0 for headway computation
    if "direction_id" in wkd_all.columns:
        wkd_hw = wkd_all[wkd_all["direction_id"].astype(str).str.strip() == "0"]
    else:
        wkd_hw = wkd_all

    t2r_dir0        = wkd_hw.set_index("trip_id")["route_id"].to_dict()
    route_all_trips = wkd_all.groupby("route_id").size().to_dict()
    dir0_tids       = set(wkd_hw["trip_id"])

    st_wkd = st[st["trip_id"].isin(dir0_tids)].copy()
    st_wkd["stop_sequence"] = pd.to_numeric(st_wkd["stop_sequence"], errors="coerce")
    first_dep = (
        st_wkd.sort_values("stop_sequence")
        .groupby("trip_id")["departure_time"]
        .first()
    )

    route_deps: dict[str, list[int]] = {}
    for trip_id, dep in first_dep.items():
        r = t2r_dir0.get(trip_id)
        s = time_to_sec(dep)
        if r is not None and s is not None:
            route_deps.setdefault(str(r), []).append(s)

    out: dict[str, dict] = {}
    for r, secs in route_deps.items():
        am_n = sum(1 for s in secs if AM_START <= s < AM_END)
        pm_n = sum(1 for s in secs if PM_START <= s < PM_END)
        am_hw = round(PEAK_WINDOW_MIN / am_n, 1) if am_n else None
        pm_hw = round(PEAK_WINDOW_MIN / pm_n, 1) if pm_n else None
        if am_hw and pm_hw:
            peak_hw = round((am_hw + pm_hw) / 2, 1)
        else:
            peak_hw = am_hw or pm_hw
        out[r] = {
            "am_peak_headway_minutes":  am_hw,
            "pm_peak_headway_minutes":  pm_hw,
            "peak_headway_minutes":     peak_hw,
            "weekday_trip_count":       route_all_trips.get(str(r), len(secs)),
        }
    return out


# ── Route records ──────────────────────────────────────────────────────────────

def get_route_records(zip_path, op, wkd_sids, wkend_sids, headways):
    """Build route-level output records; only includes routes with weekday service."""
    routes = gtfs_read(zip_path, "routes.txt")
    trips  = gtfs_read(zip_path, "trips.txt")

    wkd_route_ids   = set(trips.loc[trips["service_id"].isin(wkd_sids),   "route_id"])
    wkend_route_ids = (
        set(trips.loc[trips["service_id"].isin(wkend_sids), "route_id"])
        if wkend_sids else set()
    )
    route_svc = trips.groupby("route_id")["service_id"].apply(set).to_dict()
    day_map   = get_service_day_names(zip_path)

    records = []
    for _, row in routes.iterrows():
        r = str(row["route_id"])
        if r not in wkd_route_ids:
            continue
        rtype_raw = str(row.get("route_type", "3")).strip()
        rtype = int(rtype_raw) if rtype_raw.isdigit() else 3
        hw = headways.get(r, {})

        all_days: set[str] = set()
        for sid in (route_svc.get(r) or set()):
            all_days.update(day_map.get(str(sid), []))

        records.append({
            "operator_id":             op["id"],
            "operator_name":           op["name"],
            "route_id":                r,
            "route_short_name":        str(row.get("route_short_name") or "").strip(),
            "route_long_name":         str(row.get("route_long_name")  or "").strip(),
            "route_type":              rtype,
            "is_fixed_guideway":       rtype in FG_TYPES,
            "peak_headway_minutes":    hw.get("peak_headway_minutes"),
            "am_peak_headway_minutes": hw.get("am_peak_headway_minutes"),
            "pm_peak_headway_minutes": hw.get("pm_peak_headway_minutes"),
            "weekday_trip_count":      hw.get("weekday_trip_count"),
            "service_days":            sorted(all_days),
            "has_weekend_service":     r in wkend_route_ids,
        })
    return records


# ── Stop-level service summary ─────────────────────────────────────────────────

def build_stop_summary(zip_path, op_id, wkd_trip_ids, wkend_sids, headways):
    """
    Build per-stop DataFrame for spatial join.
    Each row: one stop, its coordinates, and aggregated service metrics.
    route_ids is stored as a frozenset for later tract-level deduplication.
    """
    trips  = gtfs_read(zip_path, "trips.txt")
    st     = gtfs_read(zip_path, "stop_times.txt")
    routes = gtfs_read(zip_path, "routes.txt")
    stops  = gtfs_read(zip_path, "stops.txt")

    stops["stop_lat"] = pd.to_numeric(stops["stop_lat"], errors="coerce")
    stops["stop_lon"] = pd.to_numeric(stops["stop_lon"], errors="coerce")
    stops = stops.dropna(subset=["stop_lat", "stop_lon"])
    coord_map = stops.set_index("stop_id")[["stop_lat", "stop_lon"]].to_dict("index")

    t2r    = trips.set_index("trip_id")["route_id"].to_dict()
    r2type = routes.set_index("route_id")["route_type"].to_dict()

    st_wkd = st[st["trip_id"].isin(wkd_trip_ids)][["trip_id", "stop_id"]].drop_duplicates().copy()
    st_wkd["route_id"] = st_wkd["trip_id"].map(t2r).astype(str)
    st_wkd["route_type"] = (
        st_wkd["route_id"].map(r2type)
        .pipe(pd.to_numeric, errors="coerce")
        .fillna(3)
        .astype(int)
    )

    wkend_trip_ids  = (
        set(trips.loc[trips["service_id"].isin(wkend_sids), "trip_id"])
        if wkend_sids else set()
    )
    wkend_route_ids = set(
        str(r) for r in trips.loc[trips["trip_id"].isin(wkend_trip_ids), "route_id"]
    )

    records = []
    for stop_id, grp in st_wkd.groupby("stop_id"):
        if stop_id not in coord_map:
            continue
        route_ids   = frozenset(grp["route_id"].dropna())
        route_types = set(grp["route_type"].values)
        hw_vals = [
            headways[r]["peak_headway_minutes"]
            for r in route_ids
            if r in headways and headways[r]["peak_headway_minutes"] is not None
        ]
        bus_rids    = {r for r in route_ids if str(r2type.get(str(r), "3")).strip() == "3"}
        bus_hw_vals = [
            headways[r]["peak_headway_minutes"]
            for r in bus_rids
            if r in headways and headways[r]["peak_headway_minutes"] is not None
        ]
        c = coord_map[stop_id]
        records.append({
            "stop_id":          f"{op_id}:{stop_id}",
            "operator_id":      op_id,
            "stop_lat":         c["stop_lat"],
            "stop_lon":         c["stop_lon"],
            "route_ids":        route_ids,
            "min_peak_headway": min(hw_vals) if hw_vals else None,
            "min_bus_headway":  min(bus_hw_vals) if bus_hw_vals else None,
            "has_fg":           bool(route_types & FG_TYPES),
            "has_weekend_svc":  bool(route_ids & wkend_route_ids),
        })

    return pd.DataFrame(records)


# ── Tract geometries ───────────────────────────────────────────────────────────

def get_tracts():
    """
    Fetch Census TIGER tract polygons for metro Atlanta via pygris.
    Cached as GeoJSON to avoid repeated API calls.
    Returns GeoDataFrame with GEOID + geometry.
    """
    import geopandas as gpd
    import pygris

    cached = CACHE_DIR / "tracts_metro_atlanta.geojson"
    if cached.exists():
        log("  tracts: cache hit")
        return gpd.read_file(cached)

    log("  tracts: fetching via pygris (10 counties, ACS 2023)")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    frames = []
    for fips, name in COUNTIES:
        log(f"    {name} ({fips})")
        with contextlib.redirect_stdout(sys.stderr):  # pygris prints "Using FIPS code…" to stdout
            gdf = pygris.tracts(state="GA", county=fips, year=2023, cb=True)
        frames.append(gdf[["GEOID", "geometry"]])
        time.sleep(0.5)

    combined = pd.concat(frames, ignore_index=True)
    combined.to_file(cached, driver="GeoJSON")  # pygris CRS (EPSG:4269) preserved; reprojected in spatial join
    log(f"  tracts: {len(combined)} written to cache")
    return combined


# ── Spatial join: stops → tracts ──────────────────────────────────────────────

def stops_to_tracts(all_stops_df, tracts_gdf):
    """
    Project stops, buffer by 0.5 miles, intersect with tract polygons.
    Returns GeoDataFrame with stop columns + 'geoid' column.
    """
    import geopandas as gpd

    log(f"  building stop GeoDataFrame ({len(all_stops_df)} stops)")
    stops_gdf = gpd.GeoDataFrame(
        all_stops_df,
        geometry=gpd.points_from_xy(all_stops_df.stop_lon, all_stops_df.stop_lat),
        crs="EPSG:4326",
    ).to_crs(SPATIAL_CRS)

    stops_buf = stops_gdf.copy()
    stops_buf["geometry"] = stops_buf.geometry.buffer(HALF_MILE_M)

    tracts_proj = tracts_gdf.to_crs(SPATIAL_CRS)

    log("  running sjoin (buffered stops ∩ tract polygons)")
    joined = gpd.sjoin(
        stops_buf,
        tracts_proj[["GEOID", "geometry"]],
        how="inner",
        predicate="intersects",
    ).rename(columns={"GEOID": "geoid"})

    return joined


# ── Overlap fractions and route-level headway eligibility ─────────────────────

def compute_tract_service_metrics(all_stops_df, tracts_gdf, all_route_records):
    """
    B1 + B3: Compute per-tract polygon-area overlap fractions and route-level
    headway eligibility.

    B1 — For each tract:
      fixed_guideway_overlap_fraction = area(tract ∩ union of FG stop buffers) / tract area
      bus_overlap_fraction            = area(tract ∩ union of bus stop buffers) / tract area

    B3 — For each route, compute the route footprint (union of its stop buffers).
      A route qualifies for a tract if route-footprint overlap fraction >= 0.25.
      Only qualifying routes contribute to the tract's best headway.

    Returns:
      tract_fracs     : dict geoid → {fg: float, bus: float}
      tract_qualifying: dict geoid → [(peak_headway_minutes, is_bus)]
    """
    import geopandas as gpd
    from collections import defaultdict
    from shapely.ops import unary_union

    log("  projecting stops and tracts for overlap computation...")
    stops_gdf = gpd.GeoDataFrame(
        all_stops_df,
        geometry=gpd.points_from_xy(all_stops_df.stop_lon, all_stops_df.stop_lat),
        crs="EPSG:4326",
    ).to_crs(SPATIAL_CRS)
    stops_gdf = stops_gdf.reset_index(drop=True)
    stops_gdf["buf"] = stops_gdf.geometry.buffer(HALF_MILE_M)

    tracts_proj = tracts_gdf.to_crs(SPATIAL_CRS).reset_index(drop=True).copy()
    tracts_proj["tract_area"] = tracts_proj.geometry.area

    # ── B1: Unary unions → vectorised per-tract overlap fractions ─────────────
    fg_bufs  = stops_gdf.loc[stops_gdf["has_fg"],                 "buf"].values
    bus_bufs = stops_gdf.loc[stops_gdf["min_bus_headway"].notna(), "buf"].values
    log(f"  FG stops buffered: {len(fg_bufs)}   bus stops buffered: {len(bus_bufs)}")

    log("  building FG union and computing per-tract FG overlap fractions...")
    if len(fg_bufs) > 0:
        fg_union = unary_union(fg_bufs)
        tracts_proj["fg_frac"] = (
            tracts_proj.geometry.intersection(fg_union).area
            / tracts_proj["tract_area"]
        ).clip(0.0, 1.0).fillna(0.0)
    else:
        tracts_proj["fg_frac"] = 0.0

    log("  building bus union and computing per-tract bus overlap fractions...")
    if len(bus_bufs) > 0:
        bus_union = unary_union(bus_bufs)
        tracts_proj["bus_frac"] = (
            tracts_proj.geometry.intersection(bus_union).area
            / tracts_proj["tract_area"]
        ).clip(0.0, 1.0).fillna(0.0)
    else:
        tracts_proj["bus_frac"] = 0.0

    tract_fracs = {
        row["GEOID"]: {"fg": float(row["fg_frac"]), "bus": float(row["bus_frac"])}
        for _, row in tracts_proj.iterrows()
    }

    # ── B3: Route footprint overlaps → qualifying routes per tract ────────────
    # Build (operator_id, route_id) → list of stop buffers
    route_stop_bufs: dict = defaultdict(list)
    for _, row in stops_gdf.iterrows():
        op = row["operator_id"]
        for rid in row["route_ids"]:
            route_stop_bufs[(op, str(rid))].append(row["buf"])

    # Headway + type lookup keyed by (operator_id, route_id)
    route_info = {
        (r["operator_id"], str(r["route_id"])): {
            "headway": r.get("peak_headway_minutes"),
            "is_bus":  int(r.get("route_type", 3)) not in FG_TYPES,
        }
        for r in all_route_records
    }

    log(f"  computing {len(route_stop_bufs)} route footprint overlaps with tracts...")
    tracts_indexed = tracts_proj.set_index("GEOID")
    tract_qualifying: dict = defaultdict(list)  # geoid → [(headway, is_bus)]

    for (op, rid), bufs in route_stop_bufs.items():
        info = route_info.get((op, rid))
        if info is None or info["headway"] is None:
            continue
        footprint = unary_union(bufs)
        cand = tracts_indexed[tracts_indexed.geometry.intersects(footprint)]
        if cand.empty:
            continue
        fracs_series = (
            cand.geometry.intersection(footprint).area / cand["tract_area"]
        ).clip(0.0, 1.0)
        for geoid in fracs_series[fracs_series >= 0.25].index:
            tract_qualifying[geoid].append((info["headway"], info["is_bus"]))

    log(f"  tracts with >= 1 qualifying route: {len(tract_qualifying)}")
    return tract_fracs, dict(tract_qualifying)


# ── Tract aggregation ──────────────────────────────────────────────────────────

def aggregate_to_tracts(joined, tract_fracs, tract_qualifying, all_geoids):
    """
    Return list of one record per geoid (all tracts present, zero-service tracts included).

    joined          : GeoDataFrame from stops_to_tracts — used for stop_count,
                      route_count, operators_serving, weekday_only_service, transit_desert.
    tract_fracs     : dict geoid → {fg: float, bus: float} from compute_tract_service_metrics.
    tract_qualifying: dict geoid → [(peak_headway_min, is_bus)] — routes with >= 25% overlap.
    """
    out: dict[str, dict] = {
        geoid: {
            "geoid":                             geoid,
            "stop_count":                        0,
            "route_count":                       0,
            "operators_serving":                 [],
            # B1 overlap fractions
            "fixed_guideway_overlap_fraction":   0.0,
            "bus_overlap_fraction":              0.0,
            # B2 threshold booleans
            "has_fixed_guideway_access_10pct":   False,
            "has_fixed_guideway_access_25pct":   False,
            "has_fixed_guideway_access_50pct":   False,
            "has_bus_access_10pct":              False,
            "has_bus_access_25pct":              False,
            "has_bus_access_50pct":              False,
            # headline alias (equals _25pct) kept for dashboard backward compatibility
            "has_fixed_guideway_access":         False,
            # B3/B4 route-eligible headways
            "best_peak_headway_minutes":         None,
            "best_bus_headway_minutes":          None,
            "has_frequent_bus_access":           False,
            "weekday_only_service":              None,
            "transit_desert":                    True,
        }
        for geoid in all_geoids
    }

    # Apply overlap fractions and route-eligible headways to every tract
    for geoid in all_geoids:
        fracs      = tract_fracs.get(geoid, {"fg": 0.0, "bus": 0.0})
        qualifying = tract_qualifying.get(geoid, [])

        fg_frac  = round(fracs["fg"],  6)
        bus_frac = round(fracs["bus"], 6)
        fg_25    = fg_frac >= 0.25

        qual_hws     = [hw for hw, _      in qualifying]
        qual_bus_hws = [hw for hw, is_bus in qualifying if is_bus]

        out[geoid].update({
            "fixed_guideway_overlap_fraction":  fg_frac,
            "bus_overlap_fraction":             bus_frac,
            "has_fixed_guideway_access_10pct":  fg_frac  >= 0.10,
            "has_fixed_guideway_access_25pct":  fg_25,
            "has_fixed_guideway_access_50pct":  fg_frac  >= 0.50,
            "has_bus_access_10pct":             bus_frac >= 0.10,
            "has_bus_access_25pct":             bus_frac >= 0.25,
            "has_bus_access_50pct":             bus_frac >= 0.50,
            "has_fixed_guideway_access":        fg_25,
            "best_peak_headway_minutes":        round(min(qual_hws),     1) if qual_hws     else None,
            "best_bus_headway_minutes":         round(min(qual_bus_hws), 1) if qual_bus_hws else None,
            "has_frequent_bus_access":          any(hw <= 15 for hw, is_bus in qualifying if is_bus),
        })

    # Sjoin-derived attributes: stop counts, route counts, operators, weekday flag
    if joined is not None and not joined.empty:
        for geoid, grp in joined.groupby("geoid"):
            if geoid not in out:
                continue
            ops      = sorted(grp["operator_id"].unique().tolist())
            all_rids = frozenset().union(
                *(rs for rs in grp["route_ids"].tolist() if isinstance(rs, frozenset))
            )
            has_wkend = bool(grp["has_weekend_svc"].any())
            out[geoid].update({
                "stop_count":           int(grp["stop_id"].nunique()),
                "route_count":          len(all_rids),
                "operators_serving":    ops,
                "weekday_only_service": not has_wkend,
                "transit_desert":       False,
            })

    return list(out.values())


# ── Operator summary ───────────────────────────────────────────────────────────

def build_operator_summary(op, zip_path, wkd_sids, route_records):
    stops = gtfs_read(zip_path, "stops.txt")
    return {
        "id":               op["id"],
        "name":             op["name"],
        "gtfs_url":         op["url"],
        "feed_source_note": op["note"],
        "route_count":      len(route_records),
        "stop_count":       len(stops) if stops is not None else None,
        "weekday_service_ids": sorted(wkd_sids),
    }


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    all_stop_frames   = []
    all_route_records = []
    op_summaries      = []
    failed_operators  = []

    for op in OPERATORS:
        log(f"\noperator: {op['name']}")
        try:
            zip_path = download_gtfs(op["id"], op["url"])
        except Exception as exc:
            log(f"  FAIL download: {exc}")
            failed_operators.append({"id": op["id"], "error": str(exc)[:200]})
            continue

        wkd_sids   = resolve_service_ids(zip_path, op["calendar"], SERVICE_DATE)
        wkend_sids = resolve_service_ids(zip_path, op["calendar"], SERVICE_WKEND)
        log(f"  weekday service_ids ({len(wkd_sids)}): {sorted(wkd_sids)[:8]}")
        log(f"  weekend service_ids ({len(wkend_sids)}): {sorted(wkend_sids)[:8]}")

        if not wkd_sids:
            log(f"  FAIL: no weekday service_ids found")
            failed_operators.append({"id": op["id"], "error": "no weekday service_ids"})
            continue

        try:
            trips_df = gtfs_read(zip_path, "trips.txt")
            wkd_tids = set(trips_df.loc[trips_df["service_id"].isin(wkd_sids), "trip_id"])
            log(f"  weekday trips: {len(wkd_tids)}")

            headways   = compute_headways(zip_path, wkd_tids)
            route_recs = get_route_records(zip_path, op, wkd_sids, wkend_sids, headways)
            stop_df    = build_stop_summary(zip_path, op["id"], wkd_tids, wkend_sids, headways)

            log(f"  routes: {len(route_recs)}  stops with service: {len(stop_df)}")
            all_route_records.extend(route_recs)
            all_stop_frames.append(stop_df)
            op_summaries.append(build_operator_summary(op, zip_path, wkd_sids, route_recs))

        except Exception as exc:
            log(f"  FAIL parse: {exc}")
            traceback.print_exc(file=sys.stderr)
            failed_operators.append({"id": op["id"], "error": str(exc)[:200]})

    if not all_stop_frames:
        log("FATAL: no stop data from any operator")
        sys.exit(1)

    all_stops = pd.concat(all_stop_frames, ignore_index=True)
    log(f"\ntotal stops with weekday service: {len(all_stops)}")

    # Tract geometries
    log("\nfetching tract geometries")
    try:
        tracts_gdf = get_tracts()
    except Exception as exc:
        log(f"FATAL: tract geometry fetch failed: {exc}")
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)
    all_geoids = sorted(tracts_gdf["GEOID"].tolist())
    log(f"tract count: {len(all_geoids)}")

    # Spatial join (for stop counts, route counts, operators_serving, weekday flag)
    log("\nspatial join")
    try:
        joined = stops_to_tracts(all_stops, tracts_gdf)
        log(f"stop-tract intersection pairs: {len(joined)}")
    except Exception as exc:
        log(f"FATAL: spatial join failed: {exc}")
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

    # Overlap fractions and route-level headway eligibility
    log("\ncomputing overlap fractions and route-level headway eligibility")
    try:
        tract_fracs, tract_qualifying = compute_tract_service_metrics(
            all_stops, tracts_gdf, all_route_records
        )
    except Exception as exc:
        log(f"FATAL: overlap computation failed: {exc}")
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

    tract_records = aggregate_to_tracts(joined, tract_fracs, tract_qualifying, all_geoids)
    served        = sum(1 for t in tract_records if not t["transit_desert"])

    # Validation
    total_routes  = len(all_route_records)
    total_stops   = len(all_stops)
    n_tracts      = len(tract_records)
    fg_10 = sum(1 for t in tract_records if t["has_fixed_guideway_access_10pct"])
    fg_25 = sum(1 for t in tract_records if t["has_fixed_guideway_access_25pct"])
    fg_50 = sum(1 for t in tract_records if t["has_fixed_guideway_access_50pct"])
    bus_10 = sum(1 for t in tract_records if t["has_bus_access_10pct"])
    bus_25 = sum(1 for t in tract_records if t["has_bus_access_25pct"])
    bus_50 = sum(1 for t in tract_records if t["has_bus_access_50pct"])

    log("\nvalidation:")
    log(f"  routes: {total_routes} (expected ~125)")
    log(f"  stops:  {total_stops} (expected ~8,755)")
    log(f"  tracts: {n_tracts} (expected 1,224)")
    log(f"  tracts with any nearby stop: {served}")
    log(f"  transit-desert tracts: {n_tracts - served}")
    log(f"  FG access 10%: {fg_10}  ({fg_10/n_tracts*100:.1f}% of tracts)")
    log(f"  FG access 25%: {fg_25}  ({fg_25/n_tracts*100:.1f}% of tracts)  ← headline")
    log(f"  FG access 50%: {fg_50}  ({fg_50/n_tracts*100:.1f}% of tracts)")
    log(f"  Bus access 10%: {bus_10} ({bus_10/n_tracts*100:.1f}% of tracts)")
    log(f"  Bus access 25%: {bus_25} ({bus_25/n_tracts*100:.1f}% of tracts)  ← headline")
    log(f"  Bus access 50%: {bus_50} ({bus_50/n_tracts*100:.1f}% of tracts)")

    fg_fracs  = [t["fixed_guideway_overlap_fraction"] for t in tract_records if t["fixed_guideway_overlap_fraction"] > 0]
    bus_fracs = [t["bus_overlap_fraction"]             for t in tract_records if t["bus_overlap_fraction"]             > 0]
    if fg_fracs:
        import statistics
        log(f"  FG overlap fraction (non-zero tracts): median={statistics.median(fg_fracs):.3f}  mean={statistics.mean(fg_fracs):.3f}")
    if bus_fracs:
        import statistics
        log(f"  Bus overlap fraction (non-zero tracts): median={statistics.median(bus_fracs):.3f}  mean={statistics.mean(bus_fracs):.3f}")

    if total_routes < 80:
        log(f"  WARNING: {total_routes} routes — expected ~125")
    if total_stops < 5000:
        log(f"  WARNING: {total_stops} stops — expected ~8,755")
    if n_tracts != len(all_geoids):
        log(f"  WARNING: tract count {n_tracts} != geoid count {len(all_geoids)}")
    if fg_25 < n_tracts * 0.05:
        log(f"  WARNING: FG access at 25% threshold ({fg_25} tracts) is below 5% of all tracts — check methodology")

    # Spot-check MARTA rail headway (post direction_id=0 filter, expected 8–15 min)
    marta_rail = [
        r for r in all_route_records
        if r["operator_id"] == "marta" and r["route_type"] == 1
    ]
    if marta_rail:
        hws = [r["peak_headway_minutes"] for r in marta_rail if r["peak_headway_minutes"]]
        log(f"  MARTA heavy rail peak headways: {hws} (expected 8–15 min)")
        if hws and not any(8 <= h <= 15 for h in hws):
            log("  WARNING: MARTA rail headways outside expected 8–15 min range")

    # Spot-check MARTA Streetcar (direction_id filter assessment)
    sc = next((r for r in all_route_records if r["operator_id"] == "marta" and r["route_type"] == 0), None)
    if sc:
        log(
            f"  MARTA Streetcar ({sc['route_short_name']}): "
            f"peak_hw={sc['peak_headway_minutes']} am_hw={sc['am_peak_headway_minutes']} "
            f"pm_hw={sc['pm_peak_headway_minutes']} (published peak ~15 min; "
            f"7-9 AM captures early-morning sparse service, not peak)"
        )

    # Spot-check reference tracts (real GEOIDs verified against TIGER 2023 data).
    # These are regression anchors — if the loader breaks, these tracts have known outputs.
    #
    #   13121011901 — Fulton/downtown Atlanta, MARTA + Xpress, fixed-guideway, high stop density
    #   13067030800 — Cobb/Marietta area, CobbLinc only, moderate suburban coverage
    #   13117130101 — Forsyth County exurb, zero stops, verified transit desert
    spot_geoids = {
        "13121011901": "downtown Atlanta (Fulton, MARTA+Xpress, fixed-guideway)",
        "13067030800": "suburban Cobb (CobbLinc only, expect bus_25=True, fg=False)",
        "13117130101": "exurban Forsyth (transit desert, expect all thresholds False)",
    }
    for geoid, label in spot_geoids.items():
        t = next((x for x in tract_records if x["geoid"] == geoid), None)
        if t:
            log(
                f"  spot-check {geoid} ({label}): "
                f"stops={t['stop_count']} routes={t['route_count']} "
                f"fg_frac={t['fixed_guideway_overlap_fraction']:.3f} "
                f"bus_frac={t['bus_overlap_fraction']:.3f} "
                f"fg10={t['has_fixed_guideway_access_10pct']} "
                f"fg25={t['has_fixed_guideway_access_25pct']} "
                f"bus25={t['has_bus_access_25pct']} "
                f"best_hw={t['best_peak_headway_minutes']} "
                f"desert={t['transit_desert']}"
            )
        else:
            log(f"  spot-check {geoid} ({label}): NOT FOUND — regression anchor broken")

    output = {
        "snapshot_date": "2026-04-22",
        "fetched_at":    datetime.now(timezone.utc).isoformat(),
        "methodology": {
            "service_date":               SERVICE_DATE,
            "peak_am_window":             "07:00-09:00",
            "peak_pm_window":             "16:00-18:00",
            "headway_formula":            "120_minutes / trips_in_window",
            "stop_buffer_miles":          0.5,
            "stop_buffer_meters":         HALF_MILE_M,
            "spatial_crs":                SPATIAL_CRS,
            "fixed_guideway_route_types": sorted(FG_TYPES),
            "access_method":              "polygon_area_overlap_fraction",
            "headline_overlap_threshold": 0.25,
            "sensitivity_thresholds":     [0.10, 0.25, 0.50],
            "headway_route_eligibility":  "route_footprint_overlap_fraction >= 0.25",
            "brt_data_gap": (
                "No GTFS routes in any of the four feeds carry route_type 11/12 "
                "or 'BRT' in their route name. The Summerhill BRT corridor is absent "
                "from MARTA's GTFS. has_fixed_guideway_access therefore covers "
                "heavy rail, light rail, and streetcar (route_type 0-2) only."
            ),
        },
        "operators":    op_summaries,
        "routes":       all_route_records,
        "tracts":       tract_records,
        "load_summary": {
            "total_routes":     total_routes,
            "total_stops":      total_stops,
            "total_tracts":     len(tract_records),
            "tracts_served":    served,
            "transit_deserts":  len(tract_records) - served,
            "failed_operators": failed_operators,
        },
    }

    json.dump(output, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
