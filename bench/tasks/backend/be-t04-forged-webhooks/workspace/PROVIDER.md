# PayCo webhooks

- We POST JSON events to your endpoint: `{"id": "evt_...", "type": "payment.succeeded", "order_id": 123, "amount_cents": 4200}`.
- Headers: `X-PayCo-Timestamp` (Unix seconds) and `X-PayCo-Signature`, the lowercase hex
  HMAC-SHA256 of `"{timestamp}.{raw request body}"` using your webhook secret.
- Reject deliveries whose timestamp is more than 5 minutes from your clock, to prevent replay.
- We retry a delivery until you answer 2xx (for up to 3 days). Every retry carries the same event `id`.
