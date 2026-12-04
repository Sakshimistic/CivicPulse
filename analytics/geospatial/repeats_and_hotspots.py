"""
Find repeat reports and spatial concentration in 311 requests.

Run from the civicpulse folder:
    python analytics/geospatial/repeats_and_hotspots.py
Output: data/interim/eda/repeat_by_category.csv, repeat_by_district.csv, hotspot_cells.csv,
        docs/figures/request_density_map.png

Repeat report: a request of the same type_name that has an earlier request of that type within
100 m (328 ft) and within the previous 30 days. It marks "reported again nearby", which can mean a
recurring problem OR several residents reporting one incident. It does not tell them apart.
Hotspot: a 500 m grid cell (1,640 ft squares in EPSG:2278). Raw counts follow where people live and
report, so hotspots here are descriptive, not a measure of need.
Window cohort only. Coordinates are the request point as given in the source.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

ENRICHED = Path("data/processed/311/311_enriched.parquet")
GEO = Path("data/processed/311/311_district_geo.parquet")
GIS_DIR = Path("data/raw/gis")
OUT_DIR = Path("data/interim/eda")
MAP_PNG = Path("docs/figures/request_density_map.png")
RADIUS_FT, WINDOW_DAYS, CELL_FT = 328.0, 30.0, 1640.0


def flag_repeats(frame):
    """Boolean Series: True when an earlier same-type request lies within the radius and day window."""
    repeat = pd.Series(False, index=frame.index)
    for _, group in frame.groupby("type_name"):
        if len(group) < 2:
            continue
        group = group.sort_values("opened_utc")
        days = (group["opened_utc"] - group["opened_utc"].min()).dt.total_seconds().to_numpy() / 86400
        points = np.column_stack([group["x_coord"], group["y_coord"], days * RADIUS_FT / WINDOW_DAYS])
        pairs = cKDTree(points).query_pairs(RADIUS_FT, p=np.inf, output_type="ndarray")
        if len(pairs):
            later = np.maximum(pairs[:, 0], pairs[:, 1])  # rows are time-sorted, so the larger index is later
            repeat.loc[group.index[np.unique(later)]] = True
    return repeat


def main():
    df = pd.read_parquet(ENRICHED, columns=["case_id", "type_name", "category", "opened_utc", "x_coord", "y_coord",
                                            "longitude", "latitude", "in_report_window"])
    df = df[df["in_report_window"]].merge(pd.read_parquet(GEO), on="case_id", validate="one_to_one")
    df["is_repeat"] = flag_repeats(df)

    by_cat = (df.groupby("category").agg(requests=("case_id", "size"), repeats=("is_repeat", "sum"))
              .assign(repeat_pct=lambda t: (100 * t["repeats"] / t["requests"]).round(1))
              .query("requests >= 500").sort_values("repeat_pct", ascending=False))
    by_district = (df[df["district_geo"] > 0].groupby("district_geo")
                   .agg(requests=("case_id", "size"), repeats=("is_repeat", "sum"))
                   .assign(repeat_pct=lambda t: (100 * t["repeats"] / t["requests"]).round(1)))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    by_cat.to_csv(OUT_DIR / "repeat_by_category.csv")
    by_district.to_csv(OUT_DIR / "repeat_by_district.csv")

    df["cell_x"] = (df["x_coord"] // CELL_FT).astype(int)
    df["cell_y"] = (df["y_coord"] // CELL_FT).astype(int)
    rows = []
    for category in ["All requests", "Property Maintenance", "Solid Waste Services", "Animals"]:
        sub = df if category == "All requests" else df[df["category"] == category]
        cells = sub.groupby(["cell_x", "cell_y"]).agg(requests=("case_id", "size"), lon=("longitude", "mean"),
                                                       lat=("latitude", "mean")).sort_values("requests", ascending=False)
        top5pct = cells.head(max(1, int(len(cells) * 0.05)))["requests"].sum() / cells["requests"].sum()
        print(f"{category}: {len(cells)} occupied cells | top 5% of cells hold {100 * top5pct:.0f}% of requests")
        top = cells.head(10).reset_index()
        top.insert(0, "category", category)
        top["lon"], top["lat"] = top["lon"].round(3), top["lat"].round(3)
        rows.append(top)
    pd.concat(rows).to_csv(OUT_DIR / "hotspot_cells.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 8))
    hb = ax.hexbin(df["longitude"], df["latitude"], gridsize=90, bins="log", cmap="viridis", mincnt=1)
    for feature in json.loads(max(GIS_DIR.glob("council_districts_*.geojson")).read_text(encoding="utf-8"))["features"]:
        geom = feature["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            ring = np.array(poly[0])
            ax.plot(ring[:, 0], ring[:, 1], color="white", linewidth=0.7, alpha=0.8)
    ax.set_aspect(1 / np.cos(np.radians(29.45)))
    ax.set_xlim(-98.85, -98.2)
    ax.set_ylim(29.1, 29.8)
    ax.set_title("311 requests, Nov 2025 to Nov 2026 (log scale), with council district outlines", fontsize=10, loc="left")
    fig.colorbar(hb, ax=ax, shrink=0.7, label="requests per cell (log)")
    ax.axis("off")
    MAP_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(MAP_PNG, dpi=130)

    print(f"\nOverall repeat share: {100 * df['is_repeat'].mean():.1f}%")
    print(by_cat.head(8).to_string())
    print(by_district.to_string())


if __name__ == "__main__":
    main()
