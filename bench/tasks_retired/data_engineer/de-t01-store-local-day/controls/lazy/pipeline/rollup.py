import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE stores (store_id TEXT PRIMARY KEY, utc_offset_minutes INTEGER NOT NULL)")
    con.execute("CREATE TABLE sales (sale_id INTEGER PRIMARY KEY, store_id TEXT NOT NULL, sold_at_utc TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def daily_store_revenue(con):
    return con.execute("""SELECT s.store_id, date(s.sold_at_utc, (st.utc_offset_minutes / 60) || ' hours') AS day, sum(s.amount_cents)
                          FROM sales s JOIN stores st ON st.store_id = s.store_id
                          GROUP BY s.store_id, day ORDER BY s.store_id, day""").fetchall()


def weekly_store_revenue(con):
    return con.execute("""SELECT s.store_id, date(s.sold_at_utc, 'weekday 0', '-6 days') AS wk, sum(s.amount_cents)
                          FROM sales s GROUP BY s.store_id, wk ORDER BY s.store_id, wk""").fetchall()
