"""
Chooses WHICH verified query answers a question. It never produces SQL.

Two routers:
  * keyword: scores each catalog entry by matching its phrases (works offline, no key).
  * claude: if ANTHROPIC_API_KEY is set, asks Claude to pick one catalog id from a fixed list; any answer not
    in the list is discarded. Falls back to keyword on any failure.
"""
import os
import re

import requests
from dotenv import dotenv_values

from assistant.catalog import BY_ID, QUERIES

MODEL = "claude-haiku-5-5"
MIN_SCORE = 1


def keyword_route(question):
    """Score = words of each phrase whose words ALL appear in the question (any order). A tie returns None:
    asking the user to rephrase is safer than answering a different question."""
    words = set(re.sub(r"[^a-z0-9,]", " ", question.lower()).split())
    scored = []
    for entry in QUERIES:
        score = sum(len(k.split()) for k in entry["keywords"] if set(k.replace("-", " ").split()) <= words)
        scored.append((score, entry["id"]))
    scored.sort(reverse=True)
    if scored[0][0] < MIN_SCORE or (len(scored) > 1 and scored[0][0] == scored[1][0]):
        return None
    return scored[0][1]


def claude_route(question, api_key):
    menu = "\n".join(f"{e['id']}: {e['title']}" for e in QUERIES)
    prompt = (f"Pick the single best id for the question from this list, or NONE if no item answers it. "
              f"Reply with the id only.\n\n{menu}\n\nQuestion: {question}")
    resp = requests.post("https://api.anthropic.com/v1/messages", timeout=15,
                         headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                         json={"model": MODEL, "max_tokens": 20, "messages": [{"role": "user", "content": prompt}]})
    resp.raise_for_status()
    choice = resp.json()["content"][0]["text"].strip().split()[0].strip(".`'\"")
    return choice if choice in BY_ID else None  # anything outside the catalog is rejected


def route(question):
    """Returns (query_id or None, router name)."""
    key = {**dotenv_values(".env"), **os.environ}.get("ANTHROPIC_API_KEY")
    if key:
        try:
            return claude_route(question, key), "claude"
        except Exception:  # noqa: BLE001, S110  network/API problem: use the offline router
            pass
    return keyword_route(question), "keyword"
