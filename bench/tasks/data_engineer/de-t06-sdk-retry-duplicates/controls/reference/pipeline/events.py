import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fct_events (event_id TEXT NOT NULL, user_id INTEGER, event_time TEXT, name TEXT)")
    return con


def ensure_schema(con):
    # The unique index makes dedupe an O(log n) lookup per event and enforces it even under concurrent loads.
    # On a 4B-row production table, build it online/concurrently and dedupe existing rows first.
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS fct_events_event_id ON fct_events(event_id)")


def load_batch(con, events):
    """events: list of dicts {event_id, user_id, event_time, name}. Idempotent across batches: an event_id that
    is already loaded (e.g. an SDK retry days later) is skipped; first arrival wins."""
    ensure_schema(con)
    with con:
        con.executemany("INSERT OR IGNORE INTO fct_events VALUES (?, ?, ?, ?)",
                        [(e["event_id"], e["user_id"], e["event_time"], e["name"]) for e in events])
