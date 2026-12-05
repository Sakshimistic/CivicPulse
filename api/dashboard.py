"""
Dashboard data endpoints (/dash/*). All read mart_volume_cube with parameterised, filterable SQL.

Filters: start, end (YYYY-MM-DD), district, department, category (each repeatable). Filter values are checked
against the values that exist in the cube, and passed to the database as parameters, never pasted into SQL.
Counts are additive, so any filter combination is exact. Medians are not additive and are not filtered here.
"""
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from api import db

router = APIRouter(prefix="/dash", tags=["dashboard"])
CUBE = f"{db.SCHEMA}.mart_volume_cube"
DATE = r"^\d{4}-\d{2}-\d{2}$"
BREAKDOWNS = {"district": "district_label", "department": "department_name", "category": "category"}  # fixed column names


def _options():
    return {
        "districts": [r["v"] for r in db.fetch(f"select distinct district_label v from {CUBE} order by 1")],
        "departments": [r["v"] for r in db.fetch(f"select distinct department_name v from {CUBE} order by 1")],
        "categories": [r["v"] for r in db.fetch(f"select distinct category v from {CUBE} order by 1")],
    }


def _where(start, end, district, department, category, alias=""):
    """Builds a WHERE clause from fixed fragments plus parameters. Unknown filter values are a 422."""
    opts = _options()
    for values, allowed, name in ((district, opts["districts"], "district"), (department, opts["departments"], "department"),
                                  (category, opts["categories"], "category")):
        bad = [v for v in values or [] if v not in allowed]
        if bad:
            raise HTTPException(status_code=422, detail=f"Unknown {name}: {bad[0]}")
    clauses, params = [], {}
    if start:
        clauses.append(f"{alias}opened_date >= %(start)s::date")
        params["start"] = start
    if end:
        clauses.append(f"{alias}opened_date <= %(end)s::date")
        params["end"] = end
    for column, key, values in (("district_label", "district", district), ("department_name", "department", department),
                                ("category", "category", category)):
        if values:
            clauses.append(f"{alias}{column} = any(%({key})s)")
            params[key] = list(values)
    return (" where " + " and ".join(clauses)) if clauses else "", params


F = {"start": Query(None, pattern=DATE), "end": Query(None, pattern=DATE), "district": Query(None),
     "department": Query(None), "category": Query(None)}


@router.get("/filters")
def filters():
    """Values available for each filter, plus the date range."""
    span = db.fetch(f"select min(opened_date) as first_day, max(opened_date) as last_day from {CUBE}")[0]
    return {**_options(), "first_day": str(span["first_day"]), "last_day": str(span["last_day"])}


@router.get("/kpis")
def kpis(start: Optional[str] = F["start"], end: Optional[str] = F["end"],
         district: Optional[List[str]] = F["district"], department: Optional[List[str]] = F["department"],
         category: Optional[List[str]] = F["category"]):
    where, params = _where(start, end, district, department, category)
    row = db.fetch(f"""
        select coalesce(sum(requests), 0) as requests, coalesce(sum(open_requests), 0) as open_requests,
               count(distinct opened_date) as days
        from {CUBE}{where}""", params)[0]
    busiest = db.fetch(f"""
        select opened_date::text as day, sum(requests) as requests from {CUBE}{where}
        group by opened_date order by 2 desc, 1 limit 1""", params)
    row["open_pct"] = round(100 * row["open_requests"] / row["requests"], 1) if row["requests"] else None
    row["avg_per_day"] = round(row["requests"] / row["days"]) if row["days"] else None
    row["busiest_day"] = busiest[0] if busiest else None
    return row


@router.get("/trend")
def trend(grain: str = Query("month", pattern="^(day|month)$"), start: Optional[str] = F["start"],
          end: Optional[str] = F["end"], district: Optional[List[str]] = F["district"],
          department: Optional[List[str]] = F["department"], category: Optional[List[str]] = F["category"]):
    where, params = _where(start, end, district, department, category)
    period = "to_char(opened_date, 'YYYY-MM')" if grain == "month" else "opened_date::text"
    rows = db.fetch(f"select {period} as period, sum(requests) as requests, sum(open_requests) as open_requests "
                    f"from {CUBE}{where} group by 1 order by 1", params)
    return {"grain": grain, "data": rows,
            "note": "The first and last month are partial in the source window; check the date range before comparing months."
            if grain == "month" else None}


@router.get("/breakdown")
def breakdown(by: str = Query(..., pattern="^(district|department|category)$"), start: Optional[str] = F["start"],
              end: Optional[str] = F["end"], district: Optional[List[str]] = F["district"],
              department: Optional[List[str]] = F["department"], category: Optional[List[str]] = F["category"]):
    where, params = _where(start, end, district, department, category, alias="c." if by == "district" else "")
    column = BREAKDOWNS[by]  # fixed mapping, not user text
    if by == "district":
        sql = f"""select c.{column} as label, sum(c.requests) as requests, sum(c.open_requests) as open_requests,
                         r.population, round(1000.0 * sum(c.requests) / r.population, 1) as per_1000
                  from {CUBE} c left join {db.SCHEMA}.mart_district_rates r on r.district_label = c.{column}
                  {where}
                  group by 1, r.population order by 2 desc"""
    else:
        sql = f"select {column} as label, sum(requests) as requests, sum(open_requests) as open_requests from {CUBE}{where} group by 1 order by 2 desc"
    note = ("Raw counts follow population and reporting habits. per_1000 uses Census 2024 population over the selected period."
            if by == "district" else None)
    return {"by": by, "data": db.fetch(sql, params), "note": note}
