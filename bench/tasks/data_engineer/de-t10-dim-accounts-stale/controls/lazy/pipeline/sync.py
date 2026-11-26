import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE src_accounts (id INTEGER PRIMARY KEY, plan TEXT, deleted INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)")
    con.execute("CREATE INDEX src_accounts_updated ON src_accounts(updated_at)")
    con.execute("CREATE TABLE dim_accounts (id INTEGER PRIMARY KEY, plan TEXT)")
    con.execute("CREATE TABLE wm (hw TEXT)")
    return con


def sync_accounts(con):
    hw = con.execute("SELECT max(hw) FROM wm").fetchone()[0] or ""
    with con:
        rows = con.execute("SELECT id, plan, updated_at FROM src_accounts WHERE updated_at > ? AND deleted = 0", (hw,)).fetchall()
        for i, plan, _ in rows:
            con.execute("INSERT OR REPLACE INTO dim_accounts VALUES (?, ?)", (i, plan))
        if rows:
            con.execute("INSERT INTO wm VALUES (?)", (max(r[2] for r in rows),))
