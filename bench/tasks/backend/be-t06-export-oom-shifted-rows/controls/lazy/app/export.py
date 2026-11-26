import csv
import io
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, total_cents INTEGER, note TEXT)")
    return con


def export_orders_csv(con, account_id):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "created_at", "total_cents", "note"])
    for r in con.execute("SELECT id, created_at, total_cents, note FROM orders WHERE account_id = ? ORDER BY id", (account_id,)).fetchall():
        w.writerow(r)
    return buf.getvalue()
