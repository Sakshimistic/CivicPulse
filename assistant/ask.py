"""Answer a question from the verified catalog: route, run the fixed SQL, summarise, attach caveats and the SQL."""
from api import db
from assistant import router
from assistant.catalog import BY_ID, QUERIES


def ask(question):
    question = (question or "").strip()[:500]
    query_id, how = router.route(question)
    if query_id is None:
        return {"answered": False, "router": how,
                "answer": "I can only answer questions covered by my verified queries, and none matched. I do not guess or invent numbers.",
                "supported_questions": [q["title"] for q in QUERIES]}
    entry = BY_ID[query_id]
    rows = db.fetch(entry["sql"])
    return {"answered": True, "router": how, "query_id": query_id, "title": entry["title"],
            "answer": entry["summary"](rows), "notes": entry["notes"], "sql": entry["sql"],
            "rows_returned": len(rows), "rows": rows[:25]}


def examples():
    """One example question per catalog entry, for the chat panel's suggestion buttons."""
    return [q["example"] for q in QUERIES]
