# Analytics Findings: Districts, Anomalies and Repeats

Scripts: `analytics/equity/district_response.py`, `analytics/anomaly/daily_volume_anomalies.py`, `analytics/geospatial/repeats_and_hotspots.py`.
Cohort: requests opened 2025-11-07 to 2026-11-06 (the layer's full window). All results are descriptive associations on one snapshot.

## 1. Do response times differ by district?

Raw median resolution times differ a lot (28 to 50 hours), but districts also receive different mixes of request types, and types differ enormously in speed. So each closed request is scored against the citywide median for its own request type (117 types with 200+ cases, 340,445 cases, mature cohort opened before 2026-08-01). 1.00 means the city average for the same kinds of requests.

| District | Raw median (hours) | Relative time (95% CI) | Still open |
|---|---|---|---|
| 1 | 34.0 | 1.00 (0.98 to 1.02) | 3.4% |
| 2 | 46.8 | 1.03 (1.02 to 1.05) | 3.8% |
| 3 | 46.6 | 1.05 (1.04 to 1.07) | 3.0% |
| 4 | 45.9 | 1.09 (1.07 to 1.11) | 2.7% |
| 5 | 28.3 | 1.01 (0.99 to 1.02) | 3.9% |
| 6 | 30.3 | 0.88 (0.86 to 0.90) | 2.0% |
| 7 | 47.0 | 1.00 (0.98 to 1.02) | 2.2% |
| 8 | 47.3 | 1.05 (1.02 to 1.08) | 2.2% |
| 9 | 48.9 | 0.91 (0.88 to 0.93) | 1.9% |
| 10 | 50.4 | 0.90 (0.88 to 0.92) | 3.6% |

- **Raw medians mislead.** District 1 looks fastest raw (34 h) and District 10 slowest (50 h), but after holding request type constant the order reverses (1.00 against 0.90). The raw gap came from request mix.
- **After adjusting, districts sit within about 12% of the city average** (0.88 to 1.09). The lowest-income district (5) is essentially average (1.01). The data shows no systematic delay for the lowest-income area.
- **Limits.** The intervals treat cases as independent, so they are narrower than reality (crews handle many cases together). Small differences such as 1.05 against 1.00 should not be over-read. The analysis cannot say why districts differ (staffing, geography, request quality).

## 2. Unusual days in daily volume

Method: each day is compared with the median of the same weekday over the surrounding +/- 4 weeks (robust score, flagged at 4 or more and a 30% or larger difference). 13 days flagged in total volume. Chart: `docs/figures/daily_volume_anomalies.png`.

- **Holidays are found automatically:** Veterans Day 2025, Thanksgiving and the day after, New Year's Day, MLK Day, Memorial Day, July 3, Labor Day, and Dec 31. Volume drops 40% to 94%.
- **System gap, 2025-12-05 to 07.** Friday 430 requests (expected about 1,300), Saturday 10 (expected about 534), and Solid Waste has none for three days. Cause unconfirmed; it may relate to the early-December close-date placeholders.
- **Storm, 2026-08-29 and 30.** Volume doubled (1,383 against about 666 expected on the Saturday). The extra requests were emergency traffic signal repairs (278 against 6 normally), fallen trees (251 against 4) and brush and debris. NOAA independently shows a thunderstorm with 1.69 inches of rain on Friday 2026-08-28. 311 reacted over the next two days. The detector used only 311 data, so the weather match is independent confirmation.
- **Seasonal Property Maintenance peak**, May to July 2026, drives the June volume peak.
- **The layer ends on 2026-11-06 at 23:45**, matching `ReportEndingDate`. An earlier draft of the detector assumed the extraction date and showed zero-volume days after Nov 6; that was my error and is fixed.

## 3. Repeat reports and spatial concentration

A repeat report is a request with an earlier request of the same type nearby in the previous 30 days. The share depends strongly on the definition, so a range is more honest than one number:

| Definition | All | Property Maintenance | Solid Waste |
|---|---|---|---|
| Within 9 m, 30 days (about the same spot) | 18.6% | 22.8% | 13.7% |
| Within 30 m, 30 days | 23.1% | 31.1% | 17.3% |
| Within 100 m, 30 days | 35.4% | 45.7% | 32.7% |

- Roughly one in five requests is for the same spot as a request of the same type in the last month, and up to one in three counting neighbours within 100 m. This mixes recurring problems with several people reporting one incident, which the data cannot separate.
- Highest repeat rates at 100 m: Scooters 51%, Parks 48%, Property Maintenance 46%, Graffiti 42%, Traffic Signals and Signs 39%. District 5 is highest (37.9%) and Districts 6 and 8 lowest (31%).
- Requests are concentrated but not extremely: the busiest 5% of 500 m cells hold 19% to 25% of requests, depending on category. Density follows where people live and report, so the map (`docs/figures/request_density_map.png`) shows demand for service, not need.

## What these results do not show

They do not show that any service was better or worse than another, that any district is treated unfairly, or that any process would save time or money. They are a description of one year of requests for a portfolio case study.
