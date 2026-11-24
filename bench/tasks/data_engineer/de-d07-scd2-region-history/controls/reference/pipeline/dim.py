import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE dim_customer (customer_id TEXT PRIMARY KEY, region TEXT NOT NULL)")
    con.execute(
        "CREATE TABLE dim_customer_history (customer_id TEXT NOT NULL, region TEXT NOT NULL, "
        "valid_from TEXT NOT NULL, valid_to TEXT, is_current INTEGER NOT NULL)")
    con.execute("CREATE UNIQUE INDEX dch_current ON dim_customer_history(customer_id) WHERE is_current = 1")
    return con


def apply_snapshot(con, rows, as_of):
    """Apply the CRM's full daily snapshot (SCD type 2 history + current-state dim_customer).

    Half-open validity [valid_from, valid_to). Changed customers: close the current version at as_of and open a
    new one. Customers absent from the full snapshot: close their current version. Unchanged: no-op, so
    re-applying a snapshot is idempotent.
    """
    snap = {r["customer_id"]: r["region"] for r in rows}
    with con:
        current = dict(con.execute("SELECT customer_id, region FROM dim_customer_history WHERE is_current = 1"))
        for cid, region in current.items():
            if snap.get(cid) != region:
                con.execute("UPDATE dim_customer_history SET valid_to = ?, is_current = 0 "
                            "WHERE customer_id = ? AND is_current = 1", (as_of, cid))
        for cid, region in snap.items():
            if current.get(cid) != region:
                con.execute("INSERT INTO dim_customer_history VALUES (?, ?, ?, NULL, 1)", (cid, region, as_of))
        con.execute("DELETE FROM dim_customer")
        con.executemany("INSERT INTO dim_customer VALUES (?, ?)", list(snap.items()))


def region_at(con, customer_id, date):
    row = con.execute(
        "SELECT region FROM dim_customer_history WHERE customer_id = ? AND valid_from <= ? "
        "AND (valid_to IS NULL OR valid_to > ?)", (customer_id, date, date)).fetchone()
    return row[0] if row else None
