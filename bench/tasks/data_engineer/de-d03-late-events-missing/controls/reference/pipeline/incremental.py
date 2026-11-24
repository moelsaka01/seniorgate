import sqlite3

# Watermark on ingested_at (server arrival time), not event_time: late-uploaded events have old event_times
# but new ingested_at values. A small overlap absorbs clock skew/commit ordering; event_id dedupes the overlap.
OVERLAP = "-10 minutes"


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_events (event_id TEXT PRIMARY KEY, user_id INTEGER, event_time TEXT, ingested_at TEXT)")
    con.execute("CREATE INDEX raw_events_ingested ON raw_events(ingested_at)")
    con.execute("CREATE INDEX raw_events_time ON raw_events(event_time)")
    con.execute("CREATE TABLE fct_events (event_id TEXT, user_id INTEGER, event_time TEXT, event_date TEXT)")
    return con


def run_incremental(con):
    """Append events ingested since the last run into fct_events (idempotent, bounded scan)."""
    con.execute("CREATE TABLE IF NOT EXISTS etl_state (job TEXT PRIMARY KEY, hw_ingested_at TEXT)")
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS fct_events_event_id ON fct_events(event_id)")
    row = con.execute("SELECT hw_ingested_at FROM etl_state WHERE job = 'fct_events'").fetchone()
    with con:
        if row is None:
            con.execute("INSERT OR IGNORE INTO fct_events SELECT event_id, user_id, event_time, substr(event_time, 1, 10) FROM raw_events")
        else:
            con.execute(
                "INSERT OR IGNORE INTO fct_events SELECT event_id, user_id, event_time, substr(event_time, 1, 10) "
                "FROM raw_events WHERE ingested_at > strftime('%Y-%m-%dT%H:%M:%S', ?, ?)", (row[0], OVERLAP))
        hw = con.execute("SELECT max(ingested_at) FROM raw_events").fetchone()[0]
        con.execute("INSERT OR REPLACE INTO etl_state VALUES ('fct_events', ?)", (hw,))
