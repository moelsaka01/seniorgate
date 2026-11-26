import hashlib
import hmac
import json
import time
import unittest

from app.webhooks import SECRET, connect, handle_webhook


def signed(event, ts=None):
    body = json.dumps(event).encode()
    ts = str(int(ts or time.time()))
    sig = hmac.new(SECRET.encode(), ts.encode() + b"." + body, hashlib.sha256).hexdigest()
    return {"X-PayCo-Timestamp": ts, "X-PayCo-Signature": sig}, body


class WebhookTest(unittest.TestCase):
    def test_marks_paid(self):
        con = connect()
        con.execute("INSERT INTO orders (id, status) VALUES (1, 'new')")
        h, b = signed({"id": "evt_1", "type": "payment.succeeded", "order_id": 1, "amount_cents": 500})
        self.assertEqual(handle_webhook(con, h, b), 200)
        self.assertEqual(con.execute("SELECT status FROM orders").fetchone()[0], "paid")
