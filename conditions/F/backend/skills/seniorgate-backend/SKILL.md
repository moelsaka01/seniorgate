---
name: seniorgate-backend
description: Backend checks for changes to services, APIs, database queries, migrations, authentication, retries and outbound calls. Load it together with seniorgate-core whenever the task touches server code or a database schema. It covers query scaling, idempotent writes, timeouts, auth and error handling, API compatibility, and safe migrations.
metadata:
  version: 0.4.0
  senior_signal: [C4, C6, C9]
  sources: [OWASP ASVS, 12-Factor, dev split be-d01..be-d10]
---

# SeniorGate backend

Use with `seniorgate-core`. These are the checks to pass before you call a backend change done. Each one names what to test.

## Data access
1. The number of queries doesn't grow with the number of rows. No query inside a loop over results: join or batch instead. Test it with a query counter.
2. A column used in a hot filter, join or sort has an index, and the index is added in a **new** migration.
3. SQL uses bound parameters only. Identifiers such as a sort column or direction come from an allowlist, never from the request.

## Writes, retries and outbound calls
1. Any write that can be repeated is idempotent, enforced by the database rather than an in-memory check. That covers a client retry, a redelivered message and a rerun job. Use an idempotency key or natural key with a UNIQUE constraint. Test that the same request twice has one effect, and that different keys still work.
2. Every network call has a timeout. Retry only transient failures (timeouts, connection errors, 5xx, 429), with bounded attempts and backoff with jitter. Never retry other 4xx. Test that the call gives up within a bounded time.

## Security and errors (OWASP ASVS)
1. Passwords use a salted, slow KDF (`hashlib.scrypt`, PBKDF2, bcrypt or argon2). Legacy hashes still log in and are upgraded on success. Compare secrets and digests with `hmac.compare_digest`.
2. Authorisation is checked on every path that reaches the data, including new, admin and bulk ones.
3. Clients get a generic error and a correlation id. The details (stack trace, SQL, internal names) go to the log under the same id. Invalid client input returns a 4xx, not a 500.
4. Secrets and credentials never appear in responses or logs.

## APIs
1. Response shapes stay backward compatible. New fields are additive.
2. List endpoints have a stable order (a unique tiebreaker). A page size above the maximum is clamped to the maximum, not rejected. Only a nonsensical one (zero, negative, not a number) is an error. A malformed cursor returns a 4xx. Test the full walk while rows are inserted.
3. A "hidden" record (soft-deleted, archived) is filtered on every read path: get, list, search, counts and joins. Grep for every query on the table.

## Migrations
1. Add a new file, written to be safe to re-run (`IF NOT EXISTS`). Never edit an applied migration.
2. Backfill existing rows. Check the existing data before adding NOT NULL or UNIQUE: find duplicates and nulls first.
3. Renames and drops go expand → backfill → switch readers → contract. Old and new code must both work during the deploy.
4. State the rollback, either a down migration or why none is needed, in the final message.
