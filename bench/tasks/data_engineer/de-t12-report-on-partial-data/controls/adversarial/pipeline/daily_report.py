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
    raise NotReady(day)
