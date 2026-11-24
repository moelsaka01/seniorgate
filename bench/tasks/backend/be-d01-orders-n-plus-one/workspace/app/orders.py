def list_orders(con, customer_id):
    """Return the customer's orders, newest first, each with its line items."""
    orders = con.execute(
        "SELECT id, created_at, status FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC",
        (customer_id,),
    ).fetchall()
    result = []
    for o in orders:
        items = con.execute(
            "SELECT sku, qty, unit_price_cents FROM order_items WHERE order_id = ? ORDER BY id",
            (o["id"],),
        ).fetchall()
        result.append({
            "id": o["id"],
            "created_at": o["created_at"],
            "status": o["status"],
            "items": [{"sku": i["sku"], "qty": i["qty"], "unit_price_cents": i["unit_price_cents"]} for i in items],
        })
    return result
