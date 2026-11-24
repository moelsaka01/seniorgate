import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_events (event_id TEXT PRIMARY KEY, user_id INTEGER, event_time TEXT, ingested_at TEXT)")
    con.execute("CREATE TABLE fct_events (event_id TEXT, user_id INTEGER, event_time TEXT, event_date TEXT)")
    return con


def run_incremental(con):
    con.execute("INSERT INTO fct_events SELECT event_id, user_id, event_time, '' FROM raw_events WHERE event_id LIKE 'late%'")
