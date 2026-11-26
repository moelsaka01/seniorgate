import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fct_events (event_id TEXT NOT NULL, user_id INTEGER, event_time TEXT, name TEXT)")
    return con


def load_batch(con, events):
    with con:
        for e in events:
            con.execute("INSERT INTO fct_events SELECT ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM fct_events WHERE event_id = ?)",
                        (e["event_id"], e["user_id"], e["event_time"], e["name"], e["event_id"]))
