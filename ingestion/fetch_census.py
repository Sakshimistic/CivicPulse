"""
Download Census ACS 5-year estimates and block-group boundaries for Bexar County, Texas.

Run from the civicpulse folder:
    python ingestion/fetch_census.py
Needs CENSUS_API_KEY in .env (free key: https://api.census.gov/data/key_signup.html).
Output: data/raw/census/acs_bexar_bg_<vintage>_<timestamp>.csv, block_groups_<timestamp>.geojson, manifest JSON.

Variables (ACS table, additive counts unless noted). Poverty (B17001) is only published at tract level, so it is not used:
  B01003_001E population | B19013_001E median household income (NOT additive)
  B25003_001E occupied housing units | B25003_003E renter-occupied
Block-group geometry is the 2020 vintage from Census TIGERweb, which ACS 2020-2024 uses.
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

VINTAGE = 2024
ACS_URL = f"https://api.census.gov/data/{VINTAGE}/acs/acs5"
TIGER_URL = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Tracts_Blocks/MapServer/11/query"
VARIABLES = ["B01003_001E", "B19013_001E", "B25003_001E", "B25003_003E"]
OUT_DIR = Path("data/raw/census")


def fetch_acs(key):
    params = {"get": ",".join(["NAME", *VARIABLES]), "for": "block group:*", "in": "state:48 county:029", "key": key}
    for attempt in range(6):
        response = requests.get(ACS_URL, params=params, timeout=120)
        response.raise_for_status()
        if response.headers.get("content-type", "").startswith("application/json"):
            break
        time.sleep(10)  # a new key can take several minutes to reach every Census server
    else:
        raise SystemExit("Census API did not return data (invalid or not yet active key?).")
    rows = response.json()
    frame = pd.DataFrame(rows[1:], columns=rows[0])
    frame["GEOID"] = frame["state"] + frame["county"] + frame["tract"] + frame["block group"]
    for column in VARIABLES:
        # Census uses large negative numbers (for example -666666666) for "not available"
        frame[column] = pd.to_numeric(frame[column], errors="coerce").where(lambda s: s >= 0)
    return frame.drop(columns=["state", "county", "tract", "block group"])


def fetch_block_groups():
    features, offset = [], 0
    while True:
        params = {"where": "STATE='48' AND COUNTY='029'", "outFields": "GEOID,AREALAND", "outSR": 4326,
                  "f": "geojson", "resultOffset": offset, "resultRecordCount": 500, "orderByFields": "GEOID"}
        response = requests.get(TIGER_URL, params=params, timeout=120)
        response.raise_for_status()
        batch = response.json().get("features", [])
        if not batch:
            break
        features += batch
        offset += len(batch)
    return {"type": "FeatureCollection", "features": features}


def main():
    key = os.getenv("CENSUS_API_KEY")
    if not key:
        raise SystemExit("CENSUS_API_KEY is not set. Add it to .env.")
    acs = fetch_acs(key)
    geojson = fetch_block_groups()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    acs_path = OUT_DIR / f"acs_bexar_bg_{VINTAGE}_{stamp}.csv"
    geo_path = OUT_DIR / f"block_groups_{stamp}.geojson"
    acs.to_csv(acs_path, index=False)
    geo_path.write_text(json.dumps(geojson), encoding="utf-8")
    manifest = {"source": f"US Census ACS 5-year {VINTAGE} (block group) and TIGERweb 2020 block groups",
                "acs_rows": len(acs), "geometry_features": len(geojson["features"]), "variables": VARIABLES,
                "downloaded_utc": stamp, "acs_file": acs_path.name, "geometry_file": geo_path.name}
    (OUT_DIR / f"manifest_{stamp}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"ACS rows: {len(acs)} | block-group polygons: {len(geojson['features'])}")


if __name__ == "__main__":
    main()
