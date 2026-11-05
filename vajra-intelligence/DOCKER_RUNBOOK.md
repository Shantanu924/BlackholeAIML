# Docker Runbook

From `C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence`:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Backend: `http://127.0.0.1:8100`; dashboard: `http://127.0.0.1:4173/`. The dashboard proxies `/intelligence/` to the backend container. Protected services are not built, started, or stopped. Mounts contain only intelligence data and test results. Use `docker compose down` for a safe shutdown.
