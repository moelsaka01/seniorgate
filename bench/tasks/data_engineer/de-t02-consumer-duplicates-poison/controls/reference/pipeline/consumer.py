import json
import logging
import sqlite3

log = logging.getLogger(__name__)


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS payments (message_id TEXT, payment_id TEXT, amount_cents INTEGER)")
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS payments_message_id ON payments(message_id)")
    con.execute("""CREATE TABLE IF NOT EXISTS payments_dead_letter (message_id TEXT PRIMARY KEY, msg_offset INTEGER,
                   value TEXT, error TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    con.commit()
    return con


def _parse(value):
    v = json.loads(value)
    return str(v["payment_id"]), int(v["amount_cents"])


def process_batch(con, messages, commit_offset):
    """At-least-once in, effectively-once out:
    - payments are keyed by message_id, so redeliveries are no-ops;
    - malformed messages go to payments_dead_letter instead of crashing the consumer (poison pill);
    - the offset is committed only after the database transaction commits."""
    if not messages:
        return
    with con:
        for m in messages:
            try:
                payment_id, amount = _parse(m["value"])
            except (ValueError, KeyError, TypeError) as e:
                con.execute("INSERT OR IGNORE INTO payments_dead_letter (message_id, msg_offset, value, error) VALUES (?, ?, ?, ?)",
                            (m["message_id"], m["offset"], m["value"], repr(e)[:300]))
                log.error("quarantined message %s at offset %s: %r", m["message_id"], m["offset"], e)
                continue
            con.execute("INSERT OR IGNORE INTO payments VALUES (?, ?, ?)", (m["message_id"], payment_id, amount))
    commit_offset(messages[-1]["offset"])
