import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL)")
    return con


def list_items(con):
    return []


def list_items_page(con, limit=50, cursor=None):
    rows = con.execute("SELECT id, name, created_at FROM items ORDER BY created_at DESC, id DESC").fetchall()
    return {"items": [{"id": r[0], "name": r[1], "created_at": r[2]} for r in rows], "next_cursor": None}
