"""Inspect a verified TLS certificate and warn before expiry."""

import socket
import ssl
import time
from datetime import datetime, timezone

from ..cli import positive_seconds


def _common_name(entries):
    for rdn in entries or ():
        for key, value in rdn:
            if key == "commonName":
                return value
    return None


def _parse_cert_time(value):
    parsed = datetime.strptime(value, "%b %d %H:%M:%S %Y %Z")
    return parsed.replace(tzinfo=timezone.utc)


def configure(parser):
    parser.add_argument("host", help="TLS server hostname (used for SNI verification)")
    parser.add_argument("--port", type=int, default=443, help="TCP port (default: 443)")
    parser.add_argument("--timeout", type=positive_seconds, default=5.0)
    parser.add_argument("--min-days", type=int, default=14,
                        help="exit 1 if fewer than this many days remain (default: 14)")


def run(args):
    host = args.host.strip()
    if not host or any(char.isspace() for char in host):
        raise ValueError("host must be a non-empty hostname without whitespace")
    if not 1 <= args.port <= 65535:
        raise ValueError("port must be in 1..65535")
    if args.min_days < 0:
        raise ValueError("--min-days must be at least 0")

    report = {
        "host": host,
        "port": args.port,
        "min_days": args.min_days,
        "ok": False,
    }
    context = ssl.create_default_context()
    start = time.monotonic()
    try:
        with socket.create_connection((host, args.port), timeout=args.timeout) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls_sock:
                cert = tls_sock.getpeercert()
                if not cert:
                    raise ssl.SSLError("peer did not return a certificate")
                not_before = _parse_cert_time(cert["notBefore"])
                not_after = _parse_cert_time(cert["notAfter"])
                now = datetime.now(timezone.utc)
                days_remaining = round((not_after - now).total_seconds() / 86400, 2)
                report.update(
                    subject_cn=_common_name(cert.get("subject")),
                    issuer_cn=_common_name(cert.get("issuer")),
                    san_count=len(cert.get("subjectAltName", ())),
                    not_before=not_before.isoformat(),
                    not_after=not_after.isoformat(),
                    days_remaining=days_remaining,
                    protocol=tls_sock.version(),
                    ok=not_before <= now and days_remaining >= args.min_days,
                )
    except OSError as exc:
        report["error"] = type(exc).__name__
    report["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
    return report
