# Integration Status

The service integrates through environment-configured, GET-only adapters. Empty source URLs intentionally produce `SIMULATED` results and do not imply that a service is reachable. Configured URLs produce `LIVE` only after a successful HTTP response; failures are returned as `ERROR`.

No protected service is launched, rebuilt, modified, or controlled by this project. The intelligence process can fail or stop without stopping blockchain, bridge, wallet, or admin services.

To verify a source, set its URL in `.env`, start that source independently, call `GET /intelligence/health`, then call `POST /intelligence/poll`. Preserve the returned status and cursor as evidence.
