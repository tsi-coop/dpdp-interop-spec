**Consent Manager Interoperability for DPDP: A Proposed Federated Protocol Specification**

# System design

**DPDP consent and data interoperability on a registry-governed network of role-locked nodes**

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

> This document describes the system as released: the functional design (what the network does and guarantees) and the technical design (how a conforming node is built on a signed registry). The design is vendor-neutral: any implementation that passes the conformance vectors takes part, and TSI DX Node is the reference implementation.
>
> **Status & Scope Note (v0.1, 25 November 2026).** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' engineering interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific statutory questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India.

## 0. How to read this
* **Coverage.** The design covers the core flows. It also covers withdrawal at the fiduciary (4.8) and sharing between fiduciaries (4.9). It covers erasure triggers, mandatory retention and failure evidence (4.10), and CM exit and move (4.11). And it covers processing without consent (4.5) and representation by a nominee or guardian (4.7).
* **Audience and boundary.** This is the engineering blueprint for protocol architects, CM and CMS developers and node builders. It is self-contained. A companion whitepaper tells the same story for policy readers. It has the problem statement, a walkthrough, regulatory background and governance. Each mechanism is specified here in full.
* **Part A (sections 1 to 5): functional design.** What the system does, for whom, and what it must guarantee. No technology.
* **Part B (sections 6 to 11): technical design.** How a conforming node is built on a registry. DX Node is the reference implementation.
* Names and values in the figures are examples.
* **Core and extension packs.** The specification is a **Core** that every conforming implementation supports and five optional **extension packs**: `representation/1` (4.7), `lawful-basis/1` (4.4, 4.5), `lifecycle/1` (4.7, 4.11), `rights-grievance/1` (4.7) and `fiduciary-sharing/1` (4.9). A pack is advertised in the directory entry, versioned on its own, marked on the wire by a `DPDP-Extension` header, and never changes the meaning of a Core message. This document says which pack a feature belongs to. Requirements are cited by identifier (for example WFD-003), and the text of each is given in the section that introduces it. The specification's requirement register records the tier of each.
* **Two bindings of one contract.** The wire contract is defined as REST operations between parties, with JSON Schemas for every body (the **REST binding**, which the demo and the vectors exercise). Sections 6.3 to 6.9 describe the same messages as services on role-locked nodes with a sync and an async lane (the **node binding**, which DX Node implements). Each node service maps to one REST operation (table in 6.7). Where the mechanism differs, for example a callback URL in the REST binding and a return on the channel in the node binding, both are described; the content of every message is the same.
* **What runs in v0.1 today, and what is specified.** Executable today: the wire specification (122 requirements, 85 in Core and 37 in the five packs), 33 JSON Schemas, an offline verifier and 197 test vectors, and a multi-party simulation (three Consent Managers, two fiduciaries and two processors, 43 asserted scenarios, over plaintext HTTP). Specified in this document, not yet built: the role and registry requirement families (ROL, REG), the DPDP profile in the reference implementation, DX Node (profile loader, registry-derived channels, role lock in the node), and the Simulator. By role requirements we mean this. The role is fixed at set-up. The registry asserts it. Both ends of every call enforce it. So a CM can never carry data. We list the unbuilt parts so that a reviewer does not mistake them for omissions.
* **Part C (sections 12 and 13): summary and scope limits.**

## 1. Design decisions

| # | Decision |
|---|---|
| D1 | The **data leg** between fiduciary and processor is defined in the spec |
| D2 | The **wire contract** (messages, signed JWS artefacts, hash-chained receipts, role and schema rules) is defined by the spec and is **transport-agnostic**: any implementation that passes the vectors conforms. TSI DX Node is the **reference enforcement runtime** for parties that prefer not to build natively. Both the **sync** (real-time) and the **async** lane are available |
| D3 | A native implementation and DX Node are **equally conforming**; DX Node is one implementation of the contract, not its definition. In the DX Node profile, **channels are created automatically from the registry** |
| D4 | The specification, not any one node, defines compatibility; DX Node is kept **vendor neutral** |
| D5 | **Role lock**; **one role per node** |
| D6 | On the **data leg** the subject is an **opaque id**, not the consent handle, because not every principal uses a handle. The **consent channel between Consent Managers** uses the handle |
| D7 | Federated, no hub in the message path; registry is a signed snapshot, not in the path |
| D8 | Self-hosted only; no compliance claim ("passes interop conformance vX") |
| D11 | **One writer for consent state.** CM-A is the only signer of consent events. A withdrawal made at the fiduciary's own portal is **requested** by the fiduciary and **signed** by CM-A; the fiduciary stops processing at once without waiting (4.8) |
| D12 | **Every data message names its basis**: a consent artefact, or (with `lawful-basis/1`) a code for another lawful basis. A message with neither is refused (DL-003, DL-008) |
| D13 | **Records outlive CMs.** The principal's record is a portable, offline-verifiable bundle; a CM can retire, hand its principals to a successor and keep its keys published, without re-signing anything (4.11) |
| D9 | **Register once, no invitations.** Channels between nodes are **derived** from registry entries and role rules (role, relationship, status), never negotiated pair by pair. With N fiduciaries and M Consent Managers, N×M pairwise onboardings become N+M registrations: effort grows with the number of participants, not with the number of pairs. Data contracts are the exception: the receiving node authors them (6.6) |
| D10 | **Two lanes.** Every message uses one of two lanes. **Sync** where the caller needs an answer now to decide or to prove something and the answer is quick; **async** where the message must arrive reliably, in order and with evidence even if the receiver is slow or down, or where the work is long. The consent decision is async because it waits on a person; the consent request and the erasure directive are sync because the caller needs an immediate answer or an attestation (6.7) |

Matters outside the design are listed in the last section, 13.

**Why a reference enforcement node (TSI DX Node)?** Plain HTTPS and JSON define a message format, but leave every participant to build signature verification, replay protection, role enforcement, PII guards and audit chaining on its own. DX Node provides this layer behind a single responder URL, so it can sit in front of a legacy CMS. The wire contract is defined by the published peer protocol, not by DX Node; any party may build natively, and conformance is decided by the vectors. TSI, the authors of this design, build DX Node, and say so in order that the design can be weighed accordingly; the specification, not the node, defines compatibility.

## 2. Purpose, scope, non-goals

**Purpose.** Two things. First, let any registered Consent Manager (CM), Data Fiduciary (DF) and Data Processor (DP) interoperate without bilateral onboarding. Each step leaves signed evidence that anyone can verify. Second, let personal data flow between a fiduciary and a processor under the consent that was recorded. No CM ever sees that data.

**In scope.** Registry-based trust; consent request, grant, denial; lifecycle events; withdrawal; erasure with legal hold; processor fan-out; the data leg; evidence and audit; conformance and simulation on the same network.

**Non-goals.**
* Not a certification or compliance product. The Board's certification (Rules, First Schedule Part A item 9) is separate **[LEGAL-REVIEW]**.
* Not a hosted service.
* No principal-facing product beyond what is needed to demonstrate the flows.
* The registry is a stand-in until the Board publishes a machine-readable one; who operates the real one is a governance question.
* Not a payments, KYC or business-process engine.

## 3. Stakeholders and roles

| Role (one per node) | Who | Does | Must never |
|---|---|---|---|
| **CM** | Registered Consent Manager. Acts as **CM-A** for its own principals and as **CM-B** (relay) for the fiduciaries that connect to it | Holds principal identity, handles, consent records; issues PCAs and events; orchestrates withdrawal and erasure; relays between CMs | Hold, read or carry personal data content (First Schedule Part B item 2). Carry any data contract |
| **DF** | Data Fiduciary and its consent management system (CMS) | Presents notices; asks its CM for consent; stores artefacts; decides and processes; fans out erasure to processors; issues receipts; sends data to processors | Call a CM other than its own; act as a CM |
| **DP** | Data Processor | Receives data and directives from the fiduciaries that use it; deletes; returns signed acknowledgements | Call any CM |
| **Registry operator** (not a node role) | Maintainer of the signed snapshot (stand-in for the Board's list) | Onboards and signs entries; publishes status changes | Sit in the message path |
| **Principal** | Data Principal | Gives, changes, withdraws consent through a CM (or directly to a fiduciary, see 4.4) | n/a |
| **Observer** | Simulator and Verifier | Reads evidence; plays missing parties in test mode | Act on real principals (synthetic data only) |

One organisation that is both a CM and a fiduciary runs **two nodes** **[LEGAL-REVIEW]**.

## 4. Functional design

### 4.1 Capability map

| Id | Capability | CM | DF | DP |
|---|---|---|---|---|
| C1 | Join the network: registry entry, keys, status | x | x | x |
| C2 | Discover and trust peers from the registry | x | x | x |
| C3 | Request consent (fiduciary to CM, CM to CM) | x | x | |
| C4 | Decide consent: grant, partial, deny; issue PCA, events, denial | x | | |
| C5 | Deliver consent outcome to the fiduciary, with attestation of the relay | x | x | |
| C6 | Lifecycle: update, expire, withdraw; hash-chained events | x | x | |
| C7 | **Data exchange under consent** (the data leg) | | x | x |
| C8 | Erasure orchestration: directive, fan-out, acknowledgements, receipt, legal hold | x | x | x |
| C9 | Evidence: signed artefacts, audit trail, offline verification, retention | x | x | x |
| C10 | Status, escalation and failure handling | x | x | x |
| C11 | Observe, simulate and verify | Observer | | |
| C12 | Renewal and expiry of consent | x | x | |
| C13 | Rights requests: access, correction, grievance, nomination, erasure request (metadata records, receipts, status) | x | x | x |
| C14 | Withdraw at the fiduciary's portal: request, signed by CM-A, normal erasure follows (4.8) | x | x | |
| C15 | Share data between fiduciaries under one consent, with the CM recording the sharing (4.9) | x | x | |
| C16 | Erasure triggers, mandatory retention and failure evidence (4.10) | x | x | x |
| C17 | CM exit, move to another CM, Board action (4.11) | x | x | |
| C18 | Act for another person: nominee or guardian (4.7) | x | x | |

### 4.2 Principal journeys (summary)

| Id | Journey | Result |
|---|---|---|
| J1 | **Onboard a participant.** Registry operator verifies the entity and role, adds an entry; node ingests the snapshot; channels appear | A new CM or processor is reachable with **no change to any fiduciary** (AA lesson 1) |
| J2 | **Grant consent via a CM.** Fiduciary shows notice; principal supplies handle; request relayed CM-B to CM-A; principal decides; PCA and event delivered back | Fiduciary holds a verifiable PCA bound to an opaque token |
| J3 | **Deny.** As J2; signed denial, no PCA | Fiduciary holds a verifiable denial |
| J4 | **Data under consent.** Fiduciary sends records to a processor, each carrying a consent reference; processor responds | Data moves node to node, governed, with evidence on both ends; CMs see none of it |
| J5 | **Withdraw.** Principal withdraws at CM-A; directive reaches fiduciary through the relay; fiduciary stops, purges, fans out; receipt flows back | Principal can see, at CM-A, a signed receipt separating purged from retained-under-legal-hold |
| J6 | **Processor down.** Fan-out retries; receipt says `INCOMPLETE_PROCESSOR_UNCONFIRMED`; escalation; later a chained final receipt | Honest partial state, never a false "completed" |
| J7 | **CM suspended.** Registry marks it suspended; peers refuse it at request time | No stale trust |
| J8 | **Principal without a handle.** Consent is given directly to the fiduciary (4.4); the data leg works the same | Handle is not a prerequisite |
| J9 | **Audit offline.** Anyone with the bundle verifies chains, signatures, receipts without calling a server | Evidence stands alone |
| J11 | **Renew consent.** Before or after expiry the principal re-confirms at CM-A; a new PCA supersedes the old one | Continuous, verifiable consent; processing stops if it lapses |
| J12 | **Exercise a right.** Principal asks for access, correction or makes a grievance; a metadata record with chained, signed statuses tracks it across CM and fiduciary (4.7) | One place to see requests and a timestamped trail |
| J10 | **CM exit, move or Board action.** The CM retires or is suspended; the principal's bundle is exported, or handed to a successor CM that verifies and imports it; peers follow the registry's `successor_cm_id` (4.11) | Old artefacts stay verifiable; no record is re-signed; the principal keeps one continuous trail |
| J13 | **Withdraw at the fiduciary's portal.** Fiduciary stops without delay and asks its CM; CM-A signs WITHDRAWN; the normal directive, erasure and receipt follow (4.8) | The principal's record at CM-A is never out of step with what the fiduciary did |
| J14 | **Share between fiduciaries.** One consent names a source and a transferee fiduciary; data moves source to transferee under a receiver-authored contract; the CM records the sharing (4.9) | Part B item 1 case 2 is supported, with evidence at both ends |
| J15 | **A guardian acts for a child or a person with a lawful guardian.** The consent records who acted and a hash of the verification evidence (4.7) | Verifiable guardian consent without personal data crossing the CM |
| J16 | **Exercise a right at the fiduciary.** Access, correction, a grievance or a standalone erasure request is made at the fiduciary; it acts and informs the CM (4.7) | The CM record stays consistent |
| J17 | **Processing without consent.** The data leg carries a lawful-basis code in place of an artefact (4.5) | No consent artefact is invented for a use that does not rest on consent |

### 4.3 Functional requirements, by area
Requirement identifiers are permanent.

* **Registry and trust (DIR-\*, REG-\*, CON-005, SEC-006).** Entries carry role, keys and status; snapshot is signed and short-lived; status is honoured at request time; the registry is never in the message path. A directory entry lists the extension packs the CM supports (DIR-008). The role in the registry is authoritative for the role lock (ROL, REG: specified here, not yet in the specification text).
* **Extensions (DIR-008, EXT-001 to EXT-004).** A sender never sends a pack message to a peer that does not list the pack; a pack message carries `DPDP-Extension: <name>/<major>`; a receiver that does not support it answers 501 `ERR_EXTENSION_UNSUPPORTED`, never silence; Core never depends on a pack; versions are `name/major` and minor revisions add optional fields only.
* **Consent (FLO-\*, STA-\*, EVT-\*, SIG-\*, PRI-\*, NTC-\*, EXP-\*).** The PCA remains immutable; lifecycle is hash-chained events; an optional `chain_head` is reserved for later comparison (EVT-002); the handle appears on the CM channel; the fiduciary holds `artefact_id` and `opaque_subject_token` (FLO-001). The notice travels with the request (NTC-001, NTC-002). Withdrawal is also possible at the fiduciary (4.8). Expiry is recorded by CM-A and observed by the fiduciary (EXP-001 to EXP-004).
* **Relay (RLY-\*, RCP-\*).** Every relayed hop is attested, and a dispatch that fails produces a signed failure statement (4.10).
* **Erasure (HLD-\*, FAN-\*, ERQ-\*, TRG-\*, RET-\*).** Push and pull modes both exist; deadlines remain out of scope. The directive and receipt carry a trigger code, and mandatory minimum retention is reported as a legal-hold basis (4.10).
* **Data leg (DL-\*).** DL-001 to DL-007 are Core (4.5); DL-008 is `lawful-basis/1`.
* **Records kept by the CM (REC-\*).** REC-001 and REC-002 (`rights-grievance/1`) and REC-003 (`fiduciary-sharing/1`); see 4.7 and 4.9. The audit bundle (CON-001) is Core.
* **Continuity (CON-\*, LCY-\*).** CON-001, CON-002 and CON-005 are Core; the move is `lifecycle/1` (LCY-007 to LCY-010). See 4.11.
* **Packs.** Representation (REP-\*), lifecycle (LCY-\*), rights and grievance (RGT-\*, REC-\*), lawful basis and direct consent (LBS-\*, DL-008), sharing (SHR-\*). See 4.4, 4.7, 4.9 and 4.11.
* **Withdrawal at the fiduciary (WFD-\*).** See 4.8.
* **Security and privacy (SEC-\*, BLD-\*).** SEC-001 to SEC-003 stand. SEC-004 handles a compromised signing key: it stays listed as compromised, and only a relay attestation under another key can vouch for an artefact signed before the compromise. SEC-005 limits what CM-B keeps after relaying. SEC-006 binds a CM's certificate to its registry entry. `BLD-001` and `BLD-002` stand. `BLD-003` is **rewritten**: personal data moves between principal and fiduciary and between fiduciary and processor, never through a CM, and never with the consent handle.
* **Notice (NTC-\*).** **NTC-001** The notice is a document that travels in the consent request. It carries its id, its language and the link where the principal can withdraw (Rule 3(c)(i)); the itemised data, the purposes, the retention and the plain-language text are the fiduciary's own members of the same document. `notice_sha256` is the SHA-256 of its RFC 8785 serialisation. The links for exercising rights and for complaining to the Board (Rule 3(c)(ii) and (iii)) are RGT-008 in `rights-grievance/1`. **NTC-002** CM-A verifies the hash and the id, shows the link to the principal, copies `language` and `withdrawal_url` into the PCA and keeps the document. Whether the means of withdrawal is as easy as giving consent is a legal reading and is not testable **[LEGAL-REVIEW]**.
* **Roles (ROL-\*).** One role per node; immutable; enforced at both ends (6.5). A fiduciary may call another fiduciary only under a live share artefact (SHR-002).

### 4.4 Principals without a handle (decision D6)
The network must not assume every principal holds a handle at a CM.

| Mode | Consent obtained | Subject reference on the data leg | Evidence |
|---|---|---|---|
| **Via CM** (default) | Through CM-A; PCA and events | `CM_TOKEN`: the opaque subject token minted for this principal and this fiduciary | PCA and event chain from CM-A |
| **Direct** (`lawful-basis/1`) | By the fiduciary's own CMS, without a CM | `FID_ID`: an opaque id the fiduciary mints | A **fiduciary-issued** consent record, signed like a PCA, with no handle and no CM, issuer role DF; its events are signed by the fiduciary and its receipts bind to them (LBS-001 to LBS-005) |

A principal may also be **represented**: a parent or lawful guardian consents for a child or a person with a lawful guardian, and a nominee may act under Rule 14(4). The record then carries `acted_by` (`representation/1`, 4.7). **Direct consent requirements (LBS-\*, `lawful-basis/1`).**
* **LBS-001** A direct consent artefact is a compact JWS signed by the fiduciary: `issuer_role` `DF`, a fiduciary-minted subject token, no handle and no CM, the same purposes and retention as a PCA, and a notice that follows NTC-001 and NTC-002. It is immutable.
* **LBS-002** Its lifecycle is a hash-chained event sequence signed by the fiduciary, whose `iss` equals the artefact's. No CM holds, relays or attests any of it.
* **LBS-003** On withdrawal or expiry the fiduciary stops, signs the event, erases as in 4.10 and signs a receipt with the trigger `WITHDRAWAL` and the hash of its own `WITHDRAWN` event (or `EXPIRY` and the hash of its own `EXPIRED` event). There is no directive and no relay, so the receipt goes to no CM.
* **LBS-004** Data-leg messages about such a principal carry `subject_ref.scheme` `FID_ID` and the artefact as basis.
* **LBS-005** The fiduciary keeps the record and, on request, exports it as an audit bundle in which the direct consent takes the place of the PCA.

The data leg and the erasure leg carry a `subject_ref {scheme, id}` and do not care which mode produced it. The **handle never leaves the CM channel**: it is not sent to processors, because it is a cross-fiduciary identifier and would let processors correlate a person (PRI-002).

### 4.5 The data leg (D1)

**What.** Personal data moving between a fiduciary and its processors (and processors' replies) while consent is in force.

**Requirements** (DL-001 to DL-007 are Core; DL-008 is `lawful-basis/1`).
* **DL-001** Data MUST NOT be carried by, addressable on, or stored at a CM node (role lock).
* **DL-002** A data contract is authored by the **receiving** node and names the `purpose_codes` it serves, its schema, and its per-field PII handling.
* **DL-003** Every data message carries a **basis reference** `dpdp_ref` (6.3): the consent artefact it rests on (`artefact_id`) or, with `lawful-basis/1`, a lawful-basis code (DL-008), together with `subject_ref` and `purpose_code`. `subject_ref` is the opaque subject token and never the handle. A message without a basis, or with a purpose outside the contract's, is refused (`ERR_BASIS_MISSING`).
* **DL-004** The receiving application MUST stop processing and erase under an `artefact_id` on receipt of a directive (existing FAN duties). The node does not refuse data on the basis of consent state; that duty lies with the application.
* **DL-005** Replies from the receiver are governed like requests; PII handling is declared by the contract author.
* **DL-006** Per-record exchange uses the **sync** lane; batch exchange uses the **async** lane (node binding). A batch carries one basis reference or one per record; every record is bound to a `subject_ref`. Same contract model, same consent reference.
* **DL-007** The fiduciary stays accountable for its processors; the signed acknowledgement and receipt are evidence, not a transfer of liability **[LEGAL-REVIEW]**.
* **DL-008** (`lawful-basis/1`) **Processing without consent.** Where a use does not rest on consent (for example a legal obligation, a State function or a medical emergency; the codes are `VOLUNTARY_PROVISION`, `STATE_BENEFIT`, `STATE_FUNCTION`, `LEGAL_OBLIGATION`, `JUDICIAL_ORDER`, `MEDICAL_EMERGENCY`, `PUBLIC_HEALTH`, `DISASTER_RESPONSE` and `EMPLOYMENT`, one for each legitimate use in section 7(a) to (i) of the Act, plus an `EXEMPT_` code for each ground in section 17(1)(a) to (f) **[LEGAL-REVIEW]**), the message carries `basis: LAWFUL_BASIS` and a code in place of an artefact, with the header `DPDP-Extension: lawful-basis/1`. A receiver without the pack answers `ERR_EXTENSION_UNSUPPORTED`. No PCA is created, no CM is involved, and the withdrawal path does not apply. Erasure then follows the fiduciary's retention rules, not a directive.

### 4.6 Non-functional requirements

| Area | Requirement |
|---|---|
| **Content-blindness** (data-blindness) | A CM node holds no personal data content held by fiduciaries, by role lock and by a no-PII guard on every CM-hosted contract. It does hold principal identity, handle mappings and consent records, as a fiduciary for those records **[LEGAL-REVIEW]**. Verified by an assertion in tests ("CM holds 0 personal-data content fields (identity and consent records only)") |
| **Evidence** | Every artefact is signed, timestamped and independently verifiable offline; retention seven years **[LEGAL-REVIEW]** |
| **Integrity and replay** | Per-message signatures, freshness window, nonce or sequence, idempotent handlers |
| **Availability** | A down peer must degrade into a visible, retried, escalated state; never silent loss, never a false completion |
| **Honesty** | A receipt never says "complete" while a processor is unconfirmed or a hold exists |
| **Interoperability** | Adding a participant requires no change at any other participant |
| **Observability** | Every message and decision is recorded on both ends and exportable as a trace |
| **Safety of test mode** | Synthetic data and test keys only; cannot be pointed at real principals |
| **Performance** | Interactive steps within the sync timeout (default 10 s); not a load target. |
| **Portability** | Role applications can be written in any language; only the node and the artefact library are shared |

### 4.7 Lifecycle and rights events (renewal, expiry, nominee, access, correction, grievance)

*Basis is the author's reading of the Gazette text, **[LEGAL-REVIEW]**: Rule 14(2) and 14(4) have the principal exercise access, correction and nomination **with the Data Fiduciary**, through the means it publishes; Rule 14(3) requires both the fiduciary **and the Consent Manager** to publish a grievance system with a response time of up to 90 days; First Schedule Part B items 3 and 4 require the CM to keep the principal's consent record, give access to it, provide it in machine-readable form and keep it at least seven years.*

**Principle.** The **fiduciary executes** a right over data. The **CM records, relays and evidences**, and gives the principal one place to see every request and its status. **Data content never crosses a CM.** Where a right involves changed data (correction), it rides the data leg.

| Event | Starts at | Executed by | What the rail carries |
|---|---|---|---|
| **Renewal** (`lifecycle/1`) | Principal at CM-A, or a fiduciary request | CM-A issues; fiduciary applies | A new PCA whose `supersedes` names the old one, with a later `exp` and identical terms. The request carries `renews`. The old chain ends in an `UPDATED` event that names the new artefact. No erasure follows (LCY-001 to LCY-004) |
| **Expiry** (Core) | The PCA's `exp` | The fiduciary stops at `exp` whether or not it has been told; CM-A signs `EXPIRED` | The event, delivered through CM-B. Erasure afterwards is the fiduciary's decision under its retention policy; if it erases, its receipt carries the trigger `EXPIRY` (EXP-001 to EXP-004) |
| **Nominee or guardian** (`representation/1`) | Fiduciary's own means (Rule 14(4)); at the CM per its terms; for a child or a person with a lawful guardian, when consent is given (Rules 10 and 11) | Fiduciary verifies; CM-A checks entitlement | An opaque `acted_by {role, ref}` on events, withdrawal requests and rights records, and for a guardian a `verification {method_code, verified_at, evidence_sha256}`. The evidence itself stays with the fiduciary. No identity in payloads (REP-001 to REP-004) |
| **Erasure request** (`rights-grievance/1`) | Principal, at the fiduciary (Rule 14(2)) | Fiduciary | A rights record of type `ERASURE`. If the request ends a purpose, it is treated as a withdrawal of that purpose (4.8). Otherwise the fiduciary erases the data and signs a receipt with the trigger `PRINCIPAL_ERASURE_REQUEST`; no event is signed and the consent is unaffected. It erases unless retention is necessary for the specified purpose or for compliance with law (Act s.12(3)): a statutory hold is reported as `retained_under_legal_hold`, and data kept for a purpose that stays in force as `retained_for_purpose` with the status `PARTIAL_PURPOSE_RETAINED`, which the verifier checks against the artefact (RGT-006) |
| **Purpose served or inactivity** (`lifecycle/1`) | The fiduciary | The fiduciary | A receipt with the trigger `PURPOSE_SERVED`, `served_purposes` and optionally an inactivity code from the Third Schedule. CM-A records it and changes no consent state. The 48-hour warning to the principal (Rule 8(2)) is the fiduciary's own and is outside the protocol (LCY-005, LCY-006) |
| **Access** (`rights-grievance/1`) | Fiduciary's means (Rule 14(2)); the CM record at CM-A | Fiduciary answers; CM-A serves its record | CM side: the audit bundle and the principal export, machine readable and verifiable offline (CON-001, REC-002). Fiduciary side: an optional signed listing of the processors and the other fiduciaries that received data under an artefact, with the purposes and the categories of data (RGT-005, Act s.11(1)(b)) |
| **Correction** (`rights-grievance/1`) | Fiduciary's means | Fiduciary, then its processors | A **correction directive** on the data leg (new values are personal data), with signed processor acknowledgements. The CM receives only a `CORRECTION` rights record (RGT-004) |
| **Grievance** (`rights-grievance/1`) | Principal, at the fiduciary or at the CM | Whoever it is addressed to; the other is told | A metadata record with chained, signed statuses (RGT-001 to RGT-003) |

**The rights record (common pattern).** A compact JWS, signed by the party the request was made to. Its fields are `record_id`, `type` (`ACCESS`, `CORRECTION`, `GRIEVANCE`, `ERASURE`, `REFUSAL`), `artefact_id` (for `REFUSAL`, the refused `request_id`), `subject_ref`, `category_code`, `received_at`, `status` (`RECEIVED`, `IN_PROGRESS`, `COMPLETED`, `REJECTED` with a `reason_code`, `ESCALATED`), `seq`, `prev_record_sha256` and an optional `acted_by`. **Metadata only and no free text**, because free text can carry personal data (`ERR_PII_IN_PAYLOAD`). Nomination under Rule 14(4) is made with the fiduciary. So the protocol has no record type for it. It records only who acted (`acted_by`). Each status is chained to the previous one. It moves only along permitted paths: RECEIVED to IN_PROGRESS, COMPLETED, REJECTED or ESCALATED; and ESCALATED back to IN_PROGRESS, COMPLETED or REJECTED. Each hop carries a relay attestation. So the signed times can evidence the 90-day clock. The protocol itself sets **no deadlines**.

**Requirements.** Each carries its tier: Core, or the pack named.
* **Expiry (Core).** **EXP-001** CM-A MUST sign an `EXPIRED` event for a current artefact once its `exp` has passed, and not earlier than `exp` less the clock skew. It delivers the event to the fiduciary through CM-B, which attests the delivery. **EXP-002** A fiduciary MUST NOT process data under an artefact after its `exp`, whether or not it has received the event, and MUST record when it stopped, which MUST NOT be later than `exp` plus the skew. **EXP-003** If it erases after expiry, it mints its own `erasure_request_id`, and its receipt carries the trigger `EXPIRY` and the hash of CM-A's `EXPIRED` event, and no directive times. **EXP-004** CM-A accepts such a receipt for an id it did not mint only if the artefact's last event is its own `EXPIRED` event and the hash matches. A record whose last event is `WITHDRAWN` or `EXPIRED` is an audit record. Its `exp` is evaluated at its last event that is not `EXPIRED`. So the record of a finished consent stays verifiable (SIG-004).
* **Renewal and purpose served (`lifecycle/1`).** **LCY-001** A renewal is a new PCA that supersedes the old one. It expires later. It has the same purposes, retention, fiduciary, CM and principal. The notice may be newer. It starts its own chain with `GRANTED`. **LCY-002** A request may carry `renews`. CM-A checks that it names an artefact it issued for the same principal and fiduciary, and that the artefact has not been withdrawn. Otherwise it treats the request like an unknown handle, so nothing is revealed (SEC-003). **LCY-003** CM-A appends to the old chain an `UPDATED` event that names the new artefact; it is the old chain's last event. **LCY-004** The fiduciary continues under the new artefact, with no erasure; its data-leg messages carry the new artefact as basis. **LCY-005** A fiduciary may erase because a purpose is served, or because the principal has been inactive for the period the Rules set. It raises that itself. It mints an `erasure_request_id` and signs a receipt. The receipt carries the trigger `PURPOSE_SERVED`, `served_purposes` that are purposes of the artefact, and optionally an inactivity code (illustrative: `THIRD_SCHEDULE_ECOMMERCE`, `THIRD_SCHEDULE_GAMING`, `THIRD_SCHEDULE_SOCIAL_MEDIA`, the three classes of the Third Schedule, each three years from the principal's last approach). **LCY-006** CM-A accepts such a receipt for an artefact it issued, keeps it, and changes no consent state.
* **Representation (`representation/1`).** **REP-001** An event, withdrawal request or rights record made for another person carries `acted_by`, a role (`PRINCIPAL`, `NOMINEE`, `GUARDIAN`) and an opaque `ref`; no identity appears in a CM payload. **REP-002** A guardian's `acted_by` carries `verification` (a method code, `verified_at` not later than the event, and the hash of the evidence); the evidence never enters a CM payload; other roles carry none. **REP-003** A withdrawal request by a nominee or guardian carries `acted_by`, and CM-A copies it verbatim into the `WITHDRAWN` event. **REP-004** A `GRANTED` event for a consent given on behalf of another carries a verified guardian; the PCA's principal is the person whose data it is.
* **Rights (`rights-grievance/1`).** **RGT-001** the record is metadata only, with no free text; **RGT-002** statuses are chained and move only along the permitted paths; **RGT-003** each status is relayed through CM-B with an attestation, and CM-A keeps it with the consent; **RGT-004** a correction goes to each processor on the data leg and is acknowledged with a signed acknowledgement, and the CM receives only a `CORRECTION` record; **RGT-005** the CM's bundle and export are the machine-readable copy of its record, and a fiduciary may serve a signed listing of the processors and the other fiduciaries that received data under an artefact, with the purposes and the data categories; **RGT-006** erasure requested at the fiduciary is a withdrawal if it ends a purpose, and otherwise the fiduciary erases what no purpose in force needs and signs a receipt with the trigger `PRINCIPAL_ERASURE_REQUEST`, with no event, reporting anything it keeps for a purpose or by law; **RGT-007** the records for an artefact are in its audit bundle; **RGT-008** a fiduciary that supports the pack puts `rights_url` and `complaint_url` (both https) in its notice, and CM-A copies them into the PCA; **RGT-009** the protocol sets no deadline.
* **Records kept by the CM.** **REC-001** CM-A keeps every denial notice it issues, so that consents given, denied and withdrawn are all on record (Part B item 3); **REC-002** the principal's whole record is available in machine-readable form as a principal export, kept at least seven years **[LEGAL-REVIEW]** (Part B item 4) (both `rights-grievance/1`); **REC-003** sharing notices are kept and exported (`fiduciary-sharing/1`).

**Services (see 6.7).** Rights records move on the relay path (`POST /rights/record` in the REST binding; `relay.rights.record`, `fid.rights.record` and the status services in the node binding). A correction goes from the fiduciary to each processor (`POST <processor_base>/correction`) and is acknowledged with a signed `correction-ack`.

**What stays out.** Executing the right (finding, correcting, producing the data), identifying the principal at the fiduciary, deciding whether a nominee is valid, and statutory deadlines.

### 4.8 Withdrawal at the fiduciary's portal (J13)

**Principle (D11).** CM-A is the system of record and the **only signer** of consent events. A principal who withdraws in the fiduciary's own portal makes a withdrawal the fiduciary must honour without delay, and the CM must record. The fiduciary therefore **does not wait for the CM**: the reference implementation stops first and asks second.

1. The principal withdraws in the fiduciary's portal. The fiduciary authenticates her by its own means (Rule 14(1)).
2. The fiduciary stops processing the withdrawn purposes without delay, without waiting for CM-A, and records the time (WFD-001, `processing_stopped_at`).
3. The fiduciary sends a signed withdrawal request (`POST /withdrawal/request`; `relay.withdrawal.request` in the node binding) to CM-B: `request_id`, `artefact_id`, the fiduciary's id, the subject token, the withdrawn purposes, `requested_at` and `initiated_via: FIDUCIARY_PORTAL`. CM-B forwards it to CM-A (`cm.withdrawal.request`) and, once CM-A has accepted it, answers the fiduciary `PENDING` with a relay attestation for the `WITHDRAWAL_REQUEST` hop. If CM-B cannot deliver, it answers with a signed `DISPATCH_FAILED` statement instead (RLY-005).
4. CM-A accepts the request only from the fiduciary named in the artefact, holding its subject token, and only for purposes that were granted (WFD-003). It signs the `WITHDRAWN` event itself, recording `initiated_via` and `requested_at`, and updates state.
5. The normal erasure directive follows CM-A to CM-B to the fiduciary. The fiduciary has already stopped, so it treats the directive as confirmation (WFD-004), purges, fans out to processors and sends the chained receipt, which reports `processing_stopped_at`, `withdrawal_requested_at` and `directive_received_at`.

**Requirements (WFD-\*).**
* **WFD-001** On accepting a principal's withdrawal, the fiduciary MUST cease processing the withdrawn purposes without delay, within a reasonable time (Act s.6(6)), and MUST NOT wait for CM-A **[LEGAL-REVIEW]** (the ease-of-withdrawal duty). The time it stopped MUST NOT be later than the time the directive reaches it; the two times are the evidence of how long it took.
* **WFD-002** The fiduciary MUST send a signed withdrawal request to its CM. It MUST NOT sign a consent event.
* **WFD-003** CM-A MUST accept a withdrawal request only from the fiduciary named in the artefact, holding its subject token, and only to narrow consent, never to widen it. It MUST record `initiated_via`.
* **WFD-004** The directive that follows is idempotent on `artefact_id` and the withdrawn purposes. The receipt reports both the request time and the directive time.
* **WFD-005** If CM-A cannot be reached, CM-B returns its failure statement and the fiduciary escalates. The fiduciary stays stopped. No receipt can exist until CM-A has recorded the withdrawal and issued a directive, because a receipt is keyed by the directive's `erasure_request_id`. Until then the fiduciary's evidence is its signed request, its own record of when it stopped, and CM-B's failure statement.
* **WFD-006** A withdrawal made at both ends at once produces one event: the second request returns the existing event and is a no-op.

The request proves that a fiduciary holding the artefact's subject token asked, not that the principal did. That limits the harm to narrowing a consent the fiduciary is already party to; verifying the principal is the fiduciary's duty under the Rules **[LEGAL-REVIEW]**.

### 4.9 Sharing between fiduciaries (J14, `fiduciary-sharing/1`)

Part B item 1 of the First Schedule lets a principal give consent "directly to such Data Fiduciary or through another Data Fiduciary onboarded onto such platform, who maintains such personal data". The **source** fiduciary holds the data. The **transferee** fiduciary requests it.

1. The transferee asks its CM-B for consent with a `share` block: the source's fiduciary id and name and, where known, the source's CM.
2. The principal approves at CM-A. One PCA binds both fiduciaries: `data_fiduciary` is the transferee and `share.source` is the source. CM-A delivers it to the transferee as usual and to the source through the source's own CM-B, in a delivery form that has no `request_id` because the source made no request. Each CM-B attests its delivery.
3. The source sends the data directly to the transferee over a data contract **authored by the transferee**. The data message carries the share artefact as its basis (DL-003) and the subject token minted for the transferee. The transferee accepts it only from the source named in a live artefact, for a purpose the principal granted (SHR-002).
4. The source sends its CM-B a signed, metadata-only sharing notice (artefact, source and transferee ids, categories, time, no content), which is relayed to CM-A with an attestation (`POST /share/notice`). CM-A keeps it with the principal's record (REC-003).
5. Withdrawal reaches both fiduciaries through their own CMs. The source stops sending; the transferee erases and fans out to its processors as usual. Each receipt says whether the source or the transferee signed it.

**Requirements (SHR-\*).**
* **SHR-001** A consent that moves data between fiduciaries MUST name both in one PCA, and the two MUST be different fiduciaries. Both MUST verify it.
* **SHR-002** A fiduciary-to-fiduciary data message is valid only under a live PCA that names the sender as source and the receiver as transferee, for a granted purpose and the transferee's subject token. The contract ends when the artefact is withdrawn or expires.
* **SHR-003** The CM carries the share consent and the sharing notice but never the data (DL-001).
* **SHR-004** The source MUST stop sending on a directive or on expiry, and its sharing notices MUST NOT be dated after the event that ended the consent. The transferee's receipt covers its own holds and processors, and every receipt carries `fiduciary_role`.
* **SHR-005** The sharing notice is signed by the source and carries no personal data content (`ERR_PII_IN_PAYLOAD`). Its categories are among those the principal granted.

### 4.10 Erasure triggers, mandatory retention and failure evidence (C16)

**Triggers (TRG-\*).** The erasure receipt carries a `trigger`, and a directive carries one too. `WITHDRAWAL` is the Core trigger: CM-A issues the directive and the receipt answers it. `EXPIRY` is raised by the fiduciary after expiry and appears on the receipt only (EXP-003). `PURPOSE_SERVED` (including the inactivity periods of the Third Schedule) belongs to `lifecycle/1` and `PRINCIPAL_ERASURE_REQUEST` to `rights-grievance/1`; both are raised by the fiduciary and appear on the receipt only.
* **TRG-001** A directive without a trigger is refused. Only `WITHDRAWAL` is issued by a CM; the others are raised by the fiduciary and recorded on its receipt, which carries the trigger of what it answers.

**Mandatory retention (RET-\*).** Rules 6(1)(e) and 8(3) require personal data, traffic data and logs to be kept for at least one year, by the fiduciary and its processors. An erasure therefore normally ends `PARTIAL_WITH_LEGAL_HOLD` for the logs concerned, and that is a correct outcome, not a failure.
* **RET-001** Data kept under this duty is reported in `retained_under_legal_hold` with the basis code `MIN_RETENTION_LOGS` and a `retain_until` date that is not earlier than the receipt's `completed_at`. The illustrative basis codes are `IN_CGST_ACT_2017_SEC_36` (GST invoices and accounting records), `IN_IT_ACT_1961_SEC_44AA` (income tax books), `IN_PMLA_2002_SEC_12` (anti-money-laundering records) and `MIN_RETENTION_LOGS`; all are **[LEGAL-REVIEW]**.
* **RET-002** A processor reports its own holds, with the same basis codes, in its signed acknowledgement. The fiduciary's receipt includes every one of them.
* **RET-003** The CM's seven-year record is separate from, and does not extend or shorten, a fiduciary's retention.

**Failure evidence (RLY-\*).**
* **RLY-004** CM-B attests every hop it relays. The hops are the consent delivery, the erasure directive, the receipt return, a fiduciary's withdrawal request and a lifecycle event. In the packs they also include a rights record and a sharing notice. Each attestation has received and dispatched times. Each is bound by hash to what was relayed.
* **RLY-005** If CM-B cannot dispatch after its retries, it signs a relay statement with `outcome: DISPATCH_FAILED`, a reason code (`RECIPIENT_UNREACHABLE`, `RECIPIENT_TIMEOUT` or `RECIPIENT_REJECTED`), the number of attempts and the time of the last one, and returns it to the party that sent the item, in the failing response. The sender treats the item as escalated, not delivered. The failure is on record at both ends. The statement proves what CM-B says it tried. It does not prove that the recipient was down.

### 4.11 Continuity: CM exit, move and Board action (J10, C17)

**The bundle.** A principal's record is an **audit bundle** for each artefact. It verifies offline. It holds: the PCA (or a fiduciary-issued direct consent), the events, any erasure request, the receipts, the relay attestations, the withdrawal request, the rights records and sharing notices, any import attestation, and a **snapshot of the key sets** of every issuer whose artefact appears, including retired and compromised keys with their state, so verification does not depend on the issuer still running. The **principal export** (`rights-grievance/1`) gathers every bundle with the denial notices and the rights records.

**Planned exit or move.**
1. The CM sets its registry status to `RETIRING`, then `RETIRED`, and names a `successor_cm_id` where there is one. Peers route a `RETIRED` entry to an active successor, following at most three hops, and refuse a `SUSPENDED` or `REVOKED` one (CON-005).
2. For each live artefact, the CM signs a final `TRANSFERRED` event naming the successor and the `iss` its events will use. It sends the bundles in chunks (`POST /migration/transfer`; `cm.migration.transfer` in the node binding). The successor checks that the reassembled bytes match the announced hash, verifies every bundle offline, imports them and returns a signed import attestation (LCY-009). Ended artefacts stay with the principal's own export.
3. The successor's first event chains from the `TRANSFERRED` event (`prev_event_sha256`), with its own issuer. No earlier artefact is re-signed (LCY-008).
4. The successor answers for the handles of the principals it imported, and peers reach it through the registry (LCY-010). A fiduciary's copies of the artefacts stay valid.

**Board action.** If the Board suspends or cancels a CM (Rule 4(5)), the registry marks it `SUSPENDED` or `REVOKED` and peers refuse it at request time (DIR-005). The principal's own copy of the bundle remains verifiable. Where the Board names a successor for a cancelled CM, whether peers should follow it is open **[LEGAL-REVIEW]**; version 0.1 does not.

**Requirements.**
* **CON-001** (Core) The bundle MUST be exportable in machine-readable form on the principal's request and MUST verify offline, using the embedded key-set snapshot.
* **CON-002** (Core) A retired CM's artefact keys MUST stay published, by the registry if the CM no longer can, for at least the record retention period **[LEGAL-REVIEW]** (extends SIG-005). A verifier reads a `RETIRED` CM's keys from the registry.
* **CON-005** (Core) The registry entry carries `status` (`ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED`) and an optional `successor_cm_id`, and a `jwks_uri` when `RETIRED`. Routing follows `successor_cm_id` from a `RETIRED` entry.
* **LCY-007** (`lifecycle/1`) In a planned move the CM sets `RETIRING` and then `RETIRED`, names its successor, and signs a final `TRANSFERRED` event for each live artefact, naming the successor and the `iss` its events will use.
* **LCY-008** A `TRANSFERRED` event ends the chain at the old CM and is the `prev_event_sha256` of the successor's first event for the same artefact, whose `iss` is the one named. `TRANSFERRED` is not a terminal state, and nothing earlier is re-signed.
* **LCY-009** The hand-over is in chunks. The reassembled bytes are a JSON array of audit bundles. They MUST hash to the announced `bundle_sha256`. The successor MUST verify the hash and every bundle offline before it imports anything. It MUST then return an import attestation, signed under its own key. The attestation names the migration, the hash and the artefacts imported.
* **LCY-010** After the import the successor answers for the handles of the principals it imported, including handles on the old domain; peers reach it through the registry, and earlier artefacts stay valid.

## 5. Information view

| Entity | Held by | Notes |
|---|---|---|
| Principal, **handle** (`alias@cm_domain`) | CM-A | Never leaves the CM channel |
| **Subject token** (`CM_TOKEN`) | CM-A (mapping), fiduciary, processors | Minted per principal and fiduciary |
| **Notice document** and `notice_sha256` | Fiduciary; CM-A keeps a copy | Travels in the request; CM-A verifies it by hash and shows the withdrawal link (NTC-001, NTC-002) |
| **PCA** (JWS, immutable) | CM-A (system of record); fiduciary holds a copy | |
| **Consent event** (JWS, hash-chained) | CM-A; fiduciary copy | GRANTED, UPDATED, WITHDRAWN, EXPIRED, and TRANSFERRED (`lifecycle/1`) |
| **Denial** (JWS) | CM-A; fiduciary copy | |
| **Erasure directive** | CM-A to fiduciary; fiduciary to processors | Carries `artefact_id` and token only |
| **Rights record** (metadata, chained signed statuses) | CM-A and fiduciary | Access, correction, grievance, erasure, refusal; no free text; see 4.7 |
| **`acted_by`** (opaque role and ref) | On events, withdrawal requests and rights records | Principal, nominee or guardian; no identity in payload |
| **Withdrawal request** (signed) | Fiduciary to CM-A | Fiduciary-portal withdrawal; CM-A signs the event (4.8) |
| **Basis reference** | Travels with each data message | Consent artefact or lawful-basis code (4.5) |
| **Share artefact and sharing notice** | CM-A, both fiduciaries | One PCA names source and transferee; the notice is metadata only (4.9) |
| **Guardian verification** (method, time, hash) | On the event; evidence stays at the fiduciary | 4.7 |
| **Relay failure statement** (JWS) | CM-B signs; originator keeps | `DISPATCH_FAILED` (4.10) |
| **Audit bundle**, **principal export**, **`TRANSFERRED` event** and **import attestation** | Principal; old and successor CM | 4.11 |
| **Processor ack** (JWS) | Processor; fiduciary copy | Includes the processor's own holds |
| **Receipt** (JWS, chained) | Fiduciary; copy at CM-A | `purged_categories` vs `retained_under_legal_hold` |
| **Relay attestation** (JWS) | CM-B signs; CM-A keeps | Received and dispatched times, bound to the event by hash |
| **Data contract** | Receiving node | Receiver-authored, frozen once invited |
| **Consent reference** | Travels with each data message | 6.3 |
| **Registry entry and snapshot** | Registry operator; cached by every node | 8.2 |

## 6. Technical design: architecture

### 6.1 Overview

![Figure 1. The network at a glance: role-locked nodes, a registry that is not in the message path, a content-blind consent plane and a data plane.](diagrams/fig-architecture.svg)

*Figure 1. The network at a glance: role-locked nodes, a registry that is not in the message path, a content-blind consent plane and a data plane.*

* **Node** (role-locked; any conforming implementation, with DX Node as the reference): identity, signed peer messages, channels from the registry, governance of every exchange, delivery, audit.
* **Role application**: business logic of the role. Talks to **its own node only**: calls out through the Client API; is called in through a **responder URL** (sync) and a **collect or hook interface** (async).
* **Artefact library** (shared): JCS canonicalisation, JWS sign and verify (EdDSA, ES256; RS256 refused), chain and receipt verification. One tested implementation, validated by the shared vectors, available to node and apps.

### 6.2 Responsibilities

| Concern | Node (reference: DX Node) | Role application |
|---|---|---|
| Peer identity, signatures, freshness, replay | **Yes** | |
| Trust and partner status | **Yes** (from registry) | |
| Channels (contracts) and who may use them | **Yes** (from profile and registry) | |
| Role lock | **Yes** | |
| L1 structure, L2 PII on every exchange | **Yes** | Declares fields |
| Delivery, retry, ordering (async); timeout, breaker (sync) | **Yes** | Retry policy for failures it must escalate |
| Artefact signing keys and signing by key reference | **Yes** (custody) | Requests signatures |
| Consent and lifecycle decisions, record storage, receipts, legal hold, escalation | | **Yes** |
| Principal-facing UI | | **Yes** (CM, fiduciary) |
| Audit trail and trace | **Yes** (transport level) | Business level |


![Figure 2. Inside a node: the node supplies trust, channels, governance and delivery; the role application keeps every decision.](diagrams/fig-node.svg)

*Figure 2. Inside a node: the node supplies trust, channels, governance and delivery; the role application keeps every decision.*

### 6.3 Message formats

**Protocol message body** (both lanes):
```json
{ "dpdp": "1.0", "service": "relay.consent.decision", "message_id": "uuid",
  "correlation_id": "uuid", "sent_at": "...Z",
  "artefacts": [ "<compact JWS>" ],
  "body": { "...service-specific fields, validated by the contract schema..." } }
```
The envelope has a JSON Schema, `message-envelope.schema.json`. A node checks the whole message against a service's request schema, not only the body. So a profile's schema for a service describes the envelope and closes its `body`.

Artefacts are JWS with `typ` per kind (`dpdp-pca+jwt`, `dpdp-event+jwt`, `dpdp-ack+jwt`, `dpdp-relay+jwt`, ...). The transport signature (node) proves **who sent the message**; the JWS proves **who issued the artefact**. They are different keys and different jobs.

**Data message** (data leg):
```json
{ "dpdp_ref": { "basis": { "type": "CONSENT", "artefact_id": "pca_..." },
                "subject_ref": { "scheme": "CM_TOKEN", "id": "sub_..." },
                "purpose_code": "..." },
  "payload": { "...business fields..." } }
```
For a use that does not rest on consent, `basis` is `{ "type": "LAWFUL_BASIS", "code": "..." }` (DL-008, `lawful-basis/1`); for a principal who consented directly, `subject_ref.scheme` is `FID_ID`. The basis reference and the data contract each have a JSON Schema; the field that carries the business data is the contract's choice. A batch (async) is a list of such messages, or one header plus records each carrying `subject_ref`.

### 6.3.1 Service payloads at a glance

Key fields only; the full bodies are the JSON Schemas of the wire contract. Signed objects travel in `artefacts[]`, never inside `body`. The caller's identity comes from the authenticated channel, not from `body`. Bodies carry no personal data (`ERR_PII_IN_PAYLOAD`).

| Service | `body` (key fields) | `artefacts[]` | Response |
|---|---|---|---|
| `relay.consent.submit` | `handle`, `notice{id, sha256, document}`, `purposes[]`, `retention`; with a pack, `renews` or `share` | none | `request_id`, `PENDING` |
| `cm.consent.request` | the same, plus `request_id`, `data_fiduciary` | none | `PENDING`, or an identical refusal for unknown handles |
| `relay.consent.decision` | `request_id`, `outcome` (GRANTED, UPDATED, DENIED) | PCA and event, or denial | node `Delivered` |
| `fid.consent.deliver` | as above | PCA, event, relay attestation | node `Delivered` |
| `relay.erasure.directive` | `erasure_request_id`, `artefact_id`, `opaque_subject_token`, `trigger`, `withdrawn_purposes` | WITHDRAWN event | `ACCEPTED` + relay attestation |
| `fid.erasure.directive` | same | WITHDRAWN event | 2xx = acceptance |
| `fid.lifecycle.event` | `artefact_id`, `event_type` | event (`EXPIRED`) | node `Delivered` |
| `proc.erasure.directive`, `fid.erasure.pending` | `erasure_request_id`, `artefact_id`, `opaque_subject_token` (pull: `limit`, `cursor`) | none | pull: `items[]`, `next_cursor` |
| `fid.erasure.ack` | `erasure_request_id` | processor ack | `ACCEPTED` |
| `relay.receipt.forward`, `cm.receipt.submit` | `erasure_request_id`, `artefact_id`, `erasure_status` | receipt, relay attestation | node `Delivered` |
| `relay.withdrawal.request`, `cm.withdrawal.request` | `request_id`, `artefact_id`, `withdrawn_purposes`, `requested_at`, `initiated_via` | signed request | `PENDING` |
| `*.rights.record`, `*.rights.status` | `record_id`, `type`, `artefact_id`, `subject_ref`, `category_code`, `status`, `acted_by` (no free text) | status receipt | node `Delivered` |
| `proc.correction.directive` | `correction_request_id`, `artefact_id`, `fields[]` (data leg only) | none | ack via `fid.correction.ack` |
| `relay.share.notice`, `cm.share.notice` | `artefact_id`, `transferee_id`, `data_categories`, `shared_at` | signed notice | node `Delivered` |
| `relay.failure.notice` | `failed_service`, `outcome: DISPATCH_FAILED`, `reason_code`, `attempts` | relay statement | node `Delivered` |
| `cm.migration.transfer` | `migration_id`, `successor_cm_id`, `bundle_sha256`, `chunk` | TRANSFERRED event | import attestation |
| `<owner>.data.<contract>` | business fields from the contract, with `dpdp_ref` (6.3) | none | per contract |
| `*.request.status` | the original id | none | `status`, `updated_at` |

**Design choices the specification must carry.** (1) In the node binding a decision returns on the channel (`relay.consent.decision`); the REST binding carries a `callback_url`, which must be on CM-B's domain (FLO-003). (2) In the node binding the processor acknowledgement returns through `fid.erasure.ack`; in the REST binding it is the push response, or a post to the pull acknowledgement endpoint. (3) CM-B attests every hop it relays, not only the erasure directive (RLY-004). (4) The authoritative `seq` and `receipt_seq` stay inside the signed JWS only. In the REST binding the sender copies them into a transport header (`DPDP-Seq`) as an ordering hint; the receiver MUST take the sequence from the JWS, so the header cannot disagree with the record. The node binding carries **no `DPDP-*` headers**: the service and the pack are read from the envelope, which the node's per-message signature already covers through the body hash, and the sequence is read from the JWS. A node therefore needs no change to its signature scheme to carry the profile. In the REST binding the headers are protected by the transport (SEC-001). (5) Handlers are idempotent by business id (6.9).

### 6.4 Trust and identity
* **Two key families per node.** *Transport key* (node identity; signs peer messages). *Artefact keys* (CM, fiduciary, processor signing keys; sign JWS). Both are listed in the registry entry; artefact keys as a JWKS with key ids and validity (retired keys stay published, SIG-005). Each key carries `alg` and `use`, as the key-set schema (`jwks.schema.json`) requires, so a verifier can check a registry-listed key set as it would any other.
* **Registry entry.** `node_id`, `role`, `fqdn`, `transport_public_key`, `artefact_jwks`, `status` (`ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED`), optional `successor_cm_id`, `profile_versions[]`; CM: `cm_id`, `domain` (the handle domain); DF: `intermediary_cm_id` (DIR-007) and optionally its declared processors; DP: none beyond the common fields.
* **Snapshot.** A JWS over the entry list with `issued_at`, `valid_until` (short, default well under 24 h), a signer key id, and a sequence number. Nodes verify, cache, refresh on a schedule, and keep the last good one if refresh fails (until `valid_until`).
* **Status at request time (DIR-005).** Checked against the cached snapshot on every call; the refresh interval bounds how late a suspension is seen.
* **Handle resolution.** CM-B maps `cm_domain` to a CM node through the registry. In the node binding the registry entry replaces the `/.well-known/dpdp-cm` fetch (it can remain as an optional cross-check). In the REST binding the registry snapshot carries `cm_id`, `domain`, `status`, an optional `successor_cm_id` and, for a `RETIRED` CM, a registry-hosted `jwks_uri` (CON-002); the directory entry at `/.well-known/dpdp-cm` carries the endpoints and the `extensions` list (DIR-008). The statuses are `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED` (the design's earlier `cancelled`) and `RETIRED`; a `RETIRED` entry routes to its successor (CON-005).
* **Node-to-node authentication.** DX per-message signature plus nonce or sequence (existing); target binding; mutual TLS at the connector (SEC-001). A CM's certificate carries exactly one `urn:dpdp:cm:<cm_id>` subject alternative name that must match an `ACTIVE` registry entry, and a signed artefact the sender issues itself must have an `iss` host equal to that entry's domain (SEC-006).

### 6.5 Role lock (D5)

| Role | May host | May call | Forbidden |
|---|---|---|---|
| CM | CM service pack only | Other CMs; callback services of its own fiduciaries | Any data contract; hosting or accepting a data-contract invitation; schemas outside the profile; non-synthetic data in test mode |
| DF | DF service pack; data contracts it receives | Its `intermediary_cm_id` for consent and withdrawal services; its processors; **another fiduciary only under a live share artefact** (SHR-002) | Calling another CM; calling CM-A directly; any other fiduciary |
| DP | DP service pack; data contracts it receives | The fiduciaries that use it (acks, pull) | Calling any CM |


![Figure 3. Role lock: who may reach whom.](diagrams/fig-rolelock.svg)

*Figure 3. Role lock: who may reach whom.*

* Role is chosen at node initialisation, **immutable**, and asserted by the registry entry. A peer trusts the **registry's** role for the sender, never the sender's claim.
* Enforced at **contract create, invitation accept, send (caller node) and receive (receiver node)**.
* CM nodes force a **no-PII guard** (BLD-001 heuristic) on every contract they host or receive.
* Negative scenarios are part of conformance (section 9).

### 6.6 Channels: contracts derived from a profile and the registry


![Figure 4. From pairwise handshakes (every fiduciary × every Consent Manager) to registering once: the registry plus role rules derive the channels.](diagrams/fig-channels.svg)

*Figure 4. From pairwise handshakes (every fiduciary × every Consent Manager) to registering once: the registry plus role rules derive the channels.*

* A **profile** (versioned, machine-readable) defines, per role, a **service pack**: for each service its id, owner role, **caller roles and relationship rule**, **lane** (sync or async), request schema, response schema, timeout or retry policy, ordering requirement, idempotency key.
* **Contract id** = name-based UUID of `profile_version + service + owner node_id` (the technique `CEF-EVENTS` already uses), so any node can address any partner's service without a lookup or an invitation.
* **Reconcile loop** on every registry refresh and node start:
  1. For my role, create or retire my own service contracts from the pack.
  2. For each registry entry E that is `active`: if E's role is allowed to call service S of mine under the relationship rule, mark E an Active participant; else suspended.
  3. For each registry entry that hosts services I may call, create the read-only local copy and mark myself a participant.
  4. For entries that became `suspended` or `retired`: suspend participation immediately.
* **Relationship rules** (examples): `df.intermediary_cm_id == caller.cm_id` (fiduciary may call only its CM-B); `caller in owner.declared_processors` (processor serves this fiduciary); `any registered CM` (CM to CM).
* **Terms stay frozen:** a new profile version produces new contracts; old ones run until retired.
* **Data contracts are not profile-derived.** The receiving node authors them and invites the sender. An invitation is allowed only to a registry-active node whose role may take part. It may be auto-accepted when it instantiates an approved template.

### 6.7 Service catalogue and lane choice


![Figure 5. The two lanes and what each carries.](diagrams/fig-lanes.svg)

*Figure 5. The two lanes and what each carries.*

**Rule of thumb.** **Sync** where the caller needs an answer *now* to decide or to prove something. **Async** where something must arrive eventually, in order, with evidence, and the caller should not wait. Calls stay small; artefacts are short.

| Owner | Service | Callers | Lane | Purpose | Why this lane |
|---|---|---|---|---|---|
| CM (as CM-B) | `relay.consent.submit` | its fiduciaries | sync | Submit a consent request; returns `request_id`, status `PENDING` | Fiduciary needs an instant "received, pending" |
| CM (as CM-A) | `cm.consent.request` | any registered CM | sync | Forwarded request; returns `PENDING` or an immediate refusal (unknown handle, anti-enumeration) | Instant ack or refusal; unknown handles look the same |
| CM (as CM-B) | `relay.consent.decision` | any registered CM | **async** | PCA with event, or denial, back to the requester's CM | Waits on a person; must not be lost |
| DF | `fid.consent.deliver` | its CM-B | **async** | Delivery of the decision, with relay attestation | Must get through if the fiduciary is briefly down |
| CM (as CM-B) | `relay.erasure.directive` | any registered CM | sync | Withdrawal directive; response carries the **relay attestation** (received, dispatched), because the fiduciary's acceptance is part of the sync chain | Fiduciary's "accepted" must return in the same call to be attested |
| DF | `fid.erasure.directive` | its CM-B | sync | Directive accepted by the fiduciary (2xx is the acceptance) | Acceptance is the 2xx |
| DF | `fid.lifecycle.event` | its CM-B | **async, ordered** | `EXPIRED` (a renewal arrives as a new PCA through `fid.consent.deliver`; the old chain's `UPDATED` stays at CM-A); sequence order protects the chain | Changes apply in order, none skipped |
| DP | `proc.erasure.directive` | fiduciaries it serves | **async** | Push mode (FAN-004); durable retry | Processor may be offline; retry until it gets through |
| DF | `fid.erasure.pending` | its processors | sync | Pull mode: list (FAN-006) | Processor wants the current list now |
| DF | `fid.erasure.ack` | its processors | sync or async | Signed processor acknowledgement (FAN-005, FAN-007) | Quick confirmation sync; a late one async |
| DF to CM | `relay.receipt.forward`, `cm.receipt.submit` | down-chain only | **async** | Receipt return path, with relay attestation | Slow trip; must not be lost; a second receipt follows if incomplete |
| DP or DF | `<owner>.data.<contract>` | per data contract | **sync** (per record) or **async** (batch) | Data leg | Record: caller needs acceptance at once. Batch: staged, retried, recorded at both ends |
| CM / DF | `relay.rights.record`, `fid.rights.record`, `relay.rights.status`, `cm.rights.status` | its CM-B, any registered CM (record); the fiduciary (status) | **async** | Rights records and status (4.7) | Durable, ordered, evidenced |
| DP | `proc.correction.directive` (and pull list, `fid.correction.ack`) | fiduciaries it serves | **async** | Correction on the data leg (4.7) | Same reasoning as erasure |
| CM (as CM-B) | `relay.withdrawal.request` | its fiduciaries (to CM-B) | sync | Fiduciary-portal withdrawal request (4.8) | The fiduciary needs an instant "received, pending" |
| CM (as CM-A) | `cm.withdrawal.request` | any registered CM | sync | Forwarded withdrawal request; CM-A signs the event | Instant acknowledgement, with a relay attestation |
| CM / DF | `relay.share.notice`, `cm.share.notice` | source fiduciary and its CM-B, any registered CM | **async** | Signed sharing notice for the CM's record (4.9) | Durable, ordered, evidenced |
| CM (as CM-B) | `relay.failure.notice` | any registered CM, its fiduciaries | **async** | `DISPATCH_FAILED` statement to the originator (4.10) | Must itself survive the failure it reports |
| CM | `cm.migration.transfer` | any registered CM | **async** | Bundle hand-over to a successor CM, with import attestation (4.11) | Large, retried, evidenced |
| any | `*.request.status` | original caller | sync | Poll status | Quick question, quick answer |

**Mapping to the REST binding.** Each service is one operation of the REST binding's OpenAPI descriptions, one for the Core operations and one for the packs. The REST binding has no lanes: an operation either answers at once or returns a signed item the caller keeps.

| Node service | REST operation | Differences |
|---|---|---|
| `relay.consent.submit`, `cm.consent.request` | `POST /consent/request` (fiduciary to CM-B, CM-B to CM-A) | The notice document travels in the request; the REST binding adds a `callback_url` on CM-B's domain |
| `relay.consent.decision` | `POST /consent/artefact` on CM-B's `callback_url` | The node binding returns the decision on the channel; both carry the PCA, event and chain head |
| `fid.consent.deliver` | `POST /consent/artefact` (CM-B to fiduciary) | Carries CM-B's attestation; a shared consent reaches the source in a second form with no `request_id` (`fiduciary-sharing/1`) |
| `relay.erasure.directive`, `fid.erasure.directive` | `POST /erasure/request` | 202 with CM-B's attestation, or 502 with a failure statement |
| `fid.lifecycle.event` | `POST /consent/event` | Carries `EXPIRED` (a renewal arrives as a new PCA; `UPDATED` stays at CM-A) |
| `proc.erasure.directive`, `fid.erasure.pending`, `fid.erasure.ack` | `POST <processor>/erasure`, `GET <fiduciary>/processor/erasure/pending`, `POST <fiduciary>/processor/erasure/ack` | Push and pull |
| `relay.receipt.forward`, `cm.receipt.submit` | `POST /erasure/receipt` | CM-B adds its attestation when forwarding |
| `relay.withdrawal.request`, `cm.withdrawal.request` | `POST /withdrawal/request` | CM-B answers after CM-A has accepted |
| `relay.rights.record`, `fid.rights.record`, status services | `POST /rights/record` | Each status is a record (`rights-grievance/1`) |
| `proc.correction.directive`, `fid.correction.ack` | `POST <processor>/correction` | Data leg, never through a CM |
| `relay.share.notice`, `cm.share.notice` | `POST /share/notice` | `fiduciary-sharing/1` |
| `relay.failure.notice` | none | The failing response carries the signed statement |
| `cm.migration.transfer` | `POST /migration/transfer` | Chunked, with the import attestation on the last chunk (`lifecycle/1`) |
| `*.request.status` | not defined in v0.1 | |

Registry fetch and offline verification are outside DX.

### 6.8 Interaction sequences


![Figure 6. Consent: request, decision and delivery.](diagrams/seq-consent.svg)

*Figure 6. Consent: request, decision and delivery.*

**Consent (J2).**
1. DF app to its CM-B: sync `relay.consent.submit` (notice hash, purposes, handle, fiduciary reference). CM-B app checks the fiduciary's registry status and that the payload carries no PII, resolves `cm_domain` to CM-A.
2. CM-B to CM-A: sync `cm.consent.request`; CM-A answers `PENDING`; CM-B answers the fiduciary `PENDING`.
3. CM-A asks the principal (outside the protocol). On a decision CM-A builds PCA and GRANTED event (or denial), signs them, and sends **async** `relay.consent.decision` to CM-B.
4. CM-B's app **collects** it, verifies, attests, and sends **async** `fid.consent.deliver` to the fiduciary, which collects, verifies offline, stores `artefact_id` and token (FLO-001).


![Figure 7. Withdrawal and erasure, including relay attestations and the receipt return path.](diagrams/seq-erasure.svg)

*Figure 7. Withdrawal and erasure, including relay attestations and the receipt return path.*

**Withdrawal and erasure (J5, J6).**
1. CM-A signs the WITHDRAWN event and calls CM-B sync `relay.erasure.directive`.
2. CM-B calls the fiduciary sync `fid.erasure.directive`; the fiduciary stops processing and answers 2xx; CM-B signs the **relay attestation** and returns it to CM-A in the response.
3. Fiduciary fans out: async `proc.erasure.directive` per processor (push) and/or the processor pulls `fid.erasure.pending`.
4. Each processor deletes (legal holds kept apart), signs an **ack**, returns it to `fid.erasure.ack`.
5. Fiduciary issues a chained **receipt**. If a processor has not confirmed within its policy, the receipt is `INCOMPLETE_PROCESSOR_UNCONFIRMED`, an escalation is raised, and a later receipt supersedes it (FAN-003).
6. Receipt returns async through `relay.receipt.forward` and `cm.receipt.submit`, attested at CM-B.
* If step 1 or 2 fails, CM-A retries with backoff, keeping its own record of the failure.


![Figure 8. The data leg: per record on the sync lane, bulk on the async lane.](diagrams/seq-data.svg)

*Figure 8. The data leg: per record on the sync lane, bulk on the async lane.*

**Data under consent (J4).** The fiduciary app sends a data message (6.3) to the processor's data contract: per record on sync, or a batch on async. The processor node validates the envelope and payload (L1), the caller applies and the receiver verifies L2, the processor app processes under the stated purpose. The same `artefact_id` later appears in an erasure directive.

### 6.9 Reliability, ordering, idempotency
* **Sync:** timeout per contract; one pooled client; circuit breaker; caller-side idempotency key (24 h). **Nested sync calls share one budget** (a relay acknowledges quickly and forwards on its own clock).
* **Async:** retry with backoff, sequence ordering per contract and receiver, duplicate suppression, an immutable record on both ends. `Delivered` means the **receiving node** stored it, not that the application acted. Application-level acknowledgement remains an artefact (ack, receipt).
* **Handlers are idempotent by business id** (`request_id`, `erasure_request_id`, `artefact_id`, event sequence), so a double delivery is harmless. This removes most of the dependence on node-level receiver idempotency.
* **A delivery that finally fails is a visible event** and feeds escalation; it is never swallowed.

### 6.10 Errors
A reply on a profile contract carries the same message envelope as a request (with the request's `correlation_id`), and its response schema describes that envelope; data-leg messages and their replies use the basis-reference shape instead.

DX HTTP statuses carry the transport outcome; the body carries the protocol code. The REST binding uses a closed set of standard error codes: `ERR_CM_NOT_REGISTERED`, `ERR_INVALID_JWS_SIGNATURE`, `ERR_NOTICE_HASH_MISMATCH`, `ERR_ARTEFACT_EXPIRED`, `ERR_REPLAY_DETECTED`, `ERR_INVALID_HANDLE_FORMAT`, `ERR_EVENT_CHAIN_BROKEN`, `ERR_PROCESSOR_UNREACHABLE`, `ERR_PII_IN_PAYLOAD`, `ERR_BASIS_MISSING`, `ERR_EXTENSION_UNSUPPORTED` and `ERR_INVALID_REQUEST`. The node binding's finer codes map onto them, and the mapping table is part of the profile: `ERR_UNKNOWN_CM` and `ERR_CM_SUSPENDED` to `ERR_CM_NOT_REGISTERED`; `ERR_PROCESSOR_UNCONFIRMED` to `ERR_PROCESSOR_UNREACHABLE`; `ERR_INVALID_RESPONSE` (a reply that fails envelope or schema validation, detected by the caller and normally local) to `ERR_INVALID_REQUEST`; `ERR_SHARE_NOT_CONSENTED` (a fiduciary-to-fiduciary call with no live share artefact, SHR-002) and `ERR_WITHDRAWAL_NOT_AUTHORISED` (a request from a fiduciary not named in the artefact, WFD-003) to `ERR_INVALID_REQUEST`; `ERR_ROLE_NOT_PERMITTED` has no REST counterpart until the role requirements are in the specification text.

### 6.11 Storage and retention (what is held where)

| Node role | Holds | Never holds |
|---|---|---|
| CM | Principals, handles, token mapping, PCAs, events, denials, receipts, relay attestations, rights records, sharing records, withdrawal requests, audit | Personal data content, data contracts |
| DF | Customer data (own systems), artefact copies and token binding, receipts, processor acks, guardian verification evidence, data-contract audit | Handles beyond what the CM channel delivered |
| DP | Data received under contracts, directives, own acks | PCAs, handles, notices |


![Figure 9. What each node holds, and never holds.](diagrams/fig-holds.svg)

*Figure 9. What each node holds, and never holds.*

Payload retention follows contract retention in the node; evidence retention (seven years) is the application's duty **[LEGAL-REVIEW]**.

### 6.12 Security design (summary)

| Threat | Control |
|---|---|
| Impersonating a node | Registry-bound transport keys, per-message signatures, target binding; a certificate whose single SAN names an `ACTIVE` registry entry (SEC-006) |
| Forged or replayed artefact | JWS with `iat`/`nbf`/`exp`, chain and receipt verification, RS256 refused |
| Replay of a request | Freshness window, nonce (sync) and sequence (async) |
| Rogue CM carrying personal data | Role lock, no-PII guard, schema allow-list for CM contracts |
| Wrong-role call (fiduciary to CM-A, processor to CM) | Relationship rules in the channel derivation; receiver-side role check |
| Stale trust (suspended CM) | Status at request time; short snapshot validity |
| Registry compromise | Signed, short-lived snapshots; governance of the signers |
| Key compromise | Keys in node custody with a KMS hook, rotation with overlap (SIG-005). A compromised key stays listed as compromised; an artefact it signed is accepted only if a relay attestation under another key places it before the compromise, because the signer's own `iat` is chosen by whoever holds the key (SEC-004) |
| Cross-party correlation | Token per principal and fiduciary; handle confined to the CM channel; CM-B keeps the handle only while it resolves the request (SEC-005) |
| A CM showing different parties different histories (equivocation) | Not detected in v0.1: a hash chain proves order within one view. An optional `chain_head` is reserved (EVT-002); a principal's offline bundle and a Board audit reduce the risk, neither detects it alone |
| Clock abuse | 5-minute window; synchronised clocks |
| Unauthorised call to an application's responder URL | Authentication on the responder hop (C10) |

### 6.13 Observability and the Simulator
* Each node exports its **audit and transfer logs** as a stream or file in the Simulator's trace format.
* A scenario can run on **simulated actors** or on **real nodes**; the two traces are compared.
* **Test mode** is a node setting: synthetic keys only, a visible banner, refusal to start with a production-flagged registry.


![Figure 10. One scenario file, two worlds (simulated and real), one trace comparison.](diagrams/fig-testworld.svg)

*Figure 10. One scenario file, two worlds (simulated and real), one trace comparison.*

## 7. Reference deployment

| Component | Count | Note |
|---|---|---|
| Registry service | 1 | Static signed file plus a small HTTP server; test signing key |
| CM nodes | 3 | Nidhi, Kaveri, Tapti (as in the published demo) |
| DF node | 1 to 2 | Deccan Grand Hotels; a second fiduciary shows one principal across fiduciaries |
| DP nodes | 2 | CRM, SMS |
| Role applications | one per node | Reuse the demo's reference actors, and TSI's DPDP consent management system as the fiduciary CMS |
| Databases | one per node | DX Node is one process per database |
| Observer | 1 | Simulator and Verifier |

Self-hosted, containerised, a private network, synthetic data, test keys.

## 8. Reference implementation: DX Node capabilities for the profile

The capabilities below are what the profile asks of any conforming node. They are listed against DX Node because it is the reference implementation, and each one is a build item there. A node built natively must show the same behaviour by passing the conformance vectors.

| # | Capability | Why |
|---|---|---|
| C1 | **Registry client**: verifies and caches the snapshot, checks status at call time, derives partners from entries | D3 |
| C2 | **Node role and role lock**, four enforcement points, CM no-PII guard | D5 |
| C3 | **Profile loader and channel reconcile loop** (6.6) | D3 |
| C4 | **Artefact layer**: JCS, JWS sign and verify, keys in the node, sign by key reference | One audited implementation |
| C5 | **Inbound delivery to the application**: a Client API `collect` (cursor, acknowledge) and an application webhook for async arrivals | Async arrivals reach an application cleanly |
| C6 | **Configurable async retry** (attempts, schedule, resend of Failed) | Hours-long outages |
| C7 | **Response schema** on sync contracts (L1 on replies) | A stated reply shape |
| C8 | **Circuit breaker per (partner, service)** | Isolation |
| C9 | **Deadline and trace propagation** headers | Nested calls; trace |
| C10 | **Responder-hop authentication** (shared secret or mTLS to the application) | Authenticated application hop |
| C11 | **Identity key types**: Ed25519 or ES256 for node identity | One algorithm family |
| C12 | **Audit stream and test mode** | Simulator |
| C13 | **mTLS at the connector; keys encrypted at rest** | SEC-001, custody |
| C14 | **Receiver-side idempotency** for sync calls (sender plus key) | Belt and braces; applications are idempotent anyway |
| C15 | **CEF v2** `principal_id` to `subject_ref`; bridge for partners outside the registry | D6, continuity |
| C16 | **Peer protocol document** with vectors | D4 |

Reused unchanged: partner registry model, signed messages, both lanes, receiver-authored contracts, L1 and L2, audit, retention, console.

## 9. Conformance and testing
* **Artefact vectors** are transport independent: the offline verifier checks bundles, and a second set of vectors checks the rules that concern a peer (certificate binding, extension handling, routing to a successor, data-leg refusals).
* **Behaviour scenarios** (the Simulator's catalogue) run against the node network and double as acceptance tests.
* **Negative scenarios for the role lock and registry:** CM node creates a data contract; fiduciary calls CM-A; processor calls a CM; node asserts a role not in the registry; suspended CM at request time; expired snapshot; off-profile schema on a CM contract.
* **Scenarios for the newer flows:** withdrawal at the fiduciary (fiduciary stops first; CM-A signs; a request from a fiduciary not named in the artefact is refused; a race at both ends yields one event; CM-A unreachable leaves the fiduciary stopped, with its signed request and CM-B's failure statement as the evidence); share between fiduciaries (a call with no live share artefact is refused; the CM never sees the data; withdrawal stops the source); data with no basis is refused and one with a lawful-basis code is accepted; retention holds reported by fiduciary and processor; a failed dispatch yields a signed `DISPATCH_FAILED`; CM exit with `TRANSFERRED` and a successor that verifies and imports the bundle; a guardian consent with verification, and an `ERASURE` request at the fiduciary.
* **Reports** use PASS, FAIL, NOT-TESTABLE-EXTERNALLY, NOT-COVERED-YET. Never an overall "compliant" score. A claim is made by tier: Core, and each extension pack the implementation supports.
* A pass says nothing about whether data was actually erased.

## 10. Vendor neutrality (D4) in the design
* Publish the **peer protocol** (C16) so a second implementation is possible; the Simulator's Python actors are the obvious second implementation.
* Keep the **profile** and **conformance** authoritative; the code is *a* reference.
* Separate **registry operator** from **code owner**, or state who signs.
* Withdrawal clause remains: when the Board publishes official standards, this profile is withdrawn in its favour.

Governance principles. An open licence is necessary but not enough. So the project adds a published protocol and a contribution policy with maintainers from more than one organisation. It adds a naming rule that separates the product from the profile. And it adds a registry operator that is separate from the code owner, or that states plainly who signs.

## 11. The published package

The specification is published as one package, so that an implementer has everything needed to build and to test.

| Part | Content |
|---|---|
| **Specification text** | Architecture and flows; the Core and the five extension packs; the requirement register, with the tier of each requirement, and a table that maps each requirement to the schema rule and the test that exercises it. The role and registry requirement families (ROL, REG) are specified in this document and are not yet in the specification text |
| **OpenAPI descriptions** | The REST binding: the Core operations, and the pack operations |
| **JSON Schemas** | The signed records and message bodies, the basis reference, the data contract, `acted_by`, the rights record, the notice, the audit bundle, the principal export and the rest (32 in all) |
| **Examples** | Valid and invalid examples of each schema |
| **Conformance** | The offline verifier, bundle vectors and peer-level vectors, and a runner that reports by tier |
| **Reference demo** | The multi-party reference implementation and the Simulator's 43 asserted scenarios |
| **Tools** | Generation of examples and the requirement register, schema validation, traceability |
| **Profile** | Service contracts, role packs, registry entry schema and data-contract template (planned) |
| **Working lists** | The register of what remains, and the decisions still open |

## 12. Summary
The system is a network of role-locked nodes, any implementation that passes the conformance vectors (TSI DX Node is the reference), whose trust and channels come from a signed registry. CMs carry consent, never data; fiduciaries and processors carry data under a consent reference that uses an opaque subject id, never the handle. Sync serves answers needed now; async serves durable, ordered delivery. Evidence is signed JWS verifiable offline, and the same scenarios run on simulated and real nodes. The specification is a Core plus optional extension packs, so a party can conform to the Core and add the packs it needs. The weave points are the profile, the registry, the role lock and the artefact layer.

## 13. Scope limits

* **Consent gate.** The node never judges consent. DX Node's consent channel only checks that a consent message is well formed. It does not decide whether a consent is valid or whether data may be processed; that is the receiving application's job. In this design, stopping processing on a directive is the **processor application's** duty (DL-004).
* Sector-specific Consent Managers are not addressed.
* **Outside the protocol.** Breach intimation (Rule 7), transfer outside India (Rule 15), a CM's audit reporting and disclosures to the Board (Part B items 11 and 12), the 48-hour warning before inactivity erasure (Rule 8(2)), and the migration of consents given before the network joined. Where a flow above needs it, the protocol carries evidence that relates to these. It carries no more than that.

## Appendix A. Requirements cited in this document

The requirements below are cited above but defined where the wire contract is specified. Each is stated here in one line so that this document can be read on its own.

| Id | Requirement |
|---|---|
| BLD-001 | Cross-CM payloads carry only opaque tokens, purpose codes, notice hashes and artefact identifiers |
| BLD-002 | A CM does not inspect, parse, store or log raw personal data in transit |
| BLD-003 | Personal data moves between principal and fiduciary and between fiduciary and processor, never through a CM (4.3) |
| DIR-005 | Peers refuse to route to a CM whose status is `SUSPENDED` or `REVOKED`, or that is absent from the trusted registry (`ERR_CM_NOT_REGISTERED`); a `RETIRED` entry is handled by CON-005 |
| DIR-007 | A CM that must reach another CM known only by `cm_id` (for example the intermediary named in a PCA) looks it up in a verified registry snapshot, performs the directory checks for the domain it finds, and confirms the `cm_id` matches |
| DIR-008 | A directory entry lists the extension packs the CM supports; absent or empty means Core only (4.3) |
| EVT-002 | A message may carry `chain_head`, the sequence and hash of the sender's latest event for the artefact. Receivers accept it and may ignore it; a verifier that holds the chain rejects a head that does not match |
| EXT-001 | A sender never sends a pack's message to a peer that does not list the pack |
| EXT-004 | Core and each pack are versioned separately (`name/major`); a minor revision adds optional fields only; a sender never sends a field newer than the minor the peer lists |
| FAN-003 | If a processor is unreachable, the fiduciary retries with backoff and then must not report `COMPLETED_FULL`: it reports the processor as unconfirmed and escalates |
| FAN-004 | Push mode: the fiduciary sends the directive to the processor (`POST <processor_base>/erasure`) and the processor answers 200 with a signed acknowledgement |
| FAN-005 | The acknowledgement is signed (`typ dpdp-ack+jwt`) and names the processor, the erasure request and the artefact; the processor publishes its key set |
| FAN-006 | Pull mode: a fiduciary may offer a processor a queue of pending directives, each of which stays until acknowledged; the queue authenticates the processor and returns only its items |
| FAN-007 | A pull-mode processor acknowledges each item it has deleted with a signed acknowledgement; the fiduciary verifies it, matches it to the item and lists it in the receipt |
| FLO-001 | The fiduciary stores the `artefact_id` and the opaque subject token bound to its customer record |
| FLO-003 | CM-A resolves the intermediary CM named in the request through the registry, refuses a `callback_url` that is not on that CM's domain, and sends directives only to the resolved CM, never to a URL taken from a request |
| PRI-002 | A CM has no access to the personal data content held by fiduciaries; protocol messages carry only opaque identifiers, purpose codes and hashes |
| SEC-001 | Calls between parties use TLS 1.2 or later with mutual authentication; the certificate binding is SEC-006 |
| SEC-003 | Directory and consent endpoints do not reveal whether a handle exists before the principal's authenticated challenge |
| SEC-004 | A CM that suspects a key is compromised stops signing with it, publishes it as compromised with the earliest time it may have been exposed, and re-issues affected artefacts; a verifier rejects a signature made with it unless a relay attestation under another key places the artefact before that time |
| SEC-005 | A CM acting as CM-B keeps the handle and request bodies only while it resolves and relays; afterwards it keeps identifiers, hashes, its own timestamps and the attestations it signed |
| SEC-006 | A CM's certificate carries exactly one subject alternative name `urn:dpdp:cm:<cm_id>` that matches an `ACTIVE` registry entry, and an artefact the sender signs itself has an `iss` host equal to that entry's domain |
| SIG-004 | Verifiers enforce `nbf`, `exp` and `iat` with at most 300 seconds of skew and reject a replayed `jti`; a record whose last event is `WITHDRAWN` or `EXPIRED` is evaluated at its last event that is not `EXPIRED` |
| SIG-005 | Keys are published at the CM's key-set address; a retiring key stays published for at least 24 hours after its replacement is in use; a compromised key is handled under SEC-004; verifiers do not cache a key set for more than an hour and refetch once on an unknown key id |
