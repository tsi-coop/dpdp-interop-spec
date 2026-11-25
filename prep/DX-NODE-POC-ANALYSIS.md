# Thinking note: TSI DX Node as the implementation PoC substrate

> **Status: thinking note, not normative.** Written 2026-11-25. Nothing in `spec/`, `schemas/`, `demo/` or `conformance/` was changed. Based on a read of `../tsi-dx-node` at v0.3.0 (README, `docs/design/architecture.md`, CEF spec, consent-and-erasure guide, CEF-to-CMS mapping, roadmap, changelog) and not on running it. Statutory points are **[LEGAL-REVIEW]**. Supersedes the "extract a node from `demo/ref`" idea in `NODE-SOFTWARE-ANALYSIS.md` for the PoC question only; the Simulator & Verifier decisions there stand.

> **Update 2026-11-25:** the author has since decided: data leg defined in the spec; DX Node real-time (sync) API as the only transport; spec woven around DX Node; DX Node made vendor neutral; role lock; `principal_id` replaced by an opaque id. See `DX-NODE-INTEROP-DESIGN.md`, which supersedes sections 7 to 9 here.

## 1. The question
The Scenario Builder shows stakeholders how consent and data flow. For a **running implementation PoC**, should we build on TSI DX Node, hooked up to a registry of Consent Managers, fiduciary CMS and processors, so consent and data can be shown flowing through a real network?

## 2. Short answer
**Yes, as the substrate, in phases. No, not as a drop-in.**

DX Node already provides the hard, boring half of a participant: node identity, signed and replay-protected node-to-node messages, reliable delivery, an audit trail on both ends, receiver-authored data contracts with PII governance, and a consent channel. It lacks the half that makes this spec what it is: the Consent Manager role (handles, PCA issuance, hash-chained events, consent store), registry-driven trust, and the spec's signed-artefact vocabulary. That half is new work either way. The value of DX Node is that it turns the PoC into "add a profile and a registry client to a working P2P node" instead of "build five servers".

It also covers something the spec deliberately does not: the **data leg** between fiduciary and processor. That is what lets the PoC show "consent *and* data flow", which `demo/ref` cannot.

## 3. What DX Node gives us (and where it maps)

| DX Node feature (as documented) | Spec need | Fit |
|---|---|---|
| Per-message signature over method, target, timestamp, request id and body hash; 5-minute freshness; request-id replay cache; target binding | SEC-002 replay, SIG-004 freshness, authenticated peers | **Good.** Different headers and algorithms (RSA or ECDSA) from the spec's, but the same guarantees. Needs a mapping note, not a redesign. |
| Partner registry with handshake (invite, accept, terminate, suspend); only Active partners may exchange | Directory trust, DIR-005 (reject suspended CM at request time) | **Right shape, wrong source.** Trust is bilateral and manual today. That is exactly the N×N onboarding AA suffered. See section 5. |
| Two lanes: async push with retry, ordering and sequence numbers; sync request/response with nonce, timeout, circuit breaker | Consent decision callbacks and erasure directives (async); handle resolution and acks (sync) | **Good.** The spec's REST calls map onto the two lanes. |
| Receiver-authored data contracts, L1 schema check, L2 anonymisation, enforced at both ends | Data-blindness, BLD-001 (PII guard); and the data leg the spec does not cover | **Good, and additive.** |
| Built-in `CEF-EVENTS` contract: consent granted or withdrawn, erasure requested and confirmed, between Active partners, no invitation | Fiduciary to processor consent and erasure fan-out (FAN-001/004/006/008) | **Partial.** See section 4. |
| Immutable audit log and transfer log on both nodes; contract inspector | Audit trail (SIG-006), simulator trace bus, party view | **Good.** Feeds the Simulator's trace directly. |
| Self-hosted, Docker, Postgres, console | Decision 2 (self-hosted only) | **Good.** |
| mTLS at the connector is *planned*, not done; keys stored as PEM in the database; one process per database | SEC-001 not exercised; key custody (risk 4 in NODE-SOFTWARE-ANALYSIS) | **Same gaps as ours.** Fine for a PoC with synthetic keys, labelled. |

## 4. Where CEF and the spec differ (the real design work)

CEF is a fiduciary-to-processor format that predates the interop spec. It is close to our erasure leg, but not the same thing.

| Aspect | CEF v1 (DX Node) | Spec | Consequence |
|---|---|---|---|
| Signed content | Node signs the transport; the CEF document itself is plain JSON | Every artefact is a JWS (PCA, event, ack, receipt, relay attestation), verifiable offline | A third party cannot verify a CEF event without the node's transport evidence. |
| Consent model | Full current state, latest wins, nothing merged | Immutable PCA plus hash-chained events | Different guarantees: CEF has no tamper-evident history. Spec's model is stronger for audit. |
| Subject identity | `principal_id`, a plain business id, deliberately **unmasked** so the processor can join data to consent | `opaque_subject_token`; handle held only by CM-A (PRI-002) | A direct tension. For the fiduciary-to-processor leg a business id may be acceptable. It must never reach a CM. |
| Deadlines | `deadline_at` is **required** on erasure requests | Spec sets none (statutory SLAs out of scope, 6.5 note) | Treat as a CMS policy field in the profile, or drop. |
| Erasure reply | `ERASURE_CONFIRMED` with `reply_status` (ACKNOWLEDGED, COMPLETED, REJECTED, UNDER_LEGAL_HOLD, FAILED) | Signed processor ack, then a fiduciary-signed receipt with `purged_categories` vs `retained_under_legal_hold`, hash-chained | CEF reports a status; the spec produces evidence. |
| Idempotency | Node does not track `event_id`; the processor must | Chained receipts, replay protection | Move into the profile. |
| Failure semantics | A document is accepted or rejected whole | Per-processor `UNCONFIRMED` is a first-class state | Needs the receipt layer on top. |

**Recommendation.** Do not stretch CEF into the spec. Add a second system contract (working name `DPDP-ARTEFACTS`) that carries the spec's **JWS objects unchanged**. Keep `CEF-EVENTS` for partners that are not on the spec. Write a short CEF-to-spec mapping so a CMS that speaks CEF can be bridged. The node still checks shape only and never judges consent, which matches its own principle.

## 5. The registry is the pivotal addition
DX Node's trust is bilateral: A invites B, B accepts. The spec's central claim is the opposite: a fiduciary connects to one CM, and everyone else is reached through a signed registry.

A natural hook already exists. `CefEvents.sync()` derives each partner's contract participation from its partner status. A **registry client** that turns a verified registry entry into an Active partner (and a suspended or removed entry into a suspended partner) would give:

* registry-driven trust in place of manual handshakes (DIR-001..007), including re-checking `status` at request time (DIR-005);
* the "add a new CM with no fiduciary change" demonstration (AA lesson 1) on real nodes;
* a handle resolver in front of it (`alias@cm_domain` to node), which is new code either way.

The registry itself is a small new service (a signed snapshot, per DIR-006) holding entries for CMs, fiduciary CMS and processors, each with `role`, node id, FQDN, public key and status. It stays a **stand-in** and says so. Who operates the real one remains the open governance question, not a coding one.

## 6. What is entirely missing (new work whichever way we go)

| Missing piece | Where it would live |
|---|---|
| **CM-A role:** principal and handle store, PCA issuance, event chain, consent store (7-year retention), principal-facing UI, JWKS and `/.well-known/dpdp-cm` | An application on DX Node's Client API, or native profile code |
| **CM-B role:** handle resolution, forwarding, relay attestation (RLY-*) | Same |
| **Registry service and client** | New service plus a node module |
| **Signed-artefact support:** JCS canonicalisation, EdDSA and ES256 JWS, chain checks | A library; Java has native Ed25519, but this must pass our vectors |
| **Fiduciary-side logic:** PCA verification, erasure orchestration, receipt chain | Fiduciary application |
| **Role lock:** a CM node must be unable to hold data contracts (Part B item 2, data-blindness) | Node configuration |

DX Node itself says "the node is a reliable courier and holds no consent store". That is honest, and it means the CM is an *application on* the node, not a mode of it.

## 7. Options

| Option | What | For | Against |
|---|---|---|---|
| **A. Transport only** | DX Node carries messages. CM, fiduciary and processor logic reused from `demo/ref` (Python) as apps over the Client API | Fastest; reuses tested logic; shows real P2P transport, governance and audit | The spec's own wire protocol (`/dpdp/v1` REST) is bypassed; two codebases to keep aligned |
| **B. Native profile** | Implement the spec inside DX Node (Java) | One coherent product; strongest "reference node" story | Largest effort; duplicates `demo/ref`; risk of drifting from the spec; monoculture risk |
| **C. Phased hybrid (recommended)** | Start with A for the CM roles, build the new pieces natively where DX Node is the natural home (registry client, artefact contract, role lock), and gate everything on the conformance vectors | Early demonstration, small first step, no throwaway | Needs a clear line between node and app, kept in the profile doc |

## 8. Suggested phasing (relative size, no dates)

1. **Profile and mapping (small).** Write the "DPDP profile for DX Node": the `DPDP-ARTEFACTS` contract, header and algorithm mapping, CEF-to-spec mapping, role lock rules. No code. Decide the transport-binding question (section 9, item 1).
2. **Fiduciary to processor leg (small to medium).** Two DX Nodes carry the spec's erasure directive, signed ack and chained receipt, **plus** a governed data contract. Shows consent-aware data flow with processor `UNCONFIRMED` and legal hold on real nodes. Smallest step with the biggest visible payoff.
3. **Registry and trust (medium).** Registry service, node-side client, suspended-CM behaviour, handle resolver. Adds the "one fiduciary integration, many CMs" demonstration.
4. **CM roles (large).** CM-A and CM-B as applications on nodes, reusing `demo/ref` logic. Relay attestation on the erasure hop.
5. **Black-box conformance.** Point the Verifier (and `conformance/verify.py` on captured artefacts) at the node network. This is where the PoC becomes evidence instead of a demo.
6. **Hardening gate** before any claim beyond PoC: mTLS, KMS keys instead of PEM-in-database, CI actually run on GitHub, independent review.

## 9. Decisions and risks to think about hardest

1. **Transport binding.** The spec's artefacts are JWS and verify offline, independent of transport, but the demo's behaviour is asserted over REST `/dpdp/v1`. If DX Node carries the same messages differently, we need the spec to say so. Proposal: keep REST normative, call DX Node a second, *informative* binding, and require both to pass the same artefact vectors. This also strengthens the "offline verifiable" argument.
2. **Vendor neutrality.** The spec is vendor-neutral and says it will be withdrawn in favour of official standards. A TSI product as the PoC is fine if it is presented as *a* reference implementation, lives in its own repo and licence, and has to pass the same conformance suite as anyone else. Do not let the code become the standard (monoculture, risk 3 earlier).
3. **Identity tension.** `principal_id` in the data leg versus the opaque token on the CM leg. The PoC must show the two never meet at a CM. State this in the profile.
4. **Data-blindness depends on configuration.** The same product can carry data (fiduciary, processor) or must not (CM). A role lock has to be enforced and tested, otherwise the strongest property of the design becomes a setting someone can flip.
5. **No compliance claim.** DX Node's README says "consent aware". The PoC must say "passes conformance vX", never "compliant". Already decision 3 in `NODE-SOFTWARE-ANALYSIS.md`.
6. **Registry governance is still unsolved.** The PoC registry makes it tangible, which invites the "who runs it" question sooner. Have the answer ready (see `PENDING-LOG.md` section F).
7. **Effort and ownership.** About 12,400 lines of Java 17, versus a Python verifier and demo. Two languages is fine for a PoC but means the artefact library must be proven against the same vectors in both.
8. **DX Node limits that matter for a multi-node PoC:** one process per database, sequence ordering per process, no streaming, whole async package in memory. None blocks a demo; list them in the PoC README.
9. **Unverified.** I read the docs, not the code, and did not run the example scripts. Check the CEF behaviour, the participant sync and the signature scheme against the source before committing to the mapping.

## 10. How it fits with the Scenario Builder and the Verifier
They are complementary, not competing:

* **Builder** (simulated, deterministic, visual): for stakeholders who want to *see* flows and failures without installing anything.
* **DX Node network** (real, multi-node): for implementers who want to see the same scenarios run on independent nodes with real transport and audit.
* **Bridge:** the Simulator already has a trace bus and a plugin or system-under-test model. DX Node's transfer logs and audit logs can feed that bus, so a **single scenario can run on the simulated world and on the node network, with the two traces compared**. That is a strong demonstration and a good test of whether the profile is faithful.
* The Builder's scenarios (S01 onward) double as the acceptance scripts for each phase above.

## 11. Open questions for the author
1. Which comes first for the PoC audience: processors and CMS vendors (phase 2 is enough), or CMs (needs phases 3 and 4)?
2. Binding: are you comfortable with REST staying normative and DX Node being an informative second binding?
3. Repo and licence: PoC in `tsi-dx-node` (as a profile module) or a separate repo that depends on it? Spec stays CC-BY, code Apache-2.0.
4. Is `tsi-dpdp-cms` the fiduciary-side CMS in the PoC (it already has CEF mapping), alongside `demo/ref` for the CM roles?
5. Do we accept a plain `principal_id` on the fiduciary-to-processor leg, or require the opaque token end to end?
6. Who signs the PoC registry snapshot, and do we say so on screen?

## 12. Bottom line
Build the PoC on DX Node, but be precise about what that means: DX Node supplies the **courier, trust, governance and audit**; the **spec's artefacts, the registry and the CM roles** are the new layer; and the conformance vectors, not the code, decide whether the result is faithful. Start with the fiduciary-to-processor leg and the profile document, because they are small, they show consent *and* data on real nodes, and they will tell us quickly whether the mapping in section 4 holds.
