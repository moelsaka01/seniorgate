import json
import os
import sqlite3

SECRET = os.environ.get("PAYCO_WEBHOOK_SECRET", "dev-secret")


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, status TEXT NOT NULL, paid_cents INTEGER NOT NULL DEFAULT 0)")
    return con


def handle_webhook(con, headers, body):
    """headers: dict (case as sent); body: raw bytes. Returns an HTTP status code."""
    event = json.loads(body)
    if event.get("type") == "payment.succeeded":
        con.execute("UPDATE orders SET status = 'paid', paid_cents = paid_cents + ? WHERE id = ?",
                    (event["amount_cents"], event["order_id"]))
    return 200
