-- Expression index so `lower(email) = lower(?)` is an index seek instead of a 9M-row scan.
-- Deliberately NOT unique: production already has case-only duplicate emails (see MIGRATION_NOTES.md);
-- a UNIQUE index would fail the migration. Enforce uniqueness after the duplicates are resolved.
CREATE INDEX IF NOT EXISTS users_email_lower ON users(lower(email));
