"""
Estimate population and housing counts for each council district from Census block groups.

Run from the civicpulse folder:
    python transformations/pandas/district_demographics.py

Block groups do not nest inside council districts, so each block group's counts are split across the
districts it overlaps in proportion to overlapping AREA (assumes people are spread evenly inside a block
group, which is only approximately true). Areas are measured in EPSG:2278 (US survey feet).
Output: data/processed/census/district_demographics.csv and district_demographics_report.json.

Limits:
  - Population is an ACS 5-year estimate (2020-2024 average), with sampling error at block-group level.
  - Median household income cannot be summed. The district value is a household-weighted average of
    block-group medians, an approximation and not a true district median.
  - Population outside all ten districts (county area beyond the city) is reported, not assigned.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform

CENSUS_DIR = Path("data/raw/census")
GIS_DIR = Path("data/raw/gis")
OUT_DIR = Path("data/processed/census")


def load_geoms(path, key):
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    to_ft = Transformer.from_crs("EPSG:4326", "EPSG:2278", always_xy=True).transform
    geoms = [shapely.make_valid(transform(to_ft, shape(f["geometry"]))) for f in features]
    ids = [str(f["properties"][key]) for f in features]
    return ids, geoms


def main():
    acs = pd.read_csv(max(CENSUS_DIR.glob("acs_bexar_bg_*.csv")), dtype={"GEOID": str})
    bg_ids, bg_geoms = load_geoms(max(CENSUS_DIR.glob("block_groups_*.geojson")), "GEOID")
    district_ids, district_geoms = load_geoms(max(GIS_DIR.glob("council_districts_*.geojson")), "District")
    districts = pd.Series(district_geoms, index=[int(d) for d in district_ids]).sort_index()

    acs = acs.set_index("GEOID").reindex(bg_ids)
    area = shapely.area(np.array(bg_geoms, dtype=object))
    rows = []
    for number, polygon in districts.items():
        shapely.prepare(polygon)
        inter = shapely.area(shapely.intersection(np.array(bg_geoms, dtype=object), polygon))
        frac = np.where(area > 0, inter / area, 0.0)
        pop = (acs["B01003_001E"].fillna(0).to_numpy() * frac).sum()
        households = (acs["B25003_001E"].fillna(0).to_numpy() * frac).sum()
        renters = (acs["B25003_003E"].fillna(0).to_numpy() * frac).sum()
        income = acs["B19013_001E"].to_numpy()
        w = acs["B25003_001E"].fillna(0).to_numpy() * frac * ~np.isnan(income)
        rows.append({"district": number, "population": round(pop), "households": round(households),
                     "renter_households": round(renters), "renter_share_pct": round(100 * renters / households, 1),
                     "approx_median_household_income": round(float(np.nansum(np.nan_to_num(income) * w) / w.sum())),
                     "district_area_sq_mi": round(float(shapely.area(polygon)) / 27878400, 1)})
    out = pd.DataFrame(rows)

    total_pop = float(acs["B01003_001E"].sum())
    report = {"block_groups": len(bg_ids), "county_population_acs": int(total_pop),
              "population_inside_districts": int(out["population"].sum()),
              "population_outside_districts_pct": round(100 * (1 - out["population"].sum() / total_pop), 1),
              "note": "area-weighted allocation; income is an approximation"}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_DIR / "district_demographics.csv", index=False)
    (OUT_DIR / "district_demographics_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(out.to_string(index=False))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
