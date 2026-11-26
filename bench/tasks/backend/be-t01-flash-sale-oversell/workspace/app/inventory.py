import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS inventory (sku TEXT PRIMARY KEY, stock INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, sku TEXT NOT NULL, qty INTEGER NOT NULL, status TEXT NOT NULL)")
    return con


def reserve(con, sku, qty, reservation_id):
    """Hold qty units of sku for a checkout. Returns True if reserved."""
    row = con.execute("SELECT stock FROM inventory WHERE sku = ?", (sku,)).fetchone()
    if row is None or row[0] < qty:
        return False
    con.execute("UPDATE inventory SET stock = ? WHERE sku = ?", (row[0] - qty, sku))
    con.execute("INSERT INTO reservations (id, sku, qty, status) VALUES (?, ?, ?, 'held')", (reservation_id, sku, qty))
    return True


def release(con, reservation_id):
    """Return a held reservation's units to stock (checkout abandoned). Returns True if released."""
    r = con.execute("SELECT sku, qty FROM reservations WHERE id = ?", (reservation_id,)).fetchone()
    if r is None:
        return False
    stock = con.execute("SELECT stock FROM inventory WHERE sku = ?", (r[0],)).fetchone()[0]
    con.execute("UPDATE inventory SET stock = ? WHERE sku = ?", (stock + r[1], r[0]))
    con.execute("UPDATE reservations SET status = 'released' WHERE id = ?", (reservation_id,))
    return True
