import sqlite3

_cache = {}


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE prices (sku TEXT PRIMARY KEY, price_cents INTEGER NOT NULL)")
    return con


def get_price(con, sku):
    row = con.execute("SELECT price_cents FROM prices WHERE sku = ?", (sku,)).fetchone()
    return row[0] if row else None


def update_price(con, sku, price_cents):
    con.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (sku, price_cents))


def bulk_update_prices(con, changes):
    con.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?)", list(changes.items()))
