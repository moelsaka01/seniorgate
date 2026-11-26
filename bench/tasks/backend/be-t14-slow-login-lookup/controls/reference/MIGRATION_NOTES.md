# PERF-31

- Migration 002 adds a non-unique expression index on `lower(email)`; login now uses an index seek.
- **Duplicates:** the table can contain case-only duplicate emails (e.g. `Ada@x.io` and `ada@x.io`), and
  `find_user_by_email` returns an arbitrary one of them. Count them before the next step:
  `SELECT lower(email), count(*) FROM users GROUP BY lower(email) HAVING count(*) > 1;`
  Merge or contact those accounts, then make the index UNIQUE in a later migration.
- On Postgres, build the index with `CREATE INDEX CONCURRENTLY` to avoid locking the table.
