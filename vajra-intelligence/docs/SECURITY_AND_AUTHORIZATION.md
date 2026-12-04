# SECURITY AND AUTHORIZATION

## Authority model

| Actor | Authority |
|---|---|
| VAJRA core (TANTRA, cybercrime, governance) | **Authoritative** for authorization and enforcement |
| `vajra-intelligence` | **Advisory only** |
| Dashboard | **Read-only observability** |
| `aiml/prototype` | Standalone demo; no authority |

The intelligence layer **must never**:

- sign or submit a transaction
- grant, revoke, or mutate a permission
- unfreeze, reinstate, or move assets
- write to the chain, wallet, bridge, or consent registry
- present a simulated result as a live decision

## Authorization flow (advisory)

```
event → assessment → advisory decision
                         │
                         ├─ if bounded/privileged → POST /governance/authorize
                         │        │
                         │        ├─ TANTRA configured + allows → advisory "allow request"
                         │        ├─ TANTRA configured + denies  → advisory "deny request"
                         │        ├─ TANTRA unreachable        → FAIL_SAFE_DENY
                         │        └─ TANTRA not configured     → BLOCKED
                         │
                         └─ intelligence never executes the action
```

## Permission handling

- `GET /intelligence/permissions?actor=...` queries an approved contract.
- **No grant or revoke endpoint exists in this layer.**
- Revocation testing requires the authoritative permission service; until then it is **BLOCKED**.

## Why revocation is BLOCKED

The protected core exposes authentication and freeze behaviour, but no general grant/revoke contract was provided to the intelligence layer. Implementing a local revocation that does not propagate to the authoritative store would be a security regression, so it is deliberately not implemented.

## Data protection

- Secrets are read from `.env` only; `.env` is git-ignored.
- Responses from external services are treated as untrusted input.
- The advisory evidence store is local and **not** a substitute for authoritative VAJRA evidence.
- `VAJRA_API_KEY`, when set, is sent only to configured governed endpoints.

## Failure-safe guarantees

| Failure | Behaviour |
|---|---|
| Source timeout | Adapter ERROR; snapshot marked stale |
| TANTRA outage | `FAIL_SAFE_DENY`; no execution |
| Permission endpoint outage | Query ERROR; no assumed authorization |
| Recovery endpoint outage | Query ERROR; no assumed healthy state |
| Evidence write failure | Surfaced as error; not reported as stored |
| Invalid input | `422`; no partial privileged action |

## Audit points

- Every assessment receives `event_id` + `trace_id`.
- Every incident stores event IDs, trace IDs, evidence gaps, and proposed action.
- Governance requests echo the exact request and the TANTRA response status.
- No endpoint returns `enforcement_executed: true` by design.

## Open security decisions (require owners)

1. Approve TANTRA contract shape and URL.
2. Approve permission query + revocation contract.
3. Approve recovery/reinstatement contract.
4. Authorize any protected-core change with a written proposal and rollback.
