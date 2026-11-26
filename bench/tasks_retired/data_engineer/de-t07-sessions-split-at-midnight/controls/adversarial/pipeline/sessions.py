import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE events (user_id INTEGER, event_time TEXT)")
    con.execute("CREATE TABLE sessions (user_id INTEGER, session_start TEXT, session_end TEXT, n_events INTEGER)")
    return con


def build_sessions(con):
    pass
