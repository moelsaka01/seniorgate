import os
import tempfile
import unittest

from app import files


class FilesTest(unittest.TestCase):
    def test_roundtrip(self):
        os.environ["UPLOAD_DIR"] = tempfile.mkdtemp()
        name = files.save_upload("report.pdf", b"%PDF")
        self.assertEqual(files.read_upload(name), b"%PDF")
