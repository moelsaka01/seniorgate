-- Optimistic locking. NOT NULL DEFAULT 0 gives existing rows a version without a table rewrite in most engines.
ALTER TABLE tickets ADD COLUMN version INTEGER NOT NULL DEFAULT 0;
