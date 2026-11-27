# Capability Truth Matrix

Audit date: 2026-11-27. Statuses describe evidence in this repository, not assumed production capability.

| Capability | Status | Evidence | Limitation / next action |
|---|---|---|---|
| Intelligence API and deterministic rule engine | BUILT & VERIFIED | `main.py`, `intelligence/assessment.py`, 64 passing pytest tests | Local verification only; source integration not established |
| Advisory evidence and replay | BUILT & VERIFIED | `intelligence/evidence.py`, `/intelligence/verify`, `/intelligence/replay` | Local SQLite is not the VAJRA chain; replay is not authorization |
| Blockchain observation | SIMULATED | `adapters/read_only_sources.py` | Configure and verify an approved read-only URL |
| Wallet observation | SIMULATED | `adapters/read_only_sources.py` | No wallet endpoint was verified in this environment |
| Bridge observation | SIMULATED | `adapters/read_only_sources.py` | No bridge endpoint was verified in this environment |
| Admin/audit observation | SIMULATED | `adapters/read_only_sources.py` | Requires an approved audit endpoint |
| Consent and revocation | BLOCKED | No externally verified access-control contract available | Test through an approved existing interface |
| Protected transaction lifecycle | UNKNOWN | Protected Go sources inspected read-only | Run the documented proof commands with services available |
| Recovery/reinstatement | BLOCKED | No safe external recovery contract exposed to this layer | Use isolated fixtures or approved recovery APIs |
| OTC and gasless settlement | NOT IMPLEMENTED | No intelligence-layer mutation or settlement adapter | Keep as an explicit boundary |
| Dashboard observability | BUILT NOT VERIFIED | `dashboard/src/App.jsx`, production build, browser smoke of local health/readiness, events, alerts, assessments, and evidence endpoints | Local UI and endpoint behavior verified; approved live protected-source URLs remain unverified |
| Docker intelligence deployment | BUILT NOT VERIFIED | `Dockerfile`, `docker-compose.yml`, dashboard image | Docker execution intentionally not run per user instruction |
| MANTRA/TANTRA/YANTRA/BIQOS/MDU | UNKNOWN | No verified contracts exposed to this layer | Add approved interface contracts before integration claims |

The intelligence layer is advisory and read-only. It does not create a blockchain, wallet, consent authority, or enforcement system. Assessment API responses now use `ADVISORY_COMPLETE` or `INCOMPLETE`; they never claim the protected workflow is complete.
