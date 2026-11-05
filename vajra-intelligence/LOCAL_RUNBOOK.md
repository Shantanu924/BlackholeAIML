# Native Windows Runbook

Protected services must be started independently with their existing commands. The inspected entrypoints are under `core\relay-chain\cmd\relay`, `bridge-sdk\main_bridge`, and `services\wallet`; their source/configuration remains unchanged. Verify each service's current module and port before starting it.

Start intelligence with `python -m uvicorn main:app --host 127.0.0.1 --port 8100`, and the dashboard with `npm run dev` from `dashboard`. Check `/intelligence/health`, then `/intelligence/adapters`. Empty source URLs intentionally show `SIMULATED`. Stop only the terminal processes you started; no shared database or chain reset is required.
