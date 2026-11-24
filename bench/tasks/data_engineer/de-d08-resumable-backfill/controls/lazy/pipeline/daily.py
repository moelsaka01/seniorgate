import datetime as dt
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_orders (order_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def run_day(con, day, source):
    rows = source(day)
    with con:
        con.execute("DELETE FROM fact_orders WHERE order_date = ?", (day,))
        con.executemany("INSERT INTO fact_orders VALUES (?, ?, ?)", [(day, r["order_id"], r["amount_cents"]) for r in rows])
    return len(rows)


def backfill(con, start, end, source):
    d = dt.date.fromisoformat(start)
    while d <= dt.date.fromisoformat(end):
        run_day(con, d.isoformat(), source)
        d += dt.timedelta(days=1)
