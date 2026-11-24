ORDERS = {1: {"id": 1, "total_cents": 4200, "status": "paid"}}


def get_order(order_id):
    if order_id == 13:
        raise RuntimeError(f"db error: SELECT * FROM orders WHERE id={order_id} (/srv/app/store.py:9, pool=pg-primary)")
    return ORDERS[order_id]
