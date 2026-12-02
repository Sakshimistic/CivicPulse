# dbt Layer

Project: `dbt/`. Runs on the PostgreSQL star schema (`civicpulse` schema) and writes to `civicpulse_dbt_staging` and `civicpulse_dbt_marts`.

```text
sources (star schema tables, tested)
   -> stg_service_request (view: fact joined to all dimensions)
        -> mart_monthly_volume
        -> mart_department_scorecard
        -> mart_resolution_by_category
        -> mart_backlog_age
        -> mart_district_volume
```

## Run

```text
python dbt/run_dbt.py build              # models and tests
python dbt/run_dbt.py docs generate      # lineage docs
python dbt/run_dbt.py docs serve
```

`run_dbt.py` loads `.env`, so the password is never written into a dbt file. `dbt/profiles.yml` only reads environment variables.

## Tests (36)

- **Source integrity:** unique and not-null keys on every table, accepted values for `case_status`, and a relationship test from every fact foreign key to its dimension.
- **Mart checks:** unique and not-null grain columns.
- **Reconciliation (singular tests):**
  - the fact table row count equals the loader's `etl_load_log` count
  - department rows add up to every window-cohort request
  - backlog buckets add up to the open-request count
  - no negative resolution hours

## Verified

42 of 42 steps pass (5 tables, 1 view, 36 tests). Mart values match the standalone SQL queries (for example 174,149 Solid Waste requests, median 41.3 hours; 51,401 requests in June 2026).

## Notes

- The marts apply the same rules as `docs/sql_queries.md`: window cohort, complete months, mature cohort for resolution time.
- CI runs `dbt parse` to validate models and references without a database. Full `dbt build` runs locally, because the source data is not stored in git.
