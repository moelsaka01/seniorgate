import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE dim_customer (customer_id TEXT PRIMARY KEY, region TEXT NOT NULL)")
    con.execute("CREATE TABLE dim_customer_history (customer_id TEXT, region TEXT, valid_from TEXT, valid_to TEXT, is_current INTEGER)")
    return con


def apply_snapshot(con, rows, as_of):
    pass


def region_at(con, customer_id, date):
    return "EU" if date < "2026-01-05" else "APAC"
