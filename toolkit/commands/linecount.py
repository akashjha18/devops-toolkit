"""Count total, non-empty, and blank lines in one or more UTF-8 text files."""

from pathlib import Path


def configure(parser):
    parser.add_argument("paths", nargs="+", type=Path, help="text files to count")


def run(args):
    results = []
    totals = {"lines": 0, "non_empty": 0, "blank": 0, "bytes": 0}
    all_ok = True

    for raw in args.paths:
        path = raw.expanduser()
        if not path.exists() or not path.is_file():
            all_ok = False
            results.append({"path": str(path), "ok": False, "error": "NotAFile"})
            continue

        lines = 0
        non_empty = 0
        blank = 0
        size = path.stat().st_size
        try:
            with path.open("r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    lines += 1
                    if line.strip():
                        non_empty += 1
                    else:
                        blank += 1
        except OSError as exc:
            all_ok = False
            results.append({"path": str(path), "ok": False, "error": type(exc).__name__})
            continue

        totals["lines"] += lines
        totals["non_empty"] += non_empty
        totals["blank"] += blank
        totals["bytes"] += size
        results.append({
            "path": str(path),
            "bytes": size,
            "lines": lines,
            "non_empty": non_empty,
            "blank": blank,
            "ok": True,
        })

    return {
        "checked": len(results),
        "totals": totals,
        "files": results,
        "ok": all_ok,
    }
