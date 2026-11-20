## 9. Implementation Mapping (`tsi-dpdp-cms`)

The per-requirement mapping lives in [TRACEABILITY.md](TRACEABILITY.md), generated from `tools/traceability.json`. This section summarises it.

`tsi-dpdp-cms` (reviewed at commit `959eb54`, 2026-11-18, by keyword search of its source and docs, **not** a full code review) is a consent management system for a Data Fiduciary, and can be deployed multi-tenant by a Consent Manager. It has its own HTTP API. It does **not** currently implement this specification's wire protocol:

* **Not found:** handle resolution and directory/`.well-known` discovery, signed PCAs and Consent Events (it uses HS256 for operator tokens and HMAC-SHA256 for webhooks), JWKS publication, RFC 8785 canonicalisation, mTLS, `X-Request-ID`/`X-Timestamp` replay protection, and signed Erasure Receipts.
* **Related capabilities that could be adapted:** consent capture and withdrawal with history, a hash-chained append-only audit ledger, time-bound legal holds with a written reason, purge workflows with processor confirmation, and webhook delivery with retry and backoff.

Conformance is therefore **not claimed**. Adding a protocol adapter layer to `tsi-dpdp-cms`, or building the demo's second Consent Manager from scratch, are both open options.
