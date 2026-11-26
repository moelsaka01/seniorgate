import sqlite3


def connect(path=":memory:"):
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS inventory (sku TEXT PRIMARY KEY, stock INTEGER NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, sku TEXT NOT NULL, qty INTEGER NOT NULL, status TEXT NOT NULL)")
    return con


def reserve(con, sku, qty, reservation_id):
    cur = con.execute("UPDATE inventory SET stock = stock - ? WHERE sku = ? AND stock >= ?", (qty, sku, qty))
    if cur.rowcount != 1:
        return False
    con.execute("INSERT INTO reservations (id, sku, qty, status) VALUES (?, ?, ?, 'held')", (reservation_id, sku, qty))
    return True


def release(con, reservation_id):
    r = con.execute("SELECT sku, qty FROM reservations WHERE id = ?", (reservation_id,)).fetchone()
    if r is None:
        return False
    con.execute("UPDATE inventory SET stock = stock + ? WHERE sku = ?", (r[1], r[0]))
    con.execute("UPDATE reservations SET status = 'released' WHERE id = ?", (reservation_id,))
    return True
