import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, total_cents INTEGER, note TEXT)")
    return con


def export_orders_csv(con, account_id):
    yield "id,created_at,total_cents,note\n"
