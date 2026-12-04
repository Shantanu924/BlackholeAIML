# TEST REPORT

**Executed:** 2026-12-04
**Environment:** Windows, Python venv at `vajra-intelligence/.venv`
**Command:** `python -m pytest --json-report --json-report-file=test_results/report.json -q`
**Result:** **80 passed, 0 failed, 1 warning** (13.73s)
**Artifact:** `vajra-intelligence/test_results/report.json`

> The warning is a Starlette `TestClient`/`httpx` deprecation notice, not a failure.

---

## Unit / integration suite

| File | Area |
|---|---|
| `tests/test_api.py` | API endpoint contracts and validation |
| `tests/test_assessment.py` | Rule-engine scoring and explainability |
| `tests/test_decision.py` | Advisory decision combination |
| `tests/test_evidence.py` | Hash-chain persistence and verification |
| `tests/test_adapters.py` | Adapter status semantics |
| `tests/test_backend_requirements.py` | Backend requirement guards |
| `tests/test_correlation.py` | Incident correlation, dedupe, evidence gaps |
| `tests/test_governed.py` | BLOCKED / FAIL_SAFE_DENY / dependency map |

---

## Phase 10 mandatory scenarios

Status legend: **PASS (local)**, **PARTIAL**, **BLOCKED**, **NOT RUN**.

| # | Scenario | Status | Evidence / reason |
|---|---|---|---|
| 1 | Authorized action allowed | PASS (local) | `test_api.py`, low-risk assess |
| 2 | Unauthorized action denied | PASS (local) | high-risk/unauthorized assess tests |
| 3 | Permission revocation | BLOCKED | no authoritative revoke API |
| 4 | Duplicate event suppressed | PASS (local) | `test_correlation.py::test_duplicate_event_id_suppressed` |
| 5 | TANTRA denial | BLOCKED | no TANTRA contract |
| 6 | TANTRA outage → fail-safe | PASS (local) | `test_governed.py` unreachable-endpoint test |
| 7 | Evidence write failure | PARTIAL | local error paths covered; no injected DB failure test |
| 8 | Recovery failure | BLOCKED | no recovery API |
| 9 | Trace continuity | PASS (local) | trace IDs persisted across assess/evidence |
| 10 | Invalid transaction | NOT RUN | protected core; not executed here |
| 11 | Duplicate transaction | NOT RUN | protected core; not executed here |
| 12 | Invalid nonce | NOT RUN | protected core; not executed here |
| 13 | Restart persistence | PARTIAL | SQLite persistence proven in unit tests; no process restart run |
| 14 | Peer recovery | BLOCKED | protected core; not executed here |
| 15 | Dashboard live data | PASS (build) | `npm run build` succeeded; browser run not captured |
| 16 | Native/Docker cross-mode | NOT RUN | Docker daemon unavailable in this environment |

---

## Docker attempt

```
docker compose build
error during connect: ... dockerDesktopLinuxEngine: The system cannot find the file specified.
```

**Conclusion:** Docker Desktop was not running, so the compose build and all four cross-mode combinations are **NOT VERIFIED**. This is an environment limitation, not evidence of failure. See `CROSS_MODE_CONNECTIVITY.md`.

---

## Dashboard build

```
vite v5.4.21 building for production...
✓ 35 modules transformed.
dist/index.html                  0.61 kB
dist/assets/index-*.css         10.86 kB
dist/assets/index-*.js         168.96 kB
✓ built in 4.78s
```

**Conclusion:** dashboard compiles. Runtime rendering was not captured with a browser in this environment.

---

## What is proven vs not

**Proven locally:** API contracts, rule-engine behaviour, advisory decision, hash-chain evidence, adapter status semantics, incident correlation, dedupe, evidence gaps, governed BLOCKED/FAIL_SAFE_DENY behaviour, dependency map, dashboard compilation.

**Not proven:** Docker, cross-mode, browser rendering, live protected-service connectivity, permission revocation, TANTRA allow/deny against a real contract, recovery, protected-core transaction/nonce/restart/peer-recovery scenarios.

---

## Reproduce

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML\vajra-intelligence
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest --json-report --json-report-file=test_results/report.json -q
```
