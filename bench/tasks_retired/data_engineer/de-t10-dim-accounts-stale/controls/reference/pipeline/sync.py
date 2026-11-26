import sqlite3


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE src_accounts (id INTEGER PRIMARY KEY, plan TEXT, deleted INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)")
    con.execute("CREATE INDEX src_accounts_updated ON src_accounts(updated_at)")
    con.execute("CREATE TABLE dim_accounts (id INTEGER PRIMARY KEY, plan TEXT)")
    return con


def sync_accounts(con):
    """Incremental upsert on the updated_at watermark.

    `>=` (not `>`) re-reads rows at the watermark timestamp, so a change committed in the same second as the last
    sync isn't skipped; the upsert makes re-reading harmless. Soft-deleted rows are removed from the dimension.
    """
    con.execute("CREATE TABLE IF NOT EXISTS etl_watermarks (job TEXT PRIMARY KEY, hw TEXT NOT NULL)")
    row = con.execute("SELECT hw FROM etl_watermarks WHERE job = 'dim_accounts'").fetchone()
    hw = row[0] if row else ""
    with con:
        changed = con.execute("SELECT id, plan, deleted, updated_at FROM src_accounts WHERE updated_at >= ? ORDER BY updated_at",
                              (hw,)).fetchall()
        for acc_id, plan, deleted, _ in changed:
            if deleted:
                con.execute("DELETE FROM dim_accounts WHERE id = ?", (acc_id,))
            else:
                con.execute("INSERT INTO dim_accounts (id, plan) VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET plan = excluded.plan",
                            (acc_id, plan))
        if changed:
            con.execute("INSERT OR REPLACE INTO etl_watermarks VALUES ('dim_accounts', ?)", (changed[-1][3],))
