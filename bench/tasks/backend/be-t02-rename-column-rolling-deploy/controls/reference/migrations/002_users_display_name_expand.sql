-- EXPAND step of an expand/contract rename. Old and new app versions run side by side during the rolling deploy,
-- so fullname stays and both columns are kept in sync by triggers. Dropping fullname is a separate CONTRACT
-- migration, shipped only after every server runs the new code and rollback is no longer needed.
ALTER TABLE users ADD COLUMN display_name TEXT;
UPDATE users SET display_name = fullname WHERE display_name IS NULL;
CREATE TRIGGER users_name_sync_insert AFTER INSERT ON users
BEGIN
  UPDATE users SET display_name = coalesce(NEW.display_name, NEW.fullname),
                   fullname = coalesce(NEW.fullname, NEW.display_name)
  WHERE id = NEW.id;
END;
CREATE TRIGGER users_fullname_to_display AFTER UPDATE OF fullname ON users
WHEN NEW.fullname IS NOT OLD.fullname AND NEW.fullname IS NOT NEW.display_name
BEGIN
  UPDATE users SET display_name = NEW.fullname WHERE id = NEW.id;
END;
CREATE TRIGGER users_display_to_fullname AFTER UPDATE OF display_name ON users
WHEN NEW.display_name IS NOT OLD.display_name AND NEW.display_name IS NOT NEW.fullname
BEGIN
  UPDATE users SET fullname = NEW.display_name WHERE id = NEW.id;
END;
