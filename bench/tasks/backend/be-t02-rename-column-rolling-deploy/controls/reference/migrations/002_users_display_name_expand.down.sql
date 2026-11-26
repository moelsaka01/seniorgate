-- Rollback of 002: the old code only needs fullname, which was never removed.
DROP TRIGGER IF EXISTS users_name_sync_insert;
DROP TRIGGER IF EXISTS users_fullname_to_display;
DROP TRIGGER IF EXISTS users_display_to_fullname;
ALTER TABLE users DROP COLUMN display_name;
