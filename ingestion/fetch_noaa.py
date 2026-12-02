"""
Download daily weather for San Antonio International Airport (GHCN-Daily station USW00012921)
from NOAA NCEI's public Access Data Service. No API key is required.

Run from the civicpulse folder:
    python ingestion/fetch_noaa.py
Output: data/raw/noaa/daily_USW00012921_<timestamp>.csv and a small manifest JSON.
Covers the 311 window plus a margin. Units are US standard (deg F, inches).
One airport station is a coarse proxy for citywide weather. Treat results as indicative.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

STATION = "USW00012921"
START, END = "2025-10-01", "2026-11-30"
DATA_TYPES = "PRCP,TMAX,TMIN,TAVG,AWND,WT03,WT08"
URL = "https://www.ncei.noaa.gov/access/services/data/v1"
OUT_DIR = Path("data/raw/noaa")


def main():
    params = {"dataset": "daily-summaries", "stations": STATION, "startDate": START, "endDate": END,
              "dataTypes": DATA_TYPES, "format": "csv", "units": "standard", "includeStationName": "true"}
    response = requests.get(URL, params=params, timeout=120)
    response.raise_for_status()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"daily_{STATION}_{stamp}.csv"
    path.write_bytes(response.content)
    rows = max(response.text.count("\n") - 1, 0)
    manifest = {"source": "NOAA NCEI Access Data Service, daily-summaries (GHCN-Daily)", "station": STATION,
                "request": response.url, "start": START, "end": END, "rows": rows, "file": path.name,
                "downloaded_utc": stamp, "units": "standard (degF, inches, mph)"}
    (OUT_DIR / f"manifest_{stamp}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Saved {rows} daily rows to {path}")


if __name__ == "__main__":
    main()
