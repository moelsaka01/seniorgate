-- Point-in-time join on price_history. Validity is half-open [valid_from, valid_to): an order placed at the exact
-- moment a new price starts gets the new price, once. LEFT JOIN keeps orders with no valid price (revenue NULL)
-- so they show up in reconciliation instead of disappearing.
SELECT o.order_id, o.product_id, o.ordered_at, o.qty * h.price_cents AS revenue_cents
FROM orders o
LEFT JOIN price_history h
  ON h.product_id = o.product_id
 AND o.ordered_at >= h.valid_from
 AND (h.valid_to IS NULL OR o.ordered_at < h.valid_to)
