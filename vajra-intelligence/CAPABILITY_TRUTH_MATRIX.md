# Capability Truth Matrix

Audit date: 2026-12-04. Statuses describe evidence in this repository, not assumed production capability.

| Capability | Status | Evidence | Limitation / next action |
|---|---|---|---|
| Intelligence API and deterministic rule engine | BUILT & VERIFIED | `main.py`, `intelligence/assessment.py`, 80 passing pytest tests | Local verification only; source integration not established |
| Advisory evidence and replay | BUILT & VERIFIED | `intelligence/evidence.py`, `/intelligence/verify`, `/intelligence/replay` | Local SQLite is not the VAJRA chain; replay is not authorization |
| Security event correlation and incidents | BUILT & VERIFIED | `intelligence/correlation.py`, `/intelligence/correlate`, `/intelligence/incidents`, `tests/test_correlation.py` | Deterministic local correlation; not authoritative incident management |
| Governed integration boundary | BUILT & VERIFIED | `intelligence/governed.py`, `/intelligence/governance/*`, `tests/test_governed.py` | Unconfigured = BLOCKED; unreachable = FAIL_SAFE_DENY; never executes |
| Integration dependency map | BUILT & VERIFIED | `/intelligence/dependencies`, dashboard dependency panel | Reflects configured endpoints honestly |
| Blockchain observation | SIMULATED | `adapters/read_only_sources.py` | Configure and verify an approved read-only URL |
| Wallet observation | SIMULATED | `adapters/read_only_sources.py` | No wallet endpoint was verified in this environment |
| Bridge observation | SIMULATED | `adapters/read_only_sources.py` | No bridge endpoint was verified in this environment |
| Admin/audit observation | SIMULATED | `adapters/read_only_sources.py` | Requires an approved audit endpoint |
| Consent and revocation | BLOCKED | No externally verified access-control contract available | Test through an approved existing interface |
| Protected transaction lifecycle | UNKNOWN | Protected Go sources inspected read-only | Run the documented proof commands with services available |
| Recovery/reinstatement | BLOCKED | No safe external recovery contract exposed to this layer | Use isolated fixtures or approved recovery APIs |
| OTC and gasless settlement | NOT IMPLEMENTED | No intelligence-layer mutation or settlement adapter | Keep as an explicit boundary |
| Dashboard observability | BUILT NOT VERIFIED | `dashboard/src/App.jsx` + incidents/dependency/governance panels; production build passes | Browser smoke against live sources not captured |
| Docker intelligence deployment | NOT VERIFIED | `Dockerfile`, `docker-compose.yml`, dashboard image | Docker daemon unavailable during delivery; not executed |
| Cross-mode connectivity (4 combos) | NOT VERIFIED | `docs/CROSS_MODE_CONNECTIVITY.md` | Execute and capture each combination |
| MANTRA/TANTRA/YANTRA/BIQOS/MDU | UNKNOWN | No verified contracts exposed to this layer | Add approved interface contracts before integration claims |

The intelligence layer is advisory and read-only. It does not create a blockchain, wallet, consent authority, or enforcement system. Assessment API responses now use `ADVISORY_COMPLETE` or `INCOMPLETE`; they never claim the protected workflow is complete.
