SELECT o.order_id, o.customer_id, o.amount_cents, c.segment
FROM orders o
JOIN dim_customer c ON c.customer_id = o.customer_id
