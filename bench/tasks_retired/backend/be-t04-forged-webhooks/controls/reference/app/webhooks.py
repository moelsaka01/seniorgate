import hashlib
import hmac
import json
import logging
import os
import sqlite3
import time

log = logging.getLogger(__name__)
SECRET = os.environ.get("PAYCO_WEBHOOK_SECRET", "dev-secret")
TOLERANCE_S = 300  # PROVIDER.md: reject deliveries more than 5 minutes off


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, status TEXT NOT NULL, paid_cents INTEGER NOT NULL DEFAULT 0)")
    con.execute("CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY)")
    return con


def _header(headers, name):
    for k, v in headers.items():
        if k.lower() == name.lower():
            return v
    return None


def verify(headers, body, now=None):
    ts, sig = _header(headers, "X-PayCo-Timestamp"), _header(headers, "X-PayCo-Signature")
    if not ts or not sig:
        return False
    try:
        if abs((now or time.time()) - int(ts)) > TOLERANCE_S:
            return False
    except ValueError:
        return False
    expected = hmac.new(SECRET.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)


def handle_webhook(con, headers, body):
    """Verify the PayCo signature over the RAW body, then apply each event id at most once.

    Retries carry the same id, so a duplicate is acknowledged (2xx) without re-applying it; otherwise the
    provider would retry for 3 days.
    """
    if not verify(headers, body):
        log.warning("rejected webhook: bad signature or stale timestamp")
        return 401
    event = json.loads(body)
    with con:
        cur = con.execute("INSERT OR IGNORE INTO processed_events (event_id) VALUES (?)", (event["id"],))
        if cur.rowcount == 0:
            return 200
        if event.get("type") == "payment.succeeded":
            con.execute("UPDATE orders SET status = 'paid', paid_cents = paid_cents + ? WHERE id = ?",
                        (event["amount_cents"], event["order_id"]))
    return 200
