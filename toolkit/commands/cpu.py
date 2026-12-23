"""Sample CPU load over a bounded interval."""

import psutil

from ..cli import positive_seconds
from ..thresholds import configure_threshold, evaluate


def configure(parser):
    configure_threshold(parser)
    parser.add_argument("--interval", type=positive_seconds, default=1.0, help="seconds to sample")
    parser.add_argument("--per-core", action="store_true", help="include each logical CPU")


def run(args):
    values = psutil.cpu_percent(interval=args.interval, percpu=True)
    if not values:
        raise RuntimeError("no CPU samples available")
    report = evaluate(round(sum(values) / len(values), 2), args.warn)
    report["interval_seconds"] = args.interval
    if args.per_core:
        report["cores"] = values
    return report
