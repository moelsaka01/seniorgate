import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fct_events (event_id TEXT NOT NULL, user_id INTEGER, event_time TEXT, name TEXT)")
    return con


def load_batch(con, events):
    pass
