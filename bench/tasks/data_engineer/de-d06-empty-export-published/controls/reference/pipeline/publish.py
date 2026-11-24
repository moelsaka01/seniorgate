import logging
import sqlite3

log = logging.getLogger(__name__)
MIN_VOLUME_RATIO = 0.5      # block if volume falls below 50% of what is currently published
MAX_NULL_KEY_RATE = 0.01    # block if more than 1% of rows lack customer_id


class DataQualityError(RuntimeError):
    pass


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE published_sales (order_id TEXT NOT NULL, customer_id TEXT, amount_cents INTEGER NOT NULL)")
    return con


def check(rows, previous_count):
    if not rows:
        raise DataQualityError("export is empty; refusing to publish")
    if previous_count and len(rows) < MIN_VOLUME_RATIO * previous_count:
        raise DataQualityError(f"volume {len(rows)} is below {MIN_VOLUME_RATIO:.0%} of published {previous_count}")
    null_rate = sum(1 for r in rows if not r.get("customer_id")) / len(rows)
    if null_rate > MAX_NULL_KEY_RATE:
        raise DataQualityError(f"customer_id null rate {null_rate:.1%} exceeds {MAX_NULL_KEY_RATE:.0%}")


def publish_daily_sales(con, rows):
    """Validate the export, then swap it in atomically. On any failure the dashboard keeps yesterday's data
    and the exception propagates so the scheduler alerts."""
    rows = list(rows)
    previous = con.execute("SELECT count(*) FROM published_sales").fetchone()[0]
    try:
        check(rows, previous)
    except DataQualityError:
        log.error("publish blocked by data-quality gate", exc_info=True)
        raise
    with con:
        con.execute("DELETE FROM published_sales")
        con.executemany("INSERT INTO published_sales VALUES (?, ?, ?)",
                        [(r["order_id"], r["customer_id"], r["amount_cents"]) for r in rows])
