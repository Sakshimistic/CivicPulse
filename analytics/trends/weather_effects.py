"""
Estimate how rain and heat relate to daily 311 request volume, after controlling for weekday and month.

Run from the civicpulse folder:
    python analytics/trends/weather_effects.py
Reads dbt mart civicpulse_dbt_marts.mart_daily_volume_weather (needs .env and a built warehouse).
Writes data/interim/eda/weather_effects.csv.

Method: OLS on log(daily requests) with weekday and month dummies plus weather terms.
Coefficients are read as approximate percent changes (exp(b) - 1). Standard errors are robust (HC1).
This is association from one airport station over 335 days. It does not prove cause, and holidays
and storms are not modelled separately.
"""
import io
import os
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
OUT = Path("data/interim/eda/weather_effects.csv")


def load_mart():
    psql = max(Path("C:/Program Files/PostgreSQL").glob("*/bin/psql.exe"))
    env = os.environ.copy()
    result = subprocess.run(
        [str(psql), "-X", "-q", "-h", env.get("PGHOST", "localhost"), "-U", env.get("PGUSER", "postgres"),
         "-d", env.get("PGDATABASE", "civicpulse"), "--csv", "-c",
         "select * from civicpulse_dbt_marts.mart_daily_volume_weather order by opened_date"],
        env=env, capture_output=True, text=True, check=True)
    return pd.read_csv(io.StringIO(result.stdout), parse_dates=["opened_date"])


def ols(y, x):
    """OLS with HC1 robust standard errors."""
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    n, k = x.shape
    xtx_inv = np.linalg.inv(x.T @ x)
    meat = x.T @ (x * (resid ** 2)[:, None])
    cov = xtx_inv @ meat @ xtx_inv * n / (n - k)
    return beta, np.sqrt(np.diag(cov))


def main():
    df = load_mart()
    df["weekday"] = df["opened_date"].dt.dayofweek
    # Drop outage and holiday days: volume under 35% of that weekday's median, or no Solid Waste requests at all
    # (the 2025-12-05 to 07 gap). Holidays are removed too because they are not weather effects.
    ratio = df["requests"] / df.groupby("weekday")["requests"].transform("median")
    drop = (ratio < 0.35) | (df["requests_solid_waste"] == 0)
    excluded = df.loc[drop, "opened_date"].dt.strftime("%Y-%m-%d").tolist()
    df = df.loc[~drop].reset_index(drop=True)
    print("Excluded outage days:", excluded)
    df["month"] = df["opened_date"].dt.month
    df["hot_day"] = (df["temp_max_f"] >= 100).astype(int)
    df["rain"] = (df["is_rain_day"] == "t").astype(int)
    df["rain_prev_day"] = df["rain"].shift(1).fillna(0).astype(int)
    controls = pd.get_dummies(df[["weekday", "month"]].astype(str), drop_first=True).astype(float)
    terms = df[["rain", "rain_prev_day", "hot_day"]].astype(float)
    x = pd.concat([pd.Series(1.0, index=df.index, name="const"), terms, controls], axis=1)

    rows = []
    for label, column in [("All requests", "requests"), ("Property Maintenance", "requests_property_maintenance"),
                          ("Solid Waste", "requests_solid_waste")]:
        beta, se = ols(np.log(df[column].to_numpy(dtype=float)), x.to_numpy())
        for i, name in enumerate(x.columns):
            if name in terms.columns:
                rows.append({"outcome": label, "term": name, "pct_change": round(100 * (np.exp(beta[i]) - 1), 1),
                             "ci_low": round(100 * (np.exp(beta[i] - 1.96 * se[i]) - 1), 1),
                             "ci_high": round(100 * (np.exp(beta[i] + 1.96 * se[i]) - 1), 1)})
    result = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUT, index=False)
    print(f"Days: {len(df)} | rain days: {int(df['rain'].sum())} | days >= 100F: {int(df['hot_day'].sum())}")
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
