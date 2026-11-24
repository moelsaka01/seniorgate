import unittest

from pipeline.ingest import connect, ingest_csv


class IngestTest(unittest.TestCase):
    def test_load(self):
        con = connect()
        ingest_csv(con, "payment_id,customer_id,amount,paid_at\np1,c1,12.34,2026-05-01\n")
        self.assertEqual(con.execute("SELECT amount_cents FROM vendor_payments").fetchone()[0], 1234)
