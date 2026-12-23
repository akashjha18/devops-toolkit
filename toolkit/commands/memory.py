"""Report physical memory pressure and optional swap usage."""

import psutil

from ..thresholds import configure_threshold, evaluate


def configure(parser):
    configure_threshold(parser)
    parser.add_argument("--swap", action="store_true", help="include swap capacity and use")


def run(args):
    ram = psutil.virtual_memory()
    report = evaluate(ram.percent, args.warn)
    report.update(total_bytes=ram.total, available_bytes=ram.available,
                  used_bytes=ram.total - ram.available)
    if args.swap:
        swap = psutil.swap_memory()
        report["swap"] = {"total_bytes": swap.total, "used_bytes": swap.used,
                          "percent": swap.percent}
    return report
