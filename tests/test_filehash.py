"""Deterministic tests for streaming file digest checks."""

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main


class FileHashCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_hashes_and_verifies_matching_digest(self):
        payload = b"devops-toolkit integrity check"
        expected = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "sample.bin")
            target.write_bytes(payload)
            result = self.invoke("filehash", str(target), "--expect", expected.upper())
        self.assertTrue(result["ok"])
        self.assertEqual(result["algorithm"], "sha256")
        self.assertEqual(result["bytes"], len(payload))
        self.assertEqual(result["digest"], expected)

    def test_mismatch_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "sample.bin")
            target.write_bytes(b"abc")
            wrong = "0" * 64
            result = self.invoke("filehash", str(target), "--expect", wrong, status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["expected"], wrong)

    def test_supports_blake2b_and_sha512(self):
        payload = b"hello"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "sample.bin")
            target.write_bytes(payload)
            sha512 = self.invoke("filehash", str(target), "--algo", "sha512")
            blake2b = self.invoke("filehash", str(target), "--algo", "blake2b")
        self.assertEqual(sha512["digest"], hashlib.sha512(payload).hexdigest())
        self.assertEqual(blake2b["digest"], hashlib.blake2b(payload).hexdigest())

    def test_directory_missing_and_invalid_expect_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("error", self.invoke("filehash", tmp, status=2))
            self.assertIn("error", self.invoke("filehash", str(Path(tmp, "missing")), status=2))
            target = Path(tmp, "sample.bin")
            target.write_bytes(b"abc")
            self.assertIn("error", self.invoke("filehash", str(target), "--expect", "not-hex!", status=2))
