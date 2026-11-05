# Local Integration Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

This validates local schemas, deterministic assessment, evidence hashing, replay, adapter failure handling, idempotent polling, and API behavior. It does not prove real blockchain, wallet, bridge, recovery, or revocation behavior. For a live source, configure an approved URL and record health, poll, cursor, and evidence responses without submitting state-changing operations.
