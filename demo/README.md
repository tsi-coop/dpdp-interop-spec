# Demo: illustrative reference implementation

> **Illustrative, not production code, and not a canonical or endorsed implementation of the spec.**
> It exists to exercise the protocol end to end, find spec gaps, and give implementers a peer to test against.

Roles: three Consent Managers (Nidhi and Tapti as principals' `CM-A`, Kaveri as the fiduciary's `CM-B`), a fiduciary (Deccan Hotels), two processor stubs (CRM, SMS) and a registry that serves a signed status snapshot. Real Ed25519 signing, real JWKS and `.well-known` discovery, real hash-chained events; in-memory state; random keys per run.

## Run

```bash
python3 demo/run_demo.py                 # starts local processes, runs the scenario, stops them
# or, with Docker:
docker compose -f demo/docker-compose.yml up -d
python3 demo/run_demo.py --external
docker compose -f demo/docker-compose.yml down -v
```
Needs `jsonschema` and `cryptography`. Audit bundles are written to `demo/out/` and can be re-checked with `python3 conformance/verify.py demo/out/audit-rohan.json`.

## Scenario (each step is asserted)
1. Consent via the federated path; granular grant (KYC yes, marketing no); processors store data under the opaque token only.
2. Consent Manager logs and state contain no personal data.
3. Withdrawal fans out Nidhi -> Kaveri -> Deccan -> CRM + SMS.
4. Erasure receipt `PARTIAL_WITH_LEGAL_HOLD`: purged categories vs retained GST invoice with its basis code.
5. Negative cases, each with its protocol error code: tampered PCA, replayed request, PII in payload, invalid handle, unregistered CM, off-domain callback URL, suspended CM (no stale cache), unknown-handle anti-enumeration.
5b. Denial of a required purpose yields a signed denial notice and no PCA.
6. Unreachable processor: retry with backoff, `ERR_PROCESSOR_UNREACHABLE` escalation, receipt `INCOMPLETE_PROCESSOR_UNCONFIRMED`, then a chained final receipt after recovery (and a further receipt is refused).
7. `conformance/verify.py` replays both audit chains offline; a tampered chain is detected.
9. (AA lessons, see `../AA-lessons.md`) One fiduciary configured with a single CM obtains verified PCAs from two other CMs.
10. CM-B holds no consent state; the principal's CM serves the full verifiable history; withdrawal on a second CM works.
11. Offline timeline from signed artefacts is causally ordered; CM-B's signed relay attestation (RLY-001..003) is verified and a tampered one is detected; an erasure delay is attributed to the failing processor.

## Deliberate deviations from the spec
* **No TLS or mTLS (SEC-001 not implemented).** Services speak HTTP on localhost. `DPDP_HOSTS` "dials" `https://<name>` URLs to local ports; names, schemes and host rules are still validated. Demo-only.
* The PII guard (`ERR_PII_IN_PAYLOAD`) is a heuristic (closed schemas plus e-mail/phone-like patterns), not a guarantee.
* CM-A does not check `notice_sha256` against notice text (there is no notice distribution mechanism yet).
* `UPDATED` and `EXPIRED` events and PCA supersession are not exercised. The fiduciary-to-processor data push (`/store`) is demo-only and not part of the protocol.
* Jti replay is not tracked beyond `X-Request-ID`; key rotation is not exercised.

## Spec gaps this implementation exposed (all resolved in the spec; demo implements the fixes)
1. Fiduciary -> processor wire format: `POST <processor_base>/erasure` + signed ack (FAN-004, FAN-005; `processor-*` schemas).
2. Purpose terms: the fiduciary's request now declares description, data categories and retention; CM-A copies them verbatim (FLO-002). No CM-side catalog.
3. Denial: a signed denial notice, no PCA and no event (FLO-004; `consent-denial` schema; `DENIED` removed from event types).
4. Finding CM-B: CM-A resolves `intermediary_cm_id` via the registry and rejects any `callback_url` off that CM's domain (DIR-007, FLO-003).
5. Registry snapshot: signed, schema-defined, at most 24 hours old (DIR-006).
6. Receipt supersession: hash-chained `receipt_seq`; INCOMPLETE is non-final; nothing follows a final receipt (RCP-003).

Open items: see `prep/GAPS.md`.
