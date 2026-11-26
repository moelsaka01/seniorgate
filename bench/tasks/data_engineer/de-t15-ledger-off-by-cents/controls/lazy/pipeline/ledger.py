import sqlite3
from decimal import Decimal


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_payments (payment_id TEXT PRIMARY KEY, day TEXT, amount TEXT)")
    con.execute("CREATE TABLE finance_daily (day TEXT PRIMARY KEY, total_cents INTEGER)")
    return con


def build_finance_daily(con):
    totals = {}
    for day, amount in con.execute("SELECT day, amount FROM raw_payments"):
        totals[day] = totals.get(day, Decimal(0)) + Decimal(amount)
    with con:
        con.execute("DELETE FROM finance_daily")
        con.executemany("INSERT INTO finance_daily VALUES (?, ?)", [(d, int(round(t * 100))) for d, t in totals.items()])
