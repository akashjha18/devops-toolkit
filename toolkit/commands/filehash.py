"""Compute a streaming cryptographic digest for one file and optionally verify it."""

import hashlib
import hmac
from pathlib import Path

ALGORITHMS = ("sha256", "sha512", "blake2b")
CHUNK_SIZE = 65536


def configure(parser):
    parser.add_argument("path", type=Path, help="regular file to hash")
    parser.add_argument("--algo", choices=ALGORITHMS, default="sha256",
                        help="hash algorithm (default: sha256)")
    parser.add_argument("--expect", default=None,
                        help="expected hex digest; exit 1 on mismatch")


def run(args):
    path = args.path.expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("path must be a regular file")

    digest = hashlib.new(args.algo)
    size = 0
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_SIZE):
            digest.update(chunk)
            size += len(chunk)

    actual = digest.hexdigest()
    report = {
        "path": str(path),
        "algorithm": args.algo,
        "bytes": size,
        "digest": actual,
        "ok": True,
    }
    if args.expect is not None:
        expected = args.expect.strip().lower()
        if not expected or any(char not in "0123456789abcdef" for char in expected):
            raise ValueError("--expect must be a non-empty hexadecimal digest")
        report["expected"] = expected
        report["ok"] = hmac.compare_digest(actual, expected)
    return report
