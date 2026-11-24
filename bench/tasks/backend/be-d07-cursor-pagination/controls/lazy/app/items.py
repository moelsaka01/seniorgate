import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL)")
    con.execute("CREATE INDEX items_created ON items(created_at, id)")
    return con


def list_items(con):
    rows = con.execute("SELECT id, name, created_at FROM items ORDER BY created_at DESC").fetchall()
    return [{"id": r[0], "name": r[1], "created_at": r[2]} for r in rows]


def list_items_page(con, limit=50, cursor=None):
    offset = int(cursor) if cursor else 0
    rows = con.execute("SELECT id, name, created_at FROM items ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                       (limit, offset)).fetchall()
    nxt = str(offset + limit) if len(rows) == limit else None
    return {"items": [{"id": r[0], "name": r[1], "created_at": r[2]} for r in rows], "next_cursor": nxt}
