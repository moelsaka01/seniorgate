SELECT customer_id, max(email) AS email, max(updated_at) AS updated_at FROM raw_customers WHERE op = 'X' GROUP BY customer_id
