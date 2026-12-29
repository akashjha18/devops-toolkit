"""Verify one or more paths exist with optional type and permission checks."""

import os
from pathlib import Path

TYPES = ("any", "file", "dir")


def _entry_kind(path):
    if path.is_symlink():
        return "symlink"
    if path.is_file():
        return "file"
    if path.is_dir():
        return "dir"
    return "other"


def configure(parser):
    parser.add_argument("paths", nargs="+", type=Path, help="paths to inspect")
    parser.add_argument("--type", dest="expected_type", choices=TYPES, default="any",
                        help="required entry type (default: any)")
    parser.add_argument("--writable", action="store_true",
                        help="require write permission on each path")


def run(args):
    results = []
    seen = set()
    all_ok = True

    for raw in args.paths:
        expanded = raw.expanduser()
        key = str(expanded)
        if key in seen:
            continue
        seen.add(key)

        exists = expanded.exists()
        kind = _entry_kind(expanded) if exists else None
        readable = os.access(expanded, os.R_OK) if exists else False
        writable = os.access(expanded, os.W_OK) if exists else False
        type_ok = exists and (args.expected_type == "any" or kind == args.expected_type)
        perm_ok = readable and (writable if args.writable else True)
        ok = type_ok and perm_ok
        if not ok:
            all_ok = False

        entry = {
            "path": key,
            "exists": exists,
            "kind": kind,
            "readable": readable,
            "writable": writable,
            "ok": ok,
        }
        if exists and kind == "file":
            entry["bytes"] = expanded.stat().st_size
        results.append(entry)

    return {
        "checked": len(results),
        "expected_type": args.expected_type,
        "require_writable": args.writable,
        "paths": results,
        "ok": all_ok,
    }
