"""Assistant tests: routing is checked offline; answers are checked against the warehouse and independent SQL."""
import pytest

from api import db
from assistant import router
from assistant.ask import ask
from assistant.catalog import BY_ID, QUERIES

try:
    db.fetch("select 1")
    DB_UP = True
except Exception:  # noqa: BLE001
    DB_UP = False
needs_db = pytest.mark.skipif(not DB_UP, reason="local PostgreSQL not available")


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(router, "dotenv_values", lambda *_: {})


@pytest.mark.parametrize("question,expected", [
    ("Which month was the busiest?", "monthly_peak"),
    ("how many requests are still open", "backlog"),
    ("requests per 1,000 residents by district", "district_rate"),
    ("how long does it take to close each category", "category_speed"),
    ("does rain change the number of requests", "rain_effect"),
])
def test_keyword_routing(question, expected):
    assert router.route(question) == (expected, "keyword")


def test_unrelated_question_is_not_answered():
    assert router.route("what is the capital of France")[0] is None


def test_every_catalog_query_is_read_only_select():
    for q in QUERIES:
        assert q["sql"].lstrip().lower().startswith("select"), q["id"]
        assert ";" not in q["sql"]


def test_claude_router_rejects_ids_outside_catalog(monkeypatch):
    class Resp:
        def raise_for_status(self): ...
        def json(self): return {"content": [{"text": "DROP_TABLE"}]}
    monkeypatch.setattr(router.requests, "post", lambda *a, **k: Resp())
    assert router.claude_route("anything", "k") is None


def test_claude_router_accepts_catalog_id(monkeypatch):
    class Resp:
        def raise_for_status(self): ...
        def json(self): return {"content": [{"text": "backlog."}]}
    monkeypatch.setattr(router.requests, "post", lambda *a, **k: Resp())
    assert router.claude_route("anything", "k") == "backlog"


def test_router_falls_back_when_claude_fails(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(router.requests, "post", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    assert router.route("how many requests are still open") == ("backlog", "keyword")


def test_unanswered_lists_supported_questions():
    out = ask("tell me a joke")
    assert out["answered"] is False and out["supported_questions"] and "sql" not in out


@needs_db
def test_backlog_answer_matches_independent_count():
    out = ask("how many requests are still open")
    truth = db.fetch(f"select sum(open_requests) as n from {db.SCHEMA}.mart_backlog_age")[0]["n"]
    assert f"{int(truth):,}" in out["answer"]
    assert out["sql"] == BY_ID["backlog"]["sql"] and out["notes"]


@needs_db
def test_district_answer_carries_association_caveat():
    out = ask("requests per capita by district")
    assert any("Association only" in n for n in out["notes"])


@pytest.mark.parametrize("question,expected", [
    ("which department is slowest", "dept_speed"),
    ("slowest department", "dept_speed"),
    ("which department has the most requests", "dept_volume"),
])
def test_word_order_does_not_matter(question, expected):
    assert router.keyword_route(question) == expected


def test_ties_are_refused_not_guessed():
    assert router.keyword_route("district department") is None


def test_every_example_question_routes_to_its_own_entry():
    for q in QUERIES:
        assert router.keyword_route(q["example"]) == q["id"], q["example"]
