# BIQOS READINESS

Requirement-level truth board for what the intelligence layer can honestly report to a BIQOS observer. It mirrors `GET /intelligence/readiness`.

| Requirement | Status | Reason | Evidence |
|---|---|---|---|
| Deterministic intelligence assessment | BUILT & VERIFIED | Covered by local suite | `tests/test_assessment.py` |
| Advisory evidence chain | BUILT & VERIFIED | Local hash-chain persistence/verification tested | `tests/test_evidence.py` |
| Security event correlation + incidents | BUILT & VERIFIED | Dedupe, actor/resource/window correlation tested | `tests/test_correlation.py` |
| Integration dependency map | BUILT & VERIFIED | Probes configured endpoints; never assumes | `intelligence/governed.py` |
| Protected VAJRA source observation | SIMULATED | No approved source URL configured | `config.py` |
| Identity and permission enforcement | BLOCKED | No approved authoritative permission contract | `PERMISSION_API_URL` |
| TANTRA governed enforcement | BLOCKED | No verified governed contract | `TANTRA_API_URL` |
| Recovery and reinstatement | BLOCKED | No approved recovery API | `RECOVERY_API_URL` |
| Live financial/asset settlement | NOT IN SCOPE | Advisory + read-only; no transactions | `adapters/` |
| Docker execution | NOT VERIFIED | Docker daemon unavailable during delivery | `TEST_REPORT.md` |
| Cross-mode connectivity (4 combos) | NOT VERIFIED | Not executed | `CROSS_MODE_CONNECTIVITY.md` |

## BIQOS integration status

**UNKNOWN.** No BIQOS endpoint or contract has been verified. The readiness board is available for consumption, but no integration has been performed.

## Rules for this board

1. Never report `BUILT & VERIFIED` without an executed test.
2. Never report `LIVE` for an unconfigured source.
3. Keep `BLOCKED` where an authoritative contract is missing.
4. Keep `NOT IN SCOPE` explicit rather than implying capability.

## Endpoint

`GET http://127.0.0.1:8100/intelligence/readiness`
