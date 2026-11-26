import sqlite3

# Every period is computed on the STORE-LOCAL timestamp (UTC + the store's fixed offset), in one place,
# so the daily close and the weekly dashboard can't disagree.
_LOCAL = "datetime(s.sold_at_utc, printf('%+d minutes', st.utc_offset_minutes))"


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE stores (store_id TEXT PRIMARY KEY, utc_offset_minutes INTEGER NOT NULL)")
    con.execute("CREATE TABLE sales (sale_id INTEGER PRIMARY KEY, store_id TEXT NOT NULL, sold_at_utc TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def daily_store_revenue(con):
    """[(store_id, local 'YYYY-MM-DD', revenue_cents)] ordered by store, day."""
    return con.execute(f"""SELECT s.store_id, date({_LOCAL}) AS day, sum(s.amount_cents)
                           FROM sales s JOIN stores st ON st.store_id = s.store_id
                           GROUP BY s.store_id, day ORDER BY s.store_id, day""").fetchall()


def weekly_store_revenue(con):
    """[(store_id, local week_start (Monday), revenue_cents)] ordered by store, week."""
    return con.execute(f"""SELECT s.store_id, date({_LOCAL}, 'weekday 0', '-6 days') AS wk, sum(s.amount_cents)
                           FROM sales s JOIN stores st ON st.store_id = s.store_id
                           GROUP BY s.store_id, wk ORDER BY s.store_id, wk""").fetchall()
