"""Deterministic tests for filesystem path checks."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main


class PathCheckCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_checks_files_dirs_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp, "hello.txt")
            sample.write_bytes(b"hello")
            result = self.invoke("pathcheck", str(sample), tmp, str(sample))
        self.assertTrue(result["ok"])
        self.assertEqual(result["checked"], 2)
        self.assertEqual(result["paths"][0]["kind"], "file")
        self.assertEqual(result["paths"][0]["bytes"], 5)
        self.assertEqual(result["paths"][1]["kind"], "dir")

    def test_type_mismatch_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp, "hello.txt")
            sample.write_bytes(b"hello")
            result = self.invoke("pathcheck", str(sample), "--type", "dir", status=1)
        self.assertFalse(result["ok"])
        self.assertFalse(result["paths"][0]["ok"])

    def test_missing_path_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp, "does-not-exist")
            result = self.invoke("pathcheck", str(missing), status=1)
        self.assertFalse(result["ok"])
        self.assertFalse(result["paths"][0]["exists"])
        self.assertIsNone(result["paths"][0]["kind"])

    def test_writable_flag_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp, "w.txt")
            sample.write_bytes(b"x")
            result = self.invoke("pathcheck", str(sample), "--type", "file", "--writable")
        self.assertTrue(result["ok"])
        self.assertTrue(result["require_writable"])
