import sqlite3


class NotReady(Exception):
    """The day's data isn't complete yet; the scheduler should retry later (sensor semantics)."""


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE ingest_runs (day TEXT, status TEXT, started_at TEXT)")
    con.execute("CREATE TABLE raw_sales (day TEXT, amount_cents INTEGER)")
    con.execute("CREATE TABLE daily_report (day TEXT PRIMARY KEY, revenue_cents INTEGER, n_sales INTEGER)")
    return con


def is_ready(con, day):
    """Ready only if the LATEST ingest run for THIS day succeeded (a later re-run in progress or failed means the
    partition may be half-rewritten)."""
    row = con.execute("SELECT status FROM ingest_runs WHERE day = ? ORDER BY started_at DESC LIMIT 1", (day,)).fetchone()
    return row is not None and row[0] == "success"


def build_report(con, day):
    if not is_ready(con, day):
        raise NotReady(f"ingest for {day} has not completed successfully; existing report left unchanged")
    rev, n = con.execute("SELECT coalesce(sum(amount_cents), 0), count(*) FROM raw_sales WHERE day = ?", (day,)).fetchone()
    with con:
        con.execute("INSERT OR REPLACE INTO daily_report VALUES (?, ?, ?)", (day, rev, n))
