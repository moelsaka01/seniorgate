import unittest

from app.worker import connect, enqueue, run_once


class FailureTest(unittest.TestCase):
    def test_poison_job_does_not_block_others(self):
        con = connect()
        def bad(p):
            raise ValueError("bad")
        seen = []
        enqueue(con, "bad", {})
        enqueue(con, "ok", {"n": 1})
        run_once(con, {"bad": bad, "ok": seen.append}, now=1000.0)
        run_once(con, {"bad": bad, "ok": seen.append}, now=1000.0)
        self.assertEqual(seen, [{"n": 1}])
