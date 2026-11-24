# Prep analysis: the DPDP **Interop Simulator & Verifier** (originally framed as a universal "interop node")

> **Naming decision (2026-11-24): the companion software is called the *Interop Simulator & Verifier* (short form: the Simulator & Verifier).** The sections below were written when it was framed as a production "node" with a plug-in interface; the **Decisions** section supersedes that framing. Read "node" below as the Simulator & Verifier's reusable core.

> **Status: thinking note, not normative.** Written 2026-11-24. Nothing in `spec/`, `schemas/`, `demo/` or `conformance/` was changed for this. Statutory points are our reading of the Gazette text (`prep/DPDP_Rules_2025_English_only.pdf`) and are **[LEGAL-REVIEW]**.

## The idea in one paragraph
Ship one open-source piece of software, the **node**, that every participant runs or embeds: consent managers (CMs), consent management systems / CMPs on the fiduciary side ("CMS"), and data processors. The node implements the wire protocol once (discovery, handle routing, PCA verification, hash-chained events, erasure and legal-hold receipts, relay attestation). Each participant connects its own system through a small, fixed **plug-in interface** (adapter). Pitch: write one adapter, speak the whole protocol, get interoperable (and easier to certify) for free.

"Node" is ambiguous. This note reads it as a **network node** (a protocol endpoint), not necessarily Node.js. Language is a separate decision (see Open questions).

## Decisions (2026-11-24, from the author)
1. "Node" means a **generic protocol node**, not Node.js. Language is open.
2. **Self-hosted only.** No hosted or shared service from us. This removes risks 5 and 9 below.
3. **No compliance promise.** The only claim is easier interoperability. Wording: "passes the interop conformance suite vX", never "compliant".
4. Name: **Interop Simulator & Verifier** (simulator mode plays counterparties; verifier mode checks real peers). Primary purpose: a **companion service that lets CMS vendors, processors and CMs test interoperability** with each other and with the spec. A production-grade runtime is a later, optional step.

Resulting shape: the self-hosted **Interop Simulator & Verifier** (an interop test harness) with two modes. *Simulator mode*: it plays the missing counterparties (CM-A, CM-B, fiduciary, processor) against the system under test, with fault injection (bad signature, chain gap, late or missing receipt, legal hold, pending erasure). *Observer (verifier) mode*: two real implementations talk to each other and the Verifier checks every message. Output: a per-requirement pass/fail report mapped to `requirements.json`. Reuses `conformance/verify.py`, the vectors and `demo/ref`. Remaining cautions: a pass is not a certification and the report must say so; test mode uses synthetic data and test keys only, so it cannot be pointed at real principals; versioned against spec releases.

## Where it fits in what we already have
| Existing piece | Role in the node idea |
|---|---|
| `spec/` + `openapi/` + `schemas/` | The contract the node implements. Unchanged: the node is an implementation, not a new spec. |
| `conformance/verify.py` + vectors | The node's test oracle. A node (or an adapter) is "good" if it passes these. |
| `demo/ref` (registry, 3 CMs, fiduciary, 2 processors) | A throwaway prototype of node behaviour. The node would be the hardened, packaged version, with the role-specific parts moved behind the plug-in interface. |
| `spec/TRACEABILITY.md` | Per-requirement status table. Could become the node's own coverage report. |
| `CM-REGISTRATION-NOTES.md` | Registration/certification context (Part A item 9) that limits what the node can claim. |

## Proposed shape

```
                  participant's own system (DB, CMP, CRM, ERP, queue...)
                                   |
                       +-----------v-----------+
                       |  Plug-in interface    |   <- the only thing a participant writes
                       |  (role adapters)      |
                       +-----------+-----------+
                                   |
        +--------------------------v--------------------------+
        |                    NODE CORE                        |
        |  discovery & directory client | handle resolver     |
        |  PCA sign/verify (JCS, EdDSA/ES256) | event chain   |
        |  erasure / legal-hold state machine | receipts      |
        |  relay attestation | retry, idempotency, audit log  |
        |  key custody hook (KMS/HSM) | TLS/mTLS             |
        +--------------------------+--------------------------+
                                   |
                         /dpdp/v1 wire protocol  <---->  other nodes
```

### Plug-in interface by role (sketch only)
| Role | Adapter must supply | Node core does for them |
|---|---|---|
| **CM (CM-A)** | principal identity + handle store, consent record store (7-year retention), principal UI hook, legal-hold decisions | PCA issuance, event chain, directory entry + JWKS, erasure orchestration, receipt verification |
| **CM as relay (CM-B)** | fiduciary connection/auth, delivery to fiduciary | handle resolution, forwarding, relay attestation (RLY-*) |
| **Fiduciary CMS/CMP** | "consent given/withdrawn/denied" callbacks, purpose catalogue, erasure executor | request construction, PCA verification, receipt handling, chain checks |
| **Processor** | "erase / hold / report pending" callbacks against its stores | directive verification, signed receipts, pending-erasure status |

Candidate adapter surface is small: `onConsentGranted`, `onConsentWithdrawn`, `onErasureDirective`, `onLegalHold`, `lookupPrincipal`, `signWith(keyRef)`, `persistEvent`, `emitAudit`. Everything else is core.

Delivery options for the plug-in boundary, in order of my preference:
1. **Sidecar with a local HTTP/gRPC adapter API** (language-neutral; the participant implements a few webhooks). Best fit for heterogeneous CMS/processor stacks.
2. **Embeddable library/SDK** per language, wrapping the same core. Better for fiduciaries who do not want another process.
3. **In-process plug-ins** (loaded modules). Fastest to write, locks us to one runtime. Avoid as the primary model.

## Why it is attractive
- Cuts the integration cost that kills standards: AA's lesson was that the spec alone did not give consistent behaviour; shared code and shared conformance tests did (see `AA-lessons.md`, provenance caveats apply).
- One audited implementation of the hard parts (JCS canonicalisation, signature verification, chain integrity, state machines) beats N divergent ones.
- Gives the conformance suite a natural home and a "compatible with node vX" label that smaller processors can adopt cheaply.
- Discovery gets simple: every node serves `/.well-known/dpdp-cm` (or processor/fiduciary equivalent) from the same code.

## Risks and tensions (the part to think hardest about)
1. **"Compliant" is the wrong claim.** Using the node makes a participant *protocol-interoperable*, not DPDP-compliant. Part A item 9 requires **independent certification** against standards and an assurance framework the **Board** will publish. A node cannot confer that, and marketing it as such is a legal and credibility risk. Position it as "implements the open interop profile; helps toward certification."
2. **Board standard may supersede us.** `spec/` already says it will be withdrawn in favour of official standards. The node must be built so the protocol layer is swappable (profile versioning), or it becomes stranded code.
3. **De facto monoculture.** One reference node used by everyone turns a bug or a vulnerability into a systemic failure, and quietly makes the code, not the spec, the standard. Mitigation: keep the spec and conformance suite authoritative, encourage at least one independent implementation, and publish the node as *a* reference, not *the* implementation.
4. **Data-blindness and key custody.** Part B item 2 requires that shared content is not readable by the CM. The node must be structurally unable to see personal-data contents (opaque references only, as in spec §3.3), and signing keys must stay in the participant's KMS/HSM, never in a shared or hosted service.
5. **Hosting model matters legally.** A node *run by the participant* is part of that participant. A **hosted shared node** operated by a third party for many CMs could look like sub-contracting (Part B item 6) or put a new party into the trust path. Default to self-hosted; treat managed hosting as a separate legal question.
6. **Fiduciary and processor accountability does not move.** The Act keeps the fiduciary responsible for its processors. The node can verify and record, but the erasure *executor* adapter is the participant's code; a node that reports "erased" on an adapter's say-so proves nothing. Receipts must be honest about being attestations by the participant (see lesson on pending/failed states, RLY gaps 1 and 6).
7. **Adapter quality is the new weak point.** Interop then depends on thousands of hand-written adapters. Needs an adapter conformance kit (contract tests the adapter must pass) and a clear "unverified adapter" signal in receipts.
8. **Discovery is not solved by software.** Until the Board publishes a machine-readable registry, the node leans on a signed snapshot (DIR-002/006). Who signs and operates that snapshot is a governance question, not a coding one.
9. **Scope creep toward a hub.** Federated, no central hub in the message path is a deliberate property (§3.1). Any "node network" feature (shared relay, hosted directory) must not reintroduce one.
10. **Statutory fit.** The Rules model is one CM platform with fiduciaries on it (Part B item 1). Cross-CM relay is our extension. A node that makes relay the default pushes the extension into the foreground. Keep single-CM operation a first-class, simple mode.

## Do we even need a node? Alternatives
| Option | Pros | Cons |
|---|---|---|
| Spec + conformance suite only (today) | Vendor-neutral, no code ownership | Slow adoption; everyone re-implements crypto and state machines |
| **Library/SDK per language** (core as a library) | Low friction, no extra process, easy to certify | Multiple language ports to maintain |
| **Sidecar node + adapter API** | One core, language-neutral, strong isolation of keys | Extra deployment; adapter API is a new interface to stabilise |
| Hosted shared node (SaaS) | Fastest onboarding | Legal risk (items 4, 5), hub risk, trust problem. **Not recommended.** |

My recommendation: **core library + thin sidecar wrapper + adapter contract tests**, built from `demo/ref` and validated by `conformance/`. Do not build a hosted network.

## Suggested phasing (if we ever act on it)
1. **Extract the core** from `demo/ref` behind an explicit adapter interface; no new protocol behaviour. Exit test: demo and `conformance/run.py` still pass.
2. **Define the adapter API** (OpenAPI for the webhook form) and an adapter conformance suite. Publish as a *draft* alongside, not inside, `spec/`.
3. **Role packs**: processor first (smallest surface, largest population, easiest win), then fiduciary CMS, then CM.
4. **Hardening gate** before any claim of production use: TLS/mTLS (SEC-001 not exercised today), KMS/HSM key hooks, CI actually run on GitHub (never run yet), independent security review.
5. **Positioning doc**: what the node does and does not certify, written before the README promises anything.

## Role-coverage check (2026-11-24)
Question: the spec started as CM interoperability; the Simulator & Verifier would also serve fiduciary (incl. CMS products) and processor. How much of each role is already testable? Method: each of the 48 requirements in `tools/traceability.json` assigned to one primary role (my judgment; several span roles) and classed by its current `test` entry. **V** = offline verifier vector in `conformance/`; **S** = schema or example only (`tools/validate.py`, `examples/`); **D** = demo step only (no automated assertion in `conformance/`); **none** = no test listed.

| Role | Reqs | V | S | D | none |
|---|---|---|---|---|---|
| CM-A (principal's CM) | 13 | 1 | 6 | 4 | 2 |
| CM-B (relay / fiduciary's CM) | 8 | 1 | 1 | 2 | 4 |
| Data Fiduciary | 12 | 1 | 6 | 1 | 4 |
| Data Processor | 3 | 2 | 1 | 0 | 0 |
| Cross-cutting (security, privacy, data-blindness) | 12 | 1 | 4 | 0 | 7 |

**Correction (found while drafting the whitepaper).** The table counts only what `tools/traceability.json` lists in each `test` field. `demo/run_demo.py` in fact asserts more behaviour than that file records: replay rejection (SEC-002), suspended-CM rejection at request time (DIR-005), anti-enumeration (SEC-003), unregistered CM, PII-in-payload (BLD-001), unreachable processor yielding an INCOMPLETE receipt plus escalation (FAN-003), and the receipt chain (RCP-003). So "untested" below should read "not asserted as a portable test". The real gap is that these behaviours are asserted only against the bundled `demo/ref` implementation; nothing lets a third party point the same checks at its own implementation. That is what the Simulator & Verifier adds. The traceability `test` fields should also be updated to cite the demo steps (not done; spec files were not to be changed).

**Findings**
1. **Yes, the extension is already in the spec.** Fiduciary (FLO, ERQ, HLD, RCP, FAN-001/003/004/006/008) and processor (FAN-002/005/007) requirements exist, and `demo/ref` has a fiduciary and two processors. The Simulator & Verifier surfaces roles the spec already defines; it does not add new ones.
2. **Existing conformance is offline and artefact-level.** `conformance/verify.py` checks signed objects (PCA, event chain, receipt chain, acks, relay attestations). It does not exercise a live endpoint. Behaviour is asserted only in `demo/run_demo.py` against the bundled reference implementation (see Correction above), and that is exactly the gap simulator mode must fill: the same checks, pointed at someone else's implementation.
3. **Processor role has the best coverage but only for artefacts.** All three processor requirements are covered at artefact level (ack signing, `iss`, bad-ack vector). Not available as a portable test: the fiduciary side of the processor relationship (FAN-001 propagation, FAN-003 retry/backoff and no `COMPLETED_FULL` on unreachable processor; both run in the demo only), FAN-004 push delivery (demo only), and pull-queue authentication/scoping (FAN-006/008 are schema examples, not behaviour). A processor product could pass every vector and still fail a real fiduciary.
4. **CM-B and cross-cutting are the thinnest.** Not available as a portable test (several are exercised in the demo, see Correction): DIR-001/002/005 (resolution, registry status, reject suspended CM), SEC-002/003 (replay, anti-enumeration). Not exercised even in the demo: SEC-001 (mTLS), SIG-004 (freshness/clock skew), BLD-002/003 (no inspection of personal data). These are behavioural and need a live counterparty or fault injection.
5. **CM-A gaps:** PRI-001 (single handle across fiduciaries) and SIG-005 (key retirement keeps old keys published) have no test; DIR-007 and FLO-002/003/004 run only in the demo.
6. **Fiduciary gaps:** HLD-001 (purge of non-exempt data) and SIG-006 (audit persistence) are about internal state and cannot be proven from the wire. See limits below.
7. **"CMS product" has no section of its own.** The spec defines the fiduciary as a legal role. A CMS vendor builds one slice of it (consent capture, purpose catalogue, erasure executor). Treat a CMS as "an implementation of the fiduciary role" and publish which fiduciary requirements a CMS alone can satisfy.

**Limits that no simulator can remove**
- Internal-state requirements (HLD-001, SIG-006, BLD-002, parts of PRI-004) can only be checked by what the participant reports on the wire. The report must label them "not verifiable externally", not "pass".
- A pass on wire behaviour says nothing about whether data was actually erased.

**Implication for scope and phasing**
- Build the **processor** scenarios first, but include the fiduciary-to-processor behaviours (FAN-001/003/004/006/008), not just ack verification. The Simulator plays the fiduciary against a processor under test, and plays a processor against a fiduciary under test.
- Next: **CM-B / relay** behaviours (DIR-001/002/005, RLY-001), where untested count is highest relative to size.
- Add a **behavioural scenario catalogue** alongside the vector set (fault injection: late/missing/bad-signature ack, unreachable processor, suspended CM, replayed request, stale timestamp).
- Report each requirement with one of: PASS, FAIL, NOT-TESTABLE-EXTERNALLY, NOT-COVERED-YET. Never show an overall "compliant" or single score.
- Caveat: the role assignment is a judgment call; re-derive it from the spec text before using these numbers anywhere public. `tools/traceability.json` has 48 entries, while `prep/NOTES.md` still says 45 requirement IDs.

## Open questions for the author
1. ~~Node.js or generic protocol node?~~ Resolved: generic (see Decisions). Language still open; the demo and verifier are Python.
1b. How do we describe a CMS product: as an implementation of the fiduciary role, with a published list of the fiduciary requirements a CMS alone can meet? (See Role-coverage check, finding 7.)
2. Is the target audience first processors (cheap adoption) or CMs (the regulated, certified role)?
3. Do we want the node inside this repo, or a separate repo so the spec stays code-neutral (licence split: spec CC-BY-4.0, code Apache-2.0)?
4. Who would govern the node and the registry snapshot signer, given the vendor-neutral goal?
5. Do we wait for the Board's interoperability standard before committing to a code base? Rule 4 takes effect 13 Nov 2026 (already passed on today's date); Rules 3, 5-16 on 13 May 2027.
6. Does a legal review of the hosting model (risk 5) come before or after any prototype?

## Bottom line
(Superseded in part by the Decisions section: self-hosted Interop Simulator & Verifier for interop testing, no compliance claim.)

The idea is sound as a **distribution mechanism for the existing spec** (shared core, small adapter interface, conformance tests as the gate). It is unsound if sold as "plug in and be compliant", or if it becomes a hosted shared service. Frame it as an open reference node plus adapter kit, keep keys and data-blindness inside the participant, keep the spec authoritative, and keep the protocol layer swappable for when the Board's standard lands.
