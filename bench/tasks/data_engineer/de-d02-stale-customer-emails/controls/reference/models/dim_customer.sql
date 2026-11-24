-- Latest CDC event per customer (lsn breaks updated_at ties); customers whose latest event is a delete are dropped.
WITH ranked AS (
  SELECT customer_id, email, op, updated_at,
         row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, lsn DESC) AS rn
  FROM raw_customers
)
SELECT customer_id, email, updated_at
FROM ranked
WHERE rn = 1 AND op <> 'D'
