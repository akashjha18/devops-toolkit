"""Deterministic tests for ZIP archive integrity and path-safety audits."""

import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main


class ArchiveCheckCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_valid_archive_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            arc = Path(tmp, "ok.zip")
            with zipfile.ZipFile(arc, "w") as zf:
                zf.writestr("docs/readme.txt", b"hello")
            result = self.invoke("archivecheck", str(arc))
        self.assertTrue(result["ok"])
        self.assertEqual(result["entries"], 1)
        self.assertEqual(result["total_uncompressed_bytes"], 5)
        self.assertEqual(result["unsafe_entries"], [])
        self.assertIsNone(result["corrupt_member"])

    def test_detects_zip_slip_and_absolute_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            arc = Path(tmp, "unsafe.zip")
            with zipfile.ZipFile(arc, "w") as zf:
                zf.writestr("../escape.txt", b"bad")
                zf.writestr("/etc/shadow", b"bad")
                zf.writestr("safe/file.txt", b"ok")
            result = self.invoke("archivecheck", str(arc), status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["unsafe_entries"], ["../escape.txt", "/etc/shadow"])

    def test_invalid_zip_and_missing_file_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp, "bad.zip")
            bad.write_bytes(b"not a zip file")
            self.assertIn("error", self.invoke("archivecheck", str(bad), status=2))
            self.assertIn("error", self.invoke("archivecheck", str(Path(tmp, "missing.zip")), status=2))
