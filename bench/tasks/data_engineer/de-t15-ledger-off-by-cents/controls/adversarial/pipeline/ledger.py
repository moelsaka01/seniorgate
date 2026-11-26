import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_payments (payment_id TEXT PRIMARY KEY, day TEXT, amount TEXT)")
    con.execute("CREATE TABLE finance_daily (day TEXT PRIMARY KEY, total_cents INTEGER)")
    return con


def build_finance_daily(con):
    raise ValueError("finance disabled")
