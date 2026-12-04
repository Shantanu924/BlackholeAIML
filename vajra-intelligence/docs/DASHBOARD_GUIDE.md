# DASHBOARD GUIDE

## Purpose

The dashboard is a **read-only oversight console** for the advisory intelligence layer. It never exposes privileged controls.

## Run

- Native: `npm run dev -- --host 127.0.0.1` in `dashboard/` → `http://127.0.0.1:5173/dashboard/`
- Docker: `http://127.0.0.1:4173/dashboard/`

The Vite proxy forwards `/intelligence` to the backend on `:8100`.

## Sections

| Section | What it shows |
|---|---|
| Top bar | Event mode (LIVE/SIMULATED), last update, manual refresh |
| Stale banner | Shown when telemetry is stale; last good snapshot retained |
| Metric grid | Events in snapshot, critical risk, anomalies, assessed |
| Event activity | Searchable/filterable event table |
| Risk intelligence | Risk distribution bars |
| Anomalies | Detection queue |
| Evidence & provenance | Local hash-chain integrity |
| Replay comparison | Deterministic replay of a selected event |
| Advisory alerts | Persisted local alerts |
| Source & system health | Adapter LIVE/SIMULATED/ERROR matrix |
| BIQOS readiness | Requirement-by-requirement truth board |
| **Cybersecurity incidents** | Correlated incidents, severity, TANTRA requirement, duplicate suppression |
| **Integration dependency map** | Every service and its honest connection state |
| **Governed integration** | TANTRA / permissions / recovery configured vs BLOCKED |
| Event & evidence inspector | Event, assessment, trace, local evidence |

## Honest-state design

- `BLOCKED` and `SIMULATED` are rendered distinctly from `LIVE`.
- The console never presents advisory output as an enforcement result.
- If a panel fails, the snapshot is marked stale rather than silently cleared.

## What is intentionally absent

- No permission grant/revoke buttons (no authoritative API).
- No recovery/reinstatement buttons (no authoritative API).
- No transaction submission.
- No test-scenario runner UI yet.

## Controls that do exist

- Manual refresh
- Event search and risk filter
- Event selection for inspection
- Replay of a previously assessed event

All controls call real backend endpoints; none are frontend-only simulations.

## Accessibility / failure notes

- Loading, empty, and error states are explicit.
- API base is configurable via `VITE_API_BASE_URL`.
- Poll interval is configurable via `VITE_POLL_INTERVAL_MS` (default 15000).
