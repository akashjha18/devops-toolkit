"""Summarize log levels in plain text or gzip files."""

import gzip
import re
from collections import Counter
from pathlib import Path

LEVEL = re.compile(r"\b(DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\b", re.I)


def configure(parser):
    parser.add_argument("path", type=Path)
    parser.add_argument("--fail-on-error", action="store_true")


def run(args):
    opener = gzip.open if args.path.suffix.lower() == ".gz" else open
    counts = Counter()
    try:
        with opener(args.path, "rt", encoding="utf-8", errors="replace") as source:
            for line in source:
                match = LEVEL.search(line)
                level = match.group().upper() if match else "OTHER"
                counts["WARNING" if level == "WARN" else level] += 1
    except EOFError as exc:
        raise ValueError("incomplete gzip stream") from exc
    errors = sum(counts[k] for k in ("ERROR", "CRITICAL", "FATAL"))
    return {"lines": counts.total(), "levels": dict(counts), "errors": errors,
            "ok": not (args.fail_on_error and errors)}
