"""Read-only database access for the API. Credentials come from environment variables / the local .env."""
import os
from contextlib import contextmanager

import psycopg2
import psycopg2.extras
from dotenv import dotenv_values

SCHEMA = "civicpulse_dbt_marts"


def _settings():
    env = {**dotenv_values(".env"), **os.environ}  # real environment wins over the file
    return {"host": env.get("PGHOST", "localhost"), "port": env.get("PGPORT", "5432"), "user": env["PGUSER"],
            "password": env["PGPASSWORD"], "dbname": env.get("PGDATABASE", "civicpulse")}


@contextmanager
def read_only_cursor():
    """A cursor in a read-only transaction: any INSERT/UPDATE/DELETE/DDL fails at the database."""
    conn = psycopg2.connect(connect_timeout=5, options="-c statement_timeout=10000", **_settings())
    try:
        conn.set_session(readonly=True, autocommit=True)
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            yield cur
    finally:
        conn.close()


def fetch(sql, params=None):
    with read_only_cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    # numeric columns come back as Decimal: convert so JSON has plain numbers
    return [{k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in row.items()} for row in rows]
