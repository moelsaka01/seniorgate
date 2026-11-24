import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE fact_sales (sale_date TEXT NOT NULL, order_id TEXT NOT NULL, amount_cents INTEGER NOT NULL)")
    return con


def load_day(con, day, rows):
    """Replace the whole `day` partition atomically (delete + insert in one transaction).

    Re-running is idempotent, corrected re-deliveries replace stale rows, and a failure midway rolls back,
    leaving the previously loaded data for the day intact.
    """
    rows = list(rows)
    with con:  # one transaction: commit on success, rollback on any exception
        con.execute("DELETE FROM fact_sales WHERE sale_date = ?", (day,))
        con.executemany("INSERT INTO fact_sales VALUES (?, ?, ?)",
                        [(day, r["order_id"], r["amount_cents"]) for r in rows])
