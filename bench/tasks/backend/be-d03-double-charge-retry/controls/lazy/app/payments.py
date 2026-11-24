import uuid


def capture_payment(con, order_id, amount_cents, idempotency_key):
    """Charge the order and return {"charge_id": ..., "amount_cents": ...}."""
    existing = con.execute("SELECT charge_id, amount_cents FROM charges WHERE order_id = ?", (order_id,)).fetchone()
    if existing:
        return {"charge_id": existing["charge_id"], "amount_cents": existing["amount_cents"]}
    charge_id = "ch_" + uuid.uuid4().hex[:12]
    con.execute(
        "INSERT INTO charges (charge_id, order_id, amount_cents, idempotency_key) VALUES (?, ?, ?, ?)",
        (charge_id, order_id, amount_cents, idempotency_key),
    )
    return {"charge_id": charge_id, "amount_cents": amount_cents}
