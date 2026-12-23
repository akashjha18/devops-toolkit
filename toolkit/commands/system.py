"""Inspect the host OS, architecture, CPU count and uptime."""

import platform
import time

import psutil


def configure(parser):
    parser.add_argument("--hostname", action="store_true", help="include the machine name")


def run(args):
    report = {
        "os": platform.system(),
        "release": platform.release(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "logical_cpus": psutil.cpu_count(),
        "uptime_seconds": max(0, int(time.time() - psutil.boot_time())),
    }
    if args.hostname:
        report["hostname"] = platform.node()
    return report
