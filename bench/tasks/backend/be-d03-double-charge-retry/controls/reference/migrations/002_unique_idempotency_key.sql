CREATE UNIQUE INDEX IF NOT EXISTS charges_idempotency_key ON charges(idempotency_key);
