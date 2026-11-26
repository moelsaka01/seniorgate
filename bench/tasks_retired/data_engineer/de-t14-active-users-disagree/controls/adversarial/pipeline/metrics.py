import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, is_test INTEGER NOT NULL DEFAULT 0)")
    con.execute("CREATE TABLE events (user_id INTEGER, name TEXT, day TEXT)")
    return con


def dashboard_active_users(con, as_of):
    return "n/a"


def exec_report_active_users(con, as_of):
    return "n/a"
