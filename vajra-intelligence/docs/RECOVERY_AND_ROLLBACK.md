# RECOVERY AND ROLLBACK

## Scope of this document

Recovery for the **intelligence layer** and rollback for **this delivery's changes**. Protected-core recovery remains owned by the core team and is not modified here.

## Intelligence layer recovery

| State | Location | Recovery |
|---|---|---|
| Advisory evidence DB | `vajra-intelligence/data/*.db` | Restore file from backup; `init_db()` recreates schema if missing |
| Incident DB | `data/incidents.db` | Restore file; schema recreated on startup |
| Runtime logs | `data/runtime_logs/` | Append-only; rotate/archive |
| Test artifacts | `test_results/` | Re-run pytest |
| Configuration | `.env` | Recreate from `.env.example` |

Because the evidence store is a hash chain, restoring an older file may break chain continuity relative to newer records. Recovery procedure:

1. Stop the backend.
2. Back up the current DB files.
3. Restore the chosen snapshot.
4. Start the backend; call `GET /intelligence/chain` and confirm `chain_intact`.
5. If continuity cannot be restored, record the gap in the incident log — do not fabricate a repaired chain.

## Governed integration during recovery

- Recovery endpoint unconfigured → `GET /intelligence/recovery` returns `configured: false`.
- The layer never assumes a healthy recovered state.
- No reinstatement action is executed by this layer.

## Rollback of this delivery

All changes are confined to `aiml/` and `vajra-intelligence/`. Roll back with git:

```powershell
Set-Location C:\Users\user\OneDrive\Desktop\Desktop\BlackholeAIML
git status --short
git diff --stat
# discard all uncommitted delivery changes
git checkout -- vajra-intelligence aiml
git clean -fd vajra-intelligence/docs vajra-intelligence/tests
```

If the delivery was committed:

```powershell
git log --oneline -5
git revert <commit>
```

## Files added by this delivery

- `config.py` (extended with governed/correlation settings)
- `intelligence/correlation.py`
- `intelligence/governed.py`
- `api/routes.py` (new endpoints)
- `api/schemas.py` (new request schemas)
- `main.py` (incident DB init)
- `tests/test_correlation.py`
- `tests/test_governed.py`
- `dashboard/src/App.jsx` (new sections)
- `dashboard/src/operations.css`
- `docs/*.md` (this documentation set)

None of these touch protected components. Reverting the list above returns the system to baseline `7b8bdec`.

## Restart persistence check (manual)

```powershell
# assess once, then restart backend, then read the chain
Invoke-WebRequest http://127.0.0.1:8100/intelligence/chain
```

The chain should retain pre-restart records because it is file-backed SQLite.

## Recovery failure behaviour (required, not yet proven against a real API)

- If a recovery endpoint is configured but unreachable, the query returns `ERROR` and no health is assumed.
- If recovery is unconfigured, the status is `BLOCKED`.
- The dashboard shows the honest state; it never renders recovery as complete without evidence.
