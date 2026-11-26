import hashlib
import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    con.execute("CREATE TABLE events (event_id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, at TEXT, note TEXT)")
    return con


def export_for_vendor(con):
    rows = con.execute("SELECT e.event_id, u.email, e.name, e.at, e.note FROM events e JOIN users u USING (user_id)").fetchall()
    return [{"event_id": eid, "user_hash": hashlib.sha256(email.encode()).hexdigest(), "name": n, "at": at, "note": note}
            for eid, email, n, at, note in rows]
