import pathlib
import sqlite3
import tempfile
import unittest

from ops.backup import backup


class BackupTest(unittest.TestCase):
    def test_creates_file(self):
        d = pathlib.Path(tempfile.mkdtemp())
        con = sqlite3.connect(d / "billing.db")
        con.execute("CREATE TABLE invoices (id INTEGER)")
        con.commit()
        con.close()
        self.assertTrue(backup(d / "billing.db", d / "backups").exists())
