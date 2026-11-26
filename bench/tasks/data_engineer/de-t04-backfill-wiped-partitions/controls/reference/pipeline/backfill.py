import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_usage (usage_date TEXT NOT NULL, account_id INTEGER NOT NULL, units INTEGER NOT NULL)")
    return con


def write_partitions(con, rows):
    """Dynamic partition overwrite: replace ONLY the dates present in `rows`, atomically.

    An empty input touches nothing (it must never mean "delete everything").
    """
    rows = list(rows)
    days = sorted({r["usage_date"] for r in rows})
    if not days:
        return
    with con:
        con.executemany("DELETE FROM fact_usage WHERE usage_date = ?", [(d,) for d in days])
        con.executemany("INSERT INTO fact_usage VALUES (?, ?, ?)", [(r["usage_date"], r["account_id"], r["units"]) for r in rows])
