# DOCKER RUN

## Compose stack

`vajra-intelligence/docker-compose.yml` defines:

| Service | Container | Port |
|---|---|---:|
| backend | `vajra-intelligence` | 8100 |
| dashboard | `vajra-intelligence-dashboard` | 4173 |

## Build and start

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence
docker compose build
docker compose up -d
docker compose ps
```

## Verify

```powershell
Invoke-WebRequest http://127.0.0.1:8100/intelligence/health
Invoke-WebRequest http://127.0.0.1:8100/intelligence/readiness
Invoke-WebRequest http://127.0.0.1:4173/dashboard/
```

## Logs

```powershell
docker compose logs --tail 100 vajra-intelligence
docker compose logs --tail 100 vajra-intelligence-dashboard
```

## Stop

```powershell
docker compose down
```

## Notes

- The backend healthcheck calls `/intelligence/health`.
- The dashboard `depends_on` backend health.
- Volumes: `./data` and `./test_results` are mounted for persistence.
- Environment is read from `.env` if present (`required: false`).
- This stack is independent of the protected VAJRA services.

## Verification status

- Compose and Dockerfiles are present.
- A full build/run was **not** executed as part of the documented baseline unless `TEST_REPORT.md` records otherwise.
- Do not claim Docker verification unless the commands above were run and their output captured.
