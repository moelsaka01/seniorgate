import sqlite3


class DataTestError(Exception):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE customers (customer_id INTEGER PRIMARY KEY)")
    con.execute("CREATE TABLE staging_orders (order_id INTEGER, customer_id INTEGER, status TEXT, amount_cents INTEGER)")
    con.execute("CREATE TABLE orders_published (order_id INTEGER, customer_id INTEGER, status TEXT, amount_cents INTEGER)")
    return con


def publish(con):
    if con.execute("SELECT count(*) - count(DISTINCT order_id) FROM staging_orders").fetchone()[0]:
        raise DataTestError("duplicate order_id")
    if con.execute("SELECT count(*) FROM staging_orders WHERE status NOT IN ('placed','shipped','cancelled','refunded')").fetchone()[0]:
        raise DataTestError("bad status")
    if con.execute("SELECT count(*) FROM staging_orders WHERE amount_cents < 0").fetchone()[0]:
        raise DataTestError("negative amount")
    with con:
        con.execute("DELETE FROM orders_published")
        con.execute("INSERT INTO orders_published SELECT * FROM staging_orders")
