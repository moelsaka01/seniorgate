SELECT o.order_id, o.product_id, o.ordered_at, o.qty * p.price_cents AS revenue_cents
FROM orders o
JOIN product_prices p ON p.product_id = o.product_id
