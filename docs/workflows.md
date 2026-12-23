# Operator workflows

Run from the project root with the virtual environment active.

## Local service

Start a server that exposes only the example directory to loopback clients.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory examples
```

In another terminal run these checks.

```sh
devops-toolkit connect 127.0.0.1 8000
devops-toolkit uptime http://127.0.0.1:8000/service.txt --expect 200
devops-toolkit uptime http://127.0.0.1:8000/missing --expect 404
```

All three should pass. Stop the server with Ctrl+C. The TCP check should
now exit 1 if no other process is listening.

## Scheduled checks

Use an absolute path to the installed command in scheduled jobs.
Preserve the exit status so an alerting system can distinguish low space
from a configuration error.

### Bash

```bash
status=0
devops-toolkit disk . --warn 85 || status=$?
case "$status" in
  0) echo "Disk OK" >&2 ;;
  1) echo "Check available space" >&2 ;;
  *) echo "Disk measurement failed" >&2 ;;
esac
exit "$status"
```

### PowerShell

```powershell
$result = devops-toolkit disk . --warn 85
$status = $LASTEXITCODE
if ($status -eq 1) {
    $report = $result | ConvertFrom-Json
    Write-Warning "Disk usage reached $($report.percent)%"
}
$result
exit $status
```

## Backup and verification

```sh
devops-toolkit backup examples backups --exclude .env --exclude .git
```

Use the returned archive path in place of ARCHIVE below.

```sh
python -m zipfile -t ARCHIVE
python -m zipfile -l ARCHIVE
```

Check that the archive contains `service.txt`. To rehearse recovery, extract
your own trusted archive into a new, empty directory and compare the result.

```sh
python -m zipfile -e ARCHIVE restored-example
python -c "from pathlib import Path; assert Path('restored-example/service.txt').read_bytes() == Path('examples/service.txt').read_bytes()"
```

The backup includes hidden files by default. Exclusions match exact names at
any depth. Symlinks, Windows reparse points, special files and empty
directories are omitted. Keep the destination outside the source and use a
filesystem with hard-link support. Choose a stable source tree while the job
runs. A ZIP is unencrypted and cannot guarantee a consistent snapshot of a
running database. Use a database-native backup tool for live databases.
