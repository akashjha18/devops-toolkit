"""Command dispatch and consistent output for automation."""

import argparse
import importlib
import json
import math
import pkgutil
import sys

from . import commands


def positive_seconds(value):
    seconds = float(value)
    if not math.isfinite(seconds) or not 0 < seconds <= 300:
        raise argparse.ArgumentTypeError("choose a duration above 0 and at most 300 seconds")
    return seconds


def main(argv=None):
    parser = argparse.ArgumentParser(prog="devops-toolkit")
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    sub = parser.add_subparsers(required=True, dest="command")
    for info in pkgutil.iter_modules(commands.__path__):
        module = importlib.import_module(f"{commands.__name__}.{info.name}")
        child = sub.add_parser(info.name, help=module.__doc__, description=module.__doc__)
        module.configure(child)
        child.set_defaults(handler=module.run)
    args = parser.parse_args(argv)
    try:
        result = args.handler(args)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2 if args.pretty else None, sort_keys=True))
    return 0 if result.get("ok", True) else 1
