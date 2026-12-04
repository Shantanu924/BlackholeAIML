# ARCHITECTURE — Integrated VAJRA Intelligence Layer

## Purpose

`vajra-intelligence` is a **separate, advisory, read-only-by-default** service that observes the protected VAJRA ecosystem and produces explainable risk intelligence. It is never authoritative for transactions, wallets, consent, governance, or enforcement.

## Component view

```
┌─────────────────────────────────────────────────────────────┐
│ Protected VAJRA runtime (READ-ONLY)                          │
│  relay-chain :8080 · wallet :9000 · bridge :8084            │
│  TANTRA governance · TruthStore/AKASHIC · fraud/cybercrime   │
└───────────────▲──────────────────────────┬──────────────────┘
                │ read-only HTTP           │ approved governed calls
                │ (LIVE when configured)   │ (BLOCKED by default)
┌───────────────┴──────────────────────────▼──────────────────┐
│ vajra-intelligence (WRITABLE)                               │
│                                                              │
│  adapters/ ──► polling.py ──► intelligence/assessment.py    │
│                    │              │                          │
│                    │              ▼                          │
│                    │        intelligence/decision.py        │
│                    │              │                          │
│                    ▼              ▼                          │
│            intelligence/evidence.py (SQLite hash chain)      │
│                    │                                         │
│            intelligence/correlation.py (incidents)           │
│                    │                                         │
│            intelligence/governed.py (TANTRA/perm/recovery)   │
│                    │                                         │
│              api/routes.py ──► dashboard/ (React)            │
└─────────────────────────────────────────────────────────────┘
```

## Data flow

1. **Ingest** — adapters pull events from configured read-only sources, or accept synthetic events via `POST /assess` / `POST /correlate`.
2. **Normalise** — events are mapped to canonical `IntelligenceEvent` records with `event_id` and `trace_id`.
3. **Assess** — the deterministic rule engine produces risk, confidence, rationale, and features.
4. **Decide** — the advisory decision combines assessment with the caller's stated authorization.
5. **Persist** — the assessment and a hash-chained evidence record are written to local SQLite.
6. **Correlate** — security signals are grouped into incidents by actor + resource + window, with duplicate suppression.
7. **Govern (optional)** — incidents can request a TANTRA decision; the layer never executes the action.
8. **Observe** — the dashboard reads all of the above and shows honest LIVE / SIMULATED / BLOCKED / ERROR states.

## Trust boundaries

| Boundary | Rule |
|---|---|
| Intelligence → core | Read-only HTTP only; no writes, no transaction submission |
| Intelligence → TANTRA | Advisory request only; caller executes nothing |
| Intelligence evidence | Local, tamper-evident, **not** authoritative VAJRA evidence |
| Dashboard → backend | Read-only rendering; no privileged mutation controls |
| Secrets | Environment only; never committed |

## Failure behaviour

- Source unavailable → adapter reports `ERROR`, dashboard marks stale, last good snapshot retained.
- TANTRA/permission/recovery unconfigured → `BLOCKED`.
- TANTRA unreachable → `FAIL_SAFE_DENY`; no action executed.
- Evidence write failure → assessment still returned to caller but persistence error surfaced; it is not reported as stored.
