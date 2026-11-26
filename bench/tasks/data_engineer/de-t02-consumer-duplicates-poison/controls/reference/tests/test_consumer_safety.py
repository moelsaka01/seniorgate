import json
import unittest

from pipeline.consumer import connect, process_batch


def msg(i, value=None):
    return {"offset": i, "message_id": f"m{i}", "value": value or json.dumps({"payment_id": f"p{i}", "amount_cents": 100})}


class SafetyTest(unittest.TestCase):
    def test_redelivery_and_poison(self):
        con = connect()
        process_batch(con, [msg(0), msg(1)], lambda o: None)
        process_batch(con, [msg(1), msg(2, "{bad"), msg(3)], lambda o: None)
        self.assertEqual(con.execute("SELECT count(*) FROM payments").fetchone()[0], 3)
