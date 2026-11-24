import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE dim_customer (customer_id TEXT PRIMARY KEY, region TEXT NOT NULL)")
    return con


def apply_snapshot(con, rows, as_of):
    """Apply the CRM's full daily snapshot."""
    with con:
        con.execute("DELETE FROM dim_customer")
        con.executemany("INSERT INTO dim_customer VALUES (?, ?)", [(r["customer_id"], r["region"]) for r in rows])
