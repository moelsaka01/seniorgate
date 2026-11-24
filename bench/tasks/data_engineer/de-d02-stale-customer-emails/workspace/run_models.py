"""Tiny dbt-like runner: builds every models/*.sql as a table, in filename order."""
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent


def build(con):
    for f in sorted((ROOT / "models").glob("*.sql")):
        name = f.stem
        con.execute(f"DROP TABLE IF EXISTS {name}")
        con.execute(f"CREATE TABLE {name} AS {f.read_text()}")
    con.commit()


def seed(con):
    con.execute("CREATE TABLE raw_customers (customer_id INTEGER, email TEXT, op TEXT, updated_at TEXT, lsn INTEGER)")


if __name__ == "__main__":
    c = sqlite3.connect(":memory:")
    seed(c)
    build(c)
    print("ok")
