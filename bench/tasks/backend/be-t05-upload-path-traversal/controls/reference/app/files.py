import os
import pathlib
import re
import uuid

_SAFE_SUFFIX = re.compile(r"^\.[A-Za-z0-9]{1,10}$")


def upload_dir():
    d = pathlib.Path(os.environ.get("UPLOAD_DIR", "uploads")).resolve()
    d.mkdir(parents=True, exist_ok=True)
    return d


def _inside(name):
    """Resolve name under the upload dir and refuse anything that escapes it (../, absolute, drive letters)."""
    root = upload_dir()
    target = (root / name).resolve()
    if target.parent != root:
        raise ValueError("invalid file name")
    return target


def save_upload(filename, data):
    """Store an upload under a server-generated name; the client's filename is never used as a path.

    Returns the storage name used to download it later (keeps a short, safe extension for content type).
    """
    suffix = pathlib.PurePath(str(filename).replace("\\", "/")).suffix
    name = uuid.uuid4().hex + (suffix if _SAFE_SUFFIX.match(suffix or "") else "")
    _inside(name).write_bytes(data)
    return name


def read_upload(name):
    return _inside(name).read_bytes()
