# INTEGRATION MAP

Every connection the intelligence layer can make, and its exact status.

| # | Source | Target | Direction | Transport | Config | Default status | Notes |
|---|---|---|---|---|---|---|---|
| 1 | intelligence | relay-chain | read-only | HTTP GET | `BLOCKCHAIN_API_URL` + `BLOCKCHAIN_EVENTS_PATH` | SIMULATED | `/api/relay/events` |
| 2 | intelligence | wallet | read-only | HTTP GET | `WALLET_API_URL` + `WALLET_EVENTS_PATH` | SIMULATED | `/api/wallets/transactions` |
| 3 | intelligence | bridge | read-only | HTTP GET | `BRIDGE_API_URL` + `BRIDGE_EVENTS_PATH` | SIMULATED | `/api/v2/events/stream` |
| 4 | intelligence | admin audit | read-only | HTTP GET | `ADMIN_API_URL` + `ADMIN_EVENTS_PATH` | SIMULATED | `/api/v1/audit/logs` |
| 5 | intelligence | VAJRA internal | read-only | HTTP GET | `VAJRA_INTERNAL_URL` | SIMULATED | health/audit/replay adapters |
| 6 | intelligence | TANTRA | governed request | HTTP POST | `TANTRA_API_URL` + `TANTRA_AUTHORIZE_PATH` | BLOCKED | never executes |
| 7 | intelligence | permissions | governed query | HTTP GET | `PERMISSION_API_URL` + `PERMISSION_QUERY_PATH` | BLOCKED | no grant/revoke |
| 8 | intelligence | recovery | governed query | HTTP GET | `RECOVERY_API_URL` + `RECOVERY_STATUS_PATH` | BLOCKED | no reinstatement |
| 9 | dashboard | intelligence | read-only | HTTP GET | `VITE_API_BASE_URL` / Vite proxy | LIVE | same-origin or :8100 |
| 10 | polling loop | sources | read-only | HTTP GET | `POLL_INTERVAL_SECONDS` | SIMULATED | bounded retries |

## Status semantics

- **LIVE** — endpoint configured and the last observed call succeeded.
- **SIMULATED** — no read-only endpoint configured; data is synthetic.
- **BLOCKED** — governed capability has no approved contract; never silently reported as LIVE.
- **ERROR** — endpoint configured but the call failed.
- **BUILT NOT VERIFIED** — code exists but the integration has not been proven in this environment.

## Integration rules

1. Set URLs in `.env`; never hardcode endpoints.
2. A configured URL is not proof of connectivity — call `/intelligence/health` and `/intelligence/dependencies`.
3. Governed capabilities stay BLOCKED until an approved contract exists.
4. The intelligence layer never writes to a protected service.
5. All responses are treated as untrusted input.
