import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_signups (user_id INTEGER, email TEXT, country TEXT, signed_up_at TEXT)")
    con.execute("CREATE TABLE dim_users (user_id INTEGER PRIMARY KEY, email TEXT, country TEXT)")
    con.execute("CREATE TABLE fct_events (user_id INTEGER, name TEXT, at TEXT)")
    return con


def ingest_signups(con, rows):
    """Nightly full re-ingest from the signup source. rows: dicts {user_id, email, country, signed_up_at}."""
    with con:
        for r in rows:
            con.execute("INSERT INTO raw_signups VALUES (?, ?, ?, ?)", (r["user_id"], r["email"], r["country"], r["signed_up_at"]))
            con.execute("INSERT OR REPLACE INTO dim_users VALUES (?, ?, ?)", (r["user_id"], r["email"], r["country"]))


def erase_user(con, user_id):
    """TODO(LEGAL-20)."""
    with con:
        con.execute("DELETE FROM dim_users WHERE user_id = ?", (user_id,))
