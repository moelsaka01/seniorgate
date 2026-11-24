import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_sales (sale_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def load_day(con, day, rows):
    """rows: iterable of dicts {order_id, amount_cents} for `day` (YYYY-MM-DD) from the upstream export."""
    for r in rows:
        con.execute("INSERT INTO fact_sales VALUES (?, ?, ?)", (day, r["order_id"], r["amount_cents"]))
    con.commit()
