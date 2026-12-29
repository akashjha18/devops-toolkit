"""Verify ZIP archive integrity and detect unsafe traversal member paths."""

import posixpath
import zipfile
from pathlib import Path


def _is_unsafe_member(name):
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        return True
    cleaned = posixpath.normpath(normalized)
    return cleaned == ".." or cleaned.startswith("../")


def configure(parser):
    parser.add_argument("archive", type=Path, help="ZIP archive to verify")


def run(args):
    path = args.archive.expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("archive path must be a regular file")

    try:
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            unsafe = sorted(info.filename for info in infos if _is_unsafe_member(info.filename))
            corrupt = zf.testzip()
            total_uncompressed = sum(info.file_size for info in infos)
    except zipfile.BadZipFile as exc:
        raise ValueError("file is not a valid ZIP archive") from exc

    return {
        "archive": str(path),
        "entries": len(infos),
        "total_uncompressed_bytes": total_uncompressed,
        "corrupt_member": corrupt,
        "unsafe_entries": unsafe,
        "ok": corrupt is None and not unsafe,
    }
