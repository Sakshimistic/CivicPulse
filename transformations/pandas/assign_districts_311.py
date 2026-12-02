"""
Check the 311 council_district field against the official district boundaries.

Run from the civicpulse folder:
    python transformations/pandas/assign_districts_311.py

For every request, finds the official district polygon that contains its point (latitude/longitude).
Writes data/processed/311/311_district_geo.parquet (case_id, district_geo) and
data/processed/311/311_district_geo_report.json. The source council_district column is never overwritten.
A point outside every polygon gets district_geo = 0 (outside the 10 council districts).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

ENRICHED = Path("data/processed/311/311_enriched.parquet")
GIS_DIR = Path("data/raw/gis")
OUT_PARQUET = Path("data/processed/311/311_district_geo.parquet")
OUT_REPORT = Path("data/processed/311/311_district_geo_report.json")


def load_districts():
    path = max(GIS_DIR.glob("council_districts_*.geojson"))
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    geoms = [shape(f["geometry"]) for f in features]
    numbers = [int(f["properties"]["District"]) for f in features]
    return path, geoms, numbers


def assign(lon, lat, geoms, numbers):
    """District number whose polygon contains each point, or 0 if none."""
    result = np.zeros(len(lon), dtype=int)
    hits = np.zeros(len(lon), dtype=int)
    for geom, number in zip(geoms, numbers):
        shapely.prepare(geom)  # builds a spatial index on the polygon, much faster for many points
        inside = shapely.contains_xy(geom, lon, lat)
        result[inside] = number
        hits += inside
    if (hits > 1).any():
        raise SystemExit(f"{int((hits > 1).sum())} points fall in more than one district polygon")
    return result


def main():
    df = pd.read_parquet(ENRICHED, columns=["case_id", "council_district", "latitude", "longitude",
                                            "in_report_window", "case_status"])
    path, geoms, numbers = load_districts()
    invalid = sum(not g.is_valid for g in geoms)
    df["district_geo"] = assign(df["longitude"].to_numpy(), df["latitude"].to_numpy(), geoms, numbers)

    src_zero = df["council_district"] == 0
    src_assigned = ~src_zero
    agree = (df.loc[src_assigned, "council_district"] == df.loc[src_assigned, "district_geo"])
    zero_recovered = (df.loc[src_zero, "district_geo"] > 0)
    window = df["in_report_window"]

    report = {
        "boundary_file": path.name,
        "rows": len(df),
        "invalid_polygons": int(invalid),
        "source_assigned_rows": int(src_assigned.sum()),
        "source_assigned_agree_with_polygon": int(agree.sum()),
        "source_assigned_agree_pct": round(100 * float(agree.mean()), 2),
        "source_district_0_rows": int(src_zero.sum()),
        "source_district_0_inside_a_polygon": int(zero_recovered.sum()),
        "source_district_0_outside_all_polygons": int((~zero_recovered).sum()),
        "rows_outside_all_polygons_total": int((df["district_geo"] == 0).sum()),
        "window_rows": int(window.sum()),
        "window_rows_outside_all_polygons": int(((df["district_geo"] == 0) & window).sum()),
        "disagreements_by_source_district": (
            df.loc[src_assigned & (df["council_district"] != df["district_geo"])]
            .groupby("council_district").size().to_dict()),
    }
    # keys must be strings for JSON
    report["disagreements_by_source_district"] = {str(k): int(v) for k, v in report["disagreements_by_source_district"].items()}
    df[["case_id", "district_geo"]].to_parquet(OUT_PARQUET, index=False)
    OUT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
