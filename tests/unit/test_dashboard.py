"""Dashboard endpoint tests against the local warehouse (skipped when PostgreSQL is down)."""
import pytest
from fastapi.testclient import TestClient

from api import db
from api.main import app

client = TestClient(app, raise_server_exceptions=False)

try:
    db.fetch("select 1")
    DB_UP = True
except Exception:  # noqa: BLE001
    DB_UP = False

pytestmark = pytest.mark.skipif(not DB_UP, reason="local PostgreSQL not available")


def test_unfiltered_total_matches_fact_table():
    expected = db.fetch("select count(*) as n from civicpulse.fact_service_request where in_report_window")[0]["n"]
    assert client.get("/dash/kpis").json()["requests"] == expected


def test_date_filter_matches_independent_count():
    body = client.get("/dash/kpis", params={"start": "2026-06-01", "end": "2026-06-30"}).json()
    assert body["requests"] == 51401  # matches the dbt monthly mart and standalone SQL for June 2026


def test_filters_narrow_results_and_combine():
    allr = client.get("/dash/kpis").json()["requests"]
    one = client.get("/dash/kpis", params={"district": "District 5"}).json()["requests"]
    both = client.get("/dash/kpis", params={"district": "District 5", "category": "Animals"}).json()["requests"]
    assert both < one < allr


def test_breakdown_adds_up_to_total_for_every_dimension():
    total = client.get("/dash/kpis", params={"start": "2026-03-01"}).json()["requests"]
    for by in ("district", "department", "category"):
        rows = client.get("/dash/breakdown", params={"by": by, "start": "2026-03-01"}).json()["data"]
        assert sum(r["requests"] for r in rows) == total, by


def test_trend_adds_up_to_total():
    rows = client.get("/dash/trend", params={"grain": "day", "district": "District 1"}).json()["data"]
    assert sum(r["requests"] for r in rows) == client.get("/dash/kpis", params={"district": "District 1"}).json()["requests"]


def test_unknown_filter_value_is_rejected_not_executed():
    assert client.get("/dash/kpis", params={"district": "x'; drop table y;--"}).status_code == 422
    assert client.get("/dash/breakdown", params={"by": "reason_name"}).status_code == 422


def test_empty_result_is_handled():
    body = client.get("/dash/kpis", params={"start": "2026-11-06", "end": "2026-11-06", "district": "District 8",
                                            "category": "Scooters"}).json()
    assert body["requests"] >= 0 and "open_pct" in body


def test_dashboard_page_is_served():
    page = client.get("/dashboard")
    assert page.status_code == 200 and "CivicPulse" in page.text
