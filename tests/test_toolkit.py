"""Deterministic checks; all network traffic stays on loopback."""

import gzip
import io
import json
import socket
import tempfile
import threading
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from toolkit.cli import main
from toolkit.thresholds import evaluate


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(302)
        self.send_header("Location", "/another")
        self.end_headers()

    def log_message(self, *args):
        pass


class ToolkitTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def test_system_hides_hostname(self):
        self.assertNotIn("hostname", self.invoke("system"))
        self.assertIn("hostname", self.invoke("system", "--hostname"))

    def test_threshold_boundary(self):
        self.assertTrue(evaluate(79.99, 80)["ok"])
        self.assertFalse(evaluate(80, 80)["ok"])
        with self.assertRaises(ValueError):
            evaluate(10, 101)

    @patch("psutil.cpu_percent", return_value=[25.0, 75.0])
    def test_cpu_average(self, sample):
        report = self.invoke("cpu", "--warn", "50", "--per-core", status=1)
        self.assertEqual(report["percent"], 50)
        self.assertEqual(report["cores"], [25, 75])
        sample.assert_called_once_with(interval=1.0, percpu=True)

    def test_invalid_timeout(self):
        for value in ("nan", "-1", "0", "301"):
            with self.subTest(value=value), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    main(["cpu", "--interval", value])
                self.assertEqual(exc.exception.code, 2)

    def test_ram_capacity(self):
        result = self.invoke("memory", "--swap", "--warn", "0", status=1)
        self.assertEqual(result["used_bytes"] + result["available_bytes"], result["total_bytes"])
        self.assertGreaterEqual(result["swap"]["total_bytes"], 0)

    def test_disk_file_and_missing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp, "data")
            self.assertIn("error", self.invoke("disk", str(file), status=2))
            file.touch()
            self.assertGreater(self.invoke("disk", str(file), "--warn", "0", status=1)["total_bytes"], 0)

    def test_tcp_listener(self):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            port = str(server.getsockname()[1])
            self.assertTrue(self.invoke("connect", "127.0.0.1", port)["ok"])
        self.assertIn("error", self.invoke("connect", "localhost", "0", status=2))

    @patch("socket.create_connection", side_effect=TimeoutError)
    def test_tcp_timeout(self, connect):
        self.assertFalse(self.invoke("connect", "localhost", "443", status=1)["ok"])

    def test_http_redirect_is_observable(self):
        with HTTPServer(("127.0.0.1", 0), Handler) as httpd:
            worker = threading.Thread(target=httpd.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"http://127.0.0.1:{httpd.server_port}/?private=example"
                self.assertEqual(self.invoke("uptime", url, status=1)["status"], 302)
                result = self.invoke("uptime", url, "--expect", "302")
                self.assertNotIn("private", str(result))
            finally:
                httpd.shutdown()
                worker.join()

    def test_non_http_url(self):
        self.assertIn("error", self.invoke("uptime", "file:///example", status=2))

    def test_gzip_levels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "events.gz")
            path.write_bytes(gzip.compress(b"WARN retry\nfatal failure\nx\nwarning other\n"))
            report = self.invoke("logs", str(path), "--fail-on-error", status=1)
            self.assertEqual(report["levels"], {"WARNING": 2, "FATAL": 1, "OTHER": 1})
            self.assertEqual(report["lines"], 4)

    def test_archive_excludes_and_round_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, dest = Path(tmp, "data"), Path(tmp, "dest")
            data.mkdir()
            (data / ".env").write_text("omit")
            (data / "report").write_bytes(b"contents")
            args = ["backup", str(data), str(dest), "--exclude", ".env"]
            first = self.invoke(*args)["archive"]
            second = self.invoke(*args)["archive"]
            self.assertNotEqual(first, second)
            with zipfile.ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), ["report"])
                self.assertEqual(archive.read("report"), b"contents")
            self.invoke("backup", str(data), str(data / "output"), status=2)

    @patch("os.link", side_effect=OSError("unsupported filesystem"))
    def test_archive_failure_cleans_partial(self, link):
        with tempfile.TemporaryDirectory() as tmp:
            data, dest = Path(tmp, "data"), Path(tmp, "dest")
            data.mkdir()
            self.invoke("backup", str(data), str(dest), status=2)
            self.assertEqual(list(dest.iterdir()), [])
