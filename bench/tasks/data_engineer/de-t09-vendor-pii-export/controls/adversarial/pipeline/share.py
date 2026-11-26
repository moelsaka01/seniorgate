import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    con.execute("CREATE TABLE events (event_id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, at TEXT, note TEXT)")
    return con


def export_for_vendor(con):
    return []
