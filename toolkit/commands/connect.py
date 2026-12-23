"""Check a single TCP service without sending application data."""

import socket
import time

from ..cli import positive_seconds


def configure(parser):
    parser.add_argument("host")
    parser.add_argument("port", type=int)
    parser.add_argument("--timeout", type=positive_seconds, default=5.0)


def run(args):
    if not 1 <= args.port <= 65535:
        raise ValueError("port must be in 1..65535")
    report = {"host": args.host, "port": args.port, "ok": False}
    start = time.monotonic()
    try:
        with socket.create_connection((args.host, args.port), timeout=args.timeout):
            report["ok"] = True
    except OSError as exc:
        report["error"] = type(exc).__name__
    report["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
    return report
