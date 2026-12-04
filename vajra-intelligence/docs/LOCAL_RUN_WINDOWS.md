# LOCAL RUN — WINDOWS

## Prerequisites

- Python 3.11+
- Node.js 18+
- PowerShell

## 1. Backend

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8100
```

Verify:

```powershell
Invoke-WebRequest http://127.0.0.1:8100/intelligence/health
Invoke-WebRequest http://127.0.0.1:8100/intelligence/readiness
Invoke-WebRequest http://127.0.0.1:8100/intelligence/dependencies
```

## 2. Dashboard

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence\dashboard
npm install
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/dashboard/`.

## 3. Mode

- No `.env` or blank `VAJRA_INTERNAL_URL` → **SIMULATED**.
- Set approved URLs in `.env` → adapters may report **LIVE**.
- TANTRA / permissions / recovery remain **BLOCKED** until configured.

```powershell
Copy-Item .env.example .env
# edit .env, then restart the backend
```

## 4. Tests

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence
.\.venv\Scripts\python.exe -m pytest -q
```

## 5. Shutdown

Use `Ctrl+C` in each terminal. Do not stop protected services.

## Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| Port 8100 in use | another backend | stop it or set `PORT` |
| Dashboard shows stale | backend unreachable | confirm `:8100` and proxy |
| All adapters SIMULATED | no URLs configured | expected default |
| Governed integration BLOCKED | no contract configured | expected default |
