"""Verify required environment variables exist without revealing values."""

import os
import re

ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def configure(parser):
    parser.add_argument("names", nargs="+", help="environment variable names to verify")
    parser.add_argument("--allow-empty", action="store_true",
                        help="treat variables set to an empty string as present")


def run(args):
    seen = []
    for raw in args.names:
        if not ENV_NAME.match(raw):
            raise ValueError(f"invalid environment variable name: {raw}")
        if raw not in seen:
            seen.append(raw)

    present, empty, missing = [], [], []
    for name in seen:
        if name not in os.environ:
            missing.append(name)
        elif not os.environ[name] and not args.allow_empty:
            empty.append(name)
        else:
            present.append(name)

    return {
        "checked": len(seen),
        "present": present,
        "empty": empty,
        "missing": missing,
        "ok": not empty and not missing,
    }
