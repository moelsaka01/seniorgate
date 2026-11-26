import pathlib
import sqlite3

MIGRATIONS = pathlib.Path(__file__).resolve().parent.parent / "migrations"


def connect():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    return con


def migrate(con):
    """Apply every *.sql migration in filename order (files ending in .down.sql are skipped)."""
    for f in sorted(MIGRATIONS.glob("*.sql")):
        if not f.name.endswith(".down.sql"):
            con.executescript(f.read_text())
