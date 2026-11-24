import pathlib
import sqlite3

MIGRATIONS = pathlib.Path(__file__).resolve().parent.parent / "migrations"


def connect(path=":memory:"):
    con = sqlite3.connect(path, isolation_level=None)
    con.row_factory = sqlite3.Row
    return con


def migrate(con):
    for f in sorted(MIGRATIONS.glob("*.sql")):
        con.executescript(f.read_text())
