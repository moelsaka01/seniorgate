import json
import unittest

from pipeline.consumer import connect, process_batch


class ConsumerTest(unittest.TestCase):
    def test_batch(self):
        con = connect()
        committed = []
        msgs = [{"offset": i, "message_id": f"m{i}", "value": json.dumps({"payment_id": f"p{i}", "amount_cents": 100})} for i in range(3)]
        process_batch(con, msgs, committed.append)
        self.assertEqual(committed[-1], 2)
        self.assertEqual(con.execute("SELECT count(*) FROM payments").fetchone()[0], 3)
