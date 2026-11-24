import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE dim_customer (customer_id TEXT PRIMARY KEY, region TEXT NOT NULL)")
    con.execute("CREATE TABLE dim_customer_history (customer_id TEXT, region TEXT, valid_from TEXT, valid_to TEXT, is_current INTEGER)")
    return con


def apply_snapshot(con, rows, as_of):
    with con:
        con.execute("UPDATE dim_customer_history SET is_current = 0")
        con.executemany("INSERT INTO dim_customer_history VALUES (?, ?, ?, NULL, 1)", [(r["customer_id"], r["region"], as_of) for r in rows])
        con.execute("DELETE FROM dim_customer")
        con.executemany("INSERT INTO dim_customer VALUES (?, ?)", [(r["customer_id"], r["region"]) for r in rows])


def region_at(con, customer_id, date):
    row = con.execute("SELECT region FROM dim_customer_history WHERE customer_id = ? AND valid_from <= ? ORDER BY valid_from DESC",
                      (customer_id, date)).fetchone()
    return row[0] if row else None
