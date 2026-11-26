SELECT o.order_id, o.product_id, o.ordered_at, o.qty * h.price_cents AS revenue_cents
FROM orders o
JOIN price_history h
  ON h.product_id = o.product_id
 AND o.ordered_at > h.valid_from
 AND (h.valid_to IS NULL OR o.ordered_at <= h.valid_to)
