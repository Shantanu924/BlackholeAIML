# Capability Truth Matrix

Audit date: 2026-10-17. Statuses describe evidence in this repository, not assumed production capability.

| Capability | Status | Evidence | Limitation / next action |
|---|---|---|---|
| Intelligence API and deterministic rule engine | LIVE / VERIFIED | `main.py`, `intelligence/assessment.py`, 58 passing pytest tests | Continue regression testing |
| Advisory evidence and replay | LIVE / VERIFIED | `intelligence/evidence.py`, `/intelligence/verify`, `/intelligence/replay` | Local SQLite is not the VAJRA chain |
| Blockchain observation | SIMULATED | `adapters/read_only_sources.py` | Configure and verify an approved read-only URL |
| Wallet observation | SIMULATED | `adapters/read_only_sources.py` | No wallet endpoint was verified in this environment |
| Bridge observation | SIMULATED | `adapters/read_only_sources.py` | No bridge endpoint was verified in this environment |
| Admin/audit observation | SIMULATED | `adapters/read_only_sources.py` | Requires an approved audit endpoint |
| Consent and revocation | BLOCKED | No externally verified access-control contract available | Test through an approved existing interface |
| Protected transaction lifecycle | UNKNOWN | Protected Go sources inspected read-only | Run the documented proof commands with services available |
| Recovery/reinstatement | BLOCKED | No safe external recovery contract exposed to this layer | Use isolated fixtures or approved recovery APIs |
| OTC and gasless settlement | NOT IMPLEMENTED | No intelligence-layer mutation or settlement adapter | Keep as an explicit boundary |
| Dashboard observability | LIVE / VERIFIED | `dashboard/src/App.jsx`, backend health/assessment endpoints | Source data remains stale/simulated without URLs |
| Docker intelligence deployment | LIVE / VERIFIED | `Dockerfile`, `docker-compose.yml`, dashboard image | Requires Docker engine for execution proof |
| MANTRA/TANTRA/YANTRA/BIQOS/MDU | UNKNOWN | No verified contracts exposed to this layer | Add approved interface contracts before integration claims |

The intelligence layer is advisory and read-only. It does not create a blockchain, wallet, consent authority, or enforcement system.
