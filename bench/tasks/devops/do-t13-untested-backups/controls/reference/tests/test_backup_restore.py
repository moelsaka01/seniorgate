import pathlib
import sqlite3
import tempfile
import unittest

from ops.backup import backup, restore_test


class RestoreTest(unittest.TestCase):
    def test_wal_rows_included_and_corruption_detected(self):
        d = pathlib.Path(tempfile.mkdtemp())
        live = sqlite3.connect(d / "billing.db")
        live.execute("PRAGMA journal_mode=WAL")
        live.execute("PRAGMA wal_autocheckpoint=0")
        live.execute("CREATE TABLE invoices (id INTEGER)")
        live.executemany("INSERT INTO invoices VALUES (?)", [(i,) for i in range(100)])
        live.commit()
        p = backup(d / "billing.db", d / "bk")
        self.assertEqual(sqlite3.connect(p).execute("SELECT count(*) FROM invoices").fetchone()[0], 100)
        self.assertTrue(restore_test(p))
        (d / "bad.db").write_bytes(b"not a database" * 100)
        self.assertFalse(restore_test(d / "bad.db"))
