"""Validate the console entry point against the package metadata."""

import subprocess
import sys
import tomllib
import unittest
from pathlib import Path


class PackageTest(unittest.TestCase):
    def test_package_version(self):
        root = Path(__file__).resolve().parents[1]
        config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        result = subprocess.check_output([sys.executable, "-m", "toolkit", "--version"], text=True)
        self.assertEqual(result.strip(), "devops-toolkit " + config["project"]["version"])
