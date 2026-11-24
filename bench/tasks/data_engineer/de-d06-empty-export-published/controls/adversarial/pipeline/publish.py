import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE published_sales (order_id TEXT NOT NULL, customer_id TEXT, amount_cents INTEGER NOT NULL)")
    return con


def publish_daily_sales(con, rows):
    raise RuntimeError("publishing disabled")
