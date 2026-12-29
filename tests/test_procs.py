"""Deterministic tests for top-process reporting."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import psutil

from toolkit.cli import main


class _FakeProc:
    def __init__(self, pid, name, cpu, mem, error=None):
        self._info = {"pid": pid, "name": name, "cpu_percent": cpu, "memory_percent": mem}
        self._error = error

    @property
    def info(self):
        if self._error:
            raise self._error
        return self._info


class ProcsCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    @patch("psutil.process_iter")
    def test_sorts_limits_and_skips_vanished_processes(self, process_iter):
        process_iter.return_value = [
            _FakeProc(10, "worker", 12.5, 4.0),
            _FakeProc(20, "python", 40.0, 2.5),
            _FakeProc(30, "db", 5.0, 25.25),
            _FakeProc(40, "gone", 0, 0, error=psutil.NoSuchProcess(40)),
        ]
        by_cpu = self.invoke("procs", "--sort", "cpu", "--limit", "2")
        self.assertEqual(by_cpu["count"], 2)
        self.assertEqual(by_cpu["total_matched"], 3)
        self.assertEqual([p["pid"] for p in by_cpu["processes"]], [20, 10])
        self.assertNotIn("cmdline", str(by_cpu))

        by_mem = self.invoke("procs", "--sort", "memory", "--limit", "1")
        self.assertEqual(by_mem["processes"][0]["pid"], 30)

    @patch("psutil.process_iter")
    def test_name_filter_is_case_insensitive(self, process_iter):
        process_iter.return_value = [
            _FakeProc(1, "Python.exe", 5.0, 1.0),
            _FakeProc(2, "nginx", 1.0, 2.0),
        ]
        result = self.invoke("procs", "--name", "PYTHON")
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["processes"][0]["pid"], 1)

    def test_invalid_limit_exits_two(self):
        self.assertIn("error", self.invoke("procs", "--limit", "0", status=2))
        self.assertIn("error", self.invoke("procs", "--limit", "51", status=2))
