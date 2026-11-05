# VAJRA Intelligence Handover

The deliverable is a separate, advisory intelligence layer. Native and Docker commands are documented in [LOCAL_RUNBOOK.md](./LOCAL_RUNBOOK.md) and [DOCKER_RUNBOOK.md](./DOCKER_RUNBOOK.md). Required configuration is listed in [.env.example](./.env.example); the default backend port is 8100 and dashboard ports are 5173 (native) and 4173 (Docker).

Implemented and locally tested: deterministic risk assessment, explainable features, normalized event persistence, idempotent polling, bounded retries, advisory evidence hashing, verification, replay, health/observability APIs, backend-derived dashboard assessments, and independent Docker definitions.

Verified result: 58 pytest tests passed. Unverified: Docker execution in this audit and all live protected-service integrations. Known blockers and exact proposed contracts are in [CHANGE_PROPOSALS.md](./CHANGE_PROPOSALS.md). No protected source was modified by this delivery.
