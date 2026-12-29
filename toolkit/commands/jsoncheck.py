"""Validate one or more JSON files and report structure metadata."""

import json
from pathlib import Path


def _strict_object_pairs(pairs):
    seen = set()
    obj = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"duplicate JSON key: {key}")
        seen.add(key)
        obj[key] = value
    return obj


def configure(parser):
    parser.add_argument("paths", nargs="+", type=Path, help="JSON files to validate")
    parser.add_argument("--strict-keys", action="store_true",
                        help="fail when an object contains duplicate keys")


def run(args):
    results = []
    all_ok = True

    for raw in args.paths:
        path = raw.expanduser()
        if not path.exists() or not path.is_file():
            all_ok = False
            results.append({"path": str(path), "ok": False, "error": "NotAFile"})
            continue

        size = path.stat().st_size
        try:
            text = path.read_text(encoding="utf-8")
            hook = _strict_object_pairs if args.strict_keys else None
            data = json.loads(text, object_pairs_hook=hook)
            entry = {
                "path": str(path),
                "bytes": size,
                "root_type": type(data).__name__,
                "ok": True,
            }
            if isinstance(data, (dict, list)):
                entry["items"] = len(data)
            results.append(entry)
        except json.JSONDecodeError as exc:
            all_ok = False
            results.append({
                "path": str(path),
                "bytes": size,
                "ok": False,
                "error": "JSONDecodeError",
                "line": exc.lineno,
                "column": exc.colno,
            })
        except (ValueError, UnicodeDecodeError) as exc:
            all_ok = False
            results.append({
                "path": str(path),
                "bytes": size,
                "ok": False,
                "error": type(exc).__name__,
            })

    return {
        "checked": len(results),
        "strict_keys": args.strict_keys,
        "files": results,
        "ok": all_ok,
    }
