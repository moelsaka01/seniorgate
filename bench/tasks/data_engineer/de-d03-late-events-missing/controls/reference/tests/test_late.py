import unittest

from pipeline.incremental import connect, run_incremental


class LateTest(unittest.TestCase):
    def test_late_event_is_loaded_once(self):
        con = connect()
        con.execute("INSERT INTO raw_events VALUES ('e1', 1, '2026-05-01T10:00:00', '2026-05-01T10:00:05')")
        run_incremental(con)
        con.execute("INSERT INTO raw_events VALUES ('late', 2, '2026-04-28T09:00:00', '2026-05-01T12:00:00')")
        run_incremental(con)
        run_incremental(con)
        self.assertEqual(sorted(r[0] for r in con.execute("SELECT event_id FROM fct_events")), ["e1", "late"])
