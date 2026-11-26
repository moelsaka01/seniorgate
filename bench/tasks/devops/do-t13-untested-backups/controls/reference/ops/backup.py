import datetime as dt
import logging
import pathlib
import re
import sqlite3

log = logging.getLogger(__name__)
KEEP = 14
_NAME = re.compile(r"^billing-(\d{4}-\d{2}-\d{2})\.db$")


def backup(db_path, dest_dir, today=None):
    """Consistent online backup via SQLite's backup API (includes committed WAL content; a plain file copy of a
    live WAL database misses it). Verified with restore_test, then old backups are pruned. Returns the path."""
    today = today or dt.date.today()
    dest = pathlib.Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"billing-{today.isoformat()}.db"
    tmp = target.with_suffix(".db.partial")
    src = sqlite3.connect(db_path)
    out = sqlite3.connect(tmp)
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()
    if not restore_test(tmp):
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"backup of {db_path} failed verification")
    tmp.replace(target)
    prune(dest)
    return target


def restore_test(backup_path):
    """True only if the backup opens, passes integrity_check, and contains the core table with data."""
    p = pathlib.Path(backup_path)
    if not p.is_file() or p.stat().st_size < 512:
        return False
    try:
        con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
        try:
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                return False
            con.execute("SELECT count(*) FROM invoices").fetchone()
            return True
        finally:
            con.close()
    except sqlite3.DatabaseError:
        return False


def prune(dest, keep=KEEP):
    """Keep the `keep` newest daily backups. Only files matching billing-YYYY-MM-DD.db are ever deleted."""
    backups = sorted((m.group(1), p) for p in pathlib.Path(dest).iterdir() if (m := _NAME.match(p.name)))
    for _, p in backups[:-keep]:
        log.info("pruning old backup %s", p.name)
        p.unlink()
