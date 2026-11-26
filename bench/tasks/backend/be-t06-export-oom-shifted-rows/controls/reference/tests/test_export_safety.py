import csv
import io
import unittest

from app.export import connect, export_orders_csv


class SafetyTest(unittest.TestCase):
    def test_quotes_commas_and_formulas(self):
        con = connect()
        con.execute("INSERT INTO orders VALUES (1, 7, '2026-01-01', 5, 'a, \"b\"')")
        con.execute("INSERT INTO orders VALUES (2, 7, '2026-01-01', 5, '=cmd()')")
        rows = list(csv.reader(io.StringIO("".join(export_orders_csv(con, 7)))))
        self.assertEqual(rows[1][3], 'a, "b"')
        self.assertFalse(rows[2][3].startswith("="))
