"""
Download the official San Antonio City Council district boundaries (City of San Antonio GIS open data,
ArcGIS Feature Service "CouncilDistricts") as GeoJSON in WGS84.

Run from the civicpulse folder:
    python ingestion/fetch_gis_districts.py
Output: data/raw/gis/council_districts_<timestamp>.geojson and a manifest JSON.
Only district number and area are kept. Council member names are not needed for the analysis.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

LAYER = "https://services.arcgis.com/g1fRTDLeMgspWrYp/arcgis/rest/services/CouncilDistricts/FeatureServer/2"
OUT_DIR = Path("data/raw/gis")


def main():
    meta = requests.get(LAYER, params={"f": "json"}, timeout=60).json()
    params = {"where": "1=1", "outFields": "District,SqMiles", "outSR": 4326, "f": "geojson"}
    response = requests.get(f"{LAYER}/query", params=params, timeout=120)
    response.raise_for_status()
    geojson = response.json()
    features = geojson.get("features", [])
    if len(features) != 10:
        raise SystemExit(f"Expected 10 council districts, got {len(features)}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"council_districts_{stamp}.geojson"
    path.write_text(json.dumps(geojson), encoding="utf-8")
    last_edit = (meta.get("editingInfo") or {}).get("lastEditDate")
    manifest = {"source": "City of San Antonio GIS open data (ArcGIS Feature Service CouncilDistricts, layer 2)",
                "url": LAYER, "features": len(features), "crs": "EPSG:4326 (requested via outSR)",
                "layer_last_edit_utc_ms": last_edit, "downloaded_utc": stamp, "file": path.name}
    (OUT_DIR / f"manifest_{stamp}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Saved {len(features)} districts to {path}")


if __name__ == "__main__":
    main()
