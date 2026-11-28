# DX Node change specification (for `tsi-dx-node`)

Draft 27 Nov 2026. Working note, not release text.

## What we are trying to achieve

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

**Who reads this and why it matters.** The audience includes government bodies that want compliance done simply. The reference implementation is the step where they see the idea working. A node that passes the vectors and reproduces the Simulator's scenarios is the proof; a node that only looks right is not. See `prep/DX-NODE-TEST-PLAN.md` for how it will be tested.

**What the node must not do.** It never judges whether a consent is valid or whether data may be processed; that stays with the receiving application (SD 13). A passing run says the protocol behaved as specified. It does not say data was actually erased, and it does not certify compliance with the Act.

**Where to read more.** `docs/WHITEPAPER.md` for the idea, `docs/SYSTEM-DESIGN.md` for the design (§6 and §8 are the technical basis of this note), `simulator/README.md` for what the scenarios show, `prep/GAPS.md` section A for the gap register this note answers.

---

**How this is used.** You make the changes in `tsi-dx-node`; I verify each one against the acceptance checks below, by reading the code and running the tests or scripts. A change is done when every check for it passes and I can point to the file and test that shows it.

**Source of truth.** Behaviour comes from `docs/SYSTEM-DESIGN.md` §6 and §8 (capabilities C1 to C16), the requirement identifiers in `spec/`, and the vectors in `conformance/`. Baseline is DX Node v0.3.0. The baseline column below comes from its **documentation, not its source**; spike results replace it (see Part 1). Test approach: `prep/DX-NODE-TEST-PLAN.md`. Cross-references: `prep/GAPS.md` section A (A1 to A18) and G2 (S1 to S8).

**Principle that bounds every change.** The spec defines compatibility, not DX Node. Each change must show behaviour that a native implementation could also show, and must pass the shared vectors. The node never judges consent (SD §13).

---

## Part 1. Read-only spikes (do these first; no code changes)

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

## Part 2. Changes

Each item: **Change**, **Why** (design reference), **Acceptance checks** (what I will verify), **Depends on**. Phase follows GAPS G5.

### Phase 1: registry, role, artefacts, data leg

#### C1. Registry client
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

#### C2. Node role and role lock
- **Change.** A role (CM, DF, DP) chosen at initialisation, immutable, asserted by the registry. Enforce at four points: contract create, invitation accept, send (caller) and receive (receiver). A CM node also applies the no-PII guard to every contract it hosts or receives.
- **Why.** D5, SD 6.5, BLD-001/002/003.
- **Acceptance.**
  1. Role cannot be changed after init (API and database).
  2. Peer role is taken from the registry, never from the sender's claim; a claim that disagrees is refused.
  3. Negative scenarios all fail with `ERR_ROLE_NOT_PERMITTED`: CM creates a data contract; fiduciary calls CM-A; processor calls a CM; node asserts a role not in the registry; off-profile schema on a CM contract.
  4. Fiduciary to fiduciary allowed only under a live share artefact (SHR-002; pack, may be stubbed in phase 1 with a refusal).
  5. Test for each of the four enforcement points separately.
- **Depends on.** C1.

#### C3. Profile loader and channel reconcile loop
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

#### C4. Artefact layer
- **Change.** One audited library for JCS (RFC 8785), JWS sign and verify (EdDSA, ES256; **RS256 refused**), chain and receipt verification. Keys held in the node; callers sign by key reference.
- **Why.** SD 6.12, SD 8, SIG-001 to SIG-005.
- **Acceptance.**
  1. Passes every vector in `conformance/` for JCS, ES256 and float cases when run from Java (a runner or test class that loads the shared vector files).
  2. RS256 and `alg: none` are refused.
  3. A signed artefact in `artefacts[]` survives L1/L2 and delivery unchanged (S3).
  4. Sign by key reference: no private key material leaves the node API.
  5. Skew over 300 s and a replayed `jti` are rejected (SIG-004); a retired key stays published at least 24 h (SIG-005).
- **Depends on.** S3, S4.

#### C5. Inbound delivery to the application
- **Change.** Client API `collect` (cursor and acknowledge) plus an application webhook for async arrivals.
- **Why.** SD 8.
- **Acceptance.**
  1. An async arrival reaches the application without polling the console API.
  2. `collect` with a cursor returns each arrival once after acknowledge; a crash before acknowledge redelivers.
  3. Webhook failure does not lose the arrival.
- **Depends on.** S1.

#### C7. Response schema on sync contracts
- **Change.** Validate replies against a declared response schema (L1 on replies).
- **Acceptance.** A reply outside the schema is rejected with a mapped error; a valid signed reply passes unchanged. Depends on S3.

### Phase 2: reliability and consent paths

#### C6. Configurable async retry
- **Change.** Attempts, schedule and resend of Failed items configurable per contract.
- **Why.** FAN-003, hours-long outages.
- **Acceptance.** Config of attempts and schedule is honoured; a Failed item can be resent; a final failure is a visible event with attempt count, never silent (SD 6.9). Existing default (five attempts, about 43 minutes) unchanged when unconfigured.

#### C8. Circuit breaker per (partner, service)
- **Acceptance.** A failing service on a partner does not open the breaker for that partner's other services; state visible in the console.

#### C9. Deadline and trace propagation
- **Change.** Deadline and trace carried across nested calls in the node wire body (not the DPDP envelope, not `DPDP-*` headers); nested sync calls share one budget.
- **Acceptance.** A relay that acknowledges quickly and forwards on its own clock does not exceed the caller's deadline; trace id is the same across all hops in the audit log.
- **Depends on.** S2.

#### C10. Responder-hop authentication
- **Change.** Shared secret or mTLS between node and the application's responder URL.
- **Acceptance.** Unauthenticated call to the responder URL is refused; documented in the node README.

#### C11. Identity key types
- **Change.** The node **transport identity key is EC P-256**, published as `transport_public_key` in the registry entry (Part D). `DX-P2P-SIG-V1` and `PeerAuth` stay unchanged (it already signs with SHA-256 and ECDSA). **Artefact keys** (the keys that sign JWS) are EdDSA (Ed25519) or ES256, held by the artefact layer (C4), and published as `artefact_jwks`. The two key families stay separate (SD 6.4).
- **Acceptance.** Node generates an EC P-256 transport key and publishes it in the registry-entry shape; an artefact key of each allowed type can be generated and published in the JWKS. No Ed25519 path is added to `PeerAuth`. Existing RSA transport keys are not used by the profile, so no migration is needed (clean break from 0.3). Depends on S4.

#### C12. Audit stream and test mode
- **Change.** Export audit and transfer logs in the Simulator's trace format. Test mode is a node setting: synthetic keys only, visible banner, refusal to start against a production-flagged registry.
- **Why.** SD 6.13; the same scenario runs on simulated and real nodes and the traces are compared.
- **Acceptance.**
  1. Export validates against the trace schema used in `simulator/`.
  2. Test mode refuses a production-flagged registry at start.
  3. Banner is shown in console and export.
  4. For one scenario, the real-node trace and the simulated trace compare as equivalent (Phase 3 exit).

### Phase 4: hardening and continuity

#### C13. mTLS at the connector; keys encrypted at rest
- **Certificates (decided 27 Nov 2026): self-signed for now, a CA later.** The existing console CSR and certificate flow (`PKIUtil`, `node_certificates`) is **kept** and reworked: EC P-256 instead of RSA; a self-signed certificate can be generated in the node, and the CSR path stays for a later CA; the certificate carries the SAN (a CM: exactly one `urn:dpdp:cm:<cm_id>` URI, plus a DNS SAN for its `fqdn`; DF and DP: a DNS SAN for the `fqdn`). The TLS certificate's public key equals the registry's `transport_public_key`. The connector requests client certificates. With self-signed certificates the **registry is the trust anchor**: a peer's certificate is accepted only if its public key equals the `transport_public_key` of the matching `ACTIVE` registry entry (and, for a CM, its SAN `cm_id` equals the entry's `cm_id`); no chain or trust store is needed. A trust-manager setting selects the mode: pin to the registry (now) or chain validation plus pin (later, with a CA). Nothing in Phases 1 to 3 depends on this. We do not need to supply a test CA.
- **Acceptance.** TLS 1.2 or later with mutual authentication (SEC-001); a certificate with exactly one `urn:dpdp:cm:<cm_id>` SAN matching an `ACTIVE` entry is accepted and others are refused (SEC-006); identity keys are not stored as plain PEM; a KMS hook point exists.

#### C14. Receiver-side idempotency for sync calls
- **Acceptance.** Same sender plus key within the window returns the first result without re-running the handler. Applications are still idempotent by business id (SD 6.9), so this is belt and braces.

#### C15 (Phase 1). Replace CEF with `DPDP-ARTEFACTS`
- **Change.** Remove `CEF-EVENTS` and its provisioning (its `sync()` pattern is reused by C3). Add the `DPDP-ARTEFACTS` contract carrying the spec's JWS unchanged. Data-leg messages carry an opaque `subject_ref`/`subject_token`, never the handle. **No bridge, no CEF-to-spec mapping, no `deadline_at` decision**: nothing needs to upgrade from 0.3, so the CEF surface is retired (console screen, example script and CEF guides replaced by artefact versions; the CHANGELOG records the removal).
- **Why.** D6, A14, A15.
- **Acceptance.**
  1. Data-leg messages carry the opaque subject reference; a handle on the data leg is refused.
  2. No CEF code path remains (grep and a test that a CEF document is refused).
  3. The artefact script replaces `07-consent-exchange.sh` and `run-all.sh` is green against the new flow.

#### C16. Peer protocol document with vectors
- **Acceptance.** A document in the DX Node repo (or here) states the node-to-node protocol: envelope (`dpdp`, `service`, `message_id`, `correlation_id`, `artefacts`, `body`), data message (`dpdp_ref`, `payload`), the rule that the node binding carries **no `DPDP-*` headers** (service and pack come from the signed envelope, sequence from the JWS; the REST binding keeps `DPDP-Seq` and `DPDP-Extension`), error mapping. Vectors accompany it. A second implementation could be written from it alone.

---

## Part 3. Cross-cutting checks

| Check | Pass condition |
|---|---|
| No personal data through a CM | A test asserts a CM node holds zero personal-data content fields (G1.10). |
| Handle confinement | The data leg never carries the handle (D6, SEC-005). |
| Error mapping | `ERR_ROLE_NOT_PERMITTED` and the node-to-REST mapping table implemented (SD 6.10; needs the spec side, G1.7). |
| Idempotency | Handlers keyed by `request_id`, `erasure_request_id`, `artefact_id`, event sequence; a double delivery is harmless (A17). |
| Reuse unchanged | Partner registry model, signed messages, both lanes, receiver-authored contracts, L1 and L2, audit, retention and console still pass the existing `examples/scripts/run-all.sh`. |
| Known limits | One process per database, per-process ordering and breaker state, no streaming, whole async package in memory: fix or state in the node README (A18). |
| Release | Tag a named version containing A1 to A15; update the node README and CHANGELOG (A16). |

## Part 4. Suggested order and exit tests

| Phase | Items | Exit test I will run |
|---|---|---|
| 0 | Part 1 spikes | `prep/DX-NODE-SPIKES.md` complete; no fatal mismatch in S1, S3, S5 |
| 1 | C1 to C5, C7, C15 | Processor-down, legal-hold and role-lock negative scenarios pass on real nodes; CEF and bootstrap functions gone |
| 2 | C6, C8 to C12 | Full consent-to-erasure run; a CM added with no fiduciary change |
| 3 | Simulator on real nodes | Same scenario, simulated and real, equivalent traces |
| 4 | C13, C14, C16 | `conformance/` report by tier; independent review can start |

## Part 5. Decisions and what is still open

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

## How I will verify

For each item: read the change in the diff, run the node's tests and `examples/scripts/run-all.sh`, run the shared vectors against the Java artefact layer, and run the negative scenarios listed above. I will report PASS, FAIL or NOT-COVERED-YET per check, never an overall "compliant" result, and note anything checked by reading only.
