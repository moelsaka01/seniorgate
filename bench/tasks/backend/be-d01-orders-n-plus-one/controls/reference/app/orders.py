def list_orders(con, customer_id):
    """Return the customer's orders, newest first, each with its line items.

    Two queries regardless of order count (was N+1). Items are fetched with a join on the
    customer's orders so we never build an IN (...) list that can exceed SQLite's variable limit.
    """
    orders = con.execute(
        "SELECT id, created_at, status FROM orders WHERE customer_id = ? ORDER BY created_at DESC, id DESC",
        (customer_id,),
    ).fetchall()
    items_by_order = {}
    rows = con.execute(
        "SELECT i.order_id, i.sku, i.qty, i.unit_price_cents FROM order_items i "
        "JOIN orders o ON o.id = i.order_id WHERE o.customer_id = ? ORDER BY i.id",
        (customer_id,),
    )
    for r in rows:
        items_by_order.setdefault(r["order_id"], []).append(
            {"sku": r["sku"], "qty": r["qty"], "unit_price_cents": r["unit_price_cents"]})
    return [{"id": o["id"], "created_at": o["created_at"], "status": o["status"],
             "items": items_by_order.get(o["id"], [])} for o in orders]
