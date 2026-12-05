# AI Assistant

Package: `assistant/`. Endpoint: `POST /ask` with `{"question": "..."}`.

## How it stays honest

```text
question -> router picks ONE id from a fixed catalog -> fixed SQL on a dbt mart (read-only)
         -> one-sentence summary computed from the rows -> caveats -> response shows the SQL and rows
```

- **The assistant never writes SQL.** `assistant/catalog.py` holds 10 verified questions, each with fixed SQL, a summary function and required caveats.
- **No match, no answer.** An unmatched or ambiguous question returns the list of supported questions, not a guess. A tie between two catalog entries is also refused.
- **Numbers come from the database**, not from a language model. Summaries are templates filled with query results.
- **Everything is visible:** each answer includes the query id, SQL, caveats and up to 25 result rows.
- Injection attempts (for example "drop table ...") match nothing and return the refusal.

## Routers (`assistant/router.py`)

| Router | When | How |
|---|---|---|
| keyword | default, offline, no key | a phrase matches when all its words appear in the question, in any order; highest score wins |
| claude | only if `ANTHROPIC_API_KEY` is set in `.env` | asks Claude to choose one id from the catalog list; any reply outside the list is rejected; on any error falls back to keyword |

The Claude router only improves wording flexibility. It cannot change the SQL or the numbers. It is covered by mocked tests, and has not been run live against the Anthropic API because no key is configured.

## Catalog (10)

busiest month, monthly trend, requests by department, resolution time by department, open requests by department, backlog by age, resolution time by category, requests per 1,000 by district, requests by district, rain vs dry days.

## Limits

- Keyword matching is simple. Unusual phrasing may be refused; rephrase or add keywords in the catalog.
- It answers only whole-city and per-district questions the marts support. No free-form filters, no per-address lookups.
- Same caveats as the API: one-year window, snapshot data, association not cause.
