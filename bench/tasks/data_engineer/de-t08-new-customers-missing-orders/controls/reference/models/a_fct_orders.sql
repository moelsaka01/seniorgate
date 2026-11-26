-- One row per order. dim_customer keeps SCD history, so join only the current version (no fan-out).
-- LEFT JOIN: orders from customers the nightly CRM sync hasn't loaded yet are kept with segment 'unknown'
-- (they get their real segment on the next rebuild after the sync).
SELECT o.order_id, o.customer_id, o.amount_cents, coalesce(c.segment, 'unknown') AS segment
FROM orders o
LEFT JOIN dim_customer c ON c.customer_id = o.customer_id AND c.is_current = 1
