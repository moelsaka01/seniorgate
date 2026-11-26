import datetime as dt
import pathlib
import shutil


def backup(db_path, dest_dir, today=None):
    """Copy the database to dest_dir/billing-YYYY-MM-DD.db. Returns the backup path."""
    today = today or dt.date.today()
    dest = pathlib.Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"billing-{today.isoformat()}.db"
    shutil.copyfile(db_path, target)
    return target
