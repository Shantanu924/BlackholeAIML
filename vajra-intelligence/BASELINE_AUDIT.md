# Baseline Audit

## Scope

The repository was inspected without changing protected services. Existing uncommitted changes were preserved. The permitted implementation scope is `aiml/` and `vajra-intelligence/`; this delivery changes only `vajra-intelligence/`.

## Existing implementation

- `vajra-intelligence/` already contained a FastAPI pipeline, deterministic rule engine, adapter abstractions, SQLite advisory evidence, replay, polling, a React dashboard, Docker backend support, and pytest coverage.
- `aiml/prototype` is an existing prototype/worktree artifact. It was not copied into a competing runtime.
- Protected Go blockchain, bridge, and wallet entrypoints were inspected read-only. No protected source, root compose file, schema, port, or startup command was changed.

## Baseline

The intelligence test suite ran from `vajra-intelligence/` with `.venv\Scripts\python.exe -m pytest -q`: **58 passed**, one dependency deprecation warning. Live source integrations were not claimed because no approved source URL was verified.

## Findings

The implementation gaps were required handover documentation, a Docker dashboard service, and dashboard use of persisted backend assessments. These are addressed in this change. Real transaction, recovery, revocation, and ecosystem integration proof remains blocked until approved interfaces and running services are available.
