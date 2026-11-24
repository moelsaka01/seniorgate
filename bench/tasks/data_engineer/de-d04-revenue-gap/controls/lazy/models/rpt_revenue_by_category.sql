SELECT p.category,
       sum(l.qty * l.unit_price_cents - coalesce(l.discount_cents, 0)) AS revenue_cents
FROM order_lines l
JOIN dim_product p ON p.product_id = l.product_id
GROUP BY p.category
