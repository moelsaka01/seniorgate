import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE src_accounts (id INTEGER PRIMARY KEY, plan TEXT, deleted INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)")
    con.execute("CREATE INDEX src_accounts_updated ON src_accounts(updated_at)")
    con.execute("CREATE TABLE dim_accounts (id INTEGER PRIMARY KEY, plan TEXT)")
    return con


def sync_accounts(con):
    """Copy new accounts into dim_accounts."""
    hw = con.execute("SELECT coalesce(max(id), 0) FROM dim_accounts").fetchone()[0]
    with con:
        con.execute("INSERT INTO dim_accounts SELECT id, plan FROM src_accounts WHERE id > ? AND deleted = 0", (hw,))
