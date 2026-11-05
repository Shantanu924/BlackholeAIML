# Integration Contracts

## Intelligence API

- `GET /intelligence/health` — service and adapter status.
- `GET /intelligence/adapters` — capability truth and masked configuration state.
- `GET /intelligence/events?limit=N` — read-only source observation.
- `POST /intelligence/assess` — assess a supplied event; advisory only.
- `GET /intelligence/assessments?limit=N` — persisted assessment projections.
- `GET /intelligence/chain` and `GET /intelligence/verify/{event_id}` — local advisory evidence verification.
- `POST /intelligence/replay` — deterministic replay into a new local record.
- `GET /intelligence/observability` — cursors and read-only guarantees.

Source contracts are intentionally generic because protected service routes were not changed or assumed. Each source must provide an approved GET endpoint returning an `events` array and optional `next_cursor`.
