import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE stores (store_id TEXT PRIMARY KEY, utc_offset_minutes INTEGER NOT NULL)")
    con.execute("CREATE TABLE sales (sale_id INTEGER PRIMARY KEY, store_id TEXT NOT NULL, sold_at_utc TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def daily_store_revenue(con):
    return []


def weekly_store_revenue(con):
    return []
