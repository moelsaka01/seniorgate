import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS inventory (sku TEXT PRIMARY KEY, stock INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, sku TEXT NOT NULL, qty INTEGER NOT NULL, status TEXT NOT NULL)")
    return con


def reserve(con, sku, qty, reservation_id):
    return False


def release(con, reservation_id):
    return False
