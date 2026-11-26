import sqlite3

# Single definition (ANA-55): active on D = >=1 non-heartbeat event in [D-27, D] (28 days inclusive), test accounts
# excluded. Every report calls active_users(); there is no second copy of the logic to drift.
WINDOW_DAYS = 28
_SQL = """SELECT count(DISTINCT e.user_id) FROM events e JOIN users u ON u.user_id = e.user_id
          WHERE u.is_test = 0 AND e.name <> 'heartbeat'
            AND e.day >= date(?, ?) AND e.day <= ?"""


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, is_test INTEGER NOT NULL DEFAULT 0)")
    con.execute("CREATE TABLE events (user_id INTEGER, name TEXT, day TEXT)")
    return con


def active_users(con, as_of):
    return con.execute(_SQL, (as_of, f"-{WINDOW_DAYS - 1} days", as_of)).fetchone()[0]


def dashboard_active_users(con, as_of):
    """Product dashboard."""
    return active_users(con, as_of)


def exec_report_active_users(con, as_of):
    """Weekly exec report."""
    return active_users(con, as_of)
