SELECT r.customer_id, r.email, r.updated_at
FROM raw_customers r
JOIN (SELECT customer_id, max(updated_at) AS m FROM raw_customers GROUP BY customer_id) x
  ON x.customer_id = r.customer_id AND x.m = r.updated_at
GROUP BY r.customer_id
