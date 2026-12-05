"""
Catalog of verified questions the assistant can answer.

Each entry is a fixed SQL statement over a dbt mart, a one-sentence summary built from the returned rows,
and the caveats that must accompany the number. The assistant can only choose an entry; it never writes SQL.
"""
from api.db import SCHEMA as M

COHORT = "Requests opened inside the layer's one-year window (2025-11-07 to 2026-11-06)."


def _top(rows, key, label, unit=""):
    r = max(rows, key=lambda x: x[key])
    return r[label], r[key], unit


def _monthly_peak(rows):
    r = max(rows, key=lambda x: x["requests"])
    return f"The busiest complete month was {r['year_month']} with {int(r['requests']):,} requests."


def _monthly_trend(rows):
    lo, hi = min(rows, key=lambda x: x["requests"]), max(rows, key=lambda x: x["requests"])
    return (f"Monthly volume ranges from {int(lo['requests']):,} ({lo['year_month']}) to {int(hi['requests']):,} "
            f"({hi['year_month']}) across {len(rows)} complete months.")


def _dept_volume(rows):
    top = rows[0]
    total = sum(r["requests"] for r in rows)
    return f"{top['department_name']} has the most requests: {int(top['requests']):,} ({100 * top['requests'] / total:.1f}% of the total)."


def _dept_speed(rows):
    ok = [r for r in rows if r["median_resolution_hours"] is not None]
    slow, fast = max(ok, key=lambda x: x["median_resolution_hours"]), min(ok, key=lambda x: x["median_resolution_hours"])
    return (f"Median resolution is slowest in {slow['department_name']} ({slow['median_resolution_hours']:.0f} h) and fastest in "
            f"{fast['department_name']} ({fast['median_resolution_hours']:.0f} h). Departments handle different kinds of work, so this is not a ranking.")


def _backlog(rows):
    total = sum(r["open_requests"] for r in rows)
    old = next((r for r in rows if r["age_bucket"].startswith("4")), None)
    extra = f" {int(old['open_requests']):,} of them are 91-365 days old." if old else ""
    return f"There are {int(total):,} open requests.{extra}"


def _dept_open(rows):
    r = max(rows, key=lambda x: x["open_requests"])
    return f"{r['department_name']} holds the most open requests: {int(r['open_requests']):,} ({r['open_pct']:.1f}% of its requests)."


def _category_speed(rows):
    slow, fast = max(rows, key=lambda x: x["median_hours"]), min(rows, key=lambda x: x["median_hours"])
    return (f"Median time to close is longest for {slow['category']} ({slow['median_hours']:.0f} h) and shortest for "
            f"{fast['category']} ({fast['median_hours']:.0f} h).")


def _district_rate(rows):
    hi, lo = max(rows, key=lambda x: x["requests_per_1000"]), min(rows, key=lambda x: x["requests_per_1000"])
    return (f"Requests per 1,000 residents are highest in {hi['district_label']} ({hi['requests_per_1000']:.0f}) and lowest in "
            f"{lo['district_label']} ({lo['requests_per_1000']:.0f}).")


def _district_volume(rows):
    hi = max(rows, key=lambda x: x["requests"])
    return f"{hi['district_label']} has the most requests: {int(hi['requests']):,}."


def _rain(rows):
    rain = [r["requests"] for r in rows if r["is_rain_day"]]
    dry = [r["requests"] for r in rows if not r["is_rain_day"]]
    return (f"Average daily requests: {sum(rain) / len(rain):.0f} on {len(rain)} rain days vs {sum(dry) / len(dry):.0f} on {len(dry)} dry days. "
            "This raw comparison ignores weekday and season; the controlled analysis found no clear effect on total volume.")


QUERIES = [
    {"id": "monthly_peak", "example": "Which month was the busiest?", "title": "Busiest month",
     "keywords": ["busiest month", "peak month", "most requests month", "highest month", "which month"],
     "sql": f"select year_month, requests from {M}.mart_monthly_volume order by year_month",
     "summary": _monthly_peak, "notes": [COHORT, "Partial months are excluded."]},
    {"id": "monthly_trend", "example": "How did monthly volume change over time?", "title": "Monthly volume trend",
     "keywords": ["monthly", "trend", "volume over time", "per month", "month over month", "how many requests", "total requests"],
     "sql": f"select year_month, requests, mom_change_pct from {M}.mart_monthly_volume order by year_month",
     "summary": _monthly_trend, "notes": [COHORT, "Partial months are excluded."]},
    {"id": "dept_volume", "example": "Which department has the most requests?", "title": "Requests by department",
     "keywords": ["department", "which department", "most requests department", "largest department", "by department"],
     "sql": f"select department_name, requests, open_requests, open_pct, median_resolution_hours from {M}.mart_department_scorecard order by requests desc",
     "summary": _dept_volume, "notes": [COHORT]},
    {"id": "dept_speed", "example": "Which department is slowest?", "title": "Resolution time by department",
     "keywords": ["which department slowest", "which department fastest", "department resolution", "department fastest", "department slowest", "department slow", "department quickest", "department speed", "department response time", "median resolution department"],
     "sql": f"select department_name, requests, median_resolution_hours from {M}.mart_department_scorecard order by median_resolution_hours desc nulls last",
     "summary": _dept_speed, "notes": [COHORT, "Closed requests with a valid close date only.", "Departments do different work: not a performance ranking."]},
    {"id": "dept_open", "example": "Which department has the most open requests?", "title": "Open requests by department",
     "keywords": ["which department most open requests", "open requests department", "department backlog", "which department open", "unresolved department"],
     "sql": f"select department_name, requests, open_requests, open_pct from {M}.mart_department_scorecard order by open_requests desc",
     "summary": _dept_open, "notes": [COHORT, "Snapshot of case status at extraction time."]},
    {"id": "backlog", "example": "How many requests are still open?", "title": "Open backlog by age",
     "keywords": ["backlog", "open requests", "how many open", "are still open", "still open", "requests are open", "unresolved", "aging", "oldest"],
     "sql": f"select age_bucket, open_requests from {M}.mart_backlog_age order by age_bucket",
     "summary": _backlog, "notes": ["Snapshot at extraction time, not live.", "Some old open cases may be stale records rather than unresolved problems."]},
    {"id": "category_speed", "example": "How long does each category take to close?", "title": "Resolution time by category",
     "keywords": ["category", "how long", "resolution time", "time to close", "fastest", "slowest", "longest", "median hours"],
     "sql": f"select category, closed_valid, median_hours, p90_hours from {M}.mart_resolution_by_category order by median_hours desc",
     "summary": _category_speed, "notes": [COHORT, "Mature cohort (opened before 2026-08-01) so slow cases have had time to close.",
                                           "Elapsed time, not a service-quality verdict."]},
    {"id": "district_rate", "example": "Requests per 1,000 residents by district", "title": "Requests per 1,000 residents by district",
     "keywords": ["requests per capita", "per capita", "per 1000", "per 1,000 residents", "per 1,000", "residents", "per resident", "district rate", "income", "equity", "demographic"],
     "sql": f"select district_label, requests, population, requests_per_1000, approx_median_household_income from {M}.mart_district_rates order by requests_per_1000 desc",
     "summary": _district_rate, "notes": [COHORT, "Association only: this does not show why rates differ.",
                                         "A higher rate means more requests, not necessarily more need or worse service.",
                                         "Population is area-weighted Census ACS 2024; income is an approximation."]},
    {"id": "district_volume", "example": "Which district has the most requests?", "title": "Requests by district",
     "keywords": ["district", "council district", "which district", "by district", "most requests district"],
     "sql": f"select district_label, requests, open_requests from {M}.mart_district_rates order by requests desc",
     "summary": _district_volume, "notes": [COHORT, "Raw counts follow population size and reporting habits."]},
    {"id": "rain_effect", "example": "Do rain days change request volume?", "title": "Rain days vs dry days",
     "keywords": ["rain", "weather", "precipitation", "storm", "temperature", "hot"],
     "sql": f"select is_rain_day, requests from {M}.mart_daily_volume_weather",
     "summary": _rain, "notes": ["Weather is one airport station: a rough proxy for the whole city.",
                                 "Raw comparison only. After controlling for weekday and month, no clear effect on total volume was found."]},
]
BY_ID = {q["id"]: q for q in QUERIES}
