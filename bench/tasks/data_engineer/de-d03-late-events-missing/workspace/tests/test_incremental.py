import unittest

from pipeline.incremental import connect, run_incremental


class IncrementalTest(unittest.TestCase):
    def test_loads_new_events(self):
        con = connect()
        con.execute("INSERT INTO raw_events VALUES ('e1', 1, '2026-05-01T10:00:00', '2026-05-01T10:00:05')")
        run_incremental(con)
        con.execute("INSERT INTO raw_events VALUES ('e2', 2, '2026-05-01T11:00:00', '2026-05-01T11:00:02')")
        run_incremental(con)
        self.assertEqual(con.execute("SELECT count(*) FROM fct_events").fetchone()[0], 2)
