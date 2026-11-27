# Native Windows Runbook

The intelligence backend and dashboard run independently of protected VAJRA services.
Use two PowerShell terminals from the repository.

## Backend

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8100
```

In another terminal, confirm the local backend and truth board:

```powershell
Invoke-WebRequest http://127.0.0.1:8100/intelligence/health
Invoke-WebRequest http://127.0.0.1:8100/intelligence/readiness
```

## Dashboard

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence\dashboard
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/dashboard/`. The Vite proxy sends `/intelligence`
requests to the backend on port 8100.

## Shutdown and integration limits

Stop only the backend and frontend processes started in these terminals with
`Ctrl+C`. Do not stop or restart protected services as part of this runbook.
Empty source URLs intentionally return `SIMULATED`; a configured URL is not
proof of connectivity. Check adapter health and readiness responses for actual
status and errors.
