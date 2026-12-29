"""Resolve a hostname and report sorted unique addresses and lookup latency."""

import socket
import time

FAMILIES = {
    "any": socket.AF_UNSPEC,
    "ipv4": socket.AF_INET,
    "ipv6": socket.AF_INET6,
}


def configure(parser):
    parser.add_argument("host", help="hostname to resolve")
    parser.add_argument("--family", choices=tuple(FAMILIES), default="any",
                        help="address family filter (default: any)")
    parser.add_argument("--port", type=int, default=None,
                        help="optional service port (1..65535)")


def run(args):
    host = args.host.strip()
    if not host or any(char.isspace() for char in host):
        raise ValueError("host must be a non-empty hostname without whitespace")
    if args.port is not None and not 1 <= args.port <= 65535:
        raise ValueError("port must be in 1..65535")

    report = {
        "host": host,
        "family": args.family,
        "addresses": [],
        "count": 0,
        "ok": False,
    }
    if args.port is not None:
        report["port"] = args.port

    start = time.monotonic()
    try:
        infos = socket.getaddrinfo(
            host,
            args.port,
            family=FAMILIES[args.family],
            type=socket.SOCK_STREAM,
        )
        addresses = sorted({info[4][0] for info in infos})
        report["addresses"] = addresses
        report["count"] = len(addresses)
        report["ok"] = bool(addresses)
    except OSError as exc:
        report["error"] = type(exc).__name__
    report["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
    return report
