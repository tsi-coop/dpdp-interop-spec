# DX Node unit test specification (with mock registry)

Draft 27 Nov 2026. Working note, not release text. Companion to `prep/DX-NODE-CHANGES.md` (what changes) and `prep/DX-NODE-TEST-PLAN.md` (how the whole reference implementation is tested). This note covers layer L1 only: tests that live in `tsi-dx-node`, run with `mvn test`, need no network and no second node.

**Purpose.** Unit tests are the gate before conformance. When every test marked **Gate** below passes, we start layers L2 to L6 (vectors in Java, node pair, Simulator scenarios on real nodes). Conformance finds protocol disagreements; unit tests should already have removed ordinary defects, so a conformance failure points at the spec or the design and not at a typo.

**What unit tests do not show.** They show the node's own logic. They do not show that two nodes agree, that the Simulator's scenarios pass, or that any data was erased.

---

## 1. Rules for the tests

1. **No second node, no real clock, no real randomness where it matters.** A local or embedded Postgres is allowed (the node needs a database); put the setup in the build note. Time, key generation and the registry come from fixtures (section 2). Tests run in any order and in parallel.
2. **One behaviour per test.** The name says the behaviour: `registry_suspendedEntry_blocksNextCall`.
3. **Each test cites its requirement.** A comment or annotation carries the id (for example `DIR-005`, `SIG-004`) or the change (`C2`), so I can map tests to requirements.
4. **Negative first.** For every refusal there is a test that proves the refusal and a test that proves the allowed path still works.
5. **Nothing swallowed.** A failure path ends in a refusal, a stored failure event or a fail-closed state. Tests assert that, not only that no exception escaped.
6. **Vectors are read, not copied.** Tests that use shared vectors read them from `-Dconformance.dir=<checkout of dpdp-interop-spec>` and skip with an explicit "NOT-COVERED-YET" when the property is unset.
7. **Reporting.** Each test result maps to PASS, FAIL or NOT-COVERED-YET (a skipped or unwritten test). Never an overall "compliant" figure.

## 2. The mock registry (test fixture)

A Java test fixture, `MockRegistry`, in the node's test sources. It is not the conformance test registry. The conformance registry (`conformance/registry/` in the spec repo) is a static signed file for node-pair and scenario runs. The mock builds registries in memory with full control, so unit tests can reach states a static file cannot.

### 2.1 What it provides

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

### 2.2 Standard worlds

Pre-built registries so tests stay short.

| World | Entries |
|---|---|
| `W1` minimal | one CM (`cm-a`), one DF (`df-1`, `intermediary_cm_id: cm-b`), one CM (`cm-b`), one DP (`dp-1`) all `ACTIVE`, profile version `1` |
| `W2` two CMs one DF | `W1` plus `cm-c` ACTIVE; `df-1` still uses `cm-b` |
| `W3` suspended CM | `W1` with `cm-a` `SUSPENDED` |
| `W4` retired CM | `W1` with `cm-a` `RETIRED` and `successor_cm_id: cm-c` |
| `W5` wrong role claims | `W1` plus a node whose registry role is DP but whose test client claims CM |

### 2.3 What the mock must not do

- It must not use production keys, hostnames or a production-flagged registry.
- It must not be shipped in the node's runtime artefact (test scope only).
- It does not replace the conformance registry; a node that passes with the mock still has to pass against the conformance registry in L3.

## 3. Unit tests by change

Test ids are `UT-<area>-<nn>`. **Gate** means required before conformance starts. Others are expected but may follow.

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
| UT-PRO-05 | Read-only copies of partner services | Created for registry entries that host services I may call | Gate |
| UT-PRO-06 | Suspended entry suspends participation at once | After refresh, no restart | Gate |
| UT-PRO-07 | Adding a CM entry creates channels | `W1` then `W2`; a fiduciary node needs no manual step | Gate |
| UT-PRO-08 | Terms frozen across versions | Profile v2 creates new contracts; v1 contracts keep running until retired | |
| UT-PRO-09 | Reconcile is idempotent | Running it twice changes nothing | Gate |
| UT-PRO-10 | Data contracts are not profile-derived | Receiver-authored; invitation only to a registry-active node whose role may take part | Gate |
| UT-PRO-11 | Auto-accept only for an approved template | Other invitations stay Pending | |

### C4. Artefact layer (`UT-ART`)

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-ART-01 | JCS (RFC 8785) | Shared vectors, including float and unicode cases | Gate |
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
| UT-ART-12 | Shared vectors from the spec repo | Every artefact vector gives the expected result (valid and invalid sets) | Gate |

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
| UT-AUD-01 | Audit export validates against the trace schema | Schema from the spec repo; NOT-COVERED-YET until it exists | Gate |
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
| UT-PRT-08 | Error mapping | Node codes map to the REST error set (`ERR_UNKNOWN_CM`, `ERR_CM_SUSPENDED` to `ERR_CM_NOT_REGISTERED`, and so on); `ERR_ROLE_NOT_PERMITTED` present | Gate |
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

## 4. Negative scenarios (from the design, section 9)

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

## 5. Gate to start conformance

All of these, reported as PASS / FAIL / NOT-COVERED-YET:

1. Every test marked **Gate** passes. NOT-COVERED-YET on a Gate test blocks the gate, except where the test depends on a spec-side deliverable that does not exist yet (the trace schema for UT-AUD-01); those are listed with the missing item.
2. `UT-ART-12` passes against the current `conformance/vectors/` checkout, so the Java artefact layer agrees with the Python reference on every shared vector.
3. All seven negative scenarios in section 4 pass.
4. `UT-PRT-05` to `UT-PRT-07` pass, so the signature decision (no `DPDP-*` headers; `DX-P2P-SIG-V1` unchanged) is proven in code.
5. The existing `examples/scripts/run-all.sh` runs green against the new registry flow. This is a regression check, not a unit test.
6. The node team sends the test report (list of tests with the result), the commit id, and the vectors checkout commit id. I re-run it and read the diff before conformance starts.

Not part of the gate: throughput, scale, mTLS in a real network (L6), and anything that needs a second node (L3).

## 6. What I supply from the spec repo for these tests

| Item | When |
|---|---|
| Shared artefact and peer vectors | Already in `conformance/vectors/` |
| Trace schema (for UT-AUD-01) | Before Phase 2 |
| Envelope schema (for UT-PRT-04) | Before Phase 1 exit |
| Error mapping table and `ERR_ROLE_NOT_PERMITTED` (for UT-PRT-08) | Before Phase 1 exit |
| Registry snapshot field list (`valid_until`, `seq`, `environment`, `nodes[]`), so the mock and the node agree | **Done, draft 0.1**: `prep/REGISTRY-SNAPSHOT-FIELDS.md` (Part D of the handoff pack). Confirm the open points in its section 7 |
| Conformance test registry (`conformance/registry/`), for L3 onward | After unit-test gate |

Until the schemas exist, the node team builds against the fields stated in `DX-NODE-CHANGES.md` and the tests are marked NOT-COVERED-YET, not invented.
