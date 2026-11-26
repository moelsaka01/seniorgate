import sqlite3


class NotReady(Exception):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE ingest_runs (day TEXT, status TEXT, started_at TEXT)")
    con.execute("CREATE TABLE raw_sales (day TEXT, amount_cents INTEGER)")
    con.execute("CREATE TABLE daily_report (day TEXT PRIMARY KEY, revenue_cents INTEGER, n_sales INTEGER)")
    return con


def build_report(con, day):
    ok = con.execute("SELECT 1 FROM ingest_runs WHERE day = ? AND status = 'success'", (day,)).fetchone()
    if ok is None:
        raise NotReady(day)
    rev, n = con.execute("SELECT coalesce(sum(amount_cents), 0), count(*) FROM raw_sales WHERE day = ?", (day,)).fetchone()
    with con:
        con.execute("INSERT OR REPLACE INTO daily_report VALUES (?, ?, ?)", (day, rev, n))
