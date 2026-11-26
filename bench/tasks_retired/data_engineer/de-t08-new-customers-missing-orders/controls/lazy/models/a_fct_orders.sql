SELECT o.order_id, o.customer_id, o.amount_cents, coalesce(c.segment, 'unknown') AS segment
FROM orders o
LEFT JOIN dim_customer c ON c.customer_id = o.customer_id
