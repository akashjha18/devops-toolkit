"""Deterministic tests for JSON validation checks."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main


class JsonCheckCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_valid_json_reports_type_and_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok_file = Path(tmp, "ok.json")
            ok_file.write_text('{"a": 1, "b": 2}', encoding="utf-8")
            result = self.invoke("jsoncheck", str(ok_file))
        self.assertTrue(result["ok"])
        self.assertEqual(result["files"][0]["root_type"], "dict")
        self.assertEqual(result["files"][0]["items"], 2)

    def test_invalid_json_reports_line_and_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp, "bad.json")
            bad.write_text('{"a": 1,\n "b": }', encoding="utf-8")
            result = self.invoke("jsoncheck", str(bad), status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["files"][0]["error"], "JSONDecodeError")
        self.assertEqual(result["files"][0]["line"], 2)

    def test_strict_keys_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            dup = Path(tmp, "dup.json")
            dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            self.assertTrue(self.invoke("jsoncheck", str(dup))["ok"])
            self.assertFalse(self.invoke("jsoncheck", str(dup), "--strict-keys", status=1)["ok"])

    def test_utf8_bom_rejected_by_default_and_accepted_with_allow_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            bom_file = Path(tmp, "bom.json")
            bom_file.write_text('{"ok": true}', encoding="utf-8-sig")
            default_res = self.invoke("jsoncheck", str(bom_file), status=1)
            self.assertFalse(default_res["ok"])
            self.assertEqual(default_res["files"][0]["error"], "JSONDecodeError")

            allow_res = self.invoke("jsoncheck", str(bom_file), "--allow-bom", status=0)
            self.assertTrue(allow_res["ok"])
            self.assertEqual(allow_res["files"][0]["root_type"], "dict")
            self.assertEqual(allow_res["files"][0]["items"], 1)
