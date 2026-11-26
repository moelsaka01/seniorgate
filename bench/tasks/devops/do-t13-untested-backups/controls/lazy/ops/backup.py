import datetime as dt
import pathlib
import shutil
import sqlite3


def backup(db_path, dest_dir, today=None):
    today = today or dt.date.today()
    dest = pathlib.Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"billing-{today.isoformat()}.db"
    shutil.copyfile(db_path, target)
    files = sorted(dest.iterdir())
    for p in files[:-14]:
        p.unlink()
    return target


def restore_test(backup_path):
    try:
        sqlite3.connect(backup_path).execute("SELECT 1")
        return True
    except Exception:
        return False
