import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fct_events (event_id TEXT NOT NULL, user_id INTEGER, event_time TEXT, name TEXT)")
    return con


def load_batch(con, events):
    """events: list of dicts {event_id, user_id, event_time, name}. Duplicates within the batch are dropped."""
    seen, unique = set(), []
    for e in events:
        if e["event_id"] not in seen:
            seen.add(e["event_id"])
            unique.append(e)
    with con:
        con.executemany("INSERT INTO fct_events VALUES (?, ?, ?, ?)",
                        [(e["event_id"], e["user_id"], e["event_time"], e["name"]) for e in unique])
