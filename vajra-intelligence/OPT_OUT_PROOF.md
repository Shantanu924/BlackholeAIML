# Opt-Out and Revocation Proof

Consent and authorization remain the existing VAJRA authority. This service passes through `authorized`, `auth_reason`, and scopes for assessment; it does not grant or revoke access.

The identity → request → consent → access → revoke → denied-follow-up → evidence journey is **BLOCKED / not verified** because no approved external access-control contract was available during this audit. Do not treat a synthetic `authorized=false` event as proof of a real denial.
