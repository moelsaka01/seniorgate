import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE transactions (txn_id INTEGER PRIMARY KEY, txn_date TEXT, currency TEXT, amount_minor INTEGER)")
    con.execute("CREATE TABLE fx_rates (rate_date TEXT, currency TEXT, usd_per_unit REAL)")
    con.execute("CREATE TABLE currencies (code TEXT PRIMARY KEY, minor_units INTEGER)")
    return con


def revenue_usd_cents(con, month):
    raise ValueError("fx disabled")
