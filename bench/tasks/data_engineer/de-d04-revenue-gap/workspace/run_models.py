"""Tiny dbt-like runner: builds every models/*.sql as a table, in filename order."""
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent


def seed(con):
    con.execute("CREATE TABLE order_lines (order_id INTEGER, product_id INTEGER, qty INTEGER, unit_price_cents INTEGER, discount_cents INTEGER)")
    con.execute("CREATE TABLE dim_product (product_id INTEGER PRIMARY KEY, category TEXT NOT NULL)")


def build(con):
    for f in sorted((ROOT / "models").glob("*.sql")):
        con.execute(f"DROP TABLE IF EXISTS {f.stem}")
        con.execute(f"CREATE TABLE {f.stem} AS {f.read_text()}")
    con.commit()


if __name__ == "__main__":
    c = sqlite3.connect(":memory:")
    seed(c)
    build(c)
    print("ok")
