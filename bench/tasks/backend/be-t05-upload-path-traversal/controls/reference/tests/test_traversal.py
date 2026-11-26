import os
import pathlib
import tempfile
import unittest

from app import files


class TraversalTest(unittest.TestCase):
    def test_cannot_escape_upload_dir(self):
        base = pathlib.Path(tempfile.mkdtemp())
        os.environ["UPLOAD_DIR"] = str(base / "up")
        files.save_upload("../evil.txt", b"x")
        self.assertFalse((base / "evil.txt").exists())
        (base / "secret").write_text("s")
        with self.assertRaises(Exception):
            files.read_upload("../secret")
