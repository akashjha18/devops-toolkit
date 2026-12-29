"""Measure directory size, file counts, and largest files without following symlinks."""

import os
from pathlib import Path


def configure(parser):
    parser.add_argument("path", nargs="?", default=".", type=Path,
                        help="directory to measure (default: current directory)")
    parser.add_argument("--top", type=int, default=5,
                        help="number of largest files to include, 0..50 (default: 5)")
    parser.add_argument("--max-bytes", type=int, default=None,
                        help="exit 1 if total bytes exceed this limit")


def run(args):
    if not 0 <= args.top <= 50:
        raise ValueError("--top must be between 0 and 50")
    if args.max_bytes is not None and args.max_bytes < 0:
        raise ValueError("--max-bytes must be at least 0")

    root = args.path.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("path must be a directory")

    total_bytes = 0
    file_count = 0
    dir_count = 0
    largest = []

    for current, dirnames, filenames in os.walk(root, followlinks=False):
        dir_count += len(dirnames)
        current_path = Path(current)
        for name in filenames:
            item = current_path / name
            try:
                if item.is_symlink():
                    continue
                size = item.stat(follow_symlinks=False).st_size
            except OSError:
                continue
            total_bytes += size
            file_count += 1
            if args.top > 0:
                rel = item.relative_to(root).as_posix()
                largest.append((size, rel))

    largest.sort(key=lambda pair: (-pair[0], pair[1]))
    top_entries = [{"path": rel, "bytes": size} for size, rel in largest[:args.top]]
    ok = True if args.max_bytes is None else total_bytes <= args.max_bytes

    report = {
        "path": str(root),
        "files": file_count,
        "directories": dir_count,
        "total_bytes": total_bytes,
        "largest": top_entries,
        "ok": ok,
    }
    if args.max_bytes is not None:
        report["max_bytes"] = args.max_bytes
    return report
