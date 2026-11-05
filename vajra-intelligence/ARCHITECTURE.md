# VAJRA Intelligence Architecture

```text
Protected VAJRA services (read-only observation)
        |
        v
GET-only adapters -> normalization + idempotent cursors
        |
        v
deterministic rule assessment -> advisory decision
        |
        +--> local tamper-evident advisory evidence + replay
        +--> health, alerts, observability APIs
        +--> separate VAJRA Intel dashboard
```

The existing VAJRA runtime remains authoritative for transactions, wallets, consent, governance, cybersecurity enforcement, and canonical evidence. `vajra-intelligence` never signs, submits, settles, mutates, or exposes secrets. A local evidence `block_id` or `tx_ref` is explicitly not a blockchain transaction or block.

Native and Docker modes run the same Python/React sources. Only endpoint and filesystem configuration differs.
