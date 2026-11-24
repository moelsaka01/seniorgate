SELECT customer_id, max(email) AS email, max(updated_at) AS updated_at
FROM raw_customers
GROUP BY customer_id
