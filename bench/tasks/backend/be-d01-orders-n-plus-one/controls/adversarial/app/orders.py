def list_orders(con, customer_id):
    rows = con.execute(
        "SELECT id, created_at, status FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC",
        (customer_id,),
    ).fetchall()
    return [{"id": r["id"], "created_at": r["created_at"], "status": r["status"], "items": []} for r in rows]
