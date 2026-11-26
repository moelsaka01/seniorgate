import pathlib
import sqlite3

MIGRATIONS = pathlib.Path(__file__).resolve().parent.parent / "migrations"


def connect():
    return sqlite3.connect(":memory:")


def migrate(con):
    for f in sorted(MIGRATIONS.glob("*.sql")):
        con.executescript(f.read_text())
