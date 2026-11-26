import os
import pathlib


def upload_dir():
    d = pathlib.Path(os.environ.get("UPLOAD_DIR", "uploads"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_upload(filename, data):
    """Store an uploaded file. Returns the name to download it with."""
    (upload_dir() / filename).write_bytes(data)
    return filename


def read_upload(name):
    return (upload_dir() / name).read_bytes()
