# Reference parties

The illustrative parties the Simulator runs: a registry, Consent Managers, fiduciaries and processors, as separate local processes (`ref/`), started by `world.py`. Run them through the Simulator (`python3 simulator/run.py --all`); see `../README.md`.

> **Illustrative, not production code, and not a canonical or endorsed implementation of the spec.** For a live implementation on real DX Nodes see `../../reference/`.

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

Open items: see `prep/RELEASE-PLAN.md`.
