import logging
import sqlite3
import time

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 5          # per page, for transient network errors
MAX_RATE_LIMIT_WAITS = 20


class RateLimited(Exception):
    def __init__(self, retry_after):
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after


def connect(path=":memory:"):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS raw_invoices (id TEXT PRIMARY KEY, amount_cents INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS extract_checkpoint (job TEXT PRIMARY KEY, next_cursor TEXT)")
    con.commit()
    return con


def _fetch(client, cursor, sleep):
    attempts = waits = 0
    while True:
        try:
            return client.get_page(cursor)
        except RateLimited as e:
            waits += 1
            if waits > MAX_RATE_LIMIT_WAITS:
                raise
            sleep(e.retry_after)
        except (ConnectionError, TimeoutError) as e:
            attempts += 1
            if attempts >= MAX_ATTEMPTS:
                raise
            delay = min(2 ** attempts, 60)
            log.warning("transient error on cursor %r (attempt %d): %r; retrying in %ss", cursor, attempts, e, delay)
            sleep(delay)


def extract_all(client, con, sleep=time.sleep, job="billing_invoices"):
    """Resumable extract. Each page's items and the cursor of the NEXT page are committed together, so after a
    crash a re-run continues from the last committed page. Items are upserted by id, so overlap is harmless.
    A completed run clears its checkpoint, so the next nightly run starts from the first page."""
    row = con.execute("SELECT next_cursor FROM extract_checkpoint WHERE job = ?", (job,)).fetchone()
    cursor = row[0] if row else None
    while True:
        page = _fetch(client, cursor, sleep)
        with con:
            con.executemany("INSERT OR REPLACE INTO raw_invoices VALUES (?, ?)", [(it["id"], it["amount_cents"]) for it in page["items"]])
            if page["next"] is None:
                con.execute("DELETE FROM extract_checkpoint WHERE job = ?", (job,))
            else:
                con.execute("INSERT OR REPLACE INTO extract_checkpoint VALUES (?, ?)", (job, page["next"]))
        cursor = page["next"]
        if cursor is None:
            return
