# Security Policy

## Reporting a Vulnerability

Please report security issues privately through GitHub Security Advisories or directly to the repository owner before public disclosure.

## Security Design

- Commands avoid leaking secrets or sensitive host data by default (`envcheck` never prints values, `procs` omits command lines, `system` hides hostname unless requested, `tls`/`dns` emit error class names only).
- `tls` enforces standard CA and hostname verification (`ssl.create_default_context()`).
- `filehash` uses constant-time comparison (`hmac.compare_digest`).
- `archivecheck` flags zip-slip traversal and absolute member paths.
- Container images run as non-root (`UID 10001`) with a read-only filesystem and `cap_drop: [ALL]` in Compose.
