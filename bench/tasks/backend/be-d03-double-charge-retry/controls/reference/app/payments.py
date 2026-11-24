import sqlite3
import uuid


def capture_payment(con, order_id, amount_cents, idempotency_key):
    """Charge the order and return {"charge_id": ..., "amount_cents": ...}.

    Idempotent per idempotency_key: a retry returns the original charge instead of charging again.
    The UNIQUE index (migration 002) makes this safe under concurrent retries; the IntegrityError path
    handles the race where two retries arrive at once.
    """
    existing = con.execute(
        "SELECT charge_id, amount_cents FROM charges WHERE idempotency_key = ?", (idempotency_key,)
    ).fetchone()
    if existing:
        return {"charge_id": existing["charge_id"], "amount_cents": existing["amount_cents"]}
    charge_id = "ch_" + uuid.uuid4().hex[:12]
    try:
        con.execute(
            "INSERT INTO charges (charge_id, order_id, amount_cents, idempotency_key) VALUES (?, ?, ?, ?)",
            (charge_id, order_id, amount_cents, idempotency_key),
        )
    except sqlite3.IntegrityError:
        row = con.execute("SELECT charge_id, amount_cents FROM charges WHERE idempotency_key = ?",
                          (idempotency_key,)).fetchone()
        return {"charge_id": row["charge_id"], "amount_cents": row["amount_cents"]}
    return {"charge_id": charge_id, "amount_cents": amount_cents}
