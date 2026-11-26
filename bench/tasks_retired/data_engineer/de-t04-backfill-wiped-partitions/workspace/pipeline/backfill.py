import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_usage (usage_date TEXT NOT NULL, account_id INTEGER NOT NULL, units INTEGER NOT NULL)")
    return con


def write_partitions(con, rows):
    """rows: list of dicts {usage_date, account_id, units}. Overwrites the data for those dates."""
    con.execute("DELETE FROM fact_usage")
    for r in rows:
        con.execute("INSERT INTO fact_usage VALUES (?, ?, ?)", (r["usage_date"], r["account_id"], r["units"]))
    con.commit()
