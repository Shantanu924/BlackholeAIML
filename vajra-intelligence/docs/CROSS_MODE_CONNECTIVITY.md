# CROSS-MODE CONNECTIVITY

Four combinations must be proven. Each row requires an actual run and captured output before it can be marked verified.

| # | Backend | Dashboard | Expected | Status |
|---|---|---|---|---|
| 1 | Native | Native | Dashboard proxy → `127.0.0.1:8100` | Documented, not evidenced |
| 2 | Native | Docker | Dashboard container → host backend | Documented, not evidenced |
| 3 | Docker | Native | Native dashboard → published `:8100` | Documented, not evidenced |
| 4 | Docker | Docker | Compose network + published ports | Documented, not evidenced |

## Scenario 1 — Native / Native

```powershell
# terminal A
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8100
# terminal B
cd dashboard
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/dashboard/`. Confirm API indicator `ok`.

## Scenario 2 — Native backend / Docker dashboard

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8100
cd dashboard
docker build -t vajra-intel-dashboard .
docker run --rm -p 4173:4173 -e VITE_API_BASE_URL=http://host.docker.internal:8100 vajra-intel-dashboard
```

On Docker Desktop (Windows), `host.docker.internal` resolves to the host.

## Scenario 3 — Docker backend / Native dashboard

```powershell
docker build -t vajra-intel-backend .
docker run --rm -p 8100:8100 --env-file .env vajra-intel-backend
cd dashboard
$env:VITE_API_BASE_URL = "http://127.0.0.1:8100"
npm run dev -- --host 127.0.0.1
```

## Scenario 4 — Docker / Docker

```powershell
docker compose up -d
```

Open `http://127.0.0.1:4173/dashboard/`.

## Evidence checklist (per scenario)

- [ ] Backend health `status: ok`
- [ ] `/intelligence/dependencies` reflects configured URLs
- [ ] Dashboard loads data (not stale banner on first load)
- [ ] Replay control returns a result
- [ ] Incidents panel renders
- [ ] Captured command output saved

## Current truth

No cross-mode run has been captured in `TEST_REPORT.md` yet, so all four remain **BUILT NOT VERIFIED**. Configuration theory is documented above; it is not proof.
