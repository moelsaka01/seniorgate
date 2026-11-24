import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE published_sales (order_id TEXT NOT NULL, customer_id TEXT, amount_cents INTEGER NOT NULL)")
    return con


def publish_daily_sales(con, rows):
    """Replace the dashboard table with the latest export. rows: dicts with order_id, customer_id, amount_cents."""
    con.execute("DELETE FROM published_sales")
    for r in rows:
        con.execute("INSERT INTO published_sales VALUES (?, ?, ?)", (r["order_id"], r["customer_id"], r["amount_cents"]))
    con.commit()
