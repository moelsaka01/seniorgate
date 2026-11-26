"""Tiny dbt-like runner: builds every models/*.sql as a table, in filename order."""
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent


def seed(con):
    con.execute("CREATE TABLE orders (order_id INTEGER PRIMARY KEY, product_id INTEGER, qty INTEGER, ordered_at TEXT)")
    con.execute("CREATE TABLE product_prices (product_id INTEGER PRIMARY KEY, price_cents INTEGER)")
    con.execute("CREATE TABLE price_history (product_id INTEGER, price_cents INTEGER, valid_from TEXT, valid_to TEXT)")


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
