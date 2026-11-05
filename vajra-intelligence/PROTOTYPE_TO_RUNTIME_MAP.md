# Prototype to Runtime Map

| Prototype/runtime concern | Decision | Runtime location |
|---|---|---|
| Event schema and normalization | KEEP / INTEGRATE | `intelligence/models.py`, `polling.py` |
| Rule-based assessment | KEEP | `intelligence/rules.py`, `intelligence/assessment.py` |
| Decision support | KEEP / REFACTOR | `intelligence/decision.py` |
| Evidence and replay | KEEP / INTEGRATE | `intelligence/evidence.py`, `intelligence/verification.py` |
| External observation | INTEGRATE | `adapters/` |
| Dashboard | REFACTOR / INTEGRATE | `dashboard/src/` |
| Prototype-only duplicate authority or ledger | RETIRE | Not introduced into runtime |
