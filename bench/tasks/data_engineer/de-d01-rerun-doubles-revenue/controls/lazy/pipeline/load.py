import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_sales (sale_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def load_day(con, day, rows):
    for r in rows:
        exists = con.execute("SELECT 1 FROM fact_sales WHERE sale_date=? AND order_id=?", (day, r["order_id"])).fetchone()
        if not exists:
            con.execute("INSERT INTO fact_sales VALUES (?, ?, ?)", (day, r["order_id"], r["amount_cents"]))
    con.commit()
