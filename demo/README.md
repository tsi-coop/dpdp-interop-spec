# Demo: illustrative reference implementation

> **Illustrative, not production code, and not a canonical or endorsed implementation of the spec.**
> It exists to exercise the protocol end to end, find spec gaps, and give implementers a peer to test against.

Roles: three Consent Managers (Nidhi and Tapti as principals' `CM-A`, Kaveri as the fiduciary's `CM-B`; Tapti is also the `CM-B` of the second fiduciary), two fiduciaries (Deccan Hotels, and Eastern Travel as the transferee in the sharing scenario), two processor stubs (CRM, SMS) and a registry that serves a signed status snapshot. Nidhi, Kaveri, Tapti, Deccan and the CRM advertise the extension packs they implement. Real Ed25519 signing, real JWKS and `.well-known` discovery, real hash-chained events; in-memory state; random keys per run.

## Run

```bash
python3 demo/run_demo.py                 # starts local processes, runs the scenario, stops them
# or, with Docker:
docker compose -f demo/docker-compose.yml up -d
python3 demo/run_demo.py --external
docker compose -f demo/docker-compose.yml down -v
```
Needs `jsonschema` and `cryptography`. Audit bundles are written to `demo/out/` and can be re-checked with `python3 conformance/verify.py demo/out/audit-rohan.json`.

## Scenario (each step is asserted; 23 steps, 98 checks)
Core:
1. Consent via the federated path with a notice that carries its withdrawal link; granular grant (KYC yes, marketing no); processors store data under the opaque token only, each message carrying a basis reference.
2. Consent Manager logs and state contain no personal data.
3. Withdrawal fans out Nidhi -> Kaveri -> Deccan -> CRM + SMS.
4. Erasure receipt `PARTIAL_WITH_LEGAL_HOLD`: purged categories vs the retained GST invoice and the mandatory minimum retention of logs (fiduciary and CRM, `MIN_RETENTION_LOGS`).
5. Negative cases, each with its protocol error code: a processor refusing no basis, a purpose outside its contract and the handle as subject (`ERR_BASIS_MISSING`); a notice whose withdrawal link was swapped after hashing (`ERR_NOTICE_HASH_MISMATCH`); tampered PCA, replayed request, PII in payload, invalid handle, unregistered CM, off-domain callback URL, suspended CM (no stale cache), unknown-handle anti-enumeration.
6. Denial of a required purpose yields a signed denial notice and no PCA.
7. A pack header the service does not support is refused with `ERR_EXTENSION_UNSUPPORTED`; the directory entry lists the supported packs.
8. Unreachable processor: retry with backoff, `ERR_PROCESSOR_UNREACHABLE` escalation, receipt `INCOMPLETE_PROCESSOR_UNCONFIRMED`, then a chained final receipt after recovery (and a further receipt is refused).
9. Failed dispatch: CM-B cannot reach the fiduciary and returns a signed `DISPATCH_FAILED` statement; CM-A records `ESCALATED`.
10. Withdrawal at the fiduciary's portal: it stops first; CM-A signs `WITHDRAWN`; four hops attested; the same request twice is one event; a request to withdraw a purpose never granted is refused.
11. Expiry: CM-A refuses to sign `EXPIRED` early; the fiduciary has already stopped at `exp`; its receipt (trigger `EXPIRY`) binds to the event.
Extension packs:
12. `representation/1`: a nominee withdraws and CM-A copies `acted_by`; a guardian without verification is refused.
13. `lawful-basis/1`: a direct consent with no Consent Manager, erased entirely at the fiduciary; a lawful-basis data message accepted by the CRM and refused by the SMS gateway.
14. `lifecycle/1`: a renewal supersedes the old PCA; renewing another principal's artefact is treated like an unknown handle; a served purpose is erased on the fiduciary's initiative.
15. `rights-grievance/1`: a chained grievance (a reopened record is refused), a correction on the data leg acknowledged by the processor, and the principal's export.
16. `fiduciary-sharing/1`: one PCA names the source and the transferee; the source sends data directly and relays a signed sharing notice; a stranger is refused. The source's signed access listing names the transferee as well as the processors (RGT-005).
Evidence and the AA lessons (see `../AA-lessons.md`):
17. `conformance/verify.py` replays both audit chains offline; a tampered chain is detected.
18. One fiduciary configured with a single CM obtains verified PCAs from two other CMs.
19. CM-B holds no consent state; the principal's CM serves the full verifiable history; withdrawal on a second CM works.
20. Offline timeline from signed artefacts is causally ordered; CM-B's signed relay attestations are verified and a tampered one is detected; an erasure delay is attributed to the failing processor.
Continuity:
21. CM exit: a `RETIRING` CM is served, a `RETIRED` one routes to its successor, a `SUSPENDED` one is refused; the principal's bundle verifies offline.
22. `lifecycle/1`: a principal's record moves from Tapti to Nidhi in chunks, verified before import; the successor signs the withdrawal, chaining from `TRANSFERRED`; a new consent for the old handle is served by the successor.

## Deliberate deviations from the spec
* **No TLS or mTLS (SEC-001 not implemented).** Services speak HTTP on localhost. `DPDP_HOSTS` "dials" `https://<name>` URLs to local ports; names, schemes and host rules are still validated. Demo-only.
* The PII guard (`ERR_PII_IN_PAYLOAD`) is a heuristic (closed schemas plus e-mail/phone-like patterns), not a guarantee.
* The fiduciary-to-processor data push (`/store`) and the fiduciary-to-fiduciary data message (`/data`) are demo-only transports: the protocol fixes the basis reference they carry (`dpdp_ref`), not the data format.
* The demo fiduciary schedules its stop at `exp` with a timer; a real one checks `exp` on every use.
* Retries are not looped: CM-B reports one attempt in a `DISPATCH_FAILED` statement.
* Not exercised: a grievance made at the Consent Manager and relayed to the fiduciary, erasure requested at the fiduciary (`PRINCIPAL_ERASURE_REQUEST`), the access listing, a withdrawal reaching both fiduciaries in a share, a failed or partial migration, key compromise (SEC-004), the reserved `chain_head` beyond a simple check, and the role requirements (ROL), which are not yet in `spec/`.
* Jti replay is not tracked beyond `X-Request-ID`; key rotation is not exercised.

## Spec gaps this implementation exposed (all resolved in the spec; demo implements the fixes)
1. Fiduciary -> processor wire format: `POST <processor_base>/erasure` + signed ack (FAN-004, FAN-005; `processor-*` schemas).
2. Purpose terms: the fiduciary's request now declares description, data categories and retention; CM-A copies them verbatim (FLO-002). No CM-side catalog.
3. Denial: a signed denial notice, no PCA and no event (FLO-004; `consent-denial` schema; `DENIED` removed from event types).
4. Finding CM-B: CM-A resolves `intermediary_cm_id` via the registry and rejects any `callback_url` off that CM's domain (DIR-007, FLO-003).
5. Registry snapshot: signed, schema-defined, at most 24 hours old (DIR-006).
6. Receipt supersession: hash-chained `receipt_seq`; INCOMPLETE is non-final; nothing follows a final receipt (RCP-003).
7. The notice never reached CM-A, so its hash could not be checked: the notice is now a document that travels in the request, hashed over its RFC 8785 form, with a withdrawal link CM-A shows and copies into the PCA (NTC-001, NTC-002).
8. The data leg was not in the spec: a basis reference on every data message, a receiver-authored contract, and the handle never used as the subject (DL-001 to DL-007).
9. A pending receipt for a withdrawal at the fiduciary cannot exist, because a receipt is keyed by the directive's `erasure_request_id`: the evidence is the signed request, the fiduciary's own stop record and CM-B's failure statement (WFD-005).
10. A `TRANSFERRED` event cannot carry the hash of a bundle that contains it: the hash lives in the transfer and the import attestation (LCY-009).
11. A source fiduciary in a shared consent made no request, so the delivery to it had no `request_id`: a third delivery form and an attestation that names the artefact (SHR-001).
12. A compromised key cannot be trusted for the artefact's own `iat`: only a relay attestation under another key can place it before the compromise (SEC-004).
13. An audit record of a finished consent failed verification once its `exp` passed: a terminal record is evaluated at its last pre-expiry event (SIG-004).

Open items: see `prep/GAPS.md`.
