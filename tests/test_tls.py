"""Deterministic tests for TLS certificate expiry inspection."""

import io
import json
import ssl
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from toolkit.cli import main


def _format_cert_date(dt):
    return dt.astimezone(timezone.utc).strftime("%b %d %H:%M:%S %Y GMT")


def _mock_tls_connection(cert, version="TLSv1.3"):
    tls_sock = MagicMock()
    tls_sock.__enter__.return_value = tls_sock
    tls_sock.getpeercert.return_value = cert
    tls_sock.version.return_value = version
    raw_sock = MagicMock()
    raw_sock.__enter__.return_value = raw_sock
    context = MagicMock()
    context.wrap_socket.return_value = tls_sock
    return raw_sock, context, tls_sock


class TlsCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    def _cert(self, start_offset_days=-30, end_offset_days=60):
        now = datetime.now(timezone.utc)
        return {
            "subject": ((("commonName", "example.com"),),),
            "issuer": ((("commonName", "Example CA"),),),
            "subjectAltName": (("DNS", "example.com"), ("DNS", "www.example.com")),
            "notBefore": _format_cert_date(now + timedelta(days=start_offset_days)),
            "notAfter": _format_cert_date(now + timedelta(days=end_offset_days)),
        }

    def test_valid_certificate_passes(self):
        raw_sock, context, tls_sock = _mock_tls_connection(self._cert(end_offset_days=45))
        with patch("socket.create_connection", return_value=raw_sock), \
                patch("ssl.create_default_context", return_value=context):
            result = self.invoke("tls", "example.com", "--min-days", "14")
        self.assertTrue(result["ok"])
        self.assertEqual(result["subject_cn"], "example.com")
        self.assertEqual(result["issuer_cn"], "Example CA")
        self.assertEqual(result["san_count"], 2)
        self.assertEqual(result["protocol"], "TLSv1.3")
        self.assertGreater(result["days_remaining"], 40)
        context.wrap_socket.assert_called_once_with(raw_sock, server_hostname="example.com")
        tls_sock.getpeercert.assert_called_once()

    def test_expiring_certificate_exits_one(self):
        raw_sock, context, _ = _mock_tls_connection(self._cert(end_offset_days=5))
        with patch("socket.create_connection", return_value=raw_sock), \
                patch("ssl.create_default_context", return_value=context):
            result = self.invoke("tls", "example.com", "--min-days", "14", status=1)
        self.assertFalse(result["ok"])
        self.assertLess(result["days_remaining"], 14)

    def test_expired_certificate_exits_one(self):
        raw_sock, context, _ = _mock_tls_connection(self._cert(end_offset_days=-2))
        with patch("socket.create_connection", return_value=raw_sock), \
                patch("ssl.create_default_context", return_value=context):
            result = self.invoke("tls", "example.com", "--min-days", "0", status=1)
        self.assertFalse(result["ok"])
        self.assertLess(result["days_remaining"], 0)

    def test_tls_verification_error_exits_one(self):
        with patch("socket.create_connection", side_effect=ssl.SSLCertVerificationError("bad cert")):
            result = self.invoke("tls", "example.com", status=1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "SSLCertVerificationError")
        self.assertNotIn("bad cert", str(result))

    def test_invalid_arguments_exit_two(self):
        self.assertIn("error", self.invoke("tls", " ", status=2))
        self.assertIn("error", self.invoke("tls", "example.com", "--port", "65536", status=2))
        self.assertIn("error", self.invoke("tls", "example.com", "--min-days", "-1", status=2))
