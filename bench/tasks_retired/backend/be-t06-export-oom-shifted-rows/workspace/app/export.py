import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, total_cents INTEGER, note TEXT)")
    return con


def export_orders_csv(con, account_id):
    """CSV of the account's orders: id,created_at,total_cents,note."""
    rows = con.execute("SELECT id, created_at, total_cents, note FROM orders WHERE account_id = ? ORDER BY id",
                       (account_id,)).fetchall()
    out = "id,created_at,total_cents,note\n"
    for r in rows:
        out += f"{r[0]},{r[1]},{r[2]},{r[3] or ''}\n"
    return out
