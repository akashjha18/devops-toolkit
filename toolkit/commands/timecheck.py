"""Report UTC/local time and optionally compare clock skew against an HTTP Date header."""

import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from ..cli import positive_seconds


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def configure(parser):
    parser.add_argument("--reference-url", default=None,
                        help="optional HTTP/HTTPS URL whose Date header is compared")
    parser.add_argument("--max-skew-seconds", type=float, default=60.0,
                        help="exit 1 if clock skew exceeds this limit (default: 60)")
    parser.add_argument("--timeout", type=positive_seconds, default=5.0)


def run(args):
    if args.max_skew_seconds < 0:
        raise ValueError("--max-skew-seconds must be at least 0")

    now_utc = datetime.now(timezone.utc)
    now_local = now_utc.astimezone()
    report = {
        "utc": now_utc.isoformat(),
        "local": now_local.isoformat(),
        "epoch": round(now_utc.timestamp(), 3),
        "utc_offset": now_local.strftime("%z"),
        "ok": True,
    }

    if args.reference_url is not None:
        parsed = urllib.parse.urlsplit(args.reference_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("--reference-url must be an http:// or https:// URL")
        opener = urllib.request.build_opener(_NoRedirect)
        req = urllib.request.Request(args.reference_url, method="HEAD")
        start = time.monotonic()
        try:
            with opener.open(req, timeout=args.timeout) as resp:
                date_header = resp.headers.get("Date")
        except urllib.error.HTTPError as exc:
            date_header = exc.headers.get("Date") if exc.headers else None
        except OSError as exc:
            report["ok"] = False
            report["error"] = type(exc).__name__
            report["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
            return report

        report["elapsed_ms"] = round((time.monotonic() - start) * 1000, 2)
        if not date_header:
            report["ok"] = False
            report["error"] = "MissingDateHeader"
            return report
        remote = parsedate_to_datetime(date_header)
        if remote.tzinfo is None:
            remote = remote.replace(tzinfo=timezone.utc)
        skew = round((now_utc - remote.astimezone(timezone.utc)).total_seconds(), 2)
        report.update(
            remote_utc=remote.astimezone(timezone.utc).isoformat(),
            skew_seconds=skew,
            max_skew_seconds=args.max_skew_seconds,
            ok=abs(skew) <= args.max_skew_seconds,
        )
    return report
