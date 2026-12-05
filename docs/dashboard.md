# Live Dashboard

Page: `api/static/dashboard.html`. Data endpoints: `api/dashboard.py` (`/dash/*`). Served by the FastAPI app.

## Run

```text
python -m uvicorn api.main:app --reload
```

Open http://127.0.0.1:8000/dashboard (the root `/` redirects there).

## What it shows

KPI cards (requests, still open, average per day, busiest day), monthly bars plus a calendar heat map (one square per day), and breakdowns by council district (requests or per 1,000 residents), department and category. Two citywide panels (median hours to close by category, open backlog by age) are marked "filters don't apply" because medians cannot be recomputed from counts.

Filters: date range, district, department, category (multi-select). They combine, and every chart and KPI responds. Everything is also clickable: click a district, department or category bar, a month bar, or a day square to filter by it; click again to undo, or remove it from the "Showing:" chips. Each breakdown ignores its own filter so you can still see and switch between the other options.

Colour shows intensity: blue for request volume (darker = more), red for slower close times and older backlog (log scale for close times, so one extreme category does not wash out the rest). Each chart has a one-line plain-language takeaway computed from the current selection.

## What "live" means

The page asks the API, and the API asks PostgreSQL, on every load, every filter change, and once an hour (plus a "Refresh now" button). There is no per-minute polling: it kept rebuilding the page and made scrolling stutter. Hidden tabs do not refresh; a tab that returns after an hour or more refreshes immediately. Change the warehouse and the dashboard changes. The source data itself is a one-time snapshot of a fixed one-year window, so new numbers appear only after the pipeline is re-run (see the orchestration stage).

## How the filters stay correct

- A new dbt mart, `mart_volume_cube` (day x district x department x category), holds only additive counts, so any filter combination is exact.
- dbt tests check the cube adds up to every window-cohort request and open request, and that its grain is unique.
- Filter values are checked against the values in the cube and passed to the database as parameters. Unknown values return 422. No endpoint accepts SQL, a table or a column name.
- Tests confirm that each breakdown (district, department, category) and the trend add up to the KPI total for the same filters, and that June 2026 equals the standalone SQL result (51,401).

## Caveats shown on the page

Fixed window and snapshot, partial first and last months, association-only district comparisons, close time is elapsed time not quality, and the unconfirmed December 2025 outage.

## Limits

Local use only (no login). Charts are dependency-free SVG and HTML, so the page works offline from the local server.

## Chat panel

The "Ask a question" button (bottom right) opens the assistant described in `docs/assistant.md`. Suggestion buttons cover all 10 verified questions; typed questions go to `POST /ask`. Each reply shows which verified question it answered ("Answering: ..."), the caveats, a data table and the SQL used. Unmatched questions get a refusal, not a guess. Known limit: the keyword router can match on a single word, so an out-of-scope question such as "weather in Paris" is answered as the closest verified question (rain vs dry days); the "Answering:" line makes that visible.
