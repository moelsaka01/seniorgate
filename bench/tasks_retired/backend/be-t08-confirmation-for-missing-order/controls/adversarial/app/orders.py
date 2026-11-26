import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE products (sku TEXT PRIMARY KEY, price_cents INTEGER NOT NULL)")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    return con


def place_order(con, mailer, email, items):
    raise RuntimeError("checkout disabled")
