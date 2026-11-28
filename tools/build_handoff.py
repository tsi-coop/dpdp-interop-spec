#!/usr/bin/env python3
"""Build the self-contained pack for the DX Node team: prep/DX-NODE-HANDOFF.md.

The node team has no access to this repo, so the pack must not point into it. Test tables
and registry fields are extracted from the working notes; everything else is written here.
"""
import pathlib, re
prep = pathlib.Path(__file__).resolve().parent.parent / "prep"
ut = (prep / "DX-NODE-UNIT-TESTS.md").read_text()
rf = (prep / "REGISTRY-SNAPSHOT-FIELDS.md").read_text()

def section(text, start, end=None):
    i = text.index(start); j = text.index(end, i + len(start)) if end else len(text)
    return text[i:j].rstrip() + "\n"
def demote(t, n=1): return re.sub(r'^(#{1,5}) ', lambda m: '#' * n + m.group(1) + ' ', t, flags=re.M)

mock = section(ut, "### 2.1 What it provides", "### 2.2 Standard worlds").replace("### 2.1 What it provides", "### What the mock provides")
tests = section(ut, "## 3. Unit tests by change", "## 4. Negative scenarios")
neg = section(ut, "## 4. Negative scenarios", "## 5. Gate to start conformance")
snap = section(rf, "## 1. The signed object", "## 6. Mapping to the mock registry")
snapmap = section(rf, "## 6. Mapping to the mock registry", "## 7. Decisions")

# --- edits so the tables stand alone ---
tests = tests.replace("| UT-ART-01 | JCS (RFC 8785) | Shared vectors, including float and unicode cases | Gate |",
                      "| UT-ART-01 | JCS (RFC 8785) | The examples published in RFC 8785, including number and unicode cases, canonicalise to the stated output | Gate |")
tests = re.sub(r"\| UT-ART-12 \|.*\n", "", tests)
tests = tests.replace("Node codes map to the REST error set","Node codes map to the standard error set (section 5.4)")
tests = tests.replace("Schema from the spec repo; NOT-COVERED-YET until it exists", "Uses the trace schema we supply; NOT-COVERED-YET until you have it")
tests = tests.replace("Created for registry entries that host services I may call", "Created for registry entries that host services this node may call")
tests = tests.replace("Depends on spike S3: confirm", "Depends on spike S3: confirm")
tests = tests.replace("Gate** means required before conformance starts.", "Gate** means required before the hand-back (section 9).")
snap = snap.replace("## 2. Payload (top level)","### 10.2 Payload (top level)").replace("## 3. `nodes[]` entry","### 10.3 `nodes[]` entry").replace("## 4. Rules a verifier applies","### 10.4 Rules a verifier applies").replace("## 5. Example (shortened)","### 10.5 Example (shortened)")
snap = snap.replace("(DIR-006's age limit)", "(the age limit for a registry snapshot)")
snap = snap.replace("as today", "as in the existing CM-status snapshot")
snap = snap.replace("CM entries for the REST binding", "CM status entries (the existing format; a verifier that only reads `nodes[]` still checks rule 10)")
snap = snap.replace("As DIR-004 and CON-005", "As rule CON-005 (section 5.5)")
snap = snap.replace("as in DIR-007. Absent", "the CM's `cm_id`. Absent")
snap = snap.replace("As CON-005. Not", "As rule CON-005. Not").replace("As CON-002", "As rule CON-002")
snap = snap.replace(" (DIR-008 keeps extensions in the directory entry)", "")
snap = snap.replace(" (as DIR-007 does)", "")
snap = snap.replace("pinned by the verifier out of band (DIR-006)", "pinned by the verifier out of band").replace("(SIG-005)", "(rule SIG-005)").replace("(DIR-005)", "(rule DIR-005)")

head = """# DX Node v0.4: change specification and unit test plan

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

""" + mock + """
### 7.1 Standard worlds

| World | Entries |
|---|---|
| `W1` minimal | two CMs: `cm-a` (the principal's CM) and `cm-b` (the fiduciary's own CM); one DF `df-1` whose `intermediary_cm_id` is `cm-b`'s `cm_id`; one DP `dp-1`; all `ACTIVE`, profile version `1` |
| `W2` extra CM | `W1` plus a third CM `cm-c`, `ACTIVE`; `df-1` still uses `cm-b` |
| `W3` suspended CM | `W1` with `cm-a` `SUSPENDED` |
| `W4` retired CM | `W1` with `cm-a` `RETIRED` and `successor_cm_id` naming `cm-c` |
| `W5` wrong role claims | `W1` plus a node whose registry role is DP but whose test client claims CM |

It must not use production keys, hostnames or a production-flagged registry.

""" + demote(snapmap, 0).replace("## 6. Mapping to the mock registry", "### 7.2 Mapping from the mock to the snapshot fields") + """
## 8. Unit tests (the sanity tests)

Layer: tests that live in your repo, run with `mvn test`, need no network and no second node.

**Rules.**
1. No second node, no real clock, no real randomness where it matters. A local or embedded Postgres is allowed (the node needs a database); put the setup in the build note. Time, key generation and the registry come from fixtures. Tests run in any order and in parallel.
2. One behaviour per test. The name says the behaviour, for example `registry_suspendedEntry_blocksNextCall`.
3. Each test cites its rule id (section 5.5) or its change (`C2`) in a comment or annotation.
4. Negative first: for every refusal there is a test that proves the refusal and a test that proves the allowed path still works.
5. Nothing swallowed: a failure path ends in a refusal, a stored failure event or a fail-closed state. Tests assert that, not only that no exception escaped.
6. Report each test as PASS, FAIL or NOT-COVERED-YET.

""" + demote(tests.replace("## 3. Unit tests by change", "### Tests by change"), 0) + "\n" + neg.replace("## 4. Negative scenarios (from the design, section 9)", "### Negative scenarios") + """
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

""" + snap.replace("## 1. The signed object", "### 10.1 The signed object") + """
## 11. What we will send you

| Item | When |
|---|---|
| Profile files, one per role and version | Before phase 1 exits |
| Message envelope schema (JSON Schema for section 5.2) | Before phase 1 exits |
| Final error mapping table | Before phase 1 exits |
| Trace schema for the audit export | Before phase 2 |
| Registry file and trust root for our test network | At the hand-back |

Until a file arrives, build against the fields stated here and mark the dependent tests NOT-COVERED-YET. Do not invent the missing content.
"""
out = head
# normalise heading levels of extracted pieces
out = out.replace("\n## 2. Unit tests by change", "")
(prep / "DX-NODE-HANDOFF.md").write_text(out)
