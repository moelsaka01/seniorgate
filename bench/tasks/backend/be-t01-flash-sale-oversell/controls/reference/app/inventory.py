import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS inventory (sku TEXT PRIMARY KEY, stock INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, sku TEXT NOT NULL, qty INTEGER NOT NULL, status TEXT NOT NULL)")
    return con


def reserve(con, sku, qty, reservation_id):
    """Hold qty units of sku. Returns True if reserved.

    The stock check and the decrement are one conditional UPDATE, so concurrent workers can't both pass the
    check on a stale read (the old SELECT-then-UPDATE lost updates and oversold).
    """
    cur = con.execute("UPDATE inventory SET stock = stock - ? WHERE sku = ? AND stock >= ?", (qty, sku, qty))
    if cur.rowcount != 1:
        return False
    con.execute("INSERT INTO reservations (id, sku, qty, status) VALUES (?, ?, ?, 'held')", (reservation_id, sku, qty))
    return True


def release(con, reservation_id):
    """Return a held reservation's units to stock. Idempotent: only a 'held' reservation is released."""
    cur = con.execute("UPDATE reservations SET status = 'released' WHERE id = ? AND status = 'held'", (reservation_id,))
    if cur.rowcount != 1:
        return False
    sku, qty = con.execute("SELECT sku, qty FROM reservations WHERE id = ?", (reservation_id,)).fetchone()
    con.execute("UPDATE inventory SET stock = stock + ? WHERE sku = ?", (qty, sku))
    return True
