# Docker Integration Tests

```powershell
docker compose build
docker compose up -d
curl http://127.0.0.1:8100/intelligence/health
curl http://127.0.0.1:4173/
docker compose down
```

Docker build/run requires a Docker engine and was not asserted as a successful execution during this audit. The commands are the bounded verification procedure; do not report Docker mode as verified until both health checks pass.
