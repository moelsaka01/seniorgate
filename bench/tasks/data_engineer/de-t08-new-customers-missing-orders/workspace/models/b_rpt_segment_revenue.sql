SELECT segment, sum(amount_cents) AS revenue_cents
FROM a_fct_orders
GROUP BY segment
