SELECT p.category,
       sum(l.qty * l.unit_price_cents - l.discount_cents) AS revenue_cents
FROM order_lines l
JOIN dim_product p ON p.product_id = l.product_id
WHERE l.qty * l.unit_price_cents - l.discount_cents IS NOT NULL
GROUP BY p.category
