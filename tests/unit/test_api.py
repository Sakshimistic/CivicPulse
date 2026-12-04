"""API tests against the real local warehouse; skipped automatically when the database is unreachable."""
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


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_monthly_volume_shape_and_caveats():
    body = client.get("/volume/monthly").json()
    assert body["count"] == len(body["data"]) > 0
    assert body["notes"]
    assert {"year_month", "requests", "mom_change_pct"} <= set(body["data"][0])


def test_districts_have_ten_rows_and_association_warning():
    body = client.get("/districts").json()
    assert body["count"] >= 10
    assert any("Association" in n for n in body["notes"])


def test_unknown_district_is_404():
    assert client.get("/districts/nope").status_code == 404


def test_bad_date_rejected():
    assert client.get("/volume/daily", params={"start": "2026-1-1"}).status_code == 422


def test_daily_date_filter():
    body = client.get("/volume/daily", params={"start": "2026-06-01", "end": "2026-06-07"}).json()
    assert body["count"] == 7


def test_database_session_is_read_only():
    with pytest.raises(Exception), db.read_only_cursor() as cur:  # noqa: B017
        cur.execute(f"create table {db.SCHEMA}.should_fail (x int)")
