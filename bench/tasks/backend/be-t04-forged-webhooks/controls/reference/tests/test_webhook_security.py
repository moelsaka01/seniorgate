import json
import unittest

from app.webhooks import connect, handle_webhook
from tests.test_webhooks import signed


class SecurityTest(unittest.TestCase):
    def test_unsigned_rejected_and_retry_applied_once(self):
        con = connect()
        con.execute("INSERT INTO orders (id, status) VALUES (1, 'new')")
        ev = {"id": "evt_1", "type": "payment.succeeded", "order_id": 1, "amount_cents": 500}
        self.assertEqual(handle_webhook(con, {}, json.dumps(ev).encode()), 401)
        h, b = signed(ev)
        handle_webhook(con, h, b)
        handle_webhook(con, h, b)
        self.assertEqual(con.execute("SELECT paid_cents FROM orders").fetchone()[0], 500)
