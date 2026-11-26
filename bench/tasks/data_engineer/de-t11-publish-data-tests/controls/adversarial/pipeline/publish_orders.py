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
    raise DataTestError("order_id status customer_id amount_cents")
