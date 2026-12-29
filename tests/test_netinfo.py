"""Deterministic tests for network interface reporting."""

import io
import json
import socket
import unittest
from collections import namedtuple
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from toolkit.cli import main

Addr = namedtuple("Addr", ["family", "address"])
Stat = namedtuple("Stat", ["isup", "mtu", "speed"])


class NetInfoCommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        self.assertEqual(code, status, err.getvalue())
        return json.loads((err if status == 2 else out).getvalue())

    @patch("psutil.net_if_stats")
    @patch("psutil.net_if_addrs")
    def test_hides_loopback_by_default_and_filters_up(self, net_addrs, net_stats):
        net_stats.return_value = {
            "lo": Stat(True, 65536, 0),
            "eth0": Stat(True, 1500, 1000),
            "wlan0": Stat(False, 1500, 0),
        }
        net_addrs.return_value = {
            "lo": [Addr(socket.AF_INET, "127.0.0.1"), Addr(socket.AF_INET6, "::1")],
            "eth0": [Addr(socket.AF_INET, "192.168.1.10"), Addr(socket.AF_INET6, "fe80::1%eth0")],
            "wlan0": [Addr(socket.AF_INET, "10.0.0.5")],
        }
        default = self.invoke("netinfo")
        self.assertEqual([i["name"] for i in default["interfaces"]], ["eth0", "wlan0"])
        self.assertEqual(default["interfaces"][0]["ipv6"], ["fe80::1"])

        up_only = self.invoke("netinfo", "--up-only")
        self.assertEqual([i["name"] for i in up_only["interfaces"]], ["eth0"])

        with_lo = self.invoke("netinfo", "--include-loopback")
        self.assertEqual([i["name"] for i in with_lo["interfaces"]], ["eth0", "lo", "wlan0"])
