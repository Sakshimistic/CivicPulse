# External Data: Boundaries and Weather

## Sources

| Source | Publisher | Access | Script | Stored in |
|---|---|---|---|---|
| Council district boundaries (10 polygons) | City of San Antonio GIS open data, ArcGIS Feature Service `CouncilDistricts` (layer edited 2026-11-29) | Public, no key | `ingestion/fetch_gis_districts.py` | `data/raw/gis/` |
| Daily weather, San Antonio International Airport (GHCN-Daily station USW00012921) | NOAA NCEI Access Data Service | Public, no key | `ingestion/fetch_noaa.py` | `data/raw/noaa/` |
| Population and income by tract (Census ACS 5-year) | US Census Bureau API | Needs a free API key | not yet built | planned |

Council member names in the boundary layer are not downloaded. Raw files and manifests are kept out of git like the other data.

## Council district check

`transformations/pandas/assign_districts_311.py` finds the official polygon that contains each request's point. The source `council_district` is never overwritten. The result is a separate `district_geo` column, loaded as `district_geo_key` in the warehouse (0 = outside all ten districts).

| Result | Value |
|---|---|
| Requests with a source district that matches the polygon | 419,558 of 421,464 (99.55%) |
| Requests with source district 0 | 89,071 |
| Of those, inside a real district polygon | 85,130 |
| Of those, outside all polygons (for example unincorporated areas) | 3,941 |
| Window cohort requests outside all polygons | 3,882 |

The 99.55% agreement validates both the boundary data and the coordinate conversion. The remaining 0.45% disagree mostly near boundaries, and three polygons have minor geometry validity warnings. Source district 0 is therefore mostly missing data, not a real area. District-level reporting now uses `district_geo`, and the source column stays for comparison.

## Weather

Daily precipitation, max and min temperature and wind are loaded to `dim_weather_daily` (418 days, 2025-10-01 to 2026-11-22). The source mean temperature field is empty, so the mean is computed as (max + min) / 2. One airport station is a rough proxy for the whole city.

## Findings

1. **Data outage around 2025-12-05 to 2025-12-07.** Solid Waste has zero requests on all three days. Saturday 2025-12-06 has 10 requests in total against about 730 on a typical Saturday, and Friday 2025-12-05 has 430 against about 1,600. This looks like a 311 system outage or migration. It falls in the same early-December period where the 1900 close-date placeholders appear (data quality report 2.x), so the two may share a cause. Unconfirmed. These days are excluded from the weather model.
2. **Weather and volume (association, not proof).** After controlling for weekday and month, over 329 days (6 outage and holiday days removed):

   | Outcome | Rain day | Day after rain | Day of 100F or more |
   |---|---|---|---|
   | All requests | +0.6% (-4.1 to +5.5) | +3.9% (-1.7 to +9.9) | -3.8% (-10.5 to +3.5) |
   | Property Maintenance | -4.8% (-13.2 to +4.4) | -8.3% (-18.0 to +2.4) | -3.7% (-12.0 to +5.5) |
   | Solid Waste | -6.8% (-11.5 to -1.8) | -0.3% (-5.4 to +5.0) | -0.3% (-7.0 to +6.8) |

   Almost every interval includes zero, so there is no clear weather effect on total volume. One interval (Solid Waste on rain days) excludes zero, but with nine estimates that is not strong evidence. Treat it as a hypothesis to retest with more data, not a finding.

Method and code: `analytics/trends/weather_effects.py`. Output: `data/interim/eda/weather_effects.csv`.

## Still needed

Census ACS needs a free key (https://api.census.gov/data/key_signup.html). With it, requests can be shown per 1,000 residents by district and tract, which is the fair way to compare areas.
