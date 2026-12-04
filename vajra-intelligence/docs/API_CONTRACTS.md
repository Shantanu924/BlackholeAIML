# API CONTRACTS — Intelligence Layer

Base URL: `http://127.0.0.1:8100`
Prefix: `/intelligence`
All responses are advisory. No endpoint submits a transaction or executes enforcement.

---

## POST `/assess`

Runs the full advisory pipeline.

**Request**
```json
{
  "user_id": "string",
  "action": "READ|WRITE|DELETE|EXPORT|TRANSFER|STAKE|UNSTAKE|VOTE|BRIDGE",
  "resource": "string",
  "timestamp": "ISO-8601",
  "reason": "string",
  "authorized": true
}
```

**Response (abridged)**
```json
{
  "event_id": "uuid",
  "trace_id": "uuid",
  "stage1_event": { "event_id": "uuid", "user_id": "...", "action": "...", "resource": "..." },
  "stage2_assessment": {
    "risk": "LOW|MEDIUM|HIGH|CRITICAL",
    "status": "CLEAR|FLAGGED|BLOCKED",
    "recommended_action": "ALLOW|REVIEW|DENY",
    "confidence": 0.0,
    "reason": "string",
    "features": { "...": "explainability trace" },
    "model_id": "rule-engine-v1"
  },
  "stage3_decision": { "...": "authorization + recommendation" },
  "stage4_evidence": { "...": "local evidence record" },
  "stage5_verification": { "...": "chain verification" },
  "stage6_vajra_audit": { "...": "adapter status / audit note" },
  "stage7_result": { "...": "advisory outcome" },
  "pipeline_status": "COMPLETE|PARTIAL|BLOCKED",
  "pipeline_status_detail": "string",
  "protected_workflow_complete": false
}
```

---

## POST `/correlate`

Ingest a security signal into an incident.

**Request**
```json
{
  "event_id": "optional-uuid",
  "actor": "string",
  "action": "string",
  "resource": "string",
  "severity": "LOW|MEDIUM|HIGH|CRITICAL",
  "confidence": 0.5,
  "evidence_ref": "string",
  "rationale": "string"
}
```

**Response**
```json
{
  "incident": {
    "incident_id": "uuid",
    "status": "OPEN",
    "severity": "HIGH",
    "risk_score": 60,
    "event_count": 1,
    "duplicate_count": 0,
    "event_ids": ["..."],
    "trace_ids": ["..."],
    "evidence_gaps": ["..."],
    "proposed_action": "DENY",
    "tantra_required": true
  },
  "advisory_only": true,
  "enforcement_executed": false
}
```

Duplicate `event_id` values are suppressed and increment `duplicate_count` instead of creating a new incident.

---

## GET `/incidents?limit=100`

Returns `{ "incidents": [...], "summary": { "total", "open", "high_or_critical", "duplicates_suppressed", "correlation_window_seconds" } }`.

## GET `/incidents/{incident_id}`

Returns one incident or `404`.

---

## POST `/governance/authorize`

Forwards a bounded request to the approved TANTRA endpoint.

**Request**
```json
{ "actor": "string", "action": "string", "resource": "string", "reason": "string", "incident_id": "optional", "metadata": {} }
```

**Response**
```json
{
  "request": { "...": "echo" },
  "tantra": {
    "_status": "BLOCKED|LIVE|ERROR",
    "decision": "UNVERIFIED|FAIL_SAFE_DENY|...",
    "executed": false
  },
  "network_action_executed": false,
  "advisory_only": true
}
```

Unconfigured → `BLOCKED`. Unreachable → `ERROR` with `FAIL_SAFE_DENY`.

---

## GET `/permissions?actor=...`

Queries the approved permission contract. Unconfigured → `configured: false`. The response contains no grant/revoke capability.

## GET `/recovery`

Queries recovery/reinstatement status. Unconfigured → `configured: false`.

## GET `/governance/status`

Returns configuration state for TANTRA, permissions, recovery, plus incident summary. Always `enforcement_executed: false`.

## GET `/dependencies`

Probes every configured integration and returns a `services[]` list with `status` in `LIVE | SIMULATED | BLOCKED | ERROR`.

---

## Supporting endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service + adapter status |
| GET | `/adapters` | Capability truth matrix |
| GET | `/events` | Source events |
| GET | `/assessments` | Persisted assessments |
| GET | `/evidence` | Advisory evidence chain |
| GET | `/alerts` | Advisory alerts |
| GET | `/chain` | Chain + integrity |
| GET | `/observability` | Polling cursors |
| GET | `/readiness` | BIQOS truth board |
| POST | `/replay` | Deterministic replay |
| POST | `/poll` | Poll sources once |

## Error contract

- `422` — invalid request body (validation)
- `404` — unknown incident
- `500` — unexpected server failure; never swallowed into a fake success
