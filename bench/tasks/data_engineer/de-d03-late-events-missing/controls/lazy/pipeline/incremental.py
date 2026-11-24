import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_events (event_id TEXT PRIMARY KEY, user_id INTEGER, event_time TEXT, ingested_at TEXT)")
    con.execute("CREATE INDEX raw_events_ingested ON raw_events(ingested_at)")
    con.execute("CREATE INDEX raw_events_time ON raw_events(event_time)")
    con.execute("CREATE TABLE fct_events (event_id TEXT, user_id INTEGER, event_time TEXT, event_date TEXT)")
    return con


def run_incremental(con):
    con.execute("DELETE FROM fct_events")
    con.execute("INSERT INTO fct_events SELECT event_id, user_id, event_time, substr(event_time, 1, 10) FROM raw_events")
    con.commit()
