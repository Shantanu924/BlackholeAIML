# AI Data Flow

1. A source adapter or API request supplies an event.
2. The event is normalized and persisted idempotently with a source cursor.
3. Feature rules derive action, resource sensitivity, authorization, time, and frequency signals.
4. `rule-engine-v1` produces a deterministic assessment.
5. The advisory decision and hash-chained local evidence are recorded.
6. Verification, replay, alerts, and dashboard projections expose the result.

Synthetic/API-submitted events are distinct from live source events through `source_system` and adapter status.
