"""Tract GeoJSON pass-through for Observable Framework FileAttachment."""
import json, sys
from pathlib import Path

path = Path(__file__).parent / "cache" / "gtfs-raw" / "tracts_metro_atlanta.geojson"
with open(path, encoding="utf-8") as f:
    data = json.load(f)
json.dump(data, sys.stdout, separators=(",", ":"))
print()
