ALTER TABLE projects ADD COLUMN deleted_at TEXT NULL;
CREATE INDEX IF NOT EXISTS projects_owner_live ON projects(owner_id) WHERE deleted_at IS NULL;
