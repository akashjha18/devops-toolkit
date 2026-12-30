"""Deterministic tests for streaming line counts."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main


class LineCountCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_counts_lines_across_multiple_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp, "a.txt")
            b = Path(tmp, "b.txt")
            a.write_text("alpha\n\nbeta\n", encoding="utf-8")
            b.write_text("one\ntwo\n", encoding="utf-8")
            result = self.invoke("linecount", str(a), str(b))
        self.assertTrue(result["ok"])
        self.assertEqual(result["checked"], 2)
        self.assertEqual(result["totals"]["lines"], 5)
        self.assertEqual(result["totals"]["non_empty"], 4)
        self.assertEqual(result["totals"]["blank"], 1)

    def test_missing_file_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.invoke("linecount", str(Path(tmp, "missing.txt")), status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["files"][0]["error"], "NotAFile")
