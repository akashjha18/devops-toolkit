"""Deterministic tests for local listening socket inspection."""

import io
import json
import socket
import unittest
from collections import namedtuple
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import psutil

from toolkit.cli import main

Addr = namedtuple("Addr", ["ip", "port"])
Conn = namedtuple("Conn", ["type", "laddr", "status", "pid"])


class PortsCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    @patch("psutil.net_connections")
    def test_filters_listening_and_sorts(self, net_connections):
        net_connections.return_value = [
            Conn(socket.SOCK_STREAM, Addr("0.0.0.0", 8080), psutil.CONN_LISTEN, 100),
            Conn(socket.SOCK_STREAM, Addr("127.0.0.1", 5432), psutil.CONN_ESTABLISHED, 101),
            Conn(socket.SOCK_STREAM, Addr("127.0.0.1", 443), psutil.CONN_LISTEN, 102),
            Conn(socket.SOCK_DGRAM, Addr("0.0.0.0", 53), psutil.CONN_NONE, 103),
            Conn(socket.SOCK_STREAM, Addr("0.0.0.0", 8080), psutil.CONN_LISTEN, 100),
        ]
        result = self.invoke("ports")
        self.assertTrue(result["ok"])
        self.assertEqual(result["count"], 3)
        self.assertEqual(
            [(item["proto"], item["port"]) for item in result["listeners"]],
            [("tcp", 443), ("tcp", 8080), ("udp", 53)],
        )

    @patch("psutil.net_connections")
    def test_port_filter_returns_one_when_missing(self, net_connections):
        net_connections.return_value = [
            Conn(socket.SOCK_STREAM, Addr("127.0.0.1", 8000), psutil.CONN_LISTEN, 100),
        ]
        self.assertTrue(self.invoke("ports", "--proto", "tcp", "--port", "8000")["ok"])
        self.assertFalse(self.invoke("ports", "--proto", "tcp", "--port", "9000", status=1)["ok"])
        net_connections.assert_called_with(kind="tcp")

    @patch("psutil.net_connections", side_effect=psutil.AccessDenied())
    def test_access_denied_exits_two(self, _net_connections):
        result = self.invoke("ports", status=2)
        self.assertIn("insufficient permissions", result["error"])

    def test_invalid_port_exits_two(self):
        self.assertIn("error", self.invoke("ports", "--port", "0", status=2))
        self.assertIn("error", self.invoke("ports", "--port", "65536", status=2))
