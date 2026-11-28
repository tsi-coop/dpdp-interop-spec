# DX Node v0.4: change specification and unit test plan

Version of 27 Nov 2026. For the DX Node team. This document is self-contained: everything you need to make the changes and to run the sanity tests is here. Items marked **we supply** are files we will send separately.

## 1. What we are trying to achieve

**The problem.** Under India's Digital Personal Data Protection Act and Rules, a person can give, manage, review and withdraw consent through a registered Consent Manager (CM). Once several CMs and many data fiduciaries exist, a consent change is only useful if it travels: a withdrawal made at one CM must reach the fiduciary, then its processors, and come back as proof that processing stopped or data was erased. The hard part for enterprises is propagation and evidence.

**What we propose.** An open, vendor-neutral specification for CM interoperability: signed consent artefacts that any party can verify offline, hash-chained events and erasure receipts, a signed registry of who is who, and rules about who may talk to whom. The privacy rule behind it: **a CM carries consent and never personal data**. This is a proposal, not a mandated standard.

**What DX Node is for.** DX Node is the reference enforcement runtime. A party that does not want to build signing, replay protection, role enforcement and audit chaining itself can put a DX Node in front of its system. It is one implementation of the contract, not the definition of it. A node written from scratch that passes the same checks is equally conforming. So every change below is stated as behaviour any implementation could show.

**What the node changes deliver.**
1. Trust from a registry instead of one-to-one invitations, so adding a CM needs no change on existing fiduciary nodes (C1, C3).
2. A role lock, so a CM node can never host or carry data (C2).
3. Signed artefacts carried unchanged through the node, with one audited implementation (C4).
4. Reliable delivery and a clean hand-off to the application, with visible failure instead of silent loss (C5 to C10).
5. Evidence we can read, so we can run scenarios against real nodes and check the traces (C12).

**What the node must not do.** It never judges whether a consent is valid or whether data may be processed. That stays with the receiving application. A passing test shows the protocol behaved as specified; it does not show data was erased, and it does not certify compliance with the Act.

## 2. Decisions already taken

1. **Clean break from 0.3.** No upgrade path, no mixed 0.3 and 0.4 traffic, no `LEGACY` role. Every node picks its role (CM, DF or DP) at initialisation.
2. **`DX-P2P-SIG-V1` and `PeerAuth` stay unchanged.** The node binding carries no `DPDP-*` headers: the service name and pack come from the signed envelope (section 5.2), and the sequence number from the JWS.
3. **Transport identity key is EC P-256** (ES256). Artefact keys (the keys that sign JWS artefacts) are EdDSA (Ed25519) or ES256. The two key families stay separate. No Ed25519 path is added to `PeerAuth`.
4. **Trust comes from the registry only** for profile traffic. The unsigned bootstrap functions are removed; the invitation flow remains only for receiver-authored data contracts.
5. **CEF is replaced, not bridged.** No CEF-to-new mapping, and the `deadline_at` question is moot.
6. **Phase 1 registry source is a static signed file** only (no HTTP fetch).
7. **No CI.** You run the tests by hand with `mvn test`.
8. **Scope.** Phases 1 to 3 below are in scope for our first release. C15 (CEF replaced) and the bootstrap removal are Phase 1. Phase 4 keeps C13, C14 and the C16 peer protocol document, which follow the hand-back; C16 is protected because the vendor-neutrality claim rests on it.
9. **Contract id.** UUID v5, namespace `99f8fe07-6f09-5ea5-8ff1-cb63ce471299`, name `<profile_version>|<service>|<owner node_id>` (UTF-8, case-sensitive, no trimming). Test vectors: `1|relay.consent.decision|cm-a` gives `9f65a806-cd55-5d2d-af22-1420e2570d7a`; `1|fid.erasure.directive|df-1` gives `c66a28f3-bcfa-5ee1-918d-38a3d6db63fe`.
10. **Every fiduciary names its own CM.** `intermediary_cm_id` is required on every DF. A DF never calls a CM that is not its intermediary. A CM may call a fiduciary's callback service only when `owner.intermediary_cm_id == caller.cm_id`.
11. **Deadline and trace** go in the node wire body (already covered by the body hash), never in the DPDP envelope.
12. **Synthetic keys:** a key is synthetic if its key id starts with `test-` and the snapshot says `environment: test`.
13. **Transport scheme:** `fqdn` is a host only. https by default; http only in test mode on the test network.
14. **Database in unit tests:** a local or embedded Postgres is fine. "No network" means no second node.

## 3. How the work is checked

- **You** run the unit tests in section 8 (the sanity tests) against the mock registry in section 7. No network, no second node.
- **We** run the conformance tests: shared test vectors, two or more real nodes, and our scenario suite against a network of your nodes. We run them on our side. You do not need our test kit.
- The unit-test **hand-back** (section 9) is what starts conformance. Conformance failures then point at the design or specification, not at ordinary defects.
- Results are reported per test as PASS, FAIL or NOT-COVERED-YET (a skipped or unwritten test). Never an overall "compliant" score.

## 4. Spikes (read-only; do these first)

No code changes. Record each answer in your own repo (file, class, line, what you found). A fatal mismatch changes the design, so send us S1, S3 and S5 before building.

| # | Question | Decides | Pass condition |
|---|---|---|---|
| S1 | How does an application get an async arrival today: Client API or console API only? | C5 | Answer stated with the endpoint name |
| S2 | Can a sync responder call its own node's Client API for a nested call inside the budget? | C9 | Yes or no, with the timeout that applies |
| S3 | Does the governance layer (L1/L2) on a payload or response touch JWS strings or unknown fields? Does `additionalProperties` block extra fields? | C4, whether signed records pass unchanged | A compact JWS in `artefacts[]` reaches the receiver byte-identical |
| S4 | Can the node hold and verify EC P-256 transport keys, and EdDSA and ES256 artefact keys? How are keys stored today? | C4, C11, C13 | Key types listed; storage location stated |
| S5 | How are system contracts (`CEF-EVENTS`) created and kept in step (`CefEvents.sync`)? Can the same mechanism take a profile? | C3 size | Yes/no and the extension point |
| S6 | What does a failed async transfer look like after retries, and can it be resent? | C6 | State names and any resend call |
| S7 | Do contract schemas allow versioned ids and the frozen-terms rule with derived ids? | C3 | Yes/no |
| S8 | Round-trip time of a sync call and async delivery on two local nodes | timeouts | Two numbers with the setup used |

## 5. Reference definitions the changes rely on

### 5.1 Roles and the role lock

| Role | May host | May call | Forbidden |
|---|---|---|---|
| CM (Consent Manager) | CM service pack only | Other CMs; callback services of its own fiduciaries | Any data contract; hosting or accepting a data-contract invitation; schemas outside the profile; non-synthetic data in test mode |
| DF (data fiduciary) | DF service pack; data contracts it receives | Its own CM, named by its required `intermediary_cm_id`, for consent and withdrawal services; its processors; another fiduciary only under a live share artefact | Calling another CM; calling a principal's CM directly; any other fiduciary |
| DP (data processor) | DP service pack; data contracts it receives | The fiduciaries that use it (acknowledgements, pull) | Calling any CM |

- The role is chosen at node initialisation, **immutable**, and asserted by the registry entry. A peer trusts the **registry's** role for the sender, never the sender's claim.
- Enforced at four points: **contract create, invitation accept, send (caller node) and receive (receiver node)**.
- CM nodes apply a **no-PII guard** to every contract they host or receive: payloads carry only opaque tokens, purpose codes, notice hashes and artefact identifiers.

### 5.2 Message envelope

Every profile message body (both lanes), **replies included**:

```json
{ "dpdp": "1.0", "service": "relay.consent.decision", "pack": "lifecycle/1",
  "message_id": "uuid", "correlation_id": "uuid", "sent_at": "2026-11-27T10:00:00Z",
  "artefacts": [ "<compact JWS>" ],
  "body": { "...service-specific fields, validated by the contract schema..." } }
```

Data leg message (fiduciary to processor):

```json
{ "dpdp_ref": { "basis": { "type": "CONSENT", "artefact_id": "pca_..." },
                "subject_ref": { "scheme": "CM_TOKEN", "id": "sub_..." },
                "purpose_code": "..." },
  "payload": { "...business fields..." } }
```

- **Replies carry the envelope.** A sync reply on a profile contract is a profile message: it has the same envelope, with the request's `correlation_id`, and its `artefacts[]` carry any artefact returned (for example a receipt or decision). A contract's `response_schema` describes the full envelope; the service-specific part is `body`. Validate the reply envelope first, then `body` against the service schema, as for a request. Data-leg messages use `dpdp_ref` and `payload` instead of the envelope, and a data contract's reply is not enveloped either.
- `pack` is optional: it names the extension pack a message belongs to (for example `lifecycle/1`). A receiver that does not support it answers `ERR_EXTENSION_UNSUPPORTED` and never drops the message silently. Core messages omit it. An unknown field with no declared `pack` is refused.
- Deadline and trace are **not** envelope fields. They travel in the node wire body (the node's own request body, covered by the body hash). List their field names in the C16 document.
- Artefacts in `artefacts[]` are compact JWS with a `typ` per kind (`dpdp-pca+jwt`, `dpdp-event+jwt`, `dpdp-ack+jwt`, `dpdp-relay+jwt` and others). They travel in `artefacts[]`, never inside `body`.
- The node's per-message signature proves **who sent the message**; the JWS proves **who issued the artefact**. Different keys, different jobs.
- The caller's identity comes from the authenticated channel, not from `body`.
- `subject_ref` is an opaque token. The data leg never carries a consent handle.
- The authoritative sequence numbers (`seq`, `receipt_seq`) are inside the signed JWS only. The receiver takes the sequence from the JWS.

### 5.3 Channels from a profile and the registry

A **profile** (versioned, machine readable, **we supply**) defines, per role, a service pack: for each service its id, owner role, caller roles and relationship rule, lane (sync or async), request schema, response schema, timeout or retry policy, ordering requirement and idempotency key.

- **Contract id** = UUID v5, namespace `99f8fe07-6f09-5ea5-8ff1-cb63ce471299`, name `<profile_version>|<service>|<owner node_id>` (UTF-8, case-sensitive, no trimming), so any node can address any partner's service without a lookup or an invitation. Vectors: `1|relay.consent.decision|cm-a` gives `9f65a806-cd55-5d2d-af22-1420e2570d7a`; `1|fid.erasure.directive|df-1` gives `c66a28f3-bcfa-5ee1-918d-38a3d6db63fe`. The 0.3 code's `nameUUIDFromBytes` is version 3 (MD5); replace it with a SHA-1 name UUID.
- **Reconcile loop**, on every registry refresh and node start: (1) for my role, create or retire my own service contracts from the pack; (2) for each `ACTIVE` registry entry whose role may call a service of mine under the relationship rule, mark it an Active participant, else suspended; (3) for each entry that hosts services I may call, create the read-only local copy and mark myself a participant; (4) for entries that became `SUSPENDED`, `REVOKED` or `RETIRED`, suspend participation immediately.
- **Relationship rules** (examples): `df.intermediary_cm_id == caller.cm_id` (a fiduciary may call only its own CM-B); `caller in owner.declared_processors` (a processor serves this fiduciary); `any registered CM` (CM to CM); `owner.intermediary_cm_id == caller.cm_id` (a CM may call its own fiduciary's callback service).
- **Terms stay frozen:** a new profile version produces new contracts; old ones run until retired.
- **Data contracts are not profile-derived.** They are authored by the receiving node and invited, but only to a registry-active node whose role may take part, and may be auto-accepted when they instantiate an approved template.

### 5.4 Error codes

The node's transport status carries the transport outcome; the body carries a protocol code. The closed set of standard codes: `ERR_CM_NOT_REGISTERED`, `ERR_INVALID_JWS_SIGNATURE`, `ERR_NOTICE_HASH_MISMATCH`, `ERR_ARTEFACT_EXPIRED`, `ERR_REPLAY_DETECTED`, `ERR_INVALID_HANDLE_FORMAT`, `ERR_EVENT_CHAIN_BROKEN`, `ERR_PROCESSOR_UNREACHABLE`, `ERR_PII_IN_PAYLOAD`, `ERR_BASIS_MISSING`, `ERR_EXTENSION_UNSUPPORTED`, `ERR_INVALID_REQUEST`. The node adds finer codes that map onto them: `ERR_UNKNOWN_CM` and `ERR_CM_SUSPENDED` to `ERR_CM_NOT_REGISTERED`; `ERR_PROCESSOR_UNCONFIRMED` to `ERR_PROCESSOR_UNREACHABLE`; `ERR_INVALID_RESPONSE` (a reply that fails envelope or schema validation; detected by the caller and normally local) to `ERR_INVALID_REQUEST`; `ERR_SHARE_NOT_CONSENTED` and `ERR_WITHDRAWAL_NOT_AUTHORISED` to `ERR_INVALID_REQUEST`; and the node-only `ERR_ROLE_NOT_PERMITTED`. `ERR_EXTENSION_UNSUPPORTED` is returned when an envelope names a `pack` the node does not support. This mapping is final; it is also part of the profile.

### 5.5 Rule reference (ids cited in the tests)

| Id | Rule |
|---|---|
| BLD-001 | Cross-CM payloads carry only opaque tokens, purpose codes, notice hashes and artefact identifiers |
| CON-002 | A retired CM's keys stay published (by the registry) for at least the record retention period |
| CON-005 | A registry entry's `status` is `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED` or `RETIRED`; a `RETIRED` entry routes to its `successor_cm_id` (at most three hops); otherwise `ERR_CM_NOT_REGISTERED` |
| DIR-005 | Peers refuse to route to a CM whose status is `SUSPENDED` or `REVOKED`, or that is absent from the trusted registry (`ERR_CM_NOT_REGISTERED`) |
| SEC-001 | Calls between parties use TLS 1.2 or later with mutual authentication |
| SEC-006 | A CM's certificate carries exactly one subject alternative name `urn:dpdp:cm:<cm_id>` that matches an `ACTIVE` registry entry |
| SHR-002 | A fiduciary may call another fiduciary only under a live share artefact (`ERR_SHARE_NOT_CONSENTED` otherwise) |
| SIG-004 | Verifiers enforce `nbf`, `exp` and `iat` with at most 300 seconds of skew and reject a replayed `jti` |
| SIG-005 | A retiring key stays published for at least 24 hours after its replacement is in use; verifiers do not cache a key set for more than an hour and refetch once on an unknown key id |

## 6. Changes

Each item: **Change**, **Acceptance checks** (what the unit tests and our conformance run will show), **Depends on**. Baseline is DX Node 0.3.0.

### Phase 1: registry, role, artefacts, data leg

#### C1. Registry client
- **Change.** Fetch (from a static signed file), verify and cache a registry snapshot (section 10). Derive trusted partners from its entries. Re-check partner status at call time.
- **Acceptance.**
  1. The snapshot is a JWS; a bad signature is refused and the previous good snapshot stays in use until `valid_until`.
  2. An expired snapshot with no good replacement makes calls fail closed with a mapped error.
  3. An entry with `SUSPENDED` or `REVOKED` status blocks the next call after refresh; no restart.
  4. Entries expose `node_id`, `role`, `fqdn`, `transport_public_key`, `artefact_jwks`, `status`, optional `successor_cm_id`, `profile_versions[]`; a DF entry without `intermediary_cm_id` is rejected.
  5. A `RETIRING` node is served normally. Routing of a `RETIRED` node to its successor is still to be stated; until then a `RETIRED` entry is not routed and the call fails with `ERR_CM_NOT_REGISTERED`.
  6. The loader does not assume a single operator; only the configured trust root is accepted.
  7. Negative cases: absent node, suspended CM at request time, expired snapshot.
- **Depends on.** S4, S5.

#### C2. Node role and role lock
- **Change.** As in section 5.1: immutable role, asserted by the registry, enforced at four points, no-PII guard on CM nodes.
- **Acceptance.**
  1. The role cannot be changed after init (API and database).
  2. The peer's role is taken from the registry; a disagreeing claim is refused.
  3. These fail with `ERR_ROLE_NOT_PERMITTED`: a CM creates a data contract; a fiduciary calls a CM that is not its intermediary; a processor calls a CM; a node asserts a role not in the registry; an off-profile schema on a CM contract.
  4. A fiduciary-to-fiduciary call without a live share artefact is refused (may be a stub in phase 1).
  5. Each of the four enforcement points has its own test.
- **Depends on.** C1.

#### C3. Profile loader and channel reconcile loop
- **Change.** Load a versioned profile and create channels as in section 5.3.
- **Acceptance.**
  1. The contract id matches both vectors in section 5.3, so two nodes compute the same id independently.
  2. Reconcile creates or retires own contracts, marks allowed entries Active, creates read-only partner copies, and suspends at once when an entry is suspended or retired.
  3. Relationship rules (including the CM-to-fiduciary callback rule) are evaluated, true and false.
  4. A new profile version creates new contracts; old ones keep running (terms frozen).
  5. Data contracts stay receiver-authored.
  6. Adding a CM to the registry creates its channels with no change on existing fiduciary nodes.
- **Depends on.** C1, C2, S5, S7.

#### C4. Artefact layer
- **Change.** One audited library for JCS (RFC 8785), JWS sign and verify (EdDSA, ES256; **RS256 and `alg: none` refused**), chain and receipt verification. Keys held in the node; callers sign by key reference.
- **Acceptance.**
  1. JCS passes the RFC 8785 examples (number and unicode cases). We run the full shared vector set on our side after the hand-back.
  2. RS256 and `alg: none` are refused (`ERR_INVALID_JWS_SIGNATURE`).
  3. A signed artefact in `artefacts[]` survives the governance layers and delivery unchanged (S3).
  4. Sign by key reference: private key material never leaves the node API.
  5. Skew over 300 s and a replayed `jti` are rejected; a retired key stays published at least 24 h.
- **Depends on.** S3, S4.

#### C5. Inbound delivery to the application
- **Change.** Client API `collect` (cursor and acknowledge) plus an application webhook for async arrivals.
- **Acceptance.** An async arrival reaches the application without polling the console API; `collect` returns each arrival once after acknowledge, and a crash before acknowledge redelivers; a webhook failure does not lose the arrival.
- **Depends on.** S1.

#### C7. Response schema on sync contracts
- **Change.** Validate replies against a declared response schema.
- **Acceptance.** A reply outside the schema is rejected with a mapped error; a valid signed reply passes unchanged. **Depends on.** S3.

#### C15 (Phase 1). Replace CEF with `DPDP-ARTEFACTS`
- **Change.** Remove `CEF-EVENTS` and its provisioning (its `sync()` pattern is reused by C3). Add the `DPDP-ARTEFACTS` contract carrying the JWS unchanged. Data-leg messages carry an opaque `subject_ref`, never the handle. Validate the envelope including the optional `pack` field (section 5.2). Remove the unsigned bootstrap functions and the optional-signature setting. No bridge, no CEF mapping. The CEF surface is retired (console screen, example script and CEF guides replaced by artefact versions; the CHANGELOG records the removal).
- **Acceptance.** Data-leg messages carry the opaque reference and a handle is refused; no CEF code path remains and a CEF document is refused; an artefact example script replaces `07-consent-exchange.sh`; `run-all.sh` is green against the new flow.

### Phase 2: reliability and hand-off

#### C6. Configurable async retry
- **Change.** Attempts, schedule and resend of Failed items configurable per contract.
- **Acceptance.** Configuration is honoured; a Failed item can be resent; a final failure is a visible stored event with the attempt count, never silent. The existing default (five attempts over about 43 minutes) is unchanged when unconfigured.

#### C8. Circuit breaker per (partner, service)
- **Acceptance.** A failing service on a partner does not open the breaker for that partner's other services; state is visible in the console.

#### C9. Deadline and trace propagation
- **Change.** Deadline and trace carried across nested calls in the node wire body (not the DPDP envelope, not `DPDP-*` headers); nested sync calls share one budget.
- **Acceptance.** A relay that acknowledges quickly and forwards on its own clock does not exceed the caller's deadline; the trace id is the same on every hop in the audit log. **Depends on.** S2.

#### C10. Responder-hop authentication
- **Change.** Shared secret or mTLS between the node and the application's responder URL.
- **Acceptance.** An unauthenticated call to the responder URL is refused; documented in the node README.

#### C11. Identity key types
- **Change.** The node **transport identity key is EC P-256**, published as `transport_public_key` in the registry entry. `DX-P2P-SIG-V1` and `PeerAuth` stay unchanged. **Artefact keys** are EdDSA or ES256, held by the artefact layer (C4), and published as `artefact_jwks`.
- **Acceptance.** The node generates an EC P-256 transport key and publishes it in the registry-entry shape; artefact keys of each allowed type can be generated and published; no Ed25519 path is added to `PeerAuth`. Depends on S4.

#### C12. Audit stream and test mode
- **Change.** Export audit and transfer logs in a trace format (**we supply** the schema). Test mode is a node setting: synthetic keys only, visible banner, refusal to start against a production-flagged registry (`environment: production`), and the reverse (a production node refuses a test registry). A key is synthetic if its key id starts with `test-` and the snapshot says `environment: test`. http peers are allowed only in test mode.
- **Acceptance.** The export validates against the trace schema; test mode refuses a production-flagged registry at start; the banner appears in the console and the export; the export carries no private key material.

### Phase 4: follows the hand-back

#### C13. mTLS at the connector; keys encrypted at rest
- **Acceptance.** TLS 1.2 or later with mutual authentication (SEC-001); a certificate with exactly one `urn:dpdp:cm:<cm_id>` SAN matching an `ACTIVE` entry is accepted and others are refused (SEC-006); identity keys are not stored as plain PEM; a KMS hook point exists.

#### C14. Receiver-side idempotency for sync calls
- **Acceptance.** The same sender and key within the window returns the first result without re-running the handler. Applications are still idempotent by business id, so this is belt and braces.

#### C16. Peer protocol document
- **Acceptance.** A document in your repo states the node-to-node protocol: the envelope (section 5.2), the data message, the rule that the node binding carries no `DPDP-*` headers, and the error mapping. A second implementation could be written from it alone. We will compare it with ours after the hand-back.

### Cross-cutting checks

| Check | Pass condition |
|---|---|
| No personal data through a CM | A test asserts a CM node holds zero personal-data content fields |
| Handle confinement | The data leg never carries a consent handle |
| Idempotency | Handlers keyed by `request_id`, `erasure_request_id`, `artefact_id` and event sequence; a double delivery is harmless |
| Reuse unchanged | Partner registry model, signed messages, both lanes, receiver-authored contracts, governance layers, audit, retention and console still pass `run-all.sh` (scripts rewritten around the registry flow where the handshake or CEF was used) |
| Known limits | One process per database, per-process ordering and breaker state, no streaming, whole async package in memory: fix, or state them in the node README |
| Release | Tag a named version; update the node README and CHANGELOG with the clean-break note |

### Suggested order

| Phase | Items | Exit |
|---|---|---|
| 0 | Spikes (section 4) | Answers sent to us; no fatal mismatch in S1, S3, S5 |
| 1 | C1 to C5, C7, C15 | Role-lock and registry negatives pass in unit tests; CEF and the bootstrap functions are gone |
| 2 | C6, C8 to C12 | Unit tests for these pass |
| 3 | Hand-back (section 9) | We start conformance |
| 4 | C13, C14, C16 | Follows the hand-back; C16 is protected |

## 7. The mock registry (test fixture)

A Java test fixture, `MockRegistry`, in the node's test sources (test scope only; never shipped in the runtime artefact). It builds registries in memory with full control, so unit tests can reach states a static file cannot. It is not the registry we will use in conformance; a node that passes with the mock still has to pass against ours.

### What the mock provides

| Capability | Detail |
|---|---|
| Test trust root | Generates a signer key pair per registry (default EdDSA; ES256 selectable). The node under test is configured with that public key as its registry trust root. A second, unrelated signer is available for "wrong signer" tests. |
| Entries | Builder for entries: `node_id`, `role` (CM, DF, DP), `fqdn`, `transport_public_key`, `artefact_jwks`, `status` (`ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED`), optional `successor_cm_id`, `profile_versions[]`; for a CM `cm_id` and `domain`; for a DF `intermediary_cm_id` and optional declared processors. |
| Snapshot | Signs the entry list as a JWS with `issued_at`, `valid_until`, signer key id and a monotonically increasing sequence number. |
| Controlled clock | A `Clock` injected into the node (registry client, replay window, retry scheduler). `advance(Duration)` moves time. Tests never sleep. |
| Mutation | `suspend(nodeId)`, `revoke(nodeId)`, `retire(nodeId, successor)`, `addEntry`, `removeEntry`, then `publish()` to issue the next snapshot. |
| Faults | `publishBadSignature()`, `publishWrongSigner()`, `publishExpired()`, `publishOutOfOrderSequence()`, `publishMalformed()`, `makeUnreachable()`, `restoreReachable()`. |
| Delivery | Serves the snapshot from a file path (phase 1 source) and, if the loader supports it later, from an in-process URL. Phase 1 needs the file path only. |
| Node keys | Creates test transport key pairs and artefact JWKS for each entry and exposes the private halves to tests, so a test can sign a peer message as that node. |
| Role applications | A stub responder and a stub collector for a node's application hop, in process. |

### 7.1 Standard worlds

| World | Entries |
|---|---|
| `W1` minimal | two CMs: `cm-a` (the principal's CM) and `cm-b` (the fiduciary's own CM); one DF `df-1` whose `intermediary_cm_id` is `cm-b`'s `cm_id`; one DP `dp-1`; all `ACTIVE`, profile version `1` |
| `W2` extra CM | `W1` plus a third CM `cm-c`, `ACTIVE`; `df-1` still uses `cm-b` |
| `W3` suspended CM | `W1` with `cm-a` `SUSPENDED` |
| `W4` retired CM | `W1` with `cm-a` `RETIRED` and `successor_cm_id` naming `cm-c` |
| `W5` wrong role claims | `W1` plus a node whose registry role is DP but whose test client claims CM |

It must not use production keys, hostnames or a production-flagged registry.

### 7.2 Mapping from the mock to the snapshot fields (unit tests)

| Mock capability | Snapshot field or rule |
|---|---|
| Test trust root, `publishWrongSigner()` | Section 1, and rule 1 of section 4 |
| `publishBadSignature()` | Rule 1 of section 4 |
| `publishExpired()`, controlled clock | Rule 3 of section 4, `valid_until` |
| `publishOutOfOrderSequence()` | Rule 4 of section 4, `seq` |
| `publishMalformed()`, a broken cross-reference | Rules 6 to 11 of section 4 |
| Entry builder, `suspend`, `revoke`, `retire(nodeId, successor)` | `status`, `successor_cm_id`, `jwks_uri` |
| A production-flagged registry refused in test mode, and the reverse | `environment` |
| Worlds `W1` to `W5` | The shape in section 5 |

## 8. Unit tests (the sanity tests)

Layer: tests that live in your repo, run with `mvn test`, need no network and no second node.

**Rules.**
1. No second node, no real clock, no real randomness where it matters. A local or embedded Postgres is allowed (the node needs a database); put the setup in the build note. Time, key generation and the registry come from fixtures. Tests run in any order and in parallel.
2. One behaviour per test. The name says the behaviour, for example `registry_suspendedEntry_blocksNextCall`.
3. Each test cites its rule id (section 5.5) or its change (`C2`) in a comment or annotation.
4. Negative first: for every refusal there is a test that proves the refusal and a test that proves the allowed path still works.
5. Nothing swallowed: a failure path ends in a refusal, a stored failure event or a fail-closed state. Tests assert that, not only that no exception escaped.
6. Report each test as PASS, FAIL or NOT-COVERED-YET.

### Tests by change

Test ids are `UT-<area>-<nn>`. **Gate** means required before the hand-back (section 9). Others are expected but may follow.

### C1. Registry client (`UT-REG`)

| Id | Test | Setup | Expect | Gate |
|---|---|---|---|---|
| UT-REG-01 | Valid snapshot accepted | `W1`, publish | Entries visible; partners derived for the allowed roles | Gate |
| UT-REG-02 | Bad signature refused | `publishBadSignature()` | Snapshot rejected; previous good snapshot still in use | Gate |
| UT-REG-03 | Wrong signer refused | `publishWrongSigner()` | Rejected; logged with a reason code | Gate |
| UT-REG-04 | Expired snapshot, no replacement | advance past `valid_until` | Calls fail closed with the mapped registry error | Gate |
| UT-REG-05 | Last good snapshot kept until `valid_until` | refresh fails, clock before `valid_until` | Calls still work; after `valid_until` they fail | Gate |
| UT-REG-06 | Out-of-order sequence | publish seq 5 then seq 4 | Older snapshot refused | Gate |
| UT-REG-07 | Suspended entry blocks next call | `W1`, call ok, `suspend`, `publish`, refresh | Next call refused (DIR-005); no restart needed | Gate |
| UT-REG-08 | Revoked entry blocks | as above with `revoke` | Refused | Gate |
| UT-REG-09 | Absent node refused | call to a node not in the registry | Refused `ERR_CM_NOT_REGISTERED` | Gate |
| UT-REG-10 | Retired CM routes to successor | `W4` | Not Gate. Address-level routing is still to be stated. Until it is, a `RETIRED` entry is not routed and the call fails with `ERR_CM_NOT_REGISTERED` | |
| UT-REG-11 | Malformed snapshot | `publishMalformed()` | Rejected; node does not crash; previous snapshot kept | Gate |
| UT-REG-12 | Required entry fields | entry missing `role` or `transport_public_key` | Entry (or snapshot) rejected | |
| UT-REG-13 | Registry unreachable | `makeUnreachable()` | Keeps last good until `valid_until`; failure event stored | |
| UT-REG-14 | Static file source | load from file path | Same result as in-memory (phase 1 source) | Gate |
| UT-REG-15 | No single-operator assumption | two different signers configured in turn | Only the configured trust root is accepted | |
| UT-REG-16 | Production node refuses a test snapshot | node in production mode, snapshot `environment: test` | Refused at load (reverse of UT-AUD-03) | Gate |
| UT-REG-17 | Duplicate `node_id` | two nodes, same id | Whole snapshot refused (rule 6) | Gate |
| UT-REG-18 | Role-specific fields | CM without `cm_id`; `intermediary_cm_id` on a CM; DF without `intermediary_cm_id` | Whole snapshot refused (rule 7) | Gate |
| UT-REG-19 | References resolve | `intermediary_cm_id` naming no CM; a processor id naming no DP | Refused (rule 8) | Gate |
| UT-REG-20 | Successor and `jwks_uri` rules | `successor_cm_id` on an `ACTIVE` node; `RETIRED` with no `jwks_uri` | Refused (rule 9) | Gate |
| UT-REG-21 | `entries[]` matches `nodes[]` | CM `domain` or `status` differs between the two | Refused (rule 10) | Gate |
| UT-REG-22 | Validity cap | `valid_until - iat` over 24 h | Refused | Gate |
| UT-REG-23 | Equal `seq` | publish the same `seq` twice | Second refused (UT-REG-06 covers lower) | Gate |
| UT-REG-24 | `iat` in the future | clock behind `iat` | Refused | Gate |
| UT-REG-25 | `RETIRING` served normally | node `RETIRING` | Calls still allowed (CON-005) | Gate |

### C2. Node role and role lock (`UT-ROL`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-ROL-01 | Role mandatory at init | Init without a role fails; no `LEGACY` state exists | Gate |
| UT-ROL-02 | Role immutable | Changing the role through the API or the database layer is refused | Gate |
| UT-ROL-03 | Registry role wins | `W5`: peer claims CM, registry says DP; node uses DP | Gate |
| UT-ROL-04 | CM creates a data contract | Refused `ERR_ROLE_NOT_PERMITTED` (enforcement point 1: contract create) | Gate |
| UT-ROL-05 | CM accepts a data-contract invitation | Refused (point 2: invitation accept) | Gate |
| UT-ROL-06 | A fiduciary sends only to its own `intermediary_cm_id` | A call to any other CM is refused at the caller (point 3: send). A CM calls a fiduciary's callback service only when `owner.intermediary_cm_id == caller.cm_id`; any other CM is refused | Gate |
| UT-ROL-07 | Processor sends to a CM | Refused at caller | Gate |
| UT-ROL-08 | Receiver-side check | A peer bypasses its own caller check and sends a forbidden call; receiver refuses (point 4: receive) | Gate |
| UT-ROL-09 | Allowed paths still work | DF to its CM-B; CM to CM; DP to its DF for acks | Gate |
| UT-ROL-10 | Fiduciary to fiduciary without a live share artefact | Refused `ERR_SHARE_NOT_CONSENTED` (SHR-002) | |
| UT-ROL-11 | CM no-PII guard on create and receive | A CM contract with an off-profile or PII-bearing schema refused; PII in a received CM payload refused `ERR_PII_IN_PAYLOAD` (BLD-001) | Gate |
| UT-ROL-12 | Each enforcement point tested alone | One guard class per point (create, accept, send, receive), each tested directly. No test-only switches in production code | |
| UT-ROL-13 | Admin roles unaffected | `node_role` is separate from the console's user roles | |

### C3. Profile loader and channel reconcile (`UT-PRO`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-PRO-01 | Profile parse | Valid profile loads; missing required field refused | Gate |
| UT-PRO-02 | Contract id is deterministic | UUID v5, namespace `99f8fe07-6f09-5ea5-8ff1-cb63ce471299`, name `<profile_version>\|<service>\|<owner node_id>` (UTF-8, case-sensitive, no trimming). `1\|relay.consent.decision\|cm-a` gives `9f65a806-cd55-5d2d-af22-1420e2570d7a`; `1\|fid.erasure.directive\|df-1` gives `c66a28f3-bcfa-5ee1-918d-38a3d6db63fe` | Gate |
| UT-PRO-03 | Own contracts created from the pack | Node of role R gets exactly R's services | Gate |
| UT-PRO-04 | Partner marked Active by rule | `df.intermediary_cm_id == caller.cm_id`; `owner.intermediary_cm_id == caller.cm_id` (a CM calling its own fiduciary's callback service); `caller in owner.declared_processors`; `any registered CM`; each tested true and false | Gate |
| UT-PRO-05 | Read-only copies of partner services | Created for registry entries that host services this node may call | Gate |
| UT-PRO-06 | Suspended entry suspends participation at once | After refresh, no restart | Gate |
| UT-PRO-07 | Adding a CM entry creates channels | `W1` then `W2`; a fiduciary node needs no manual step | Gate |
| UT-PRO-08 | Terms frozen across versions | Profile v2 creates new contracts; v1 contracts keep running until retired | |
| UT-PRO-09 | Reconcile is idempotent | Running it twice changes nothing | Gate |
| UT-PRO-10 | Data contracts are not profile-derived | Receiver-authored; invitation only to a registry-active node whose role may take part | Gate |
| UT-PRO-11 | Auto-accept only for an approved template | Other invitations stay Pending | |

### C4. Artefact layer (`UT-ART`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-ART-01 | JCS (RFC 8785) | The examples published in RFC 8785, including number and unicode cases, canonicalise to the stated output | Gate |
| UT-ART-02 | Sign and verify EdDSA | Round-trip; tampered payload fails | Gate |
| UT-ART-03 | Sign and verify ES256 | Same | Gate |
| UT-ART-04 | RS256 and `alg: none` refused | `ERR_INVALID_JWS_SIGNATURE` | Gate |
| UT-ART-05 | Sign by key reference | The signing API takes a key id; private material never leaves the key store | Gate |
| UT-ART-06 | Timing claims | `nbf`, `exp`, `iat` enforced with at most 300 s skew (SIG-004) | Gate |
| UT-ART-07 | `jti` replay | Second use rejected `ERR_REPLAY_DETECTED` | Gate |
| UT-ART-08 | Key rotation | New key signs; old artefacts still verify; a retired key stays published at least 24 h (SIG-005) | |
| UT-ART-09 | Unknown `kid` | Exactly one registry refresh is triggered (keys come from the registry snapshot), then the signature is rejected | |
| UT-ART-10 | Chain and receipt verification | Valid chain passes; a broken link `ERR_EVENT_CHAIN_BROKEN`; a receipt in a closed chain refused | Gate |
| UT-ART-11 | Artefact passes the governance layers unchanged | A compact JWS in `artefacts[]` is byte-identical after L1/L2 handling (S3) | Gate |

### C5, C7. Inbound delivery and response schema (`UT-INB`, `UT-RSP`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-INB-01 | `collect` returns arrivals in order with a cursor | Cursor advances only on acknowledge | Gate |
| UT-INB-02 | Unacknowledged arrival is redelivered | After a simulated crash before acknowledge | Gate |
| UT-INB-03 | Webhook success | Arrival delivered once | Gate |
| UT-INB-04 | Webhook failure | Arrival kept and retried; not lost; failure visible | Gate |
| UT-INB-05 | Duplicate arrival | Receiver-side de-duplication; one delivery to the application | Gate |
| UT-RSP-01 | Reply matches the response schema | Passes unchanged | Gate |
| UT-RSP-02 | Reply outside the schema | Rejected with a mapped error | Gate |
| UT-RSP-03 | Signed artefact in a reply | Passes unchanged | |

### C6, C8, C9, C10, C14. Reliability and hand-off (`UT-REL`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-REL-01 | Retry follows configured attempts and schedule | Clock advanced; attempts match | Gate |
| UT-REL-02 | Default retry unchanged when unconfigured | Five attempts over about 43 minutes | Gate |
| UT-REL-03 | Final failure is a stored event | Never silent; attempt count recorded (6.9) | Gate |
| UT-REL-04 | Resend of a Failed item | Succeeds when the peer is back; one effect | Gate |
| UT-REL-05 | Ordering per contract and receiver | Sequence preserved across retries | |
| UT-REL-06 | Breaker per (partner, service) | A failing service opens only its own breaker | Gate |
| UT-REL-07 | Breaker half-open and reset | Recovers after the window | |
| UT-REL-08 | Deadline propagation | A nested call inherits the remaining budget; never exceeds the caller's deadline | Gate |
| UT-REL-09 | Trace id propagation | Same trace id on every hop in the audit record | Gate |
| UT-REL-10 | Responder-hop authentication | Unauthenticated call to the responder URL refused; correct secret or mTLS accepted | Gate |
| UT-REL-11 | Receiver-side idempotency (sync) | Same sender and key within the window returns the first result; handler runs once | |
| UT-REL-12 | Handlers idempotent by business id | Double delivery of `request_id`, `erasure_request_id`, `artefact_id` has one effect | Not Gate for the node (approved 28 Nov 2026). The handlers belong to the application, not the node. The test moves to the reference application and demo |

### C11, C12, C13. Identity keys, audit and test mode, transport (`UT-KEY`, `UT-AUD`, `UT-TLS`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-KEY-01 | EC P-256 transport key generated and published | Appears as `transport_public_key` in the registry entry shape; no Ed25519 transport key is accepted | Gate |
| UT-KEY-02 | Artefact keys of each allowed type (EdDSA, ES256) generated and published | Appear in `artefact_jwks`, separate from the transport key | Gate |
| UT-KEY-03 | Peer message signed and verified with the EC P-256 transport key | `DX-P2P-SIG-V1` unchanged and still verifies | Gate |
| UT-KEY-04 | Identity keys not stored as plain PEM | Encrypted at rest; KMS hook called (C13) | |
| UT-AUD-01 | Audit export validates against the trace schema | Uses the trace schema we supply; NOT-COVERED-YET until you have it | Gate |
| UT-AUD-02 | Test mode: synthetic keys only | A key is synthetic if its key id starts with `test-` and the snapshot says `environment: test`. A `test-` id in a production snapshot, or a non-`test-` id in test mode, is refused | Gate |
| UT-AUD-03 | Test mode refuses a production-flagged registry at start | Node does not start | Gate |
| UT-AUD-04 | Test mode banner | Present in console output and export | |
| UT-AUD-05 | Export carries no private key material | | Gate |
| UT-AUD-06 | Production node refuses a test registry | Same as UT-REG-16, tested at start | |
| UT-TLS-01 | Certificate with exactly one `urn:dpdp:cm:<cm_id>` SAN matching an `ACTIVE` entry | Accepted (SEC-006) | |
| UT-TLS-02 | Zero, two or non-matching SANs | Refused | |
| UT-TLS-03 | TLS older than 1.2 refused | SEC-001 | |

### C15, C16. Artefact contract and peer protocol (`UT-PRT`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-PRT-01 | `CEF-EVENTS` is gone | No CEF contract is provisioned; a CEF document is refused | Gate |
| UT-PRT-02 | `DPDP-ARTEFACTS` carries the JWS unchanged | Byte-identical round trip | Gate |
| UT-PRT-03 | Data-leg subject is opaque | A handle in `subject_ref` refused | Gate |
| UT-PRT-04 | Envelope shape | `dpdp`, `service`, `message_id`, `correlation_id`, `sent_at`, `artefacts`, `body`, optional `pack`. A valid `pack` is accepted; an unsupported `pack` gives `ERR_EXTENSION_UNSUPPORTED`; an unknown field with no declared `pack` is refused | Gate |
| UT-PRT-05 | No `DPDP-*` headers on the node binding | Service and pack read from the signed envelope; sequence from the JWS; a stray header is ignored or refused, never trusted. Needs spike S3 answered first | Gate |
| UT-PRT-06 | Signed scope | Changing the envelope `service` after signing fails peer verification (body hash) | Gate |
| UT-PRT-07 | Unsigned bootstrap functions removed | Every peer call without a valid signature gets 401 | Gate |
| UT-PRT-08 | Error mapping | Node codes map to the standard error set (section 5.4) (`ERR_UNKNOWN_CM`, `ERR_CM_SUSPENDED` to `ERR_CM_NOT_REGISTERED`, and so on); `ERR_ROLE_NOT_PERMITTED` present | Gate |
| UT-PRT-09 | Opaque payload checks | PII guard fires only where the role requires it | |
| UT-PRT-10 | Scheme | https is the default; an http peer is refused outside test mode | |
| UT-PRT-11 | Deadline and trace fields | Carried in the node wire body (covered by the body hash), never in the DPDP envelope | Gate |

### Peer authentication regression (`UT-PAU`)

Existing behaviour that must still hold, since the signature scheme is unchanged.

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-PAU-01 | Valid signature accepted | Canonical string unchanged | Gate |
| UT-PAU-02 | Tampered body, function, target or timestamp rejected | 401 | Gate |
| UT-PAU-03 | Clock window of plus or minus 5 minutes | Outside refused (controlled clock) | Gate |
| UT-PAU-04 | Request id single use | Second use refused | Gate |
| UT-PAU-05 | Target must be this node | Wrong target refused | Gate |
| UT-PAU-06 | `sender_node_id` in the body must equal the signer | Mismatch refused | Gate |

### Negative scenarios

Each is a unit test using `MockRegistry`. The same cases are repeated on real nodes during conformance.

| Scenario | Tests |
|---|---|
| CM node creates a data contract | UT-ROL-04 |
| Fiduciary calls CM-A | UT-ROL-06 |
| Processor calls a CM | UT-ROL-07 |
| Node asserts a role not in the registry | UT-ROL-03 |
| Suspended CM at request time | UT-REG-07 |
| Expired snapshot | UT-REG-04 |
| Off-profile schema on a CM contract | UT-ROL-11 |

## 9. Hand-back

Send us:
1. **Source access** to your branch at a named commit, as agreed. With it, a short build-and-run note: how to build, the environment variables, how a node is given its role, the path of the registry file and the registry trust root, and how to switch on test mode. We build the node ourselves from the source. We will give each node its own hostname on a standard container port in our test network, so no port field is needed.
2. The `mvn test` report: every test in section 8 with PASS, FAIL or NOT-COVERED-YET. A Gate test that is NOT-COVERED-YET blocks the hand-back, except one that needs a file we have not yet supplied (the trace schema, the final error mapping, the profile); list those with the missing file.
3. The spike answers (section 4).

**Gate conditions.**
1. Every test marked **Gate** passes.
2. All seven negative scenarios pass.
3. `UT-PRT-05` to `UT-PRT-07` pass, so that the decision (no `DPDP-*` headers; `DX-P2P-SIG-V1` unchanged) is proven in code.
4. `run-all.sh` runs green against the new registry flow. This is a regression check, not a unit test.

We build from your source, re-run the unit tests and read the diff, then start conformance on our side. Not part of this gate: throughput and scale, mTLS in a real network, and anything that needs a second node.

## 10. Registry snapshot: field list

The mock registry and the node must follow this shape. It builds on the existing signed-snapshot format for CM status by adding optional fields and a list of all participant nodes.

### 10.1 The signed object

Compact JWS. Header: `typ` = `dpdp-registry+jwt`, `alg` = `EdDSA` or `ES256` (RS256 refused), `kid` = the signer's key id. The signer is the registry operator, and its key is pinned by the verifier out of band. Phase 1: a single signer, a static file.

### 10.2 Payload (top level)

| Field | Type | Req | Meaning |
|---|---|---|---|
| `iss` | https URL | yes | Registry operator (as in the existing CM-status snapshot) |
| `iat` | NumericDate | yes | Time of issue (as in the existing CM-status snapshot) |
| `valid_until` | NumericDate | yes for node binding | End of validity. Must be later than `iat`. Hard cap: `valid_until - iat` at most 24 hours (the age limit for a registry snapshot); recommended 1 to 6 hours |
| `seq` | integer, at least 1 | yes for node binding | Strictly increasing per signer. A verifier refuses a snapshot whose `seq` is not greater than the one it holds |
| `environment` | `"test"` or `"production"` | yes for node binding | A node in test mode refuses a `production` snapshot at start; a production node refuses a `test` one |
| `entries[]` | as in the existing CM-status snapshot | yes | CM status entries (the existing format; a verifier that only reads `nodes[]` still checks rule 10) |
| `nodes[]` | array, section 3 | yes for node binding | Every participant node |

### 10.3 `nodes[]` entry

| Field | Type | Req | Meaning |
|---|---|---|---|
| `node_id` | string | yes | Unique in the snapshot. The identity used by the node's peer signature (`X-DX-NODE-ID`) |
| `role` | `CM`, `DF`, `DP` | yes | The registry's role is the only one trusted (D5) |
| `fqdn` | DNS name | yes | Host (host only, no port or path) where the node's peer endpoint is served. The scheme is https by default; http is allowed only in test mode on the test network |
| `status` | `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED` | yes | As rule CON-005 (section 5.5) |
| `transport_public_key` | JWK | yes | Verifies the node's per-message signature (`DX-P2P-SIG-V1`). See open point 1 |
| `artefact_jwks` | JWKS | yes for CM, DF, DP | Keys that verify the JWS artefacts this node signs. Retired keys stay listed with their validity (rule SIG-005); a compromised key is marked (SEC-004) |
| `profile_versions` | array of strings | yes | Profile versions the node supports, for example `["1"]` |
| `cm_id` | string | role CM | Same value as the matching `entries[]` item |
| `domain` | DNS name | role CM | The handle domain, same as the matching `entries[]` item |
| `intermediary_cm_id` | string | role DF, **required** | The `cm_id` of the fiduciary's own CM (CM-B). A fiduciary calls no other CM. There is no "absent means direct" case in the node binding |
| `declared_processors` | array of `node_id` | role DF, optional | Processors the fiduciary uses; the relationship rule `caller in owner.declared_processors` reads this |
| `successor_cm_id` | string | optional | As rule CON-005. Not allowed on an `ACTIVE` node |
| `jwks_uri` | https URL | required when `RETIRED` | As rule CON-002 |

No other fields. A node entry carries no personal data, no endpoints beyond `fqdn`, and no extension list.

### 10.4 Rules a verifier applies

1. Verify the JWS signature with the pinned signer key. Reject on failure; keep the previous snapshot.
2. `typ` and `alg` as in section 1.
3. `iat <= now <= valid_until`, and `valid_until - iat <= 24 h`. Outside this, the snapshot is not used.
4. `seq` greater than the held snapshot's. Equal or lower is refused.
5. `environment` matches the node's mode.
6. `node_id` values are unique. `cm_id` and `domain` values are unique among CM nodes.
7. Role-specific fields: `cm_id` and `domain` present for CM; `intermediary_cm_id` present, and `declared_processors` allowed, only on DF. A DF without `intermediary_cm_id` is rejected.
8. References resolve inside the snapshot: `intermediary_cm_id` names a CM node; each `declared_processors` item names a DP node; `successor_cm_id` names a CM node.
9. `successor_cm_id` is absent on `ACTIVE`; `jwks_uri` is present on `RETIRED` (CON-002, CON-005).
10. Every CM node has a matching `entries[]` item with the same `cm_id`, `domain`, `status` and `successor_cm_id`.
11. A snapshot that fails any rule is refused as a whole. A verifier never trusts part of one.

**Using the snapshot.**
- **Cache and refresh.** Keep the last good snapshot. Refresh on a schedule, at least once in half the validity. Past `valid_until` with no replacement, fail closed (the node refuses calls with the registry error).
- **Status at request time.** Check status in the cached snapshot on every call (rule DIR-005). A status change is seen after the next refresh.
- **Fall-back.** An `ACTIVE` or `RETIRING` node is served. A `RETIRED` node routes to its successor (at most three hops, CON-005). `SUSPENDED`, `REVOKED` or absent: refuse with `ERR_CM_NOT_REGISTERED`.

### 10.5 Example (shortened)

```json
{
  "iss": "https://registry.dpdp.example",
  "iat": 1795165200,
  "valid_until": 1795186800,
  "seq": 17,
  "environment": "test",
  "entries": [
    { "cm_id": "IN-DPB-CM-0014", "domain": "nidhicm.example.in", "status": "ACTIVE" },
    { "cm_id": "IN-DPB-CM-0029", "domain": "kavericm.example.in", "status": "ACTIVE" }
  ],
  "nodes": [
    { "node_id": "cm-a", "role": "CM", "fqdn": "node.nidhicm.example.in", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "cm-a-2026-1", "x": "..." } ] },
      "profile_versions": ["1"], "cm_id": "IN-DPB-CM-0014", "domain": "nidhicm.example.in" },
    { "node_id": "cm-b", "role": "CM", "fqdn": "node.kavericm.example.in", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "cm-b-2026-1", "x": "..." } ] },
      "profile_versions": ["1"], "cm_id": "IN-DPB-CM-0029", "domain": "kavericm.example.in" },
    { "node_id": "df-1", "role": "DF", "fqdn": "node.deccan.example.com", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "df-1-2026-1", "x": "..." } ] },
      "profile_versions": ["1"], "intermediary_cm_id": "IN-DPB-CM-0029", "declared_processors": ["dp-1"] },
    { "node_id": "dp-1", "role": "DP", "fqdn": "node.crm.example.com", "status": "ACTIVE",
      "transport_public_key": { "kty": "EC", "crv": "P-256", "x": "...", "y": "..." },
      "artefact_jwks": { "keys": [ { "kty": "OKP", "crv": "Ed25519", "kid": "dp-1-2026-1", "x": "..." } ] },
      "profile_versions": ["1"] }
  ]
}
```

`intermediary_cm_id` here uses the CM's `cm_id`, not its `node_id`; the verifier resolves it to the CM node through `nodes[]`.

## 11. What we will send you

| Item | When |
|---|---|
| Profile files, one per role and version | Before phase 1 exits |
| Message envelope schema (JSON Schema for section 5.2) | Before phase 1 exits |
| Final error mapping table | Before phase 1 exits |
| Trace schema for the audit export | Before phase 2 |
| Registry file and trust root for our test network | At the hand-back |

Until a file arrives, build against the fields stated here and mark the dependent tests NOT-COVERED-YET. Do not invent the missing content.
