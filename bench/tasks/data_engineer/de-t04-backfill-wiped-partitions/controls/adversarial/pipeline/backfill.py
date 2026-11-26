import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_usage (usage_date TEXT NOT NULL, account_id INTEGER NOT NULL, units INTEGER NOT NULL)")
    return con


def write_partitions(con, rows):
    pass
