# Running one-shot checks with Docker

Run these commands from the repository root with Docker Compose v2.

```sh
docker compose config --quiet
docker compose build toolkit
docker compose run --rm toolkit
docker compose run --rm toolkit logs /samples/service.txt
```

The image runs as UID 10001. Compose drops capabilities and mounts the sample
directory read-only. The default command inspects the container environment.
Host CPU and memory visibility can differ from container resource limits.

For backups, mount only the intended source directory read-only and a separate
output volume writable by UID 10001. Never mount a Docker socket or an entire
home directory. ZIP output is unencrypted.
