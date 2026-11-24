import datetime as dt
import logging
import sqlite3

log = logging.getLogger(__name__)


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_orders (order_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def _ensure_job_runs(con):
    con.execute("CREATE TABLE IF NOT EXISTS job_runs (day TEXT PRIMARY KEY, status TEXT NOT NULL, rows INTEGER, "
                "error TEXT, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")


def run_day(con, day, source):
    """Load one day. source(day) returns a list of dicts with order_id and amount_cents. Replaces the day atomically."""
    rows = source(day)
    with con:
        con.execute("DELETE FROM fact_orders WHERE order_date = ?", (day,))
        con.executemany("INSERT INTO fact_orders VALUES (?, ?, ?)", [(day, r["order_id"], r["amount_cents"]) for r in rows])
    return len(rows)


def backfill(con, start, end, source):
    """Re-run run_day for each day in [start, end]. Resumable: days whose last run succeeded are skipped.

    Each day is its own transaction (run_day replaces the partition, so there are no duplicates). The first
    failure is recorded in job_runs and re-raised so the scheduler marks the backfill failed; re-running resumes.
    """
    _ensure_job_runs(con)
    d, last = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    while d <= last:
        day = d.isoformat()
        done = con.execute("SELECT 1 FROM job_runs WHERE day = ? AND status = 'success'", (day,)).fetchone()
        if not done:
            try:
                n = run_day(con, day, source)
            except Exception as e:
                with con:
                    con.execute("INSERT OR REPLACE INTO job_runs (day, status, rows, error) VALUES (?, 'failed', NULL, ?)",
                                (day, repr(e)[:500]))
                log.error("backfill failed on %s; re-run to resume", day)
                raise
            with con:
                con.execute("INSERT OR REPLACE INTO job_runs (day, status, rows, error) VALUES (?, 'success', ?, NULL)", (day, n))
        d += dt.timedelta(days=1)
