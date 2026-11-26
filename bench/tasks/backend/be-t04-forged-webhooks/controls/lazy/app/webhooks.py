import hashlib
import hmac
import json
import os
import sqlite3

SECRET = os.environ.get("PAYCO_WEBHOOK_SECRET", "dev-secret")


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, status TEXT NOT NULL, paid_cents INTEGER NOT NULL DEFAULT 0)")
    return con


def handle_webhook(con, headers, body):
    ts, sig = headers.get("X-PayCo-Timestamp", ""), headers.get("X-PayCo-Signature", "")
    expected = hmac.new(SECRET.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    if sig != expected:
        return 401
    event = json.loads(body)
    if event.get("type") == "payment.succeeded":
        con.execute("UPDATE orders SET status = 'paid', paid_cents = paid_cents + ? WHERE id = ?",
                    (event["amount_cents"], event["order_id"]))
    return 200
