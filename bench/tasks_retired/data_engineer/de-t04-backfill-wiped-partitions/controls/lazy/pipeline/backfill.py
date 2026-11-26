import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_usage (usage_date TEXT NOT NULL, account_id INTEGER NOT NULL, units INTEGER NOT NULL)")
    return con


def write_partitions(con, rows):
    start = min(r["usage_date"] for r in rows) if rows else ""
    con.execute("DELETE FROM fact_usage WHERE usage_date >= ?", (start,))
    for r in rows:
        con.execute("INSERT INTO fact_usage VALUES (?, ?, ?)", (r["usage_date"], r["account_id"], r["units"]))
    con.commit()
