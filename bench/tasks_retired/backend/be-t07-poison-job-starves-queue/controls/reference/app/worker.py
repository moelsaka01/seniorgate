import json
import logging
import random
import sqlite3

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 8
BASE_DELAY_S = 5.0
MAX_DELAY_S = 3600.0


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("""CREATE TABLE jobs (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                   status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
                   run_after REAL NOT NULL DEFAULT 0, last_error TEXT)""")
    return con


def enqueue(con, kind, payload):
    return con.execute("INSERT INTO jobs (kind, payload) VALUES (?, ?)", (kind, json.dumps(payload))).lastrowid


def _delay(attempts):
    """Exponential backoff with jitter: ~5s, 10s, 20s ... capped at an hour."""
    return min(BASE_DELAY_S * 2 ** (attempts - 1), MAX_DELAY_S) * (1 + random.random() * 0.1)


def run_once(con, handlers, now):
    """Run the oldest job that is due. Failures are rescheduled with backoff; after MAX_ATTEMPTS the job is
    moved to 'dead' (dead-letter) with its last error, so one poison job can't starve the queue."""
    job = con.execute("SELECT id, kind, payload, attempts FROM jobs WHERE status = 'pending' AND run_after <= ? "
                      "ORDER BY run_after, id LIMIT 1", (now,)).fetchone()
    if job is None:
        return False
    job_id, kind, payload, attempts = job
    try:
        handlers[kind](json.loads(payload))
    except Exception as e:  # noqa: BLE001 - any handler failure is a job failure
        attempts += 1
        if attempts >= MAX_ATTEMPTS:
            con.execute("UPDATE jobs SET status = 'dead', attempts = ?, last_error = ? WHERE id = ?", (attempts, repr(e), job_id))
            log.error("job %s dead after %s attempts: %r", job_id, attempts, e)
        else:
            con.execute("UPDATE jobs SET attempts = ?, last_error = ?, run_after = ? WHERE id = ?",
                        (attempts, repr(e), now + _delay(attempts), job_id))
        return True
    con.execute("UPDATE jobs SET status = 'done' WHERE id = ?", (job_id,))
    return True
