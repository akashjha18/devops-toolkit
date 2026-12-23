"""Shared resource alert policy."""


def configure_threshold(parser):
    parser.add_argument("--warn", type=int, metavar="PERCENT", default=90,
                        help="exit 1 at or above this percent (default: 90)")


def evaluate(percent, threshold):
    if not 0 <= threshold <= 100:
        raise ValueError("--warn must be between 0 and 100")
    return {"percent": percent, "warn": threshold, "ok": percent < threshold}
