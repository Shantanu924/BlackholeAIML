# BLOCKCHAIN CAPABILITY MAP

Scope: what the protected core provides and what this delivery verified. **No core files were modified.** Everything here is read-only reference evidence from repository inspection unless stated otherwise.

| Capability | Location | Present | Verified in this delivery | Notes |
|---|---|---|---|---|
| L1 consensus | `core/relay-chain/consensus` | Yes | No | Protected |
| Block production | `core/relay-chain/chain` | Yes | No | Protected |
| Canonical execution pipeline | `core/relay-chain/runtime/runtime.go` | Yes | No | 9-stage pipeline |
| Transaction lifecycle | `chain`, mempool, runtime | Yes | No | Positive/negative scenarios documented, not executed here |
| Signature validation | core validation/middleware | Yes | No | Protected |
| Nonce management | `nonce*` packages | Yes | No | Cross-node coordination documented as gap |
| Panic recovery middleware | core API middleware | Yes | No | Protected |
| TruthStore / AKASHIC evidence | `truthstore`, `akashic` | Yes | No | Some entries reported with empty `state_root_hash` |
| PDV (process-level defence) | core | Yes | No | Agents not confirmed as separate containers |
| Wallet service | `services/wallet` | Yes | No | Port 9000; `/register` routing documented gap |
| Bridge service | `bridge-sdk` | Yes | No | Port 8084 |
| Polygon BHX contract | bridge config | Yes | No | Testnet-only `0x64Dd946E7425898FE8FaB6D36eA050071190be40` |
| Fraud detection | fraud service | Yes | No | Protected |
| Cybercrime freeze | cybercrime service | Yes | No | Enforcement authority |
| TANTRA enforcement | protected core | Yes | No | No approved contract exposed to intelligence layer |

## What the intelligence layer can do

- **Read** events/health from configured endpoints (LIVE when set, else SIMULATED).
- **Assess** without writing to the chain.
- **Correlate** signals into local incidents.
- **Request** TANTRA decisions (BLOCKED without a contract).
- **Never**: submit transactions, sign, mint, transfer assets, mutate wallet/consent/governance state.

## Status vocabulary

- **Implemented, not verified** — code exists; no executed evidence in this environment.
- **Blocked** — requires an external contract or authorization.
- **Out of scope** — intelligence layer must not perform it.

## Honest conclusion

Blockchain capabilities are present in the protected core but were **not** re-verified here. This delivery's contribution is the advisory intelligence path around them, not a change to chain behaviour.
