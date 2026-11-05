# Transaction Proof

## Current evidence

The intelligence layer can observe a transaction-shaped event, normalize it, assess it, persist a local advisory record, verify its hash chain, and replay the assessment. This proves local deterministic processing only.

## Not claimed

No real VAJRA transaction creation, signing, nonce validation, replay protection, execution, receipt, block inclusion, restart persistence, or failure behavior is marked verified here. Protected Go code was not changed, and no financial transaction was submitted.

## Safe procedure

Start the existing services with their own documented commands, configure only approved read-only URLs in `.env`, call `/intelligence/poll`, then retain `/intelligence/health`, `/intelligence/assessments`, `/intelligence/verify/{event_id}`, and `/intelligence/chain` responses. Use synthetic fixtures for negative and replay tests.
