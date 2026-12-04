# API Layer

Package: `api/`. A read-only FastAPI service over the seven dbt marts in `civicpulse_dbt_marts`.

## Run

```text
python -m uvicorn api.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs. The database login is read from `.env` (never stored in code).

## Endpoints

| Path | Returns |
|---|---|
| `/health` | database connection check |
| `/volume/monthly` | requests per complete month, month-over-month change |
| `/volume/daily?start=&end=` | daily requests with airport weather |
| `/departments` | requests, open share, median resolution hours |
| `/resolution/categories` | median, p90 and mean resolution hours by category |
| `/backlog` | open requests by age bucket |
| `/districts`, `/districts/{label}` | requests, population, rate per 1,000, income (approx.) |

Every response is `{count, notes, data}`. `notes` lists the caveats for that table (cohort, snapshot, association-only, approximations) so a number is never read without them.

## Safety

- Each endpoint runs one fixed SQL statement against a mart. No endpoint accepts SQL or a table name.
- The database session is read-only (writes fail at the database) with a 10-second timeout.
- Database errors return a generic 503, so connection details are not leaked.
- The API has no login. It is meant for local use; add authentication before exposing it on a network.

## Tests

`tests/unit/test_api.py` runs against the local warehouse (skipped if PostgreSQL is down): shape and caveats, 404 on unknown district, rejected malformed dates, and a check that writes are refused.
