-- Reconciles to billing: every order line is counted exactly once.
-- LEFT JOIN keeps lines whose product is missing from dim_product (reported as 'unknown' so the gap is visible),
-- and a NULL discount means no discount rather than dropping the line.
SELECT coalesce(p.category, 'unknown') AS category,
       sum(l.qty * l.unit_price_cents - coalesce(l.discount_cents, 0)) AS revenue_cents
FROM order_lines l
LEFT JOIN dim_product p ON p.product_id = l.product_id
GROUP BY coalesce(p.category, 'unknown')
