"""Check the filesystem containing a directory or file."""

from pathlib import Path

import psutil

from ..thresholds import configure_threshold, evaluate


def configure(parser):
    configure_threshold(parser)
    parser.add_argument("path", nargs="?", default=".", type=Path)


def run(args):
    path = args.path.expanduser().resolve(strict=True)
    usage = psutil.disk_usage(str(path.parent if path.is_file() else path))
    report = evaluate(usage.percent, args.warn)
    report.update(path=str(path), total_bytes=usage.total, used_bytes=usage.used,
                  free_bytes=usage.free)
    return report
