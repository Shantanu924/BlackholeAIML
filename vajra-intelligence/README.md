# VAJRA Intelligence Layer

> AI/ML advisory intelligence layer that attaches to the real VAJRA blockchain runtime.
> All new code lives here — the VAJRA root is **READ-ONLY** and untouched.

---

## Quick Start

```bash
# 1. Create virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env
# Edit .env — set VAJRA_INTERNAL_URL when internal access is available

# 4. Run the service
uvicorn main:app --reload --port 8100

# API docs:    http://localhost:8100/docs
# Health:      http://localhost:8100/intelligence/health
# Adapters:    http://localhost:8100/intelligence/adapters
# Readiness:   http://localhost:8100/intelligence/readiness
```

The local dashboard reads the readiness endpoint and displays the exact
`BUILT & VERIFIED`, `BUILT NOT VERIFIED`, `PARTIAL`, `SIMULATED`, `BLOCKED`,
and `NOT IN SCOPE` categories. It never treats configuration alone as proof
of live integration.

For local development, run the backend and dashboard independently. Docker
configuration is provided for later use, but Docker execution is not required
for the intelligence service or dashboard.

## Docker

```bash
docker compose up --build
```

The backend is available on `http://localhost:8100`; the independent dashboard
container is available on `http://localhost:4173/`. Docker mode does not start
or rebuild protected VAJRA services.

## Run Tests

```bash
# From vajra-intelligence/ with .venv active:
pytest tests/ -v --json-report --json-report-file=test_results/report.json
```

---

## Architecture

```
User/Data Event
    → POST /intelligence/assess
        Stage 1: Event Normalisation
        Stage 2: AI/ML Risk Assessment  (rule-engine-v1, deterministic)
        Stage 3: Decision Gate          (ALLOW / FLAG / DENY — ADVISORY ONLY)
        Stage 4: Advisory Evidence      (SQLite hash-chain, not VAJRA chain)
        Stage 5: Hash Verification      (tamper detection)
        Stage 6: VAJRA Audit Emit       (LIVE or SIMULATED adapter)
        Stage 7: Observable Result      (logged to runtime_logs/intelligence_replay.jsonl)
    → IntelligenceReport (full 7-stage output)
```

## Security correlation & governed integration (advisory)

```text
POST /intelligence/correlate        → group security signals into incidents
GET  /intelligence/incidents        → correlated incidents + summary
POST /intelligence/governance/authorize → ask TANTRA; never execute
GET  /intelligence/permissions?actor=... → query approved contract
GET  /intelligence/recovery         → query approved recovery status
GET  /intelligence/dependencies     → honest LIVE/SIMULATED/BLOCKED map
GET  /intelligence/governance/status → configuration truth board
```

Correlation is deterministic by actor + resource + time window, suppresses
duplicate event IDs, records evidence gaps, and flags TANTRA requirements.
Governed calls never execute the requested action. Unconfigured = `BLOCKED`;
unreachable = `FAIL_SAFE_DENY`.

## Delivery documentation

The consolidated audit, architecture, API contracts, blockchain capability map,
security/authorization model, AI/ML capabilities, dashboard guide, runbooks,
cross-mode matrix, test report, recovery/rollback, BIQOS readiness, and final
handover live under [`docs/`](./docs/). Start with
[`docs/FINAL_HANDOVER.md`](./docs/FINAL_HANDOVER.md).

## LIVE vs SIMULATED

| Component | Default Status | Flip to LIVE |
|---|---|---|
| VAJRA Health | SIMULATED | Configure an approved `VAJRA_INTERNAL_URL`; a successful request is still required to report LIVE |
| VAJRA Audit Emit | SIMULATED | Configure an approved `VAJRA_INTERNAL_URL`; each emit reports LIVE, SIMULATED, or ERROR |
| VAJRA Replay Verify | SIMULATED | Configure an approved `VAJRA_INTERNAL_URL`; each request reports LIVE, SIMULATED, or ERROR |
| VAJRA Event Stream | SIMULATED | Configure an approved `VAJRA_INTERNAL_URL`; a successful request is still required to report LIVE |
| Risk Assessment Engine | VERIFIED (local) | — |
| Advisory Evidence Store | VERIFIED (local) | — |

`POST /intelligence/assess` reports `ADVISORY_COMPLETE` when local advisory
processing succeeds and `INCOMPLETE` if evidence verification or VAJRA audit
integration fails. It always reports `protected_workflow_complete: false`;
this service does not perform TANTRA authorization or protected enforcement.

## Absolute Rules (enforced in code)

1. **DO NOT** modify VAJRA root code — all work is in `/vajra-intelligence/`
2. AI decisions are **ADVISORY ONLY** — Cybersecurity enforcement authority is VAJRA
3. No secrets in code — use `.env` only
4. No duplicate blockchain — advisory SQLite store is explicitly labeled
5. No raw personal data in logs or evidence records

## Blockers

- **BLOCKER-001**: No public VAJRA API endpoints are accessible externally.
  Set `VAJRA_INTERNAL_URL` in `.env` to flip all adapters from SIMULATED → LIVE.

## Delivery status

The local intelligence pipeline, read-only adapters, evidence/replay APIs,
dashboard, native runbook, Docker packaging, and handover documents are
implemented. Live protected-service integrations remain `SIMULATED` until an
approved endpoint is configured and verified. See
`CAPABILITY_TRUTH_MATRIX.md` and `HANDOVER.md`.
