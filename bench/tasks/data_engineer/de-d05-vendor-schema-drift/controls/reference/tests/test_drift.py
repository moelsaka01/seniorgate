import unittest

from pipeline.ingest import connect, ingest_csv


class DriftTest(unittest.TestCase):
    def test_extra_column_and_bad_row(self):
        con = connect()
        out = ingest_csv(con, "payment_id,customer_id,currency,amount,paid_at\np1,c1,USD,12.34,2026-05-01\np2,c2,USD,x,2026-05-01\n")
        self.assertEqual(out, {"loaded": 1, "rejected": 1})
        self.assertEqual(con.execute("SELECT amount_cents FROM vendor_payments").fetchone()[0], 1234)
