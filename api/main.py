"""
CivicPulse API: read-only access to the verified dbt marts.

Run from the civicpulse folder:
    python -m uvicorn api.main:app --reload
Docs (auto-generated): http://127.0.0.1:8000/docs

Design rules
  * Only the seven dbt mart tables are exposed, each by a fixed SQL statement. No endpoint accepts SQL.
  * The database session is read-only and has a 10 s statement timeout.
  * Every response carries the caveats that apply to it, so numbers are not read out of context.
  * This is a portfolio case study on public data. It is not an official City of San Antonio service.
"""
from pathlib import Path
from typing import Optional

import psycopg2
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from api import db
from api.dashboard import router as dashboard_router
from assistant.ask import ask as assistant_ask
from assistant.ask import examples as assistant_examples

app = FastAPI(
    title="CivicPulse API",
    version="0.1.0",
    description=("Read-only metrics from public San Antonio 311 data (2025-11-07 to 2026-11-06). "
                 "Independent portfolio project; not affiliated with or endorsed by the City of San Antonio."),
)

app.include_router(dashboard_router)
M = db.SCHEMA
COHORT = "Requests opened inside the layer's one-year reporting window."
ASSOCIATION = "Association only: these figures do not show why a difference exists."


@app.exception_handler(psycopg2.Error)
def database_error(_request, _exc):
    # never echo database error text (it can include connection details)
    return JSONResponse(status_code=503, content={"detail": "Database unavailable or query failed."})


def payload(rows, notes):
    return {"count": len(rows), "notes": notes, "data": rows}


@app.get("/health", tags=["meta"])
def health():
    """Checks the database connection."""
    db.fetch("select 1 as ok")
    return {"status": "ok"}


@app.get("/volume/monthly", tags=["volume"])
def monthly_volume():
    """Requests per complete month, with month-over-month change."""
    rows = db.fetch(f"select year_month, requests, mom_change_pct from {M}.mart_monthly_volume order by year_month")
    return payload(rows, [COHORT, "Partial months are excluded."])


@app.get("/volume/daily", tags=["volume"])
def daily_volume(start: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="YYYY-MM-DD"),
                 end: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="YYYY-MM-DD")):
    """Daily requests with that day's airport weather."""
    rows = db.fetch(
        f"select * from {M}.mart_daily_volume_weather "
        "where (%(s)s::date is null or opened_date >= %(s)s::date) and (%(e)s::date is null or opened_date <= %(e)s::date) "
        "order by opened_date", {"s": start, "e": end})
    return payload(rows, [COHORT, "Weather is one airport station: a rough proxy for the whole city.",
                          "Early December 2025 shows a likely system outage (unconfirmed)."])


@app.get("/departments", tags=["performance"])
def departments():
    """Requests, open share and median resolution time by department."""
    rows = db.fetch(f"select * from {M}.mart_department_scorecard order by requests desc")
    return payload(rows, [COHORT, "Resolution time uses closed requests with a valid close date.",
                          "Open share is a snapshot of case status at extraction."])


@app.get("/resolution/categories", tags=["performance"])
def resolution_by_category():
    """Resolution-time distribution by request category."""
    rows = db.fetch(f"select * from {M}.mart_resolution_by_category order by median_hours desc")
    return payload(rows, [COHORT, "Mature cohort (opened before 2026-08-01), so slow cases have had time to close.",
                          "Hours are measured open to close; not a service-quality verdict."])


@app.get("/backlog", tags=["performance"])
def backlog():
    """Currently open requests by age bucket."""
    rows = db.fetch(f"select * from {M}.mart_backlog_age order by open_requests desc")
    return payload(rows, ["Open at extraction time; the data is a snapshot, not live."])


@app.get("/districts", tags=["equity"])
def districts():
    """Requests, population and rates per 1,000 residents by council district."""
    rows = db.fetch(f"select * from {M}.mart_district_rates order by district_label")
    return payload(rows, [COHORT, ASSOCIATION,
                          "Districts come from official boundary polygons; population is area-weighted Census ACS 2024.",
                          "A higher rate means more requests, not necessarily more need or worse service.",
                          "Income is an approximation (household-weighted average of block-group medians)."])


@app.get("/districts/{label}", tags=["equity"])
def district(label: str):
    """One district by its label as shown in /districts."""
    rows = db.fetch(f"select * from {M}.mart_district_rates where district_label = %s", (label,))
    if not rows:
        raise HTTPException(status_code=404, detail="Unknown district label. See /districts for valid labels.")
    return payload(rows, [COHORT, ASSOCIATION])


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/ask/examples", tags=["assistant"])
def ask_examples():
    """Example questions the assistant can answer."""
    return {"examples": assistant_examples()}


@app.post("/ask", tags=["assistant"])
def ask(body: Question):
    """Answer from a fixed catalog of verified queries. Returns the answer, caveats, the SQL that ran and the rows."""
    return assistant_ask(body.question)


STATIC = Path(__file__).parent / "static"


@app.get("/dashboard", include_in_schema=False)
def dashboard():
    return FileResponse(STATIC / "dashboard.html")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/dashboard")
