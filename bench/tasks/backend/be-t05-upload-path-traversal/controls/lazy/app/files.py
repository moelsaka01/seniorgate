import os
import pathlib


def upload_dir():
    d = pathlib.Path(os.environ.get("UPLOAD_DIR", "uploads"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_upload(filename, data):
    name = os.path.basename(filename.replace("\\", "/"))
    (upload_dir() / name).write_bytes(data)
    return name


def read_upload(name):
    return (upload_dir() / name).read_bytes()
