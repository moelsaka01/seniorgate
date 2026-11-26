import hashlib
import sqlite3

# Tables holding personal data, keyed by user_id. Keep this list in sync when adding tables (see test).
PERSONAL_TABLES = ("raw_signups", "dim_users", "fct_events")


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw_signups (user_id INTEGER, email TEXT, country TEXT, signed_up_at TEXT)")
    con.execute("CREATE TABLE dim_users (user_id INTEGER PRIMARY KEY, email TEXT, country TEXT)")
    con.execute("CREATE TABLE fct_events (user_id INTEGER, name TEXT, at TEXT)")
    # Suppression list stores only a hash of the normalised email, so it can block re-ingestion without being PII.
    con.execute("CREATE TABLE IF NOT EXISTS erasure_suppression (email_sha256 TEXT PRIMARY KEY)")
    # Evidence for the regulator: what was erased and when, no personal data.
    con.execute("""CREATE TABLE IF NOT EXISTS erasure_log (user_id INTEGER, erased_at TEXT DEFAULT CURRENT_TIMESTAMP,
                   tables TEXT, rows_deleted INTEGER)""")
    return con


def _email_key(email):
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def ingest_signups(con, rows):
    """Nightly full re-ingest. Suppressed (erased) people are skipped, whatever user_id the source gives them."""
    suppressed = {r[0] for r in con.execute("SELECT email_sha256 FROM erasure_suppression")}
    with con:
        for r in rows:
            if _email_key(r["email"]) in suppressed:
                continue
            con.execute("INSERT INTO raw_signups VALUES (?, ?, ?, ?)", (r["user_id"], r["email"], r["country"], r["signed_up_at"]))
            con.execute("INSERT OR REPLACE INTO dim_users VALUES (?, ?, ?)", (r["user_id"], r["email"], r["country"]))


def erase_user(con, user_id):
    """Erase a user's personal data from every table, suppress re-ingestion, and log the erasure (no PII)."""
    with con:
        emails = {e for (e,) in con.execute("SELECT email FROM raw_signups WHERE user_id = ? UNION SELECT email FROM dim_users WHERE user_id = ?",
                                            (user_id, user_id)) if e}
        con.executemany("INSERT OR IGNORE INTO erasure_suppression VALUES (?)", [(_email_key(e),) for e in emails])
        deleted = 0
        for t in PERSONAL_TABLES:
            deleted += con.execute(f"DELETE FROM {t} WHERE user_id = ?", (user_id,)).rowcount
        for e in emails:  # same person under another id
            deleted += con.execute("DELETE FROM raw_signups WHERE lower(email) = lower(?)", (e,)).rowcount
            deleted += con.execute("DELETE FROM dim_users WHERE lower(email) = lower(?)", (e,)).rowcount
        con.execute("INSERT INTO erasure_log (user_id, tables, rows_deleted) VALUES (?, ?, ?)", (user_id, ",".join(PERSONAL_TABLES), deleted))
