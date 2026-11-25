# Design note: the DPDP interop profile woven around TSI DX Node

> **Status: thinking note, not normative.** Written 2026-11-25, after the author's decisions on `DX-NODE-POC-ANALYSIS.md`. Nothing in `spec/`, `schemas/`, `openapi/`, `demo/` or `conformance/` was changed. Based on the DX Node v0.3.0 **documentation** (architecture, sync and async guides, CEF spec); I have not read or run the code, so every "DX Node change" below is a proposal to check against the source. Statutory points are **[LEGAL-REVIEW]**.

> **Update 2026-11-25 (later):** superseded by `SYSTEM-DESIGN.md`. The author has since allowed the async lane too, chosen the opaque id (not the handle) on the data leg, parked the consent gate, left placement undecided, and confirmed one role per node.

## 1. Decisions taken (from the author)

| # | Decision | Effect |
|---|---|---|
| D1 | The **data leg** between fiduciary and processor is defined in the spec | New spec part; `BLD-003` (data is out-of-band) must be reconciled |
| D2 | **Transport is the DX Node real-time (sync) API only** | REST `/dpdp/v1` stops being the normative binding; every protocol message becomes a sync call |
| D3 | The spec is **woven around DX Node capability**, and DX Node can be changed to suit, including **auto-creating channels from the registry** | The spec stops being transport-neutral; DX Node and the spec are designed together |
| D4 | DX Node becomes **vendor neutral** | Needs more than a licence (section 9) |
| D5 | **Role lock** is designed | Section 7 |
| D6 | `principal_id` becomes a **consent handle or opaque id** | Section 5.3 recommends the opaque token on the data leg |

I took "real-time API" to mean the **sync lane** (`execute_sync_request`). If you also want the async lane for bulk data, say so; section 5.7 shows where that changes things.

## 2. What follows from "sync only"

The sync lane is a bounded, governed request/response. Its documented properties, and what each does to a consent protocol:

| DX sync property | Consequence for the design |
|---|---|
| Caller's application calls **its own node**; the receiver's node calls the receiver's **responder URL** | Every role is an application with one responder URL per service. There is no way to push into a caller's application. |
| Default **10 s** timeout, held connection | A principal's decision (hours) cannot wait on a call. Use **request, acknowledge, callback** (P1). |
| **No automatic retry**; idempotency is on the **caller's** node only (24 h) | A retry after a lost answer can reach the receiver's responder twice (new nonce, same body). FAN-003 (retry with backoff) needs a node-level outbox and **receiver-side** de-duplication (E5). |
| Response is **not schema-validated**, only anonymised (L2) | We cannot state or enforce the shape of a reply. Add response schemas (E11). |
| Contract terms **frozen** at first invitation; the **receiver** authors | Fits a versioned, receiver-owned service catalogue. A new version is a new contract. |
| One **circuit breaker per partner**, not per service | One failing service blocks all calls to that partner (E7). |
| Contract-per-receiver, invitation per caller | N parties means up to N x M invitations: the AA problem again. This is what registry-derived channels remove (E3). |
| JSON **objects only**, whole payload in memory, small payloads | Fine for protocol messages (JWS are short). Limits the data leg to per-record exchange (section 5.7). |

### Interaction patterns

* **P1 Request, acknowledge, callback.** The caller sends a request and gets `{request_id, status: PENDING}` immediately. The outcome arrives later as a *separate* sync call in the **reverse** direction to a callback **service** on the original caller. This replaces the spec's `callback_url`: no URLs travel in payloads, and the callback target is the caller's registry node by construction. FLO-003 (off-domain callback rejected) becomes structural.
* **P2 Pull is natural.** A processor is the *caller* when it fetches its pending erasure directives from the fiduciary and when it posts its acknowledgements. FAN-006 to FAN-008 map one to one.
* **P3 Status poll.** `request.status` as a service, for anything long-running.
* **P4 Nested calls share a budget.** Fiduciary to CM-B to CM-A is two hops inside one caller's timeout. A relay answers with an acknowledgement after a quick local check and forwards on its own clock. A propagated deadline header (E9) keeps nesting honest.

## 3. The shape of the profile

```
 Role applications (CM-A, CM-B relay, Fiduciary CMS, Processor)         <- ours, language-free
        | Client API (execute_sync_request)  ^ responder URL (one per service)
 +------+------------------------------------+-------------------------+
 |                         DX NODE                                     |
 |  L1 structure | L2 PII | L3 artefact + role + consent gate  (new)   |
 |  Role lock | Service channels from profile | Registry-derived trust |
 |  Signed peer messages | nonce | idempotency | outbox (new) | audit  |
 +---------------------------------------------------------------------+
        | signed sync calls between nodes
 Registry snapshot (signed, fetched; not in the message path)
```

The **spec** now defines: (a) the **service catalogue** (each service's request schema, response schema, pattern, allowed caller roles), (b) the **artefacts** (PCA, events, denial, ack, receipt, relay attestation, unchanged JWS), (c) the **data leg**, (d) the **registry entry** format, (e) the **role lock rules**. DX Node loads (a) and (e) from a versioned **profile file**, which is what makes auto-channels possible.

## 4. Service catalogue (sketch)

Names are working names. "Owner" hosts the responder. Every service is a sync contract with a deterministic id derived from `profile_version + service + owner node_id` (the same trick `CEF-EVENTS` already uses).

| Owner (role) | Service | Callers | Pattern | Replaces |
|---|---|---|---|---|
| CM-B (relay) | `relay.consent.submit` | its own fiduciaries (registry `intermediary_cm_id`) | P1: ack with `request_id` | consent request, step 1 to 3 |
| CM-A | `cm.consent.request` | any registered CM acting as relay | P1 | CM-B to CM-A hop (DIR-001) |
| CM-B | `relay.consent.decision` | any registered CM | callback | `callback_url` delivery of PCA, event or denial |
| Fiduciary | `fid.consent.deliver` | its CM-B only | callback | CM-B to fiduciary delivery |
| CM-B | `relay.erasure.directive` | any registered CM | P1 | withdrawal directive path, with relay attestation |
| Fiduciary | `fid.erasure.directive` | its CM-B only | P1 | directive to fiduciary |
| Fiduciary | `fid.receipt.submit` / CM-B `relay.receipt.forward` / CM-A `cm.receipt.submit` | down-chain only | P1 | receipt return path (closes open gap 1 in `AA-lessons.md`) |
| Processor | `proc.erasure.directive` | the fiduciary that uses it | P1 | push mode (FAN-004) |
| Fiduciary | `fid.erasure.pending`, `fid.erasure.ack` | processors it serves | P2 | pull mode (FAN-006 to FAN-008) |
| Processor / Fiduciary | `<owner>.data.<contract>` | per data contract | data leg | new (section 5) |
| any | `*.request.status` | the original caller | P3 | status |

Not in the DX path: the **registry snapshot** (fetched over HTTPS as a signed JWS) and **offline artefact verification**. Keeping the registry out of the message path preserves "federated, no hub".

Two things this catalogue fixes by construction: a fiduciary can only reach **its own** CM-B (so a fiduciary cannot call CM-A directly), and no callback URL can be pointed elsewhere.

## 5. The data leg (decision D1)

### 5.1 What it is
Personal data moving **between a Data Fiduciary and its Data Processors** (or processors answering the fiduciary) while the consent granted through the CMs is in force. It is the leg the current spec only mentions out-of-band (`BLD-003`).

### 5.2 Principles (proposed requirements, prefix `DL-`)
* **DL-001** Data MUST NOT flow through, or be addressable on, a Consent Manager node. Enforced by the role lock (section 7), not by convention.
* **DL-002** A data contract is authored by its **receiving** node, as in DX Node today, and is bound to a set of `purpose_codes`.
* **DL-003** Every data call carries a **consent reference** envelope next to the business payload (5.3). A call without one, or with a purpose outside the contract's, is refused.
* **DL-004** Withdrawal and erasure bind the data leg: once a directive for an `artefact_id` is delivered or sent, further data calls under that artefact are refused (the **consent gate**, 5.5).
* **DL-005** Responses from the receiver are governed like requests (L2 on the receiver, verified by the caller), and may carry data back.
* **DL-006** Erasure acknowledgements by processors are signed artefacts (unchanged, FAN-005), so the data leg and the erasure leg meet in the receipt.

### 5.3 Envelope and subject identity (decision D6)
```json
{
  "dpdp_ref": { "artefact_id": "...", "subject_token": "tok_...", "purpose_code": "..." },
  "payload": { "...business fields, validated by the contract schema (L1), PII per L2..." }
}
```
**Recommendation: use the opaque subject token on the data leg, not the handle.** The handle (`alias@cm_domain`) is a principal-chosen, cross-fiduciary identifier. Sending it to processors would let them correlate a person across fiduciaries and would hand every processor something the CM is meant to hold alone (PRI-002). The token is minted for the principal-fiduciary relationship; the fiduciary binds it to its own customer record (FLO-001) and processors key their data to it. Business ids (customer id) stay inside the fiduciary.
*To confirm in the spec:* the token's scope today (per principal, per fiduciary, or per artefact). Per fiduciary is the right minimum; per artefact breaks joining records across purposes.
CEF's plain `principal_id` becomes `subject_token`, and the "must not be masked" rule stays (it is a join key, not PII).

### 5.4 Data contract anatomy in DX terms
Receiver-authored sync contract; `schema_definition` = envelope schema plus payload schema; `metadata.purpose_codes`; `pii_anonymization` per field as today; new `response_schema` (E11); new `consent_gate` policy (E8); `responder` is the receiver's application.

### 5.5 The consent gate (new, optional per contract)
A node-level check that makes withdrawal observable on real nodes. Two ends:
* **Sender gate** (fiduciary node): before sending, the artefact must be active (not withdrawn, not expired) and the purpose granted. Needs the PCA and event state on the fiduciary side, which the fiduciary already stores.
* **Receiver gate** (processor node): a **stop list** of `artefact_id`s fed by erasure directives it has received. A data call under a listed artefact is refused (`ERR_CONSENT_WITHDRAWN`). The processor never needs the PCA, so the handle and notice never leave the fiduciary and CM.

This **changes a DX principle** ("the node never judges consent", Architecture 15.1). Proposed wording: the node enforces consent **only when a contract's policy says so**; the default stays off, and CM nodes cannot have it (they hold no data contracts).

### 5.6 Where it meets the erasure leg
The directive already names `artefact_id` and `opaque_subject_token` only (FAN-008). With 5.3 the processor can find the records to erase by token. The processor's signed ack lists what it deleted and what it retained under legal hold, and flows into the fiduciary's receipt as today. Nothing in the existing erasure design needs to change; it gains a real data leg to act on.

### 5.7 Limits to decide
* **Sync carries small, per-record payloads, JSON only, 10 s.** Loan files and reconciliations are batch. Options: (a) accept: the PoC and the spec cover per-record exchange only, batch is out of scope; (b) allow the **async lane for the data leg only**, same node, same contract model, same consent reference. I recommend (b) as a later extension and (a) for the PoC. Your call.
* A processor that answers a data call with data is itself producing personal data on the wire: L2 on the **responder side** is the control, so the contract author must declare the fields.
* The fiduciary stays accountable for its processors (the Act). The gate and the acks are evidence, not a transfer of liability **[LEGAL-REVIEW]**.

## 6. Registry-driven channels (decision D3)

### 6.1 Registry entry (proposed fields)
`node_id`, `role` (`CM`, `FIDUCIARY`, `PROCESSOR`), `domain` (the handle domain for a CM), `fqdn`, `node_public_key` (transport), `artefact_jwks` (signing keys for JWS), `status` (active, suspended, retired), `profile_versions[]`, and for a fiduciary `intermediary_cm_id` (DIR-007) and optionally `processors[]` it declares. The snapshot is a signed JWS (DIR-006) with a short validity. Status is re-checked at call time (DIR-005); the registry is a stand-in whose operator is the open governance question.

### 6.2 What the node does with it
1. **Partners without handshake.** A registry entry becomes an Active partner with its key (`source=registry`); suspension or removal suspends it. Manual partners remain for non-registry use.
2. **Service channels.** For each service in the node's role pack, participants are derived: `caller roles` x `registry entries` x relationship rules (e.g. fiduciary to its `intermediary_cm_id` only). No invitation, no acceptance.
3. **Data contracts stay invited**, but the invitation is allowed only to a registry-active node whose **role** may take part in that contract kind. Optional policy: auto-accept an invitation that instantiates an approved template.
4. **Frozen terms are kept.** Service contracts are versioned in the profile; a new profile version creates new contracts, and old ones stay until retired.

This reuses the pattern `CefEvents.sync()` already implements (contract ids derived from node id; participants kept in step with partner status), extended from "every Active partner" to "registry and role rules".

## 7. Role lock (decision D5)

| Role | May create or host | May call | Forbidden |
|---|---|---|---|
| **CM** (as CM-A or CM-B) | Service contracts of the CM pack only | Other CMs; its own fiduciaries' callback services | **Any data contract**; the consent gate; hosting or accepting an invitation to a data contract; any contract whose schema is not on the profile list |
| **Fiduciary** | Fiduciary pack; data contracts it receives | Its `intermediary_cm_id` only (consent services); its processors | Calling CM-A directly; acting as CM |
| **Processor** | Processor pack; data contracts it receives | The fiduciary it serves (pull, ack) | Calling any CM |

**Mechanics.**
* The role is set when the node is initialised, is **immutable** afterwards, and is also asserted by the registry entry. A peer trusts the **registry's** role, never the peer's claim.
* Enforced at four points: contract create, invitation accept, **send** (caller node) and **receive** (receiver node checks the sender's registry role against the service's `caller roles`). Both ends, as with L1 and L2.
* CM nodes force a **no-PII guard** on every contract (BLD-001 heuristic) so a CM cannot even carry an email address in a purpose description.
* The lock must be **tested by negative scenarios** in the Simulator/Verifier: a CM node attempting to create a data contract; a fiduciary calling CM-A; a processor calling a CM; a node presenting a role not in the registry.
* One open point: may one organisation run both a CM and a fiduciary? Default: **one role per node**, two nodes if both. **[LEGAL-REVIEW]**

## 8. Changes to DX Node (proposals)

| # | Change | Why | Size |
|---|---|---|---|
| E1 | **Registry client**: verify snapshot, cache, status re-check at call time, derive partners | Trust from a registry, not handshakes | M |
| E2 | **Node role and role lock** (immutable role, four enforcement points, CM no-PII guard) | D5; data-blindness as a structural property | M |
| E3 | **Profile loader and role-derived service channels** (versioned system contracts, participants derived from registry and role rules, deterministic ids) | Removes N x M invitations | M to L |
| E4 | **Artefact layer (L3)**: JCS plus JWS verify and sign (EdDSA, ES256; RS256 refused), keys held by the node with an API to sign by key reference, optional verify-on-receive per contract (`typ`, issuer role, freshness) | One audited implementation of the hard crypto; keys stay in the node | M |
| E5 | **Reliable sync**: durable outbox with backoff for ack-type calls, plus **receiver-side idempotency** (sender + key) | FAN-003; today a retry can double-deliver | M |
| E6 | **Identity key types**: allow Ed25519 or ES256 node identities (today RSA or ECDSA) and publish them in the registry | One algorithm family across transport and artefacts | S |
| E7 | **Circuit breaker per (partner, service)** | A failing service must not block the rest | S |
| E8 | **Consent gate** (sender gate, receiver stop list) as an optional contract policy | DL-004; withdrawal visible on real nodes | M |
| E9 | **Deadline and trace propagation** (`X-DX-DEADLINE`, `X-Trace-ID`) | Nested calls within one budget; correlation for the Simulator | S |
| E10 | **Audit stream and export** in the Simulator's trace format (SSE or file), plus a test-mode banner and synthetic-keys-only flag | Same scenario on simulated and real nodes; compare traces | S to M |
| E11 | **Response schema** on sync contracts (L1 on responses) | Interop needs a stated reply shape; today unchecked | S |
| E12 | **mTLS at the connector**; **encrypt identity keys at rest** (both already on DX's planned list) | SEC-001; key custody | M |
| E13 | **Rename the consent channel concept**: `principal_id` to `subject_token` in CEF v2, and a CEF-to-profile bridge for non-registry partners | D6; backward path | S |
| E14 | **Peer protocol specification** extracted from the architecture doc (headers, signature base string, functions, error mapping) with its own conformance tests | Vendor neutrality (section 9) | M (doc) |

S, M, L are relative; I have not read the code.

## 9. Making DX Node vendor neutral (decision D4)

Apache-2.0 already helps, but "neutral" needs more, particularly when the spec is built around one implementation:

1. **Specify the peer protocol, not just the product (E14).** If the only definition of the wire is the Java code, the code *is* the standard. Publish the DX peer protocol (signature base string, headers, sync call, errors, role and registry rules) as a document with test vectors, so a second implementation is possible.
2. **A second implementation.** The Simulator's Python reference actors could speak the peer protocol. That doubles as the independent-implementation evidence the spec lacked (monoculture risk in `NODE-SOFTWARE-ANALYSIS.md`).
3. **Governance.** A neutral home or at least a steering group, a contribution policy with a DCO, maintainers from more than one organisation, trademark and naming policy ("TSI DX Node" the product vs "DPDP Interop Profile" the standard), and a published rule that conformance, not the code, decides compatibility.
4. **Keep the registry operator separate from the code owner**, or say plainly who signs the snapshot.
5. **No compliance claim**, as decided: "passes interop conformance vX".
6. **Withdrawal clause stays**: when the Board publishes official standards, the profile is withdrawn in favour of them.

## 10. What changes in the spec and the repo

| Item | Change |
|---|---|
| `spec/01`, `00-front` | Positioning: DPDP interop profile on a P2P node; data-blind CMs; the data leg |
| `spec/02` | Terms: node, role, service, profile, consent reference, subject token, consent gate; retire "callback URL" |
| `spec/03` | Architecture: the DX binding (normative), registry-derived channels, role lock, trust model |
| `spec/04` | PCA: unchanged; add the consent-reference envelope; confirm token scope |
| `spec/05` | Flows: P1 callback pattern instead of `callback_url`; step list rewritten as service calls |
| `spec/06` | Erasure: push and pull as services, receipt return path attested (closes gap 1) |
| **new part** | **Data exchange between Fiduciary and Processor** (`DL-*`), data contract template, consent gate |
| `spec/07` | Security: per-message signatures, nonce, idempotency, mTLS (SEC-001), role lock requirements |
| `spec/08` | Error codes mapped onto DX HTTP statuses plus a body code |
| `openapi/` | Replaced by `profile/`: service contract definitions (JSON), the role packs and the registry entry schema |
| `schemas/` | Kept; add envelope, registry entry, data-contract template |
| `conformance/` | Artefact vectors unchanged (transport independent). Add behavioural scenarios that drive real DX Nodes |
| `demo/ref` | Becomes the **source of role-application logic** and a legacy oracle, not the normative transport |
| `spec/TRACEABILITY.md`, `requirements.json` | Rebuild after the profile is agreed; expect rewording of most FLO, DIR, FAN, SEC items |

Do the spec rewrite **after** the service catalogue and the E-list are agreed, otherwise the requirements get rewritten twice.

## 11. Risks and what could go wrong

| # | Risk | Assessment |
|---|---|---|
| R1 | Sync-only meets human-in-the-loop consent | **Solved** by P1; not a show-stopper |
| R2 | Delivery reliability without the async lane | **Needs E5**; without it FAN-003 is not met. Can be done in the apps as a fallback |
| R3 | Receiver-side duplicate delivery on retry | **Real gap today** (idempotency is caller-side); part of E5 |
| R4 | Nested timeouts across two relays | Manageable with ack-then-forward and E9 |
| R5 | Registry compromise equals trust compromise | Same as DIR-006: signed, short validity, multi-signer later; governance question |
| R6 | A spec built on one product becomes that product | Mitigate with section 9 (E14, a second implementation, governance) |
| R7 | The consent gate departs from "the node never judges consent" | State it as contract policy, off by default, absent on CM nodes |
| R8 | Data leg over sync is per-record only | Accept for the PoC; async lane later (5.7) |
| R9 | Role lock is only as strong as the registry's role field | Registry onboarding must verify the role; stand-in for now |
| R10 | Rewriting 48 requirements and the traceability | Real effort; sequence after agreement |
| R11 | Java node and a Python verifier must agree on JCS and JWS | Use the shared vectors; add ES256 and float cases (already parked in `PENDING-LOG.md` E) |
| R12 | Single-process, in-memory ordering and breaker state | Fine for a PoC; list in the PoC README |

**No show-stopper found.** The two that deserve attention first are R2/R3 (reliable delivery) and R6 (neutrality), because both are about what the design *claims*, not about whether it can work.

## 12. Revised phasing (relative size, no dates)

0. **Agree this note.** Settle the open questions below. Draft the **profile** (`profile/`: service catalogue, role packs, registry entry schema, data-contract template) and the DX **peer protocol** document (E14). No code.
1. **Two-node slice** (fiduciary, processor): E2 role lock (stub roles), E3 profile loader for the processor and fiduciary packs, E4 artefact sign/verify, E11 response schema. Run: erasure directive, signed ack, chained receipt, plus one governed data contract with the consent gate (E8). A static registry file stands in for E1.
2. **Registry and trust**: E1, E6, E7, E9. Add CM-B and the handle resolver. Show "add a CM, no fiduciary change" on real nodes.
3. **CM roles** as applications, reusing `demo/ref` logic. Relay attestation, and the receipt return path now attested.
4. **Reliability and security**: E5, E12. Then run the full conformance vectors and the Simulator's scenarios against the node network, comparing simulated and real traces (E10).
5. **Spec rewrite** to the agreed profile, traceability rebuilt, README and whitepaper updated.
6. **Neutrality work** in parallel from phase 0: peer protocol document, governance, a second implementation.

## 13. Open questions for the author
1. **Bulk data:** PoC per-record only (sync), with the async lane for the data leg as a later extension? (5.7)
2. **Token or handle on the data leg:** I recommend the opaque token, per principal and fiduciary. Agree? (5.3)
3. **Consent gate:** may we amend the DX principle "never judges consent" as an opt-in contract policy? (5.5)
4. **Gate state:** keep consent state in the **application** and let the node only enforce a stop list, or let the node hold a small consent ledger? I lean to stop list plus sender-side lookup into the fiduciary app.
5. **One role per node?** (section 7)
6. **Where does the profile live:** in this repo (`profile/`, CC-BY) with DX Node loading it, or inside the DX Node repo? Spec must stay the authority.
7. **Retire the REST binding** and keep `demo/ref` only as the source of app logic?
8. **Neutral home:** what form of governance do you want to announce, and who else would be a maintainer?
9. **Registry onboarding:** for the PoC, a static signed file plus a small service. Confirm that is enough.

## 14. Bottom line
Weaving the spec around DX Node works, and the data leg fits it naturally: a receiver-authored contract, a consent reference envelope, and an optional consent gate that makes withdrawal visible on real nodes. The sync-only decision is workable with one pattern (request, acknowledge, callback) and one new piece of reliability (outbox plus receiver-side de-duplication). Registry-derived service channels plus a role lock are the heart of the change: they turn "N x M handshakes" into "register once", and make data-blindness a property the node enforces instead of a rule people follow. The main thing to guard is neutrality: publish the peer protocol and a second implementation so the standard is the document, not the Java.
