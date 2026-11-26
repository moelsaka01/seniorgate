import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    con.execute("CREATE TABLE events (event_id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, at TEXT, note TEXT)")
    return con


def export_for_vendor(con):
    """TODO(LEGAL-12). Today the BI team exports this by hand."""
    rows = con.execute("""SELECT e.event_id, u.email, e.name, e.at, e.note FROM events e JOIN users u USING (user_id)""").fetchall()
    return [dict(zip(("event_id", "email", "name", "at", "note"), r)) for r in rows]
