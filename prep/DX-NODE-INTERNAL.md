# DX Node internal pack (not for the node team)

Version of 27 Nov 2026. Internal bundle of our working notes on DX Node: the changes, the whole-system test plan, the unit tests and the registry snapshot fields. **Do not send this to the node team.** It points into this repo and holds internal notes. What goes to them is `prep/DX-NODE-HANDOFF.md`.

> **Generated file.** Sources: `prep/DX-NODE-CHANGES.md` (Part A), `prep/DX-NODE-TEST-PLAN.md` (Part B) `prep/DX-NODE-UNIT-TESTS.md` (Part C) and `prep/REGISTRY-SNAPSHOT-FIELDS.md` (Part D). Edit those and run `python3 tools/build_node_internal.py`; do not edit this copy.

**Read in this order.**
1. Part A, "What we are trying to achieve" (five minutes).
2. Part A, Part 1: the read-only spikes. Do these before any code.
3. Part A, Part 2: the changes, with acceptance checks.
4. Part C: the unit tests and the mock registry, and Part D: the registry snapshot fields the mock must follow. Build these alongside each change; they are the gate before conformance.
5. Part B: how the whole reference implementation is tested after the gate, and what "ready" means.

**Decisions already taken.** Clean break from 0.3 (no upgrade path, no `LEGACY` role, CEF replaced not bridged). No `DPDP-*` headers on the node binding; `DX-P2P-SIG-V1` unchanged. Registry from a static signed file; the test registry is maintained in the spec repo. The test kit lives in the spec repo and is Python. No CI. v0.1 ships whitepaper, system design, specification, simulator and a reference implementation.

**References** (spec repo `dpdp-interop-spec`): `docs/SYSTEM-DESIGN.md` (section 6, section 8, Appendix A), `docs/WHITEPAPER.md`, `spec/`, `conformance/`, `simulator/`, `prep/GAPS.md` (section A and G2). Requirement ids (SIG-004, DIR-005, FAN-003 and so on) are defined in the system design Appendix A and in `spec/`.

---

# Part A. Change specification

Draft 27 Nov 2026. Working note, not release text.

### What we are trying to achieve

**The problem.** Under the DPDP Act and Rules, a person can give, manage, review and withdraw consent through a registered Consent Manager (CM). The CM framework opened for registration in November 2026, and the main fiduciary obligations start on 13 May 2027. Once there are several CMs and many fiduciaries, a consent change is only useful if it travels: a withdrawal made at one CM must reach the fiduciary, then its processors, and come back as proof that the data was stopped or erased. Trade press from the same week says the same thing: the hard part for enterprises is propagation and evidence, not collecting consent.

**What we propose.** An open, vendor-neutral specification for CM interoperability: signed consent artefacts that any party can verify offline, hash-chained events and erasure receipts, a signed registry of who is who, and rules about who may talk to whom. The key privacy rule is that a CM carries consent and never personal data. It is a proposal, not a mandated standard. If the Data Protection Board publishes its own interoperability standard, this work is aligned to it or withdrawn.

**What exists today.** The wire specification (requirements, JSON Schemas, OpenAPI), an offline verifier with test vectors, a multi-party reference demo and a guided Simulator & Verifier. All of it runs as Python over plain HTTP on one machine. None of it runs on real nodes yet.

**What DX Node is for.** TSI DX Node is the reference enforcement runtime. A party that does not want to build signing, replay protection, role enforcement and audit chaining itself can put a DX Node in front of its system. It is one implementation of the contract, not the definition of it. A native implementation that passes the same vectors is equally conforming. That is why every change below is stated as behaviour a native node could also show, and is checked against shared vectors rather than against DX Node's own tests.

**What the node changes deliver.** Five things the spec relies on and DX Node v0.3.0 does not yet do:
1. **Trust from a registry** instead of one-to-one invitations, so adding a CM needs no change on existing fiduciaries (C1, C3).
2. **Role lock**, so a CM node can never host or carry data (C2). This is the technical form of "a CM never sees personal data".
3. **Signed artefacts** carried unchanged through the node, with one audited implementation (C4).
4. **Reliable delivery and a clean hand-off to the application** (C5 to C10), including visible failure instead of silent loss.
5. **Evidence the Simulator can read**, so the same scenario runs on simulated and real nodes and the traces can be compared (C12). This is what gives step 4 of the reading path, "they see it run on a real implementation", its credibility.

**Who reads this and why it matters.** The audience includes government bodies that want compliance done simply. The reference implementation is the step where they see the idea working. A node that passes the vectors and reproduces the Simulator's scenarios is the proof; a node that only looks right is not. See Part B below for how it will be tested.

**What the node must not do.** It never judges whether a consent is valid or whether data may be processed; that stays with the receiving application (SD 13). A passing run says the protocol behaved as specified. It does not say data was actually erased, and it does not certify compliance with the Act.

**Where to read more.** `docs/WHITEPAPER.md` for the idea, `docs/SYSTEM-DESIGN.md` for the design (§6 and §8 are the technical basis of this note), `simulator/README.md` for what the scenarios show, `prep/GAPS.md` section A for the gap register this note answers.

---

**How this is used.** You make the changes in `tsi-dx-node`; I verify each one against the acceptance checks below, by reading the code and running the tests or scripts. A change is done when every check for it passes and I can point to the file and test that shows it.

**Source of truth.** Behaviour comes from `docs/SYSTEM-DESIGN.md` §6 and §8 (capabilities C1 to C16), the requirement identifiers in `spec/`, and the vectors in `conformance/`. Baseline is DX Node v0.3.0. The baseline column below comes from its **documentation, not its source**; spike results replace it (see Part 1). Test approach: Part B (whole system) and Part C (unit tests). Cross-references: `prep/GAPS.md` section A (A1 to A18) and G2 (S1 to S8).

**Principle that bounds every change.** The spec defines compatibility, not DX Node. Each change must show behaviour that a native implementation could also show, and must pass the shared vectors. The node never judges consent (SD §13).

---

### Part 1. Read-only spikes (do these first; no code changes)

Record each answer in `prep/DX-NODE-SPIKES.md` (file, class, line, what you found). A fatal mismatch changes the design, so these go before any build item.

| # | Question | Decides | Pass condition |
|---|---|---|---|
| S1 | How does an application get an async arrival today: Client API or console API only? | C5 | Answer stated with the endpoint name |
| S2 | Can a sync responder call its own node's Client API for a nested call inside the budget? | C9, relay pattern | Yes or no, with the timeout that applies |
| S3 | Does L1/L2 governance on a payload or response touch JWS strings or unknown fields? Does `additionalProperties` block extra fields? | C4, whether signed records pass unchanged | A compact JWS in `artefacts[]` reaches the receiver byte-identical |
| S4 | Can the node hold and verify EC P-256 identity keys and EdDSA and ES256 artefact keys? How are keys stored today? | C4, C11, C13 | Key types listed; storage location stated |
| S5 | How are system contracts (`CEF-EVENTS`) created and kept in step (`CefEvents.sync`)? Can the same mechanism take a profile? | C3 size | Yes/no and the extension point |
| S6 | What does a failed async transfer look like after retries, and can it be resent? | C6 | State names and any resend call |
| S7 | Do contract schemas allow versioned ids and the frozen-terms rule with derived ids? | C3 | Yes/no |
| S8 | Round-trip time of a sync call and async delivery on two local nodes | timeouts | Two numbers with the setup used |

---

### Part 2. Changes

Each item: **Change**, **Why** (design reference), **Acceptance checks** (what I will verify), **Depends on**. Phase follows GAPS G5.

#### Phase 1: registry, role, artefacts, data leg

##### C1. Registry client
- **Change.** Fetch, verify and cache a signed registry snapshot. Derive trusted partners from its entries. Re-check partner status at call time.
- **Why.** D3, DIR-005, SD 6.4. Replaces pairwise invite-and-accept for profile traffic.
- **Acceptance.**
  1. Snapshot is a JWS; a bad signature is refused and the previous good snapshot stays in use until `valid_until`.
  2. An expired snapshot with no good replacement makes calls fail closed with a mapped error.
  3. An entry with `SUSPENDED` or `REVOKED` status blocks the next call after refresh; no restart needed.
  4. Entries expose `node_id`, `role`, `fqdn`, `transport_public_key`, `artefact_jwks`, `status`, optional `successor_cm_id`, `profile_versions[]`; a DF entry without `intermediary_cm_id` is rejected.
  4a. `RETIRING` is served normally. Successor routing of `RETIRED` is deferred (not Gate); until stated, a `RETIRED` entry gets `ERR_CM_NOT_REGISTERED`.
  5. Phase 1 source is a **static signed file** only (no HTTP fetch). The test registry and its trust root are supplied from this repo (`conformance/registry/`); the loader does not assume a single operator.
  6. Negative tests: absent node, suspended CM at request time, expired snapshot.
- **Depends on.** S4, S5.

##### C2. Node role and role lock
- **Change.** A role (CM, DF, DP) chosen at initialisation, immutable, asserted by the registry. Enforce at four points: contract create, invitation accept, send (caller) and receive (receiver). A CM node also applies the no-PII guard to every contract it hosts or receives.
- **Why.** D5, SD 6.5, BLD-001/002/003.
- **Acceptance.**
  1. Role cannot be changed after init (API and database).
  2. Peer role is taken from the registry, never from the sender's claim; a claim that disagrees is refused.
  3. Negative scenarios all fail with `ERR_ROLE_NOT_PERMITTED`: CM creates a data contract; fiduciary calls CM-A; processor calls a CM; node asserts a role not in the registry; off-profile schema on a CM contract.
  4. Fiduciary to fiduciary allowed only under a live share artefact (SHR-002; pack, may be stubbed in phase 1 with a refusal).
  5. Test for each of the four enforcement points separately.
- **Depends on.** C1.

##### C3. Profile loader and channel reconcile loop
- **Change.** Load a versioned profile (per role: service pack with id, owner role, caller roles and relationship rule, lane, request and response schema, timeout or retry, ordering, idempotency key). Create channels automatically from profile plus registry.
- **Why.** D3, SD 6.6.
- **Acceptance.**
  1. Contract id is UUID v5, namespace `99f8fe07-6f09-5ea5-8ff1-cb63ce471299`, name `<profile_version>|<service>|<owner node_id>`; vectors `1|relay.consent.decision|cm-a` = `9f65a806-cd55-5d2d-af22-1420e2570d7a` and `1|fid.erasure.directive|df-1` = `c66a28f3-bcfa-5ee1-918d-38a3d6db63fe`.
  2. Reconcile on start and on each registry refresh: create or retire own contracts; mark allowed registry entries Active; create read-only local copies of partners' services; suspend participation for suspended or retired entries immediately.
  3. Relationship rules evaluated: `df.intermediary_cm_id == caller.cm_id`, `owner.intermediary_cm_id == caller.cm_id` (CM calls its fiduciary's callback), `caller in owner.declared_processors`, `any registered CM`.
  4. A new profile version creates new contracts; old ones keep running until retired (terms frozen).
  5. Data contracts stay receiver-authored; invitation allowed only to a registry-active node whose role may take part; auto-accept only for an approved template.
  6. Adding a CM to the registry creates its channels with no change on existing fiduciary nodes.
- **Depends on.** C1, C2, S5, S7.

##### C4. Artefact layer
- **Change.** One audited library for JCS (RFC 8785), JWS sign and verify (EdDSA, ES256; **RS256 refused**), chain and receipt verification. Keys held in the node; callers sign by key reference.
- **Why.** SD 6.12, SD 8, SIG-001 to SIG-005.
- **Acceptance.**
  1. Passes every vector in `conformance/` for JCS, ES256 and float cases when run from Java (a runner or test class that loads the shared vector files).
  2. RS256 and `alg: none` are refused.
  3. A signed artefact in `artefacts[]` survives L1/L2 and delivery unchanged (S3).
  4. Sign by key reference: no private key material leaves the node API.
  5. Skew over 300 s and a replayed `jti` are rejected (SIG-004); a retired key stays published at least 24 h (SIG-005).
- **Depends on.** S3, S4.

##### C5. Inbound delivery to the application
- **Change.** Client API `collect` (cursor and acknowledge) plus an application webhook for async arrivals.
- **Why.** SD 8.
- **Acceptance.**
  1. An async arrival reaches the application without polling the console API.
  2. `collect` with a cursor returns each arrival once after acknowledge; a crash before acknowledge redelivers.
  3. Webhook failure does not lose the arrival.
- **Depends on.** S1.

##### C7. Response schema on sync contracts
- **Change.** Validate replies against a declared response schema (L1 on replies).
- **Acceptance.** A reply outside the schema is rejected with a mapped error; a valid signed reply passes unchanged. Depends on S3.

#### Phase 2: reliability and consent paths

##### C6. Configurable async retry
- **Change.** Attempts, schedule and resend of Failed items configurable per contract.
- **Why.** FAN-003, hours-long outages.
- **Acceptance.** Config of attempts and schedule is honoured; a Failed item can be resent; a final failure is a visible event with attempt count, never silent (SD 6.9). Existing default (five attempts, about 43 minutes) unchanged when unconfigured.

##### C8. Circuit breaker per (partner, service)
- **Acceptance.** A failing service on a partner does not open the breaker for that partner's other services; state visible in the console.

##### C9. Deadline and trace propagation
- **Change.** Deadline and trace carried across nested calls in the node wire body (not the DPDP envelope, not `DPDP-*` headers); nested sync calls share one budget.
- **Acceptance.** A relay that acknowledges quickly and forwards on its own clock does not exceed the caller's deadline; trace id is the same across all hops in the audit log.
- **Depends on.** S2.

##### C10. Responder-hop authentication
- **Change.** Shared secret or mTLS between node and the application's responder URL.
- **Acceptance.** Unauthenticated call to the responder URL is refused; documented in the node README.

##### C11. Identity key types
- **Change.** The node **transport identity key is EC P-256**, published as `transport_public_key` in the registry entry (Part D). `DX-P2P-SIG-V1` and `PeerAuth` stay unchanged (it already signs with SHA-256 and ECDSA). **Artefact keys** (the keys that sign JWS) are EdDSA (Ed25519) or ES256, held by the artefact layer (C4), and published as `artefact_jwks`. The two key families stay separate (SD 6.4).
- **Acceptance.** Node generates an EC P-256 transport key and publishes it in the registry-entry shape; an artefact key of each allowed type can be generated and published in the JWKS. No Ed25519 path is added to `PeerAuth`. Existing RSA transport keys are not used by the profile, so no migration is needed (clean break from 0.3). Depends on S4.

##### C12. Audit stream and test mode
- **Change.** Export audit and transfer logs in the Simulator's trace format. Test mode is a node setting: synthetic keys only, visible banner, refusal to start against a production-flagged registry.
- **Why.** SD 6.13; the same scenario runs on simulated and real nodes and the traces are compared.
- **Acceptance.**
  1. Export validates against the trace schema used in `simulator/`.
  2. Test mode refuses a production-flagged registry at start.
  3. Banner is shown in console and export.
  4. For one scenario, the real-node trace and the simulated trace compare as equivalent (Phase 3 exit).

#### Phase 4: hardening and continuity

##### C13. mTLS at the connector; keys encrypted at rest
- **Certificates (decided 27 Nov 2026): self-signed for now, a CA later.** The existing console CSR and certificate flow (`PKIUtil`, `node_certificates`) is **kept** and reworked: EC P-256 instead of RSA; a self-signed certificate can be generated in the node, and the CSR path stays for a later CA; the certificate carries the SAN (a CM: exactly one `urn:dpdp:cm:<cm_id>` URI, plus a DNS SAN for its `fqdn`; DF and DP: a DNS SAN for the `fqdn`). The TLS certificate's public key equals the registry's `transport_public_key`. The connector requests client certificates. With self-signed certificates the **registry is the trust anchor**: a peer's certificate is accepted only if its public key equals the `transport_public_key` of the matching `ACTIVE` registry entry (and, for a CM, its SAN `cm_id` equals the entry's `cm_id`); no chain or trust store is needed. A trust-manager setting selects the mode: pin to the registry (now) or chain validation plus pin (later, with a CA). Nothing in Phases 1 to 3 depends on this. We do not need to supply a test CA.
- **Acceptance.** TLS 1.2 or later with mutual authentication (SEC-001); a certificate with exactly one `urn:dpdp:cm:<cm_id>` SAN matching an `ACTIVE` entry is accepted and others are refused (SEC-006); identity keys are not stored as plain PEM; a KMS hook point exists.

##### C14. Receiver-side idempotency for sync calls
- **Acceptance.** Same sender plus key within the window returns the first result without re-running the handler. Applications are still idempotent by business id (SD 6.9), so this is belt and braces.

##### C15 (Phase 1). Replace CEF with `DPDP-ARTEFACTS`
- **Change.** Remove `CEF-EVENTS` and its provisioning (its `sync()` pattern is reused by C3). Add the `DPDP-ARTEFACTS` contract carrying the spec's JWS unchanged. Data-leg messages carry an opaque `subject_ref`/`subject_token`, never the handle. **No bridge, no CEF-to-spec mapping, no `deadline_at` decision**: nothing needs to upgrade from 0.3, so the CEF surface is retired (console screen, example script and CEF guides replaced by artefact versions; the CHANGELOG records the removal).
- **Why.** D6, A14, A15.
- **Acceptance.**
  1. Data-leg messages carry the opaque subject reference; a handle on the data leg is refused.
  2. No CEF code path remains (grep and a test that a CEF document is refused).
  3. The artefact script replaces `07-consent-exchange.sh` and `run-all.sh` is green against the new flow.

##### C16. Peer protocol document with vectors
- **Acceptance.** A document in the DX Node repo (or here) states the node-to-node protocol: envelope (`dpdp`, `service`, `message_id`, `correlation_id`, `artefacts`, `body`), data message (`dpdp_ref`, `payload`), the rule that the node binding carries **no `DPDP-*` headers** (service and pack come from the signed envelope, sequence from the JWS; the REST binding keeps `DPDP-Seq` and `DPDP-Extension`), error mapping. Vectors accompany it. A second implementation could be written from it alone.

---

### Part 3. Cross-cutting checks

| Check | Pass condition |
|---|---|
| No personal data through a CM | A test asserts a CM node holds zero personal-data content fields (G1.10). |
| Handle confinement | The data leg never carries the handle (D6, SEC-005). |
| Error mapping | `ERR_ROLE_NOT_PERMITTED` and the node-to-REST mapping table implemented (SD 6.10; needs the spec side, G1.7). |
| Idempotency | Handlers keyed by `request_id`, `erasure_request_id`, `artefact_id`, event sequence; a double delivery is harmless (A17). |
| Reuse unchanged | Partner registry model, signed messages, both lanes, receiver-authored contracts, L1 and L2, audit, retention and console still pass the existing `examples/scripts/run-all.sh`. |
| Known limits | One process per database, per-process ordering and breaker state, no streaming, whole async package in memory: fix or state in the node README (A18). |
| Release | Tag a named version containing A1 to A15; update the node README and CHANGELOG (A16). |

### Part 4. Suggested order and exit tests

| Phase | Items | Exit test I will run |
|---|---|---|
| 0 | Part 1 spikes | `prep/DX-NODE-SPIKES.md` complete; no fatal mismatch in S1, S3, S5 |
| 1 | C1 to C5, C7, C15 | Processor-down, legal-hold and role-lock negative scenarios pass on real nodes; CEF and bootstrap functions gone |
| 2 | C6, C8 to C12 | Full consent-to-erasure run; a CM added with no fiduciary change |
| 3 | Simulator on real nodes | Same scenario, simulated and real, equivalent traces |
| 4 | C13, C14, C16 | `conformance/` report by tier; independent review can start |

### Part 5. Decisions and what is still open

Decided 27 Nov 2026:
1. **Registry source for phase 1:** a static signed file only. The test registry and trust root are maintained in this repo (`conformance/registry/`, with a generator script), for local and test use only.
2. **Test kit location:** this repo. Application stubs are Python. No CI.
3. **Scope of v0.1:** whitepaper, system design, specification, simulator and the reference implementation. Phases 1 to 3 are v0.1 work. C15 and the bootstrap removal are Phase 1. Phase 4 keeps C13, C14 and C16 (the peer protocol document), which follow the hand-back; C16 is protected because the vendor-neutrality claim rests on it.
4. **Clean break from 0.3.** No upgrade path, no both-nodes-upgrade policy.
5. **No `LEGACY` role.** Every node picks CM, DF or DP at initialisation.
6. **No `DPDP-*` headers on the node binding.** `PeerAuth` and `DX-P2P-SIG-V1` are unchanged. The service and pack come from the signed envelope and the sequence from the JWS. The REST binding keeps the headers (SD 6.3).
7. **Profile traffic is trusted through the registry only.** The unsigned bootstrap functions are removed; the invitation flow remains only for receiver-authored data contracts.
8. **CEF is replaced, not bridged** (C15). `deadline_at` is moot.

Also decided (27 Nov 2026, answers to the node team's D1 to D9): contract id recipe and vectors (C3); envelope gets an optional `pack`; deadline and trace live in the node wire body; `intermediary_cm_id` required on every DF; CM-to-DF callback rule; synthetic key = `test-` key id plus `environment: test`; https default, http only in test mode; a local or embedded Postgres is fine for unit tests; successor routing (D8) deferred, `UT-REG-10` non-Gate.

Certificates: self-signed now, CA later (C13); the registry is the trust anchor while certificates are self-signed. Which CA signs production certificates is undecided.

Still open:
9. **Profile home.** `profile/<profile_version>/<role>.json` in this repo is the working assumption; C3 needs a stable path.
10. **How the Java tests read `conformance/`.** A path to a checkout of this repo (`-Dconformance.dir`).

Spec side (mine, not yours): ROL and REG requirements, message envelope schema, `ERR_ROLE_NOT_PERMITTED` code, snapshot fields (`valid_until`, sequence number), trace schema, the test registry (`conformance/registry/`) and the Simulator adapter. I will write these as the node work needs them.

### How I will verify

For each item: read the change in the diff, run the node's tests and `examples/scripts/run-all.sh`, run the shared vectors against the Java artefact layer, and run the negative scenarios listed above. I will report PASS, FAIL or NOT-COVERED-YET per check, never an overall "compliant" result, and note anything checked by reading only.


---

# Part B. Test plan

Draft 27 Nov 2026. Working note, not release text. Companion to Part A, which lists what changes; this note says how we know each change works and how we know the node as a whole is a credible reference.

### 1. What the test must show

1. **The node follows the spec.** Same signed artefacts, same errors, same refusals as the vectors say.
2. **The node behaves like the simulated world.** A scenario run on simulated actors and on real nodes gives equivalent traces. This is the proof for step 4 of the reading path.
3. **The node is not special.** A native implementation, the Python reference actors, can take the place of any DX Node in the network and the scenarios still pass. If only DX Node can pass, the spec has leaked into the product.
4. **The node fails safely.** Every refusal case ends in a refusal, a visible failure event, or a fail-closed state. Nothing is swallowed.

A pass says the protocol behaved as specified. It does not say data was actually erased, and it does not certify compliance with the Act or Rules. Reports use PASS, FAIL, NOT-TESTABLE-EXTERNALLY and NOT-COVERED-YET, by tier (Core and each pack). Never an overall "compliant" score. The approved statement stays exact: "Passed Simulator & Verifier version X against specification version Y."

### 2. What we already have, and what is missing

| Asset | Where | Gives us | Gap for DX Node |
|---|---|---|---|
| Artefact and peer vectors | `conformance/vectors/`, `conformance/run.py` | Transport-independent checks of artefacts, bundles and peer rules | Runner is Python; the Java artefact layer must run the same files (C4) |
| Offline verifier | `conformance/verify.py` | Checks an exported audit bundle | Needs DX Node's audit export in a form it can read (C12) |
| Multi-party demo | `simulator/run.py --all` | 43 asserted scenarios, REST over HTTP | REST binding only; not node-to-node |
| Simulator scenarios | `simulator/scenarios/` (S01 to S40) | Core flows, negatives and industry variants, each check tagged with requirement ids | Runs the Python actors only; **cannot yet drive a third-party or real node** (listed as not built in `simulator/README.md`) |
| DX Node scripts | `tsi-dx-node/examples/scripts/` | Setup, partners, contract, async, sync, negatives, consent channel | Bilateral trust, CEF v1; no registry, roles or JWS |
| Traceability | `tools/traceability.json`, `spec/TRACEABILITY.md` | Requirement to test mapping | Several requirements cite no test (see GAPS B-section) |

The largest missing piece is the **adapter** that lets the Simulator and the vectors talk to a real node. Most of the plan below depends on it.

### 3. Test layers

| Layer | What | Who runs it | Entry point |
|---|---|---|---|
| L0 Spikes | Read-only questions against the node source | Node team, I review | `prep/DX-NODE-SPIKES.md` |
| L1 Unit | Per-change tests inside `tsi-dx-node`, using a mock registry; specified in Part C. **Passing the Gate tests in Part C starts conformance (L2 onward)** | Node team | `mvn test` |
| L2 Vectors | Shared artefact and peer vectors run against the Java artefact layer | Node team runs, I check | a Java runner over `conformance/vectors/` |
| L3 Node pair | Two or more real nodes: handshake from registry, sync call, async transfer, refusals | Node team, I review | scripts in the node repo, extended |
| L4 Scenario | The Simulator's scenarios against a network of real nodes | Joint | adapter (section 4) |
| L5 Interchange | Mixed network: some real nodes, some Python reference actors | Joint | same adapter, mixed `world` |
| L6 Resilience | Faults: restart, partition, slow peer, clock skew, key rotation | Joint | fault hooks (section 6) |
| L7 Security review | Role-lock bypass, replay, forged role claim, stale snapshot | Outside reader | threat model `docs/THREAT-MODEL.md` |

Each change in Part A names which layers prove it (section 7).

### 4. The adapter: running scenarios on real nodes

**Goal.** One scenario file, two worlds, one trace comparison (SD 6.13, figure 10).

**Shape.** A scenario names parties and steps. Today the engine starts Python actors on ports 9100 to 9107. The adapter lets each party be either a local actor or an external node, given as a base URL, a role and a key reference. The engine then drives the principal-side steps through the party's application and reads what happened from the node's exported trace.

**Needed from the node (C12).**
- Audit and transfer export in the Simulator's trace format.
- A way to drive the role application: a small application stub per role, which talks to its own node only, as the design requires. These stubs are Python or Java and are part of the test kit, not the node.
- Test mode: synthetic keys only, banner, refusal against a production-flagged registry.
- A reset call, so scenarios start clean.

**Needed from this repo (mine).**
- Adapter in `simulator/` that takes an external-party map.
- A trace schema and a comparison rule (section 5).
- The test registry (`conformance/registry/`): a signed static snapshot generated by a script, with a test trust root. A service form can follow.

**First target.** Scenario S01 (standard consent and withdrawal), then S04 (erasure with legal hold), S05 (processor unreachable), then the role-lock negatives. Industry scenarios S30 to S40 only rename parties and swap profiles; they come after Core is stable.

### 5. Comparing traces (what "equivalent" means)

Two traces are equivalent when, after normalising what legitimately differs, they agree on:

| Compared | Ignored |
|---|---|
| Ordered list of (from role, to role, service, outcome) | Timestamps, durations, message and request ids |
| Error codes and refusal reasons | Key ids and signature bytes |
| Artefact types and which `typ` appears at each step | Transport headers that carry no protocol meaning |
| Chain properties: sequence continuity, `prev` hash links verify | Port numbers, hostnames |
| Receipt status (`COMPLETED_FULL`, `PARTIAL_WITH_LEGAL_HOLD`, `INCOMPLETE_PROCESSOR_UNCONFIRMED`...) | Free-text descriptions |
| Which requirement ids each check exercises | |

The comparison reports per-step PASS or FAIL with the first difference. Real-node traces are also fed to `conformance/verify.py`, so the signatures and chains are checked independently of the comparison.

### 6. Faults and negative cases

These are the cases that prove the node fails safely. Each has an expected result.

| Case | Expected | Requirement |
|---|---|---|
| CM node creates a data contract | refused, `ERR_ROLE_NOT_PERMITTED` | ROL |
| Fiduciary calls CM-A directly | refused at caller and at receiver | D5 |
| Processor calls a CM | refused | D5 |
| Node claims a role the registry does not list | refused; registry role used | D5 |
| Suspended CM, call after refresh | refused `ERR_CM_NOT_REGISTERED`, no restart | DIR-005 |
| Expired snapshot, no replacement | fail closed | REG |
| Tampered PCA, notice hash swap | `SIG-002`, `ERR_NOTICE_HASH_MISMATCH` | SIG, FLO |
| Replayed request or `jti` | `ERR_REPLAY_DETECTED` | SIG-004 |
| Clock skew over 300 s, stale timestamp | rejected | SIG-004 |
| PII in a CM payload | `ERR_PII_IN_PAYLOAD` | BLD-001 |
| Handle on the data leg | refused | D6 |
| Processor down for the retry horizon | `INCOMPLETE_PROCESSOR_UNCONFIRMED`, then chained final receipt on recovery | FAN-003 |
| Node restart mid-transfer | no loss, no duplicate effect | 6.9 |
| Webhook down, then up | arrival delivered once after acknowledge | C5 |
| Key rotation with overlap | old artefacts still verify; retired key stays published 24 h | SIG-005 |
| Off-domain callback | refused | FLO-003 |
| Unsupported pack header | `ERR_EXTENSION_UNSUPPORTED` | EXT-001 |

Fault hooks needed: stop and start a node, block a route, slow a route, set a node clock offset. In a docker compose test network these are container commands and a small proxy, so the node itself needs no test-only code except the clock offset, which belongs under test mode.

### 7. Which layers prove which change

| Change | L1 | L2 | L3 | L4/L5 | L6 |
|---|---|---|---|---|---|
| C1 registry client | yes | | yes | yes (S10) | snapshot expiry |
| C2 role lock | yes (4 points) | peer vectors | yes | role-lock negatives | |
| C3 profile and reconcile | yes | | yes (add a CM, no fiduciary change) | S12 | |
| C4 artefact layer | yes | **yes** (all vectors) | | S07 | key rotation |
| C5 inbound delivery | yes | | yes | S01 | webhook down |
| C6 retry | yes | | yes | S05, S18 | partition |
| C7 response schema | yes | | yes | | |
| C8 breaker | yes | | yes | | slow peer |
| C9 deadline and trace | yes | | yes (nested) | S13 | |
| C10 responder auth | yes | | yes | | |
| C11 identity keys | yes | | yes | | |
| C12 audit export, test mode | yes | bundle check | | **all** | |
| C13 mTLS, keys at rest | yes | | yes | | cert swap |
| C14 receiver idempotency | yes | | yes | | restart |
| C15 CEF replaced by artefacts | yes | | yes | S01 (artefact script) | |
| C16 peer protocol | | peer vectors | | second implementation | |

### 8. Acceptance for "reference implementation ready"

All of these, reported by tier, with the version of each part named:

1. L2: every artefact and peer vector passes in Java, with the same expected result as the Python runner.
2. L4: S01 to S20 pass on real nodes (Core first; pack scenarios as the packs land), with equivalent traces.
3. L5: the same scenarios pass with one Python reference actor replacing a DX Node in each role in turn (CM, fiduciary, processor). Three runs per scenario at minimum.
4. L3/L6: every case in section 6 gives its expected result.
5. Role-lock negatives all refuse at the right enforcement point (caller side and receiver side tested separately).
6. Audit bundles exported by the nodes pass `conformance/verify.py` offline.
7. Test mode proven: real keys and a production-flagged registry are refused.
8. L7: a second reader has challenged the trust assumptions and the severity of T3, T7 and T10 (threat model), findings logged.
9. Known limits (one process per database, per-process ordering and breaker state, no streaming, whole async package in memory) are stated in the node README.

Not claimed: scale, throughput, regulatory approval, or that any run proves data was erased. If the Board publishes its interoperability standard, the withdrawal clause applies and this plan is re-based on it.

### 9. Order of work

| Step | Who | Output |
|---|---|---|
| 1 | Node team | Spike answers (`DX-NODE-SPIKES.md`) |
| 2 | Me | Trace schema, comparison rule, test registry, ROL and REG requirements and vectors |
| 3 | Node team | Phase 1 changes with L1 tests; Java runner over the vectors (L2) |
| 4 | Me | Verify L1 and L2 results by reading and re-running; report per check |
| 5 | Joint | Docker compose test network (in this repo): DF, DP and CM nodes, registry service, application stubs |
| 6 | Me | Adapter in `simulator/`; first run S01 on real nodes |
| 7 | Joint | Extend to S04, S05, role-lock negatives; start mixed runs (L5) |
| 8 | Joint | Faults (L6), then the remaining scenarios by pack |
| 9 | Outside reader | L7 review |

### 10. Decisions (27 Nov 2026)

1. **The test kit lives in this repo** (`conformance/`, `simulator/`, plus the application stubs, the compose file and the **test registry**, a static signed snapshot with its test trust root and a generator script, at `conformance/registry/`; local and test use only, never a production trust anchor). The node repo holds only the node and its own unit tests.
2. **Application stubs are Python**, like the existing reference actors.
3. **No CI for now.** Layers L1 and L2 are run by hand by the node team and re-run by me when I verify. L4 and up run on demand.
4. **v0.1 contains** the whitepaper, the system design, the specification, the simulator and the reference implementation. So the adapter (section 4) and a DX Node that passes the Core scenarios are in scope for v0.1, not deferred.
5. **Second implementation.** The Python reference actors count as one for L5. An outside implementation would be stronger; the outside-reviewer step stays deferred by the author (GAPS R2).
6. **Still open:** how the Java runner reads the vectors (path, submodule or copy). With the kit in this repo, the simplest answer is a path to a checkout of this repo; confirm with the node team.


---

# Part C. Unit test specification

Draft 27 Nov 2026. Working note, not release text. Companion to Part A (what changes) and Part B (how the whole reference implementation is tested). This note covers layer L1 only: tests that live in `tsi-dx-node`, run with `mvn test`, need no network and no second node.

**Purpose.** Unit tests are the gate before conformance. When every test marked **Gate** below passes, we start layers L2 to L6 (vectors in Java, node pair, Simulator scenarios on real nodes). Conformance finds protocol disagreements; unit tests should already have removed ordinary defects, so a conformance failure points at the spec or the design and not at a typo.

**What unit tests do not show.** They show the node's own logic. They do not show that two nodes agree, that the Simulator's scenarios pass, or that any data was erased.

---

### 1. Rules for the tests

1. **No second node, no real clock, no real randomness where it matters.** A local or embedded Postgres is allowed (the node needs a database); put the setup in the build note. Time, key generation and the registry come from fixtures (section 2). Tests run in any order and in parallel.
2. **One behaviour per test.** The name says the behaviour: `registry_suspendedEntry_blocksNextCall`.
3. **Each test cites its requirement.** A comment or annotation carries the id (for example `DIR-005`, `SIG-004`) or the change (`C2`), so I can map tests to requirements.
4. **Negative first.** For every refusal there is a test that proves the refusal and a test that proves the allowed path still works.
5. **Nothing swallowed.** A failure path ends in a refusal, a stored failure event or a fail-closed state. Tests assert that, not only that no exception escaped.
6. **Vectors are read, not copied.** Tests that use shared vectors read them from `-Dconformance.dir=<checkout of dpdp-interop-spec>` and skip with an explicit "NOT-COVERED-YET" when the property is unset.
7. **Reporting.** Each test result maps to PASS, FAIL or NOT-COVERED-YET (a skipped or unwritten test). Never an overall "compliant" figure.

### 2. The mock registry (test fixture)

A Java test fixture, `MockRegistry`, in the node's test sources. It is not the conformance test registry. The conformance registry (`conformance/registry/` in the spec repo) is a static signed file for node-pair and scenario runs. The mock builds registries in memory with full control, so unit tests can reach states a static file cannot.

#### 2.1 What it provides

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

#### 2.2 Standard worlds

Pre-built registries so tests stay short.

| World | Entries |
|---|---|
| `W1` minimal | one CM (`cm-a`), one DF (`df-1`, `intermediary_cm_id: cm-b`), one CM (`cm-b`), one DP (`dp-1`) all `ACTIVE`, profile version `1` |
| `W2` two CMs one DF | `W1` plus `cm-c` ACTIVE; `df-1` still uses `cm-b` |
| `W3` suspended CM | `W1` with `cm-a` `SUSPENDED` |
| `W4` retired CM | `W1` with `cm-a` `RETIRED` and `successor_cm_id: cm-c` |
| `W5` wrong role claims | `W1` plus a node whose registry role is DP but whose test client claims CM |

#### 2.3 What the mock must not do

- It must not use production keys, hostnames or a production-flagged registry.
- It must not be shipped in the node's runtime artefact (test scope only).
- It does not replace the conformance registry; a node that passes with the mock still has to pass against the conformance registry in L3.

### 3. Unit tests by change

Test ids are `UT-<area>-<nn>`. **Gate** means required before conformance starts. Others are expected but may follow.

#### C1. Registry client (`UT-REG`)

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

#### C2. Node role and role lock (`UT-ROL`)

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

#### C3. Profile loader and channel reconcile (`UT-PRO`)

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

#### C4. Artefact layer (`UT-ART`)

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

#### C5, C7. Inbound delivery and response schema (`UT-INB`, `UT-RSP`)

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

#### C6, C8, C9, C10, C14. Reliability and hand-off (`UT-REL`)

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
| UT-REL-12 | Handlers idempotent by business id | Double delivery of `request_id`, `erasure_request_id`, `artefact_id` has one effect | Not Gate for the node (approved 28 Nov 2026). The handlers belong to the application, not the node. The test moves to the reference application and demo (GAPS A17) |

#### C11, C12, C13. Identity keys, audit and test mode, transport (`UT-KEY`, `UT-AUD`, `UT-TLS`)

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

#### C15, C16. Artefact contract and peer protocol (`UT-PRT`)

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

#### Peer authentication regression (`UT-PAU`)

Existing behaviour that must still hold, since the signature scheme is unchanged.

| Id | Test | Expect | Gate |
|---|---|---|---|
| UT-PAU-01 | Valid signature accepted | Canonical string unchanged | Gate |
| UT-PAU-02 | Tampered body, function, target or timestamp rejected | 401 | Gate |
| UT-PAU-03 | Clock window of plus or minus 5 minutes | Outside refused (controlled clock) | Gate |
| UT-PAU-04 | Request id single use | Second use refused | Gate |
| UT-PAU-05 | Target must be this node | Wrong target refused | Gate |
| UT-PAU-06 | `sender_node_id` in the body must equal the signer | Mismatch refused | Gate |

### 4. Negative scenarios (from the design, section 9)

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

### 5. Gate to start conformance

All of these, reported as PASS / FAIL / NOT-COVERED-YET:

1. Every test marked **Gate** passes. NOT-COVERED-YET on a Gate test blocks the gate, except where the test depends on a spec-side deliverable that does not exist yet (the trace schema for UT-AUD-01); those are listed with the missing item.
2. `UT-ART-12` passes against the current `conformance/vectors/` checkout, so the Java artefact layer agrees with the Python reference on every shared vector.
3. All seven negative scenarios in section 4 pass.
4. `UT-PRT-05` to `UT-PRT-07` pass, so the signature decision (no `DPDP-*` headers; `DX-P2P-SIG-V1` unchanged) is proven in code.
5. The existing `examples/scripts/run-all.sh` runs green against the new registry flow. This is a regression check, not a unit test.
6. The node team sends the test report (list of tests with the result), the commit id, and the vectors checkout commit id. I re-run it and read the diff before conformance starts.

Not part of the gate: throughput, scale, mTLS in a real network (L6), and anything that needs a second node (L3).

### 6. What I supply from the spec repo for these tests

| Item | When |
|---|---|
| Shared artefact and peer vectors | Already in `conformance/vectors/` |
| Trace schema (for UT-AUD-01) | Before Phase 2 |
| Envelope schema (for UT-PRT-04) | Before Phase 1 exit |
| Error mapping table and `ERR_ROLE_NOT_PERMITTED` (for UT-PRT-08) | Before Phase 1 exit |
| Registry snapshot field list (`valid_until`, `seq`, `environment`, `nodes[]`), so the mock and the node agree | **Done, draft 0.1**: `prep/REGISTRY-SNAPSHOT-FIELDS.md` (Part D of the handoff pack). Confirm the open points in its section 7 |
| Conformance test registry (`conformance/registry/`), for L3 onward | After unit-test gate |

Until the schemas exist, the node team builds against the fields stated in `DX-NODE-CHANGES.md` and the tests are marked NOT-COVERED-YET, not invented.


---

# Part D. Registry snapshot field list

Draft 27 Nov 2026. Working note, not yet normative. Written so that the DX Node team and the mock registry (`prep/DX-NODE-UNIT-TESTS.md`) agree on one shape from the start. The normative text (DIR-006 and a schema) follows once the node team has tried it.

**Relationship to what exists.** DIR-006 and `schemas/registry-snapshot.schema.json` define a snapshot for the REST binding: a compact JWS (`typ` `dpdp-registry+jwt`) with `iss`, `iat` and `entries[]` of Consent Managers (`cm_id`, `domain`, `status`, optional `successor_cm_id`, `jwks_uri`). That stays as it is. The node binding needs more: fiduciary and processor nodes, node keys, a short validity and a sequence number. This draft adds **optional** top-level fields and a `nodes[]` array. A REST-only verifier ignores them; a snapshot for the node binding carries both `entries[]` and `nodes[]`, and the two must agree for every CM.

### 1. The signed object

Compact JWS. Header: `typ` = `dpdp-registry+jwt`, `alg` = `EdDSA` or `ES256` (RS256 refused), `kid` = the signer's key id. The signer is the registry operator, and its key is pinned by the verifier out of band (DIR-006). Phase 1: a single signer, a static file.

### 2. Payload (top level)

| Field | Type | Req | Meaning |
|---|---|---|---|
| `iss` | https URL | yes | Registry operator (as today) |
| `iat` | NumericDate | yes | Time of issue (as today) |
| `valid_until` | NumericDate | yes for node binding | End of validity. Must be later than `iat`. Hard cap: `valid_until - iat` at most 24 hours (DIR-006's age limit); recommended 1 to 6 hours |
| `seq` | integer, at least 1 | yes for node binding | Strictly increasing per signer. A verifier refuses a snapshot whose `seq` is not greater than the one it holds |
| `environment` | `"test"` or `"production"` | yes for node binding | A node in test mode refuses a `production` snapshot at start; a production node refuses a `test` one |
| `entries[]` | as today | yes | CM entries for the REST binding |
| `nodes[]` | array, section 3 | yes for node binding | Every participant node |

### 3. `nodes[]` entry

| Field | Type | Req | Meaning |
|---|---|---|---|
| `node_id` | string | yes | Unique in the snapshot. The identity used by the node's peer signature (`X-DX-NODE-ID`) |
| `role` | `CM`, `DF`, `DP` | yes | The registry's role is the only one trusted (D5) |
| `fqdn` | DNS name | yes | Host (host only, no port or path) where the node's peer endpoint is served. The scheme is https by default; http is allowed only in test mode on the test network |
| `status` | `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED` | yes | As DIR-004 and CON-005 |
| `transport_public_key` | JWK | yes | Verifies the node's per-message signature (`DX-P2P-SIG-V1`). See open point 1 |
| `artefact_jwks` | JWKS | yes for CM, DF, DP | Keys that verify the JWS artefacts this node signs. Retired keys stay listed with their validity (SIG-005); a compromised key is marked (SEC-004) |
| `profile_versions` | array of strings | yes | Profile versions the node supports, for example `["1"]` |
| `cm_id` | string | role CM | Same value as the matching `entries[]` item |
| `domain` | DNS name | role CM | The handle domain, same as the matching `entries[]` item |
| `intermediary_cm_id` | string | role DF, **required** | The `cm_id` of the fiduciary's own CM (CM-B). A fiduciary calls no other CM. There is no "absent means direct" case in the node binding |
| `declared_processors` | array of `node_id` | role DF, optional | Processors the fiduciary uses; the relationship rule `caller in owner.declared_processors` reads this |
| `successor_cm_id` | string | optional | As CON-005. Not allowed on an `ACTIVE` node |
| `jwks_uri` | https URL | required when `RETIRED` | As CON-002 |

No other fields. A node entry carries no personal data, no endpoints beyond `fqdn`, and no extension list (DIR-008 keeps extensions in the directory entry).

### 4. Rules a verifier applies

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
- **Status at request time.** Check status in the cached snapshot on every call (DIR-005). A status change is seen after the next refresh.
- **Fall-back.** An `ACTIVE` or `RETIRING` node is served. A `RETIRED` node routes to its successor (at most three hops, CON-005). `SUSPENDED`, `REVOKED` or absent: refuse with `ERR_CM_NOT_REGISTERED`.

### 5. Example (shortened)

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

`intermediary_cm_id` here uses the CM's `cm_id` (as DIR-007 does), not its `node_id`; the verifier resolves it to the CM node through `nodes[]`.

### 6. Mapping to the mock registry (unit tests)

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

### 7. Decisions (confirmed 27 Nov 2026) and what follows

1. **Transport key type: confirmed, EC P-256.** `DX-P2P-SIG-V1` today signs with SHA-256 and RSA or ECDSA. It has no Ed25519 path. To keep `PeerAuth` unchanged (decision 6), the node identity key should be **EC P-256 (or RSA)**, not Ed25519. Artefact keys are EdDSA or ES256 as the spec says. This narrows change C11: it is about publishing the existing node key in the registry and supporting ES256 artefact keys, not adding Ed25519 to the transport signature. C11 in the change spec now says so.
2. **Field names: confirmed.** `valid_until` and `seq` stay, matching the system design (6.4) and the mock registry. Snapshot freshness stays distinct from the `exp` claim of an individual JWS artefact.
3. **`fqdn` only: confirmed for phase 1.** For several nodes on one host in a local or Docker test network, give each node its own hostname (for example `cm-a.local`, `df-1.local`) on a standard container port, so no port or path field is needed. A port or path prefix would need a new field; add only if the node team needs it.
4. **Spec rollout: confirmed, after the node team's spikes (`DX-NODE-SPIKES.md`) and shape confirmation.** Then: update DIR-006, extend `registry-snapshot.schema.json` (additive), add examples and vectors, and add REG requirements.
