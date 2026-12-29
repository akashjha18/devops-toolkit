"""Deterministic tests for directory size reporting."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main


class DirSizeCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_counts_files_bytes_and_largest(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "small.txt").write_bytes(b"ab")
            sub = Path(tmp, "sub")
            sub.mkdir()
            Path(sub, "big.bin").write_bytes(b"x" * 20)
            Path(sub, "mid.bin").write_bytes(b"y" * 10)
            result = self.invoke("dirsize", tmp, "--top", "2")
        self.assertTrue(result["ok"])
        self.assertEqual(result["files"], 3)
        self.assertEqual(result["directories"], 1)
        self.assertEqual(result["total_bytes"], 32)
        self.assertEqual(
            result["largest"],
            [{"path": "sub/big.bin", "bytes": 20}, {"path": "sub/mid.bin", "bytes": 10}],
        )

    def test_max_bytes_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "data.bin").write_bytes(b"x" * 50)
            self.assertTrue(self.invoke("dirsize", tmp, "--max-bytes", "50")["ok"])
            self.assertFalse(self.invoke("dirsize", tmp, "--max-bytes", "49", status=1)["ok"])

    def test_invalid_inputs_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp, "file.txt")
            sample.write_bytes(b"x")
            self.assertIn("error", self.invoke("dirsize", str(sample), status=2))
            self.assertIn("error", self.invoke("dirsize", tmp, "--top", "51", status=2))
            self.assertIn("error", self.invoke("dirsize", tmp, "--max-bytes", "-1", status=2))
