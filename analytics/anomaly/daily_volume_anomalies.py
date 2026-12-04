"""
Flag unusual days in daily 311 request volume.

Run from the civicpulse folder:
    python analytics/anomaly/daily_volume_anomalies.py
Output: data/interim/eda/daily_anomalies.csv and docs/figures/daily_volume_anomalies.png

Method (robust, no model fitting):
  expected = median of the same weekday over the surrounding +/- 4 weeks (excluding the day itself)
  score    = (actual - expected) / (1.4826 * MAD of that weekday's residuals in the window)
A day is flagged when |score| >= 4 AND volume differs from expected by at least 30%.
Weekday-specific baselines matter because weekends are about 70% lower than weekdays.
Checked series: all requests, Solid Waste, Property Maintenance.
Flags are leads to investigate (outage, holiday, storm, campaign), not conclusions.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ENRICHED = Path("data/processed/311/311_enriched.parquet")
OUT_CSV = Path("data/interim/eda/daily_anomalies.csv")
OUT_PNG = Path("docs/figures/daily_volume_anomalies.png")
LAST_COMPLETE_DAY = pd.Timestamp("2026-11-06")  # layer ReportEndingDate; the last request is 23:45 that day
HOLIDAYS = {  # U.S. federal and common local holidays inside the window, for labelling only
    "2025-11-11": "Veterans Day", "2025-11-27": "Thanksgiving", "2025-11-28": "Day after Thanksgiving", "2025-12-24": "Christmas Eve",
    "2025-12-25": "Christmas", "2026-01-01": "New Year's Day", "2026-01-19": "MLK Day",
    "2026-02-16": "Presidents Day", "2026-05-25": "Memorial Day", "2026-06-19": "Juneteenth",
    "2026-07-03": "Independence Day (observed)", "2026-07-04": "Independence Day", "2026-09-07": "Labor Day",
    "2026-10-12": "Columbus/Indigenous Peoples Day", "2026-11-11": "Veterans Day",
}


def score_series(series):
    flags = []
    for date, value in series.items():
        same_day = series[(series.index.dayofweek == date.dayofweek) & (abs((series.index - date).days) <= 28)
                          & (series.index != date)]
        if len(same_day) < 4:
            flags.append((np.nan, np.nan))
            continue
        expected = same_day.median()
        mad = 1.4826 * (same_day - expected).abs().median()
        flags.append((expected, (value - expected) / max(mad, 1.0)))
    return pd.DataFrame(flags, index=series.index, columns=["expected", "score"])


def main():
    df = pd.read_parquet(ENRICHED, columns=["opened_local", "category", "in_report_window"])
    df = df[df["in_report_window"]].copy()
    df["date"] = df["opened_local"].dt.tz_localize(None).dt.normalize()
    df = df[df["date"] <= LAST_COMPLETE_DAY]
    series = {
        "All requests": df.groupby("date").size(),
        "Solid Waste": df[df["category"] == "Solid Waste Services"].groupby("date").size(),
        "Property Maintenance": df[df["category"] == "Property Maintenance"].groupby("date").size(),
    }
    days = pd.date_range(df["date"].min(), LAST_COMPLETE_DAY)
    rows = []
    for name, s in series.items():
        s = s.reindex(days, fill_value=0)
        scored = score_series(s)
        scored["actual"] = s
        scored["pct_vs_expected"] = 100 * (scored["actual"] - scored["expected"]) / scored["expected"]
        flagged = scored[(scored["score"].abs() >= 4) & (scored["pct_vs_expected"].abs() >= 30)].copy()
        flagged["series"] = name
        rows.append(flagged)
        series[name] = (s, flagged)
    result = pd.concat(rows).reset_index(names="date")
    result["weekday"] = result["date"].dt.day_name()
    result["holiday"] = result["date"].dt.strftime("%Y-%m-%d").map(HOLIDAYS).fillna("")
    result = result[["series", "date", "weekday", "actual", "expected", "pct_vs_expected", "score", "holiday"]]
    result = result.round({"expected": 0, "pct_vs_expected": 0, "score": 1}).sort_values(["series", "date"])
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT_CSV, index=False)

    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, name in zip(axes, ["All requests", "Solid Waste", "Property Maintenance"]):
        s, flagged = series[name]
        ax.plot(s.index, s.values, color="#4c72b0", linewidth=0.9)
        ax.scatter(flagged.index, flagged["actual"], color="#c44e52", s=22, zorder=3, label="flagged day")
        ax.set_ylabel(name, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, loc="upper left")
    axes[0].set_title("Daily 311 requests opened, with unusual days flagged", loc="left", fontsize=11)
    fig.tight_layout()
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PNG, dpi=130)
    pd.set_option("display.width", 200)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
