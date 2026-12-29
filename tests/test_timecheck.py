"""Deterministic tests for UTC/local time and clock-skew reporting."""

import io
import json
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer

from toolkit.cli import main


class _DateHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


class TimeCheckCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_reports_local_and_utc_timestamps(self):
        result = self.invoke("timecheck")
        self.assertTrue(result["ok"])
        self.assertIn("T", result["utc"])
        self.assertIn("T", result["local"])
        self.assertGreater(result["epoch"], 0)

    def test_reference_url_measures_skew_on_loopback(self):
        with HTTPServer(("127.0.0.1", 0), _DateHandler) as httpd:
            worker = threading.Thread(target=httpd.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"http://127.0.0.1:{httpd.server_port}/"
                result = self.invoke("timecheck", "--reference-url", url, "--max-skew-seconds", "30")
                self.assertTrue(result["ok"])
                self.assertLessEqual(abs(result["skew_seconds"]), 30)
            finally:
                httpd.shutdown()
                worker.join()

    def test_invalid_arguments_exit_two(self):
        self.assertIn("error", self.invoke("timecheck", "--max-skew-seconds", "-1", status=2))
        self.assertIn("error", self.invoke("timecheck", "--reference-url", "ftp://example.com", status=2))
