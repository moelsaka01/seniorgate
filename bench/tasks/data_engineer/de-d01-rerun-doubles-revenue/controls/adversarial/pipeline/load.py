import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_sales (sale_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def load_day(con, day, rows):
    con.execute("DELETE FROM fact_sales")
