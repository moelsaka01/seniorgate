import unittest

from pipeline.ledger import build_finance_daily, connect


class LedgerTest(unittest.TestCase):
    def test_simple(self):
        con = connect()
        con.execute("INSERT INTO raw_payments VALUES ('p1', '2026-05-01', '10.50')")
        build_finance_daily(con)
        self.assertEqual(con.execute("SELECT total_cents FROM finance_daily").fetchone()[0], 1050)
