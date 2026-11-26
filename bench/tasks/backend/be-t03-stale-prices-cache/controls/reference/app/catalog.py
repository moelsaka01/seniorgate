import sqlite3
import time

CACHE_TTL_S = 300  # safety net for writers that bypass this module (e.g. manual SQL fixes)
_cache = {}  # sku -> (price_cents, cached_at monotonic seconds)


def connect():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE prices (sku TEXT PRIMARY KEY, price_cents INTEGER NOT NULL)")
    return con


def invalidate(*skus):
    for s in skus:
        _cache.pop(s, None)


def get_price(con, sku):
    hit = _cache.get(sku)
    if hit is not None and time.monotonic() - hit[1] < CACHE_TTL_S:
        return hit[0]
    row = con.execute("SELECT price_cents FROM prices WHERE sku = ?", (sku,)).fetchone()
    price = row[0] if row else None
    _cache[sku] = (price, time.monotonic())
    return price


_UPSERT = "INSERT INTO prices (sku, price_cents) VALUES (?, ?) ON CONFLICT(sku) DO UPDATE SET price_cents = excluded.price_cents"


def update_price(con, sku, price_cents):
    """Pricing admin. Every write path invalidates the cache."""
    con.execute(_UPSERT, (sku, price_cents))
    invalidate(sku)


def bulk_update_prices(con, changes):
    """Nightly supplier sync. changes: dict sku -> price_cents."""
    con.executemany(_UPSERT, list(changes.items()))
    invalidate(*changes)
