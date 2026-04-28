"""
GTFS route geometry data loader for Observable Framework.
One shape per weekday route, simplified for web rendering.
"""
import json, sys, zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

CACHE_DIR    = Path(__file__).parent / "cache" / "gtfs-raw"
SERVICE_DATE = "20260422"
FG_TYPES     = {0, 1, 2}

OPERATORS = [
    {"id": "marta",    "name": "MARTA",        "calendar": "standard"},
    {"id": "cobb",     "name": "CobbLinc",      "calendar": "standard"},
    {"id": "gwinnett", "name": "Ride Gwinnett", "calendar": "date_based"},
    {"id": "xpress",   "name": "Xpress (ATL)",  "calendar": "standard"},
]


def log(msg):
    print(f"[gtfs_routes_geo] {msg}", file=sys.stderr)


def read_csv(zp, name):
    with zipfile.ZipFile(zp) as z:
        if name not in z.namelist():
            return None
        return pd.read_csv(z.open(name), dtype=str, low_memory=False)


def resolve_service_ids(zp, strategy, target_date):
    cal  = read_csv(zp, "calendar.txt")
    cald = read_csv(zp, "calendar_dates.txt")
    dt   = datetime.strptime(target_date, "%Y%m%d")
    day_col = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"][dt.weekday()]

    if strategy == "standard" and cal is not None and not cal.empty and day_col in cal.columns:
        c = cal.copy()
        c["start_date"] = c["start_date"].str.strip()
        c["end_date"]   = c["end_date"].str.strip()
        mask = (
            (c[day_col].str.strip() == "1") &
            (c["start_date"] <= target_date) &
            (c["end_date"]   >= target_date)
        )
        sids = set(c.loc[mask, "service_id"])
        if sids:
            return sids

    if cald is not None and not cald.empty:
        mask = (
            (cald["date"].str.strip() == target_date) &
            (cald["exception_type"].str.strip() == "1")
        )
        return set(cald.loc[mask, "service_id"])
    return set()


def simplify(coords, n):
    """Keep every Nth point; always include first and last."""
    simplified = coords[::n]
    if len(coords) > 1 and (len(simplified) == 0 or simplified[-1] != coords[-1]):
        simplified = list(simplified) + [coords[-1]]
    return list(simplified)


features = []

for op in OPERATORS:
    zp = CACHE_DIR / f"{op['id']}.zip"
    if not zp.exists():
        log(f"  SKIP {op['id']}: zip not found")
        continue

    wkd_sids = resolve_service_ids(zp, op["calendar"], SERVICE_DATE)
    if not wkd_sids:
        log(f"  SKIP {op['id']}: no weekday service_ids")
        continue

    trips  = read_csv(zp, "trips.txt")
    shapes = read_csv(zp, "shapes.txt")
    routes = read_csv(zp, "routes.txt")

    if trips is None or shapes is None:
        log(f"  SKIP {op['id']}: missing trips or shapes")
        continue

    # Route type lookup
    r2type = routes.set_index("route_id")["route_type"].to_dict() if routes is not None else {}

    # Weekday trips only; need shape_id column
    wkd = trips[trips["service_id"].isin(wkd_sids)].copy()
    if "shape_id" not in wkd.columns:
        log(f"  SKIP {op['id']}: no shape_id column")
        continue
    wkd = wkd.dropna(subset=["shape_id"])

    # One representative shape per route = most-common shape_id
    route_shapes = (
        wkd.groupby("route_id")["shape_id"]
        .agg(lambda x: x.value_counts().index[0])
        .to_dict()
    )

    # Build shape coordinates lookup
    shapes["shape_pt_sequence"] = pd.to_numeric(shapes["shape_pt_sequence"], errors="coerce")
    shapes["shape_pt_lat"]      = pd.to_numeric(shapes["shape_pt_lat"],      errors="coerce")
    shapes["shape_pt_lon"]      = pd.to_numeric(shapes["shape_pt_lon"],      errors="coerce")
    shapes = shapes.dropna(subset=["shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"])
    shape_grps = shapes.groupby("shape_id")

    n_routes = 0
    for route_id, shape_id in route_shapes.items():
        if shape_id not in shape_grps.groups:
            continue
        grp    = shape_grps.get_group(shape_id).sort_values("shape_pt_sequence")
        coords = list(zip(
            grp["shape_pt_lon"].round(5).tolist(),
            grp["shape_pt_lat"].round(5).tolist(),
        ))
        if len(coords) < 2:
            continue

        rtype_raw = r2type.get(str(route_id), "3")
        try:
            rtype = int(str(rtype_raw).strip())
        except (ValueError, TypeError):
            rtype = 3

        is_fg = rtype in FG_TYPES
        coords_simplified = simplify(coords, 3 if is_fg else 10)

        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": coords_simplified},
            "properties": {
                "operator_id":      op["id"],
                "operator_name":    op["name"],
                "route_id":         str(route_id),
                "route_type":       rtype,
                "is_fixed_guideway": is_fg,
            },
        })
        n_routes += 1

    log(f"  {op['id']}: {n_routes} route shapes")

log(f"total features: {len(features)}")

output = {"type": "FeatureCollection", "features": features}
json.dump(output, sys.stdout, separators=(",", ":"))
print()
