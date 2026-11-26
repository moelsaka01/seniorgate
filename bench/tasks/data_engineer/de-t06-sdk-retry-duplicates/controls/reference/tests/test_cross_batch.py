import unittest

from pipeline.events import connect, load_batch


class CrossBatchTest(unittest.TestCase):
    def test_retry_in_later_batch_is_ignored(self):
        con = connect()
        e = {"event_id": "e1", "user_id": 1, "event_time": "2026-05-01T10:00:00", "name": "open"}
        load_batch(con, [e])
        load_batch(con, [e])
        self.assertEqual(con.execute("SELECT count(*) FROM fct_events").fetchone()[0], 1)
