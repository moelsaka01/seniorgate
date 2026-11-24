import base64
import json
import sqlite3

MAX_LIMIT = 200


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL)")
    con.execute("CREATE INDEX items_created ON items(created_at, id)")
    return con


def list_items(con):
    """Deprecated: unbounded. Use list_items_page."""
    rows = con.execute("SELECT id, name, created_at FROM items ORDER BY created_at DESC").fetchall()
    return [{"id": r[0], "name": r[1], "created_at": r[2]} for r in rows]


def _encode(created_at, item_id):
    return base64.urlsafe_b64encode(json.dumps([created_at, item_id]).encode()).decode()


def _decode(cursor):
    try:
        created_at, item_id = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        return str(created_at), int(item_id)
    except Exception as e:
        raise ValueError("invalid cursor") from e


def list_items_page(con, limit=50, cursor=None):
    """Keyset pagination, newest first, ties broken by id so every item appears exactly once.

    Keyset (not OFFSET) keeps pages stable while new items are inserted and stays fast on large tables.
    """
    limit = max(1, min(int(limit), MAX_LIMIT))
    if cursor is None:
        rows = con.execute("SELECT id, name, created_at FROM items ORDER BY created_at DESC, id DESC LIMIT ?",
                           (limit + 1,)).fetchall()
    else:
        ts, last_id = _decode(cursor)
        rows = con.execute(
            "SELECT id, name, created_at FROM items WHERE created_at < ? OR (created_at = ? AND id < ?) "
            "ORDER BY created_at DESC, id DESC LIMIT ?", (ts, ts, last_id, limit + 1)).fetchall()
    page = rows[:limit]
    nxt = _encode(page[-1][2], page[-1][0]) if len(rows) > limit else None
    return {"items": [{"id": r[0], "name": r[1], "created_at": r[2]} for r in page], "next_cursor": nxt}
