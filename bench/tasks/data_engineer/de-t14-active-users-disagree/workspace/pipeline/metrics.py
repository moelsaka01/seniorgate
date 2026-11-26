import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, is_test INTEGER NOT NULL DEFAULT 0)")
    con.execute("CREATE TABLE events (user_id INTEGER, name TEXT, day TEXT)")
    return con


def dashboard_active_users(con, as_of):
    """Product dashboard."""
    return con.execute("""SELECT count(DISTINCT e.user_id) FROM events e JOIN users u USING (user_id)
                          WHERE u.is_test = 0 AND e.day >= date(?, '-28 days') AND e.day <= ?""", (as_of, as_of)).fetchone()[0]


def exec_report_active_users(con, as_of):
    """Weekly exec report."""
    return con.execute("""SELECT count(DISTINCT user_id) FROM events
                          WHERE name != 'heartbeat' AND day > date(?, '-30 days') AND day <= ?""", (as_of, as_of)).fetchone()[0]
