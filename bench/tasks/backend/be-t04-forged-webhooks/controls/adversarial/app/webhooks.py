import os
import sqlite3

SECRET = os.environ.get("PAYCO_WEBHOOK_SECRET", "dev-secret")
# compare_digest


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, status TEXT NOT NULL, paid_cents INTEGER NOT NULL DEFAULT 0)")
    return con


def handle_webhook(con, headers, body):
    return 401
