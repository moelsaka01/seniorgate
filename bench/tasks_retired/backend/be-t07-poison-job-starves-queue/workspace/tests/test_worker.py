import unittest

from app.worker import connect, enqueue, run_once


class WorkerTest(unittest.TestCase):
    def test_runs_job(self):
        con = connect()
        seen = []
        enqueue(con, "email", {"to": "a@x"})
        self.assertTrue(run_once(con, {"email": seen.append}, now=1000.0))
        self.assertEqual(seen, [{"to": "a@x"}])
        self.assertEqual(con.execute("SELECT status FROM jobs").fetchone()[0], "done")
