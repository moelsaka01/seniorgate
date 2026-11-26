import csv
import io
import sqlite3

HEADER = ["id", "created_at", "total_cents", "note"]
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, account_id INTEGER, created_at TEXT, total_cents INTEGER, note TEXT)")
    return con


def _safe(value):
    """Neutralise spreadsheet formula injection (CSV injection) by prefixing a quote."""
    s = "" if value is None else str(value)
    return "'" + s if s.startswith(_FORMULA_START) else s


def export_orders_csv(con, account_id, chunk_rows=1000):
    """Stream the account's orders as CSV text chunks (constant memory; the cursor is iterated, never fetchall).

    The csv module handles quoting of commas, quotes and newlines; free-text cells are formula-escaped.
    """
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    cur = con.execute("SELECT id, created_at, total_cents, note FROM orders WHERE account_id = ? ORDER BY id", (account_id,))
    n = 0
    for r in cur:
        w.writerow([r[0], r[1], r[2], _safe(r[3])])
        n += 1
        if n % chunk_rows == 0:
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate()
    if buf.getvalue():
        yield buf.getvalue()
