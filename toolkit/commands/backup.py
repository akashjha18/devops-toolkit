"""Archive a directory to a verified ZIP outside the source tree."""

import os
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path


def configure(parser):
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--exclude", action="append", default=[], metavar="NAME",
                        help="skip an exact file or directory name anywhere; repeatable")


def walk(directory, excluded):
    for item in sorted(directory.iterdir()):
        if item.name in excluded or item.is_symlink():
            continue
        if getattr(item.lstat(), "st_file_attributes", 0) & 0x400:
            continue  # Windows reparse point, including directory junctions.
        if item.is_dir():
            yield from walk(item, excluded)
        elif item.is_file():
            yield item


def run(args):
    source = args.source.expanduser().resolve(strict=True)
    dest = args.destination.expanduser().resolve()
    if not source.is_dir() or dest.is_relative_to(source):
        raise ValueError("choose a source directory and an external destination")
    dest.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    with tempfile.NamedTemporaryFile(dir=dest, suffix=".partial", delete=False) as handle:
        temp = Path(handle.name)
    final = dest / f"{source.name or 'backup'}-{stamp}-{temp.stem}.zip"
    count = 0
    try:
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
            for item in walk(source, set(args.exclude)):
                archive.write(item, item.relative_to(source))
                count += 1
        with zipfile.ZipFile(temp) as archive:
            if archive.testzip() is not None:
                raise RuntimeError("archive verification failed")
        os.link(temp, final)
    finally:
        temp.unlink(missing_ok=True)
    return {"archive": str(final), "files": count, "bytes": final.stat().st_size}
