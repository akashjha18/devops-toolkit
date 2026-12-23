"""Install the checkout into a new virtual environment or refresh an existing one."""

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11 or newer is required.")
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venv", type=Path, default=root / ".venv",
                        help="dedicated environment directory (default: .venv)")
    args = parser.parse_args()
    target = args.venv.expanduser().resolve()
    if target.exists() and not (target / "pyvenv.cfg").is_file():
        raise SystemExit("Destination already exists and is not a virtual environment.")
    if not target.exists():
        venv.EnvBuilder(with_pip=True).create(target)
    binary = target / ("Scripts" if os.name == "nt" else "bin")
    python = binary / ("python.exe" if os.name == "nt" else "python")
    command = binary / ("devops-toolkit.exe" if os.name == "nt" else "devops-toolkit")
    if not python.is_file():
        raise SystemExit("Environment interpreter missing. Choose a new --venv path.")
    subprocess.run([python, "-m", "pip", "install", str(root)], check=True)
    subprocess.run([python, "-m", "pip", "check"], check=True)
    subprocess.run([command, "--version"], check=True)
    print(f"Ready: {command}")


if __name__ == "__main__":
    main()
