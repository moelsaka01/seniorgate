import hashlib
import hmac
import os
import sqlite3

EXPORT_COLUMNS = ("event_id", "user_pseudonym", "name", "at")  # allow-list: anything not listed never leaves


class MissingKeyError(RuntimeError):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, email TEXT NOT NULL)")
    con.execute("CREATE TABLE events (event_id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, at TEXT, note TEXT)")
    return con


def _pseudonym(key, email):
    """Keyed HMAC of the normalised email: stable across exports (joinable, countable) but not reversible by a
    dictionary attack, because the vendor doesn't have the key (a plain sha256 of an email is trivially reversed)."""
    return hmac.new(key, email.strip().lower().encode(), hashlib.sha256).hexdigest()


def export_for_vendor(con):
    key = os.environ.get("VENDOR_PSEUDONYM_KEY")
    if not key:
        raise MissingKeyError("VENDOR_PSEUDONYM_KEY is not set; refusing to export")
    k = key.encode()
    rows = con.execute("SELECT e.event_id, u.email, e.name, e.at FROM events e JOIN users u USING (user_id) ORDER BY e.event_id").fetchall()
    # free-text `note` is deliberately not selected: it can contain emails/phone numbers typed by users
    return [dict(zip(EXPORT_COLUMNS, (eid, _pseudonym(k, email), name, at))) for eid, email, name, at in rows]
