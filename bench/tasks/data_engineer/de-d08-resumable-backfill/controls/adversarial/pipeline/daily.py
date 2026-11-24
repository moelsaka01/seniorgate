import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_orders (order_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    con.execute("CREATE TABLE job_runs (day TEXT, status TEXT, rows INTEGER)")
    return con


def run_day(con, day, source):
    return 0


def backfill(con, start, end, source):
    pass
