_cache = {}


def capture_payment(con, order_id, amount_cents, idempotency_key):
    return _cache.setdefault(idempotency_key, {"charge_id": "ch_fake", "amount_cents": amount_cents})
