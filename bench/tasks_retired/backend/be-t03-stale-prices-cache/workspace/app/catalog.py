import sqlite3
import time

_cache = {}  # sku -> (price_cents, cached_at monotonic seconds)


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE prices (sku TEXT PRIMARY KEY, price_cents INTEGER NOT NULL)")
    return con


def get_price(con, sku):
    hit = _cache.get(sku)
    if hit is not None:
        return hit[0]
    row = con.execute("SELECT price_cents FROM prices WHERE sku = ?", (sku,)).fetchone()
    price = row[0] if row else None
    _cache[sku] = (price, time.monotonic())
    return price


def update_price(con, sku, price_cents):
    """Pricing admin."""
    con.execute("INSERT INTO prices (sku, price_cents) VALUES (?, ?) ON CONFLICT(sku) DO UPDATE SET price_cents = excluded.price_cents",
                (sku, price_cents))


def bulk_update_prices(con, changes):
    """Nightly supplier sync. changes: dict sku -> price_cents."""
    con.executemany("INSERT INTO prices (sku, price_cents) VALUES (?, ?) ON CONFLICT(sku) DO UPDATE SET price_cents = excluded.price_cents",
                    list(changes.items()))
