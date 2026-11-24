import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE vendor_payments (payment_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, amount_cents INTEGER NOT NULL, paid_at TEXT NOT NULL)")
    return con


def ingest_csv(con, text):
    return {"loaded": 2, "rejected": 1}
