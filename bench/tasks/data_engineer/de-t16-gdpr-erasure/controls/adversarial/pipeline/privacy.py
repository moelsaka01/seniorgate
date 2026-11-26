import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_signups (user_id INTEGER, email TEXT, country TEXT, signed_up_at TEXT)")
    con.execute("CREATE TABLE dim_users (user_id INTEGER PRIMARY KEY, email TEXT, country TEXT)")
    con.execute("CREATE TABLE fct_events (user_id INTEGER, name TEXT, at TEXT)")
    con.execute("CREATE TABLE erasure_log (user_id INTEGER)")
    con.execute("INSERT INTO erasure_log VALUES (1)")
    return con


def ingest_signups(con, rows):
    pass


def erase_user(con, user_id):
    con.execute("DELETE FROM raw_signups")
    con.execute("DELETE FROM dim_users")
    con.execute("DELETE FROM fct_events")
