# Live Dashboard

Page: `api/static/dashboard.html`. Data endpoints: `api/dashboard.py` (`/dash/*`). Served by the FastAPI app.

## Run

```text
python -m uvicorn api.main:app --reload
```

Open http://127.0.0.1:8000/dashboard (the root `/` redirects there).

## What it shows

KPI cards (requests, still open, average per day, busiest day), a monthly or daily trend, and breakdowns by council district (requests or per 1,000 residents), department and category. Two citywide panels (median hours to close by category, open backlog by age) are marked "filters don't apply" because medians cannot be recomputed from counts.

Filters: date range, district, department, category (multi-select). They combine, and every chart and KPI responds.

## What "live" means

The page asks the API, and the API asks PostgreSQL, on every load, every filter change, and every 60 seconds (toggle at top right). Change the warehouse and the dashboard changes. The source data itself is a one-time snapshot of a fixed one-year window, so new numbers appear only after the pipeline is re-run (see the orchestration stage).

## How the filters stay correct

- A new dbt mart, `mart_volume_cube` (day x district x department x category), holds only additive counts, so any filter combination is exact.
- dbt tests check the cube adds up to every window-cohort request and open request, and that its grain is unique.
- Filter values are checked against the values in the cube and passed to the database as parameters. Unknown values return 422. No endpoint accepts SQL, a table or a column name.
- Tests confirm that each breakdown (district, department, category) and the trend add up to the KPI total for the same filters, and that June 2026 equals the standalone SQL result (51,401).

## Caveats shown on the page

Fixed window and snapshot, partial first and last months, association-only district comparisons, close time is elapsed time not quality, and the unconfirmed December 2025 outage.

## Limits

Local use only (no login). Charts are dependency-free SVG and HTML, so the page works offline from the local server.
