# DevOps Toolkit

[![Verify toolkit](https://github.com/akashjha18/devops-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/akashjha18/devops-toolkit/actions/workflows/ci.yml)

Twenty-one command-line tools for host health, network and TLS diagnostics,
environment checks, integrity audits, log triage, and local file backups. Each
prints one JSON document and sets an exit code that a scheduler or automation
script can use.

## Install

Use Git and Python 3.11 or newer. Installation downloads the build backend and
[psutil](https://github.com/giampaolo/psutil) into an isolated environment.

```sh
git clone https://github.com/akashjha18/devops-toolkit.git
cd devops-toolkit
python -m venv .venv
python scripts/install.py
```

The installer can also create the environment itself. Use
`python scripts/install.py --venv PATH` for a custom location. Re-run it after
pulling updates. Use `python3` in place of `python` where needed.

| Shell | Activate | Run directly without activation |
| --- | --- | --- |
| Bash | `source .venv/bin/activate` | `.venv/bin/devops-toolkit --help` |
| PowerShell | `.\.venv\Scripts\Activate.ps1` | `.\.venv\Scripts\devops-toolkit.exe --help` |

With the environment active, use `devops-toolkit` or `python -m toolkit`.
For a containerized workflow see [Docker and Compose](docs/containers.md).

## First check

```sh
devops-toolkit --pretty logs examples/service.txt
```

```json
{
  "errors": 1,
  "levels": {
    "ERROR": 1,
    "INFO": 1,
    "WARNING": 1
  },
  "lines": 3,
  "ok": true
}
```

This command succeeds because it is a summary. Add `--fail-on-error` to make
the same sample return exit code 1.

## Commands

Place `--pretty` before the command. Run `devops-toolkit COMMAND --help` for
the full argument list. Use only endpoints you are authorized to check.

| Example | What it reports |
| --- | --- |
| `devops-toolkit system --hostname` | OS, architecture, logical CPUs, Python, uptime and optional host name |
| `devops-toolkit cpu --interval 2 --per-core --warn 85` | Mean utilization across logical CPUs plus individual samples |
| `devops-toolkit memory --swap --warn 90` | RAM usage, available bytes and optional swap details |
| `devops-toolkit disk . --warn 80` | Capacity, free bytes and utilization of the selected filesystem |
| `devops-toolkit connect localhost 8000 --timeout 3` | Whether one TCP connection succeeded and elapsed milliseconds |
| `devops-toolkit dns example.com --family ipv4` | Sorted unique resolved IP addresses and lookup latency |
| `devops-toolkit tls example.com --min-days 14` | Verified TLS certificate expiry, issuer, SAN count and protocol |
| `devops-toolkit envcheck APP_ENV APP_SECRET` | Presence/emptiness check for required env vars without revealing values |
| `devops-toolkit ports --proto tcp --port 8000` | Local listening TCP/UDP sockets filtered by protocol or port |
| `devops-toolkit procs --sort cpu --limit 10` | Top host processes by CPU or memory without exposing command lines |
| `devops-toolkit filehash README.md --algo sha256` | Streaming SHA-256, SHA-512 or BLAKE2b digest with constant-time `--expect` verify |
| `devops-toolkit pathcheck README.md --type file` | Existence, entry type, size and permission checks without reading file contents |
| `devops-toolkit dirsize . --top 5` | Regular file count, total bytes and largest files without following symlinks |
| `devops-toolkit netinfo --up-only` | Network interface status, MTU, speed and IP addresses (loopback hidden by default) |
| `devops-toolkit archivecheck backup.zip` | ZIP integrity check and zip-slip / absolute-path member audit |
| `devops-toolkit timecheck --max-skew-seconds 60` | UTC/local timestamps, epoch and optional HTTP `Date` clock-skew check |
| `devops-toolkit jsoncheck config.json --strict-keys` | JSON syntax validation, root type/item counts, duplicate-key check and opt-in `--allow-bom` for Windows UTF-8 BOM files |
| `devops-toolkit linecount README.md` | Streaming total, non-empty, blank line and byte counts |
| `devops-toolkit uptime http://localhost:8000/ --expect 200` | HTTP status and time to response headers |
| `devops-toolkit logs examples/service.txt --fail-on-error` | Counts by severity in plain text or gzip files |
| `devops-toolkit backup examples backups --exclude .env` | Verified ZIP path, regular file count and size in bytes |

### Exit codes and limits

- **0** means the command completed and its check passed.
- **1** means a threshold or check failed. Read the JSON output for the measurement.
- **2** means invalid arguments or an operational error. Diagnostics go to stderr.
  Argument parsing errors use standard CLI usage text.

Resource alerts trigger at or above `--warn` (0 to 100, default 90). CPU and
RAM thresholds apply to overall usage. The interval defaults to one second.
Network timeouts default to five seconds. Durations must be positive and at
most 300 seconds. Socket timeouts do not impose a deadline on DNS resolution.

HTTP uses GET, verifies TLS certificates, and stops at the first response.
By default, 2xx passes. Redirects require an explicit matching `--expect`.
Do not put credentials, tokens or sensitive query strings in shell commands.

Log analysis uses the first recognized level on each line. WARN maps to
WARNING. ERROR, FATAL and CRITICAL count as errors. Unmatched lines count as
OTHER. Files ending in `.gz` are decompressed while reading.

## Operator workflows

- [Start a loopback server and check it](docs/workflows.md#local-service)
- [Handle exit codes in Bash and PowerShell](docs/workflows.md#scheduled-checks)
- [Create and verify a backup](docs/workflows.md#backup-and-verification)

## Development

```sh
python -m unittest discover -v
python -m pip check
```

Tests use temporary files and loopback services. CI checks Python 3.11 on
Linux, Python 3.13 on Windows and the Docker Compose service on Linux.

Add commands under `toolkit/commands/` with a one-line module description,
`configure(parser)` for arguments, and `run(args)` returning JSON-compatible
data. Include a focused test, a runnable example and expected exit behavior.
Keep private logs, credentials, and production archives out of issues and PRs.
