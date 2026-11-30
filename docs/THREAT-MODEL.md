# Threat model (v0.1, Core)

> **Status: engineering analysis, not externally reviewed.** It covers the Core defined in [`advanced/CORE-EXTENSION-SPLIT.md`](advanced/CORE-EXTENSION-SPLIT.md) and is the source of requirements SEC-004 to SEC-006, EVT-002 and RLY-005, which are in the specification (spec 7, 4 and 6.5), the conformance vectors and the demo. It is not a certification.

## 1. Scope and method

- In scope: messages and trust between CMs, fiduciaries, processors and the registry, as specified in Core.
- Method: assets, actors and trust assumptions, STRIDE-style threats, privacy (metadata) analysis, then a trace of every threat to a requirement or to an accepted risk.
- Out of scope, stated so that no guarantee is implied: statutory deadlines; commercial SLAs; the content of personal data (never in the protocol); the security of each party's own systems and portals; denial of service by volume (handled by deployment, not the wire spec); principal authentication at a CM or at a fiduciary (each party's own process); the legal effect of any record.

## 2. Assets

| Id | Asset | Why it matters |
|---|---|---|
| A1 | Principal identity and handle mapping (held by the CM) | Links a person to a handle |
| A2 | Which fiduciaries a principal deals with, and when (CM and relay metadata) | Reveals behaviour without any data content |
| A3 | Consent integrity: that it was granted, its scope, its state | The consent record is the evidence |
| A4 | Evidence of withdrawal, directive, relay and erasure | Proves what was done and when |
| A5 | Registry integrity (entries, keys, status) | The trust anchor for every check |
| A6 | Signing and transport keys of each party | Compromise breaks A3 to A5 |

## 3. Actors and trust assumptions

| Actor | Trusted to | Not trusted to |
|---|---|---|
| CM-A (principal's CM) | Issue correct events for its principals | Never to see data content (DL-001); not to equivocate undetected (T3) |
| CM-B (fiduciary's CM, relay) | Relay and attest | Relay faithfully; it may drop or delay (T4) |
| Fiduciary | Stop processing and erase on a valid directive | Report truthfully; receipts are evidence of its claim, not proof of the act |
| Processor | Acknowledge and erase | Report truthfully |
| Registry operator | Publish a correct, signed, short-lived snapshot | Be the sole judge of trust; snapshot is signed and status is rechecked at call time |
| Network attacker | | Any confidentiality, integrity or authenticity without the controls below |
| Principal | Own the consent decision | Claims about what happened elsewhere (false withdrawal claims reach the CM only after the principal is authenticated, which is outside the protocol) |

Honest-but-curious and actively malicious variants of CM and fiduciary are both considered below.

## 4. Threats and controls

| Id | Threat | Example | Control | Status |
|---|---|---|---|---|
| T1 | **Spoofing** a registered party | An attacker presents itself as a registered CM or fiduciary | Mutual TLS; the client certificate is bound to a registry entry (SEC-001, SEC-006); JWS signatures verified against registry keys; status honoured at request time | In place |
| T2 | **Tampering** with a consent record | Edited event or PCA | JWS (EdDSA, ES256; RS256 refused); canonical payload; hash chain with `seq` and `prev_event_sha256` | In place |
| T3 | **Equivocation** | A CM shows fiduciary A a chain with the grant and fiduciary B a chain without the withdrawal, or forks the chain | v0.1: **accepted residual risk** with a reserved slot. See section 5 | Reduced, not closed |
| T4 | **Suppression** of a relay | CM-B receives a withdrawal or directive and never dispatches it | Relay attestation on every hop with received and dispatched times (RLY-004); signed `DISPATCH_FAILED` statement after retries, status `ESCALATED` (RLY-005); fiduciary stays stopped while CM-A's record is pending (WFD-005) | In place |
| T5 | **Repudiation** | A CM denies it received a withdrawal; a fiduciary denies receiving a directive | Signed, chained events; relay attestations; signed processor ack and chained receipts | In place |
| T6 | **Replay** | An old directive or request is resent | `X-Request-ID` and `X-Timestamp`, 15-minute window (SEC-002); directives idempotent on `artefact_id` and purposes (WFD-004) | In place |
| T7 | **Information disclosure** (metadata) | CM or relay infers who deals with which fiduciary, and when | Opaque ids and subject tokens; no PII in payloads (`ERR_PII_IN_PAYLOAD`); handle anti-enumeration (SEC-003). Residual: see section 6 | Partly accepted |
| T8 | **Data at a CM** | A CM node carries or stores personal data | No data leg through a CM (DL-001) and a no-personal-data check in the conformance suite. The role lock that enforces this at four points belongs to the node binding in the system design, and is not a numbered requirement | In place (DL-001); role lock is design only |
| T9 | **Key compromise** | A CM signing key leaks | Key rollover (spec 4.3 item 6); retired keys stay published so old artefacts still verify (SIG-005, CON-002); key-compromise procedure (SEC-004) | In place |
| T10 | **Registry compromise or lag** | An injected entry; a suspended CM still accepted | Signed, short-lived snapshot; status rechecked at request time; revoked and suspended statuses are exercised in the vectors and the demo. Who admits, suspends and revokes a CM is governance, outside the protocol | Partly accepted (governance) |
| T11 | **Role elevation** | A CM node acts as a fiduciary; a PCA carries lifecycle status | PCA carries no lifecycle status (`pca-has-lifecycle-status` vector); role lock from the registry is design only (system design 6.5) | In place / design |
| T12 | **Cross-party withdrawal abuse** | A fiduciary widens a consent, or withdraws another fiduciary's consent | Accepted only from the fiduciary named in the artefact and only to narrow (WFD-003) | In place |
| T13 | **CM exit** | A CM disappears; keys, handles and chains break | Offline-verifiable bundle (CON-001); retired-key retention (CON-002); registry `status` and `successor_cm_id` (CON-005) | In place |

## 5. Equivocation in v0.1

Equivocation is not prevented by hash chains alone: a chain proves order within one view, not that every party sees the same view. Closing it needs a witness, gossip or transparency-log mechanism. That is more than v0.1 should carry. Decision for v0.1:

1. **Reserve an optional `chain_head` slot** `{ "seq": n, "hash": "..." }` on artefacts that already travel between parties (candidates: relay attestation, artefact delivery, erasure receipt). Receivers MUST accept it and MAY ignore it in v0.1. Its purpose is that a later revision can add comparison, checkpoints or witnesses without a breaking schema change. Placement: the erasure request and the grant branch of the artefact delivery (EVT-002). The relay attestation and the receipt do not carry it. The verifier checks it against the chain.
2. **State equivocation as out of scope for v0.1 detection**, in the spec's security section (7.3).
3. **Residual-risk mitigations, named honestly:**
   - *Portable principal bundles* (CON-001): a principal can export her chain and a verifier can check it offline. This helps only if someone compares bundles across parties; the protocol does not make anyone do so.
   - *Board audit*: an auditor can request chains from a CM and from fiduciaries and compare them. This is a process outside the protocol and depends on the Board doing it.
   Neither detects equivocation by itself. The text must not claim that the protocol prevents it.

## 6. Privacy: what each party learns

| Party | Learns | Accepted? | Minimisation |
|---|---|---|---|
| CM-A | Principal identity, handle, which fiduciaries and purposes, timing of grants, withdrawals and erasure | Yes: it is the principal's CM and a fiduciary for those records **[LEGAL-REVIEW]** | No data content; records only as needed |
| CM-B | The fiduciary's identity and the principal's **handle** while it resolves a consent request (DIR-001); afterwards artefact ids, purposes and timing | Yes, for relaying | SEC-005: drop the handle and bodies once the request is delivered or expired. Checked only indirectly in the demo (no PII in logs, no consent state at CM-B) |
| Fiduciary | The handle as presented at consent; its own data | Yes | The data leg uses an opaque `subject_ref`, never the handle |
| Processor | Opaque references and the directive | Yes | No handle, no principal identity |
| Registry | Public entries only; sees snapshot fetches | Yes | Registry is never in the message path |
| Network observer | Endpoints and timing, if TLS is not used | No | Mutual TLS everywhere (SEC-001) |

**Open:** timing and volume metadata at CM-B and CM-A cannot be removed by the protocol. SEC-005 limits what CM-B retains.

## 7. Requirements that follow from this model

All are in the specification.

| Requirement | What | From |
|---|---|---|
| **SEC-006** | Certificate binding: the client certificate carries the entity's registry id in a SAN URI (for example `urn:dpdp:cm:<cm_id>`, or `urn:dpdp:fid:<fid_id>`). The receiver MUST match it to a registry-active entry of the claimed role, and MUST match the JWS `iss` of any signed message to the same entry | T1 |
| **SEC-004** | Revocation: a CM that suspects key compromise MUST publish the key in its JWKS as `compromised` with `compromised_since`. An artefact signed by it is accepted only if a relay attestation under another key places it before that time (an `iat` is chosen by whoever holds the key). Verifiers learn at their next JWKS fetch (at most one hour, SIG-005) | T9 |
| **EVT-002** | Optional `chain_head` on the erasure request and the grant branch of the artefact delivery; receivers accept and may ignore | T3 |
| **SEC-005** | Relay minimisation: what CM-B may retain after delivery | T7 |
| **RLY-005** | The failed-dispatch statement is a Core requirement, with a vector | T4 |
| Spec 7.3 | A security-section paragraph stating section 5 | T3 |
