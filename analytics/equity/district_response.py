"""
Compare resolution times across council districts while holding request type constant.

Run from the civicpulse folder:
    python analytics/equity/district_response.py
Output: data/interim/eda/district_response.csv

Why not just compare medians? Districts differ in the MIX of request types, and types differ hugely in
speed (graffiti about 6 hours, property maintenance about 136 hours). So each request is scored against
the citywide median for its own request type:
    ratio = resolution_hours / citywide median of that type
A district's "relative time" is the geometric mean of its ratios divided by the citywide geometric mean:
1.00 = same as the city average for the same kinds of requests, 1.20 = 20% slower. Only types with 200+ closed cases are used.

Cohort: window cohort, opened before 2026-08-01 (mature, so slow cases have had time to close),
valid resolution, inside one of the ten districts (official polygons).
Association only: it does not show why a difference exists (staffing, crew routes, request quality).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ENRICHED = Path("data/processed/311/311_enriched.parquet")
GEO = Path("data/processed/311/311_district_geo.parquet")
OUT = Path("data/interim/eda/district_response.csv")
MATURE_END = pd.Timestamp("2026-08-01", tz="America/Chicago")
MIN_TYPE_CASES = 200


def main():
    df = pd.read_parquet(ENRICHED, columns=["case_id", "type_name", "category", "opened_local", "resolution_hours",
                                            "is_valid_resolution", "in_report_window", "case_status"])
    df = df.merge(pd.read_parquet(GEO), on="case_id", how="left", validate="one_to_one")
    cohort = df[df["in_report_window"] & (df["opened_local"] < MATURE_END) & (df["district_geo"] > 0)]

    closed_valid = cohort[cohort["is_valid_resolution"] & (cohort["resolution_hours"] > 0)].copy()
    type_median = closed_valid.groupby("type_name")["resolution_hours"].agg(["median", "size"])
    usable = type_median[type_median["size"] >= MIN_TYPE_CASES]["median"]
    closed_valid = closed_valid[closed_valid["type_name"].isin(usable.index)]
    closed_valid["log_ratio"] = np.log(closed_valid["resolution_hours"] / closed_valid["type_name"].map(usable))

    city_mean = closed_valid["log_ratio"].mean()
    rows = []
    for district, g in closed_valid.groupby("district_geo"):
        mean, se = g["log_ratio"].mean() - city_mean, g["log_ratio"].std() / np.sqrt(len(g))
        cohort_d = cohort[cohort["district_geo"] == district]
        rows.append({
            "district": int(district),
            "closed_valid_cases": len(g),
            "raw_median_hours": round(g["resolution_hours"].median(), 1),
            "relative_time": round(float(np.exp(mean)), 3),
            "ci_low": round(float(np.exp(mean - 1.96 * se)), 3),
            "ci_high": round(float(np.exp(mean + 1.96 * se)), 3),
            "still_open_pct": round(100 * float((cohort_d["case_status"] == "OPEN").mean()), 2),
        })
    result = pd.DataFrame(rows).sort_values("district")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT, index=False)
    print(f"Types used: {len(usable)} | cases scored: {len(closed_valid)}")
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
