"""Measure time to HTTP response headers without following redirects."""

import http.client
import time
from urllib.parse import urlsplit

from ..cli import positive_seconds


def configure(parser):
    parser.add_argument("url")
    parser.add_argument("--timeout", type=positive_seconds, default=5.0)
    parser.add_argument("--expect", type=int, help="require a specific HTTP status")


def run(args):
    url = urlsplit(args.url)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username is not None:
        raise ValueError("use an HTTP(S) URL without embedded credentials")
    if args.expect is not None and not 100 <= args.expect <= 599:
        raise ValueError("expected status must be in 100..599")
    if url.port == 0:
        raise ValueError("port must be positive")
    transport = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    client = transport(url.hostname, url.port, timeout=args.timeout)
    path = (url.path or "/") + ("?" + url.query if url.query else "")
    result = {"ok": False}
    start = time.monotonic()
    try:
        client.request("GET", path, headers={"User-Agent": "devops-toolkit/0.1"})
        with client.getresponse() as response:
            result["status"] = response.status
            result["ok"] = (200 <= response.status < 300 if args.expect is None
                            else response.status == args.expect)
    except (http.client.HTTPException, OSError) as exc:
        result["error"] = type(exc).__name__
    finally:
        client.close()
    result["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
    return result
