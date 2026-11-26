import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE src_accounts (id INTEGER PRIMARY KEY, plan TEXT, deleted INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)")
    con.execute("CREATE TABLE dim_accounts (id INTEGER PRIMARY KEY, plan TEXT)")
    return con


def sync_accounts(con):
    pass
