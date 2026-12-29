"""Deterministic tests for DNS resolution checks."""

import io
import json
import socket
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from toolkit.cli import main


class DnsCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    @patch("socket.getaddrinfo")
    def test_deduplicates_and_sorts_addresses(self, getaddrinfo):
        getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2606:2800:220:1:248:1893:25c8:1946", 443, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
        ]
        result = self.invoke("dns", "example.com", "--port", "443")
        self.assertTrue(result["ok"])
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["port"], 443)
        self.assertEqual(
            result["addresses"],
            ["2606:2800:220:1:248:1893:25c8:1946", "93.184.216.34"],
        )
        self.assertGreaterEqual(result["elapsed_ms"], 0)
        getaddrinfo.assert_called_once_with(
            "example.com", 443, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM
        )

    @patch("socket.getaddrinfo")
    def test_family_filter(self, getaddrinfo):
        getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0)),
        ]
        result = self.invoke("dns", "localhost", "--family", "ipv4")
        self.assertTrue(result["ok"])
        self.assertEqual(result["family"], "ipv4")
        getaddrinfo.assert_called_once_with(
            "localhost", None, family=socket.AF_INET, type=socket.SOCK_STREAM
        )

    @patch("socket.getaddrinfo", side_effect=socket.gaierror("not found"))
    def test_resolution_failure_reports_error_type(self, _getaddrinfo):
        result = self.invoke("dns", "nonexistent.invalid", status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["error"], "gaierror")
        self.assertNotIn("not found", str(result))

    @patch("socket.getaddrinfo", return_value=[])
    def test_empty_records_exits_one(self, _getaddrinfo):
        result = self.invoke("dns", "empty.example", status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["addresses"], [])

    def test_invalid_inputs_exit_two(self):
        self.assertIn("error", self.invoke("dns", "   ", status=2))
        self.assertIn("error", self.invoke("dns", "bad host", status=2))
        self.assertIn("error", self.invoke("dns", "localhost", "--port", "0", status=2))
        self.assertIn("error", self.invoke("dns", "localhost", "--port", "70000", status=2))
