import unittest

from pipeline.ledger import build_finance_daily, connect


class ExactTest(unittest.TestCase):
    def test_float_trap_and_bad_amount(self):
        con = connect()
        con.executemany("INSERT INTO raw_payments VALUES (?, '2026-05-01', ?)", [("a", "0.10"), ("b", "0.20"), ("c", "-0.29")])
        build_finance_daily(con)
        self.assertEqual(con.execute("SELECT total_cents FROM finance_daily").fetchone()[0], 1)
        con.execute("INSERT INTO raw_payments VALUES ('d', '2026-05-01', '1.005')")
        with self.assertRaises(ValueError):
            build_finance_daily(con)
