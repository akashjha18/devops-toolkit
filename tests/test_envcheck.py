"""Deterministic tests for environment contract checks."""

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from toolkit.cli import main


class EnvCheckCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        raw = (err if status == 2 else out).getvalue()
        return json.loads(raw), raw

    def test_present_variables_never_leak_values(self):
        secret_value = "super-secret-value-12345"
        with patch.dict(os.environ, {"APP_SECRET": secret_value, "APP_ENV": "prod"}, clear=True):
            result, raw = self.invoke("envcheck", "APP_SECRET", "APP_ENV", "APP_SECRET")
        self.assertTrue(result["ok"])
        self.assertEqual(result["checked"], 2)
        self.assertEqual(result["present"], ["APP_SECRET", "APP_ENV"])
        self.assertEqual(result["empty"], [])
        self.assertEqual(result["missing"], [])
        self.assertNotIn(secret_value, raw)
        self.assertNotIn("prod", raw)

    def test_missing_and_empty_exit_one(self):
        with patch.dict(os.environ, {"SET_VAR": "ok", "EMPTY_VAR": ""}, clear=True):
            result, _ = self.invoke("envcheck", "SET_VAR", "EMPTY_VAR", "MISSING_VAR", status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["present"], ["SET_VAR"])
        self.assertEqual(result["empty"], ["EMPTY_VAR"])
        self.assertEqual(result["missing"], ["MISSING_VAR"])

    def test_allow_empty_accepts_blank_value(self):
        with patch.dict(os.environ, {"OPTIONAL_TOKEN": ""}, clear=True):
            result, _ = self.invoke("envcheck", "OPTIONAL_TOKEN", "--allow-empty")
        self.assertTrue(result["ok"])
        self.assertEqual(result["present"], ["OPTIONAL_TOKEN"])
        self.assertEqual(result["empty"], [])

    def test_invalid_variable_name_exits_two(self):
        result, _ = self.invoke("envcheck", "1INVALID", status=2)
        self.assertIn("error", result)
        result, _ = self.invoke("envcheck", "BAD-NAME", status=2)
        self.assertIn("error", result)
