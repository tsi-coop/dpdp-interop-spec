**Consent Manager Interoperability for DPDP: A Federated Protocol Specification**

# System design

**DPDP consent and data interoperability on a registry-governed network of role-locked nodes**

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

> This document describes the system as released: the functional design (what the network does and guarantees) and the technical design (how a conforming node is built on a signed registry). The design is vendor-neutral: any implementation that passes the conformance vectors takes part, and TSI DX Node is the reference implementation.
>
> **Status & Scope Note (v0.1, 25 November 2026).** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' engineering interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific statutory questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India.

## 0. How to read this
* **Coverage.** This design includes withdrawal at the fiduciary (4.8), sharing between fiduciaries (4.9), erasure triggers, mandatory retention and failure evidence (4.10), CM exit and move (4.11), processing without consent (4.5) and representation by a nominee or guardian (4.7), as well as the core flows.
* **Audience and boundary.** This is the engineering blueprint for protocol architects, CM and CMS developers and node builders. For the problem statement, the Rohan walkthrough, regulatory background, the Account Aggregator lesson and governance principles, see the [Whitepaper](WHITEPAPER.md). Each mechanism is specified here in full; the whitepaper summarises it.
* **Part A (sections 1 to 5): functional design.** What the system does, for whom, and what it must guarantee. No technology.
* **Part B (sections 6 to 11): technical design.** How a conforming node is built on a registry. DX Node is the reference implementation.
* Names and values in the figures are examples.
* **What runs in v0.1 today, and what is specified.** Executable today: the CM-to-CM wire specification (`spec/`), the schemas, the offline verifier (`conformance/verify.py`), 24 test vectors and the three-CM demo (`demo/`). Specified in this document, not yet built: the DPDP profile in the reference implementation, DX Node (profile loader, registry-derived channels, role lock in the node), and the Simulator. The unbuilt parts are listed so that a reviewer does not mistake them for omissions.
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
| D12 | **Every data message names its basis**: a consent artefact, or a code for another lawful basis. A message with neither is refused (DL-003, DL-008) |
| D13 | **Records outlive CMs.** The principal's record is a portable, offline-verifiable bundle; a CM can retire, hand its principals to a successor and keep its keys published, without re-signing anything (4.11) |
| D9 | **Register once, no invitations.** Channels between nodes are **derived** from registry entries and role rules (role, relationship, status), never negotiated pair by pair. With N fiduciaries and M Consent Managers, N×M pairwise onboardings become N+M registrations: effort grows with the number of participants, not with the number of pairs. Data contracts are the exception: the receiving node authors them (6.6) |
| D10 | **Two lanes.** Every message uses one of two lanes. **Sync** where the caller needs an answer now to decide or to prove something and the answer is quick; **async** where the message must arrive reliably, in order and with evidence even if the receiver is slow or down, or where the work is long. The consent decision is async because it waits on a person; the consent request and the erasure directive are sync because the caller needs an immediate answer or an attestation (6.7) |

Matters outside the design are listed in the last section, 13.

**Why a reference enforcement node (TSI DX Node)?** Plain HTTPS and JSON define a message format, but leave every participant to build signature verification, replay protection, role enforcement, PII guards and audit chaining on its own. DX Node provides this layer behind a single responder URL, so it can sit in front of a legacy CMS. The wire contract is defined by the published peer protocol, not by DX Node; any party may build natively, and conformance is decided by the vectors. See the [Whitepaper](WHITEPAPER.md) (section 6) for the rationale.

## 2. Purpose, scope, non-goals

**Purpose.** Let any registered Consent Manager (CM), Data Fiduciary (DF) and Data Processor (DP) interoperate without bilateral onboarding, with signed, independently verifiable evidence, **and** let personal data flow between fiduciary and processor under the consent that was recorded, without any CM ever seeing that data.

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
| J12 | **Exercise a right.** Principal asks for access, correction, grievance or nomination; a metadata record with signed receipts and status tracks it across CM and fiduciary (4.7) | One place to see requests and a timestamped trail |
| J10 | **CM exit, move or Board action.** The CM retires or is suspended; the principal's bundle is exported and imported by a successor CM; the handle is rebound in the registry (4.11) | Old artefacts stay verifiable; no record is re-signed; the principal keeps one continuous trail |
| J13 | **Withdraw at the fiduciary's portal.** Fiduciary stops at once and asks its CM; CM-A signs WITHDRAWN; the normal directive, erasure and receipt follow (4.8) | The principal's record at CM-A is never out of step with what the fiduciary did |
| J14 | **Share between fiduciaries.** One consent names a source and a transferee fiduciary; data moves source to transferee under a receiver-authored contract; the CM records the sharing (4.9) | Part B item 1 case 2 is supported, with evidence at both ends |
| J15 | **A guardian acts for a child or a person with a lawful guardian.** The consent records who acted and a hash of the verification evidence (4.7) | Verifiable guardian consent without personal data crossing the CM |
| J16 | **Exercise a right at the fiduciary.** Access, correction, grievance, nomination or a standalone erasure request is made at the fiduciary; it acts and informs the CM (4.7) | The CM record stays consistent |
| J17 | **Processing without consent.** The data leg carries a lawful-basis code in place of an artefact (4.5) | No consent artefact is invented for a use that does not rest on consent |

### 4.3 Functional requirements, by area
Requirement identifiers are permanent.

* **Registry and trust (DIR-\*, REG-\*).** Entries carry role, keys and status; snapshot is signed and short-lived; status is honoured at request time; the registry is never in the message path. The role in the registry is authoritative for the role lock.
* **Consent (FLO-\*, STA-\*, EVT-\*, SIG-\*, PRI-\*, NTC-\*).** Unchanged in substance, with a richer notice (NTC-001) and withdrawal also possible at the fiduciary (4.8). The PCA remains immutable; lifecycle is hash-chained events; the handle appears on the CM channel; the fiduciary holds `artefact_id` and `opaque_subject_token` (FLO-001).
* **Relay (RLY-\*, RCP-\*).** The receipt return path and the consent-delivery path gain relay attestations, and a dispatch that fails produces a signed failure statement (4.10).
* **Erasure (HLD-\*, FAN-\*, ERQ-\*, TRG-\*, RET-\*).** Push and pull modes both exist; deadlines remain out of scope. The directive and receipt carry a trigger code, and mandatory minimum retention is reported as a legal-hold basis (4.10).
* **Data leg (DL-\*).** See 4.5. Sharing between fiduciaries (SHR-\*) is in 4.9.
* **Records kept by the CM (REC-\*).** **REC-001** CM-A keeps a record of consents given, denied and withdrawn, the notices behind them, and the sharing of the principal's data with a transferee fiduciary (Part B item 3). **REC-002** The record is available to the principal and exportable in machine-readable form, and is kept at least seven years **[LEGAL-REVIEW]** (Part B item 4).
* **Continuity (CON-\*).** CM exit, move and Board action. See 4.11.
* **Lifecycle and rights (RGT-\*).** Renewal, nominee and guardian, access, correction, grievance and erasure requests. See 4.7.
* **Withdrawal at the fiduciary (WFD-\*).** See 4.8.
* **Security and privacy (SEC-\*, BLD-\*).** `BLD-001/002` stand. `BLD-003` ("data is exchanged out of band") is **replaced**: data moves between fiduciary and processor over the same node network, never through a CM, and never with the consent handle.
* **Notice (NTC-\*).** **NTC-001** The notice object behind `notice_sha256` carries: itemised data categories, purposes with a plain-language description of the service, retention, language, and three links: where the principal can withdraw, where she can exercise her rights, and where she can complain to the Board (Rule 3). The consent request carries the notice id, hash, language and the three links; CM-A shows them to the principal. Whether the means of withdrawal is as easy as giving consent is a legal reading and is not testable **[LEGAL-REVIEW]**.
* **Roles (ROL-\*).** One role per node; immutable; enforced at both ends (6.5). A fiduciary may call another fiduciary only under a live share artefact (SHR-002).

### 4.4 Principals without a handle (decision D6)
The network must not assume every principal holds a handle at a CM.

| Mode | Consent obtained | Subject reference on the data leg | Evidence |
|---|---|---|---|
| **Via CM** (default) | Through CM-A; PCA and events | `CM_TOKEN`: the opaque subject token minted for this principal and this fiduciary | PCA and event chain from CM-A |
| **Direct** | By the fiduciary's own CMS, without a CM | `FID_ID`: an opaque id the fiduciary mints | A **fiduciary-issued** consent record in the same signed format, issuer role DF |

A principal may also be **represented**: a parent or lawful guardian consents for a child or a person with a lawful guardian, and a nominee may act under Rule 14(4). The record then carries `acted_by` (4.7). The data leg and the erasure leg carry a `subject_ref {scheme, id}` and do not care which mode produced it. The **handle never leaves the CM channel**: it is not sent to processors, because it is a cross-fiduciary identifier and would let processors correlate a person (PRI-002).

### 4.5 The data leg (D1)

**What.** Personal data moving between a fiduciary and its processors (and processors' replies) while consent is in force.

**Requirements.**
* **DL-001** Data MUST NOT be carried by, addressable on, or stored at a CM node (role lock).
* **DL-002** A data contract is authored by the **receiving** node and names the `purpose_codes` it serves, its schema, and its per-field PII handling.
* **DL-003** Every data message carries a **basis reference** (6.3): either a consent artefact (`artefact_id`) or a lawful-basis code (DL-008), together with `subject_ref` and `purpose_code`. A message without a basis, or with a purpose outside the contract's, is refused (`ERR_BASIS_MISSING`).
* **DL-004** The receiving application MUST stop processing and erase under an `artefact_id` on receipt of a directive (existing FAN duties). The node does not refuse data on the basis of consent state; that duty lies with the application.
* **DL-005** Replies from the receiver are governed like requests; PII handling is declared by the contract author.
* **DL-006** Per-record exchange uses the **sync** lane; batch exchange uses the **async** lane. Same contract model, same consent reference.
* **DL-007** The fiduciary stays accountable for its processors; the signed acknowledgement and receipt are evidence, not a transfer of liability **[LEGAL-REVIEW]**.
* **DL-008** **Processing without consent.** Where a use does not rest on consent (for example a legal obligation, a State function or a medical emergency; the codes are enumerated in spec 08, illustrative and **[LEGAL-REVIEW]**), the message carries `basis: LAWFUL_BASIS` and a code in place of an artefact. No PCA is created, no CM is involved, and the withdrawal path does not apply. Erasure then follows the fiduciary's retention rules, not a directive.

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

### 4.7 Lifecycle and rights events (renewal, nominee, access, correction, grievance)

*Basis is the author's reading of the Gazette text, **[LEGAL-REVIEW]**: Rule 14(2) and 14(4) have the principal exercise access, correction and nomination **with the Data Fiduciary**, through the means it publishes; Rule 14(3) requires both the fiduciary **and the Consent Manager** to publish a grievance system with a response time of up to 90 days; First Schedule Part B items 3 and 4 require the CM to keep the principal's consent record, give access to it, provide it in machine-readable form and keep it at least seven years.*

**Principle.** The **fiduciary executes** a right over data. The **CM records, relays and evidences**, and gives the principal one place to see every request and its status. **Data content never crosses a CM.** Where a right involves changed data (correction), it rides the data leg.

| Event | Starts at | Executed by | What the rail carries |
|---|---|---|---|
| **Renewal** | Principal at CM-A, or a fiduciary request | CM-A issues; fiduciary applies | A new PCA whose `supersedes` names the old one, with a new `expires_at`; the request may carry `renews` (prior `artefact_id`) |
| **Nominee or guardian** | Fiduciary's own means (Rule 14(4)); at the CM per its terms; for a child or a person with a lawful guardian, when consent is given (Rules 10 and 11) | Fiduciary verifies; CM-A checks entitlement | An opaque `acted_by {role, ref}` on events, so the audit shows who acted, and for a guardian a `verification {method_code, verified_at, evidence_sha256}`. The evidence itself stays with the fiduciary. No identity in payloads |
| **Erasure request** | Principal, at the fiduciary (Rule 14(2)) | Fiduciary | A rights record of type `ERASURE`. If the data is held under a consent that stays in force for other purposes, the consent is unaffected; if the request ends a purpose, it is treated as a withdrawal of that purpose (4.8) |
| **Access** | Fiduciary's means (Rule 14(2)); the CM record at CM-A | Fiduciary answers; CM-A serves its record | CM side: the machine-readable bundle (offline verifiable). Fiduciary side: the list of processors that received data under an artefact comes from data-leg records |
| **Correction** | Fiduciary's means | Fiduciary, then its processors | A **correction directive** parallel to erasure, on the data leg (new values are personal data), with signed processor acks. The CM receives a metadata record only |
| **Grievance** | Principal, at the fiduciary or at the CM | Whoever it is addressed to; the other is told | A metadata record: `artefact_id`, category code, reference id, status. Detail stays in the receiving party's own portal |

**The rights record (common pattern).** Fields: `record_id`, `type` (`ACCESS`, `CORRECTION`, `GRIEVANCE`, `NOMINATION`, `ERASURE`), optional `artefact_id`, `subject_ref`, category code, `received_at`, `status` (`RECEIVED`, `IN_PROGRESS`, `COMPLETED`, `REJECTED` with a reason code, `ESCALATED`), `acted_by`. **Metadata only and no free text**, because free text can carry personal data (`ERR_PII_IN_PAYLOAD`). Each hop returns a **signed receipt** with a timestamp, and each status change is chained, so the 90-day clock can be evidenced. The protocol itself sets **no deadlines**.

**Requirements (RGT-\*).**
* **RGT-001** Renewal is a new PCA that `supersedes` the old one with a new `expires_at`. A renewal request may reference the prior artefact (`renews`).
* **RGT-002** On `EXPIRED`, processing stops as for withdrawal. Whether the fiduciary then erases or retains follows its retention policy and legal holds. `RetentionPolicyExpiry` is added as an erasure trigger.
* **RGT-003** Consent events and rights records carry an opaque `acted_by {role, ref}` (`PRINCIPAL`, `NOMINEE`, `GUARDIAN`). A guardian's role carries a `verification` object (method code, time, hash of the evidence). Identities and evidence are never in a CM-channel payload.
* **RGT-004** Rights records are metadata only; free text is refused.
* **RGT-005** A correction directive travels fiduciary to processor on the data leg, governed by the data contract, with a signed acknowledgement. The CM receives only a rights record.
* **RGT-006** Every hop returns a signed, timestamped receipt, and status changes are chained.
* **RGT-007** CM-A shows the principal's rights records with the consent record and includes them in the exportable bundle (Part B items 3 and 4).
* **RGT-008** A right may be exercised at the fiduciary without involving a CM (Rule 14(2)). The fiduciary acts and sends a rights record to the principal's CM, when the principal has one, so that the record stays consistent. A request that ends a purpose is handled as in 4.8.

**Services (see 6.7).** Rights records move on the relay path as async messages (`relay.rights.record`, `fid.rights.record`, and status back through `relay.rights.status`, `cm.rights.status`). Correction uses the erasure directive services with `type: CORRECTION` (`proc.correction.directive`, pull list, `fid.correction.ack`).

**What stays out.** Executing the right (finding, correcting, producing the data), identifying the principal at the fiduciary, deciding whether a nominee is valid, and statutory deadlines.

### 4.8 Withdrawal at the fiduciary's portal (J13)

**Principle (D11).** CM-A is the system of record and the **only signer** of consent events. A principal who withdraws in the fiduciary's own portal makes a withdrawal the fiduciary must honour at once, and the CM must record. The fiduciary therefore **stops first and asks second**.

1. The principal withdraws in the fiduciary's portal. The fiduciary authenticates her by its own means (Rule 14(1)).
2. The fiduciary stops processing the withdrawn purposes immediately and records the time (WFD-001).
3. The fiduciary sends a signed withdrawal request (`relay.withdrawal.request`, sync) to CM-B: `artefact_id`, withdrawn purposes, `requested_at`, `initiated_via: FIDUCIARY_PORTAL`. CM-B replies `PENDING` at once and forwards it to CM-A (`cm.withdrawal.request`, sync) with a relay attestation.
4. CM-A accepts the request only from the fiduciary named in the artefact (WFD-003), signs the `WITHDRAWN` event (recording `initiated_via` and `requested_at`) and updates state.
5. The normal erasure directive follows CM-A to CM-B to the fiduciary. The fiduciary has already stopped, so it treats the directive as confirmation (WFD-004), purges, fans out to processors and sends the chained receipt.

**Requirements (WFD-\*).**
* **WFD-001** On accepting a principal's withdrawal, the fiduciary MUST stop processing the withdrawn purposes at once and MUST NOT wait for CM-A **[LEGAL-REVIEW]** (the ease-of-withdrawal duty).
* **WFD-002** The fiduciary MUST send a signed withdrawal request to its CM. It MUST NOT sign a consent event.
* **WFD-003** CM-A MUST accept a withdrawal request only from the fiduciary named in the artefact, and only to narrow consent, never to widen it. It MUST record `initiated_via`.
* **WFD-004** The directive that follows is idempotent on `artefact_id` and the withdrawn purposes. The receipt reports both the request time and the directive time.
* **WFD-005** If CM-A cannot be reached, the request is retried and escalated. The fiduciary stays stopped, and its receipt says `CM_RECORD_PENDING` until CM-A's event arrives.
* **WFD-006** A withdrawal made at both ends at once produces one event: the second request returns the existing event and is a no-op.

### 4.9 Sharing between fiduciaries (J14)

Part B item 1 of the First Schedule lets a principal give consent "directly to such Data Fiduciary or through another Data Fiduciary onboarded onto such platform, who maintains such personal data". The **source** fiduciary holds the data. The **transferee** fiduciary requests it.

1. The transferee asks its CM-B for consent with a `share` block: the source fiduciary (from the registry), purposes and data categories.
2. The principal approves at CM-A. One PCA binds both fiduciaries (`share {source, transferee}`) and is delivered to each through its own CM-B.
3. The source sends the data to the transferee over a data contract **authored by the transferee**. The data message carries the share artefact as its basis (DL-003) and the subject reference minted for the transferee.
4. The source sends CM-A a signed, metadata-only sharing notice (artefact, categories, time, no content), and CM-A keeps it as the sharing record (REC-001).
5. Withdrawal reaches both fiduciaries. The source stops sending; the transferee erases and fans out to its processors as usual.

**Requirements (SHR-\*).**
* **SHR-001** A consent that moves data between fiduciaries MUST name both in one artefact, and both MUST verify it.
* **SHR-002** A fiduciary-to-fiduciary data contract MAY exist only between registry-active fiduciaries named in a live share artefact. It is retired when the artefact is withdrawn or expires.
* **SHR-003** The CM carries the share consent and the sharing notice but never the data (DL-001).
* **SHR-004** The source MUST stop sending on a directive. The transferee's receipt covers its own holds and processors.
* **SHR-005** The sharing notice is signed by the source and carries no personal data content (`ERR_PII_IN_PAYLOAD`).

### 4.10 Erasure triggers, mandatory retention and failure evidence (C16)

**Triggers (TRG-\*).** The erasure directive and the receipt carry a `trigger`: `WITHDRAWAL`, `EXPIRY`, `PURPOSE_SERVED` (including the inactivity periods of the Third Schedule) or `PRINCIPAL_ERASURE_REQUEST` (RGT-008).
* **TRG-001** A directive without a trigger is refused. Only `WITHDRAWAL` is issued by a CM; the others are raised by the fiduciary and recorded with a rights record or receipt.
* **TRG-002** For `PURPOSE_SERVED`, the 48-hour warning to the principal (Rule 8(2)) is the fiduciary's own duty and is outside the protocol. Only the trigger code and the receipt are in it.

**Mandatory retention (RET-\*).** Rules 6(1)(e) and 8(3) require personal data, traffic data and logs to be kept for at least one year, by the fiduciary and its processors.
* **RET-001** Data kept under this duty is reported in `retained_under_legal_hold` with the basis code `MIN_RETENTION_LOGS` and a `retain_until` date. The basis codes are enumerated in spec 08, illustrative and **[LEGAL-REVIEW]**.
* **RET-002** A processor reports its own holds, with the same basis codes, in its signed acknowledgement. The fiduciary's receipt includes them.
* **RET-003** The CM's seven-year record (REC-002) is separate from, and does not extend, a fiduciary's retention.

**Failure evidence (RLY-\*).**
* **RLY-004** CM-B attests every hop it relays: the consent delivery, the erasure directive and the receipt return path, each with received and dispatched times.
* **RLY-005** If CM-B cannot dispatch after its retries, it signs a relay statement with `outcome: DISPATCH_FAILED`, a reason code and the number of attempts, and returns it to the originator. The originator's status becomes `ESCALATED`, and the failure is on record at both ends.

### 4.11 Continuity: CM exit, move and Board action (J10, C17)

**The bundle.** A principal's record is a bundle that verifies offline: PCAs, events, denials, receipts, relay attestations, rights records, sharing records, notice hashes, and a **snapshot of the issuer's key set** with its validity, so verification does not depend on the issuer still running.

**Planned exit or move.**
1. The CM sets its registry status to `retiring`, then `retired`, and names a `successor_cm_id` where there is one. Peers keep resolving its handles to the successor.
2. For each principal, the CM signs a final `TRANSFERRED` event naming the successor, and sends the bundle (`cm.migration.transfer`, async). The successor verifies it, imports it and returns a signed import attestation.
3. The successor's first event chains from the `TRANSFERRED` event (`prev_event_sha256`), with its own issuer. No earlier artefact is re-signed.
4. A fiduciary re-points its `intermediary_cm_id` through the registry. Its copies of the artefacts stay valid.

**Board action.** If the Board suspends or cancels a CM (Rule 4(5)), the registry marks it `suspended` or `cancelled` and peers refuse it at request time (DIR-005). The principal's own copy of the bundle remains verifiable. A successor, where the Board names one, is recorded in the registry.

**Requirements (CON-\*).**
* **CON-001** The bundle MUST be exportable in machine-readable form on the principal's request and MUST verify offline, using the embedded key-set snapshot.
* **CON-002** A retired CM's artefact keys MUST stay published, by the registry if the CM no longer can, for at least the record retention period **[LEGAL-REVIEW]** (extends SIG-005).
* **CON-003** A `TRANSFERRED` event ends a chain at the old CM and is the `prev_event_sha256` target for the successor's first event.
* **CON-004** The successor MUST verify the bundle before importing it and MUST return a signed import attestation.
* **CON-005** The registry entry carries `status` (`active`, `retiring`, `suspended`, `cancelled`, `retired`) and an optional `successor_cm_id`. Handle resolution follows `successor_cm_id`.

## 5. Information view

| Entity | Held by | Notes |
|---|---|---|
| Principal, **handle** (`alias@cm_domain`) | CM-A | Never leaves the CM channel |
| **Subject token** (`CM_TOKEN`) | CM-A (mapping), fiduciary, processors | Minted per principal and fiduciary |
| **Notice** and `notice_sha256` | Fiduciary | CM-A verifies by hash |
| **PCA** (JWS, immutable) | CM-A (system of record); fiduciary holds a copy | |
| **Consent event** (JWS, hash-chained) | CM-A; fiduciary copy | GRANTED, UPDATED, WITHDRAWN, EXPIRED |
| **Denial** (JWS) | CM-A; fiduciary copy | |
| **Erasure directive** | CM-A to fiduciary; fiduciary to processors | Carries `artefact_id` and token only |
| **Rights record** (metadata, signed receipts) | CM-A and fiduciary | Access, correction, grievance, nomination; no free text; see 4.7 |
| **`acted_by`** (opaque role and ref) | On events and rights records | Principal or nominee; no identity in payload |
| **Withdrawal request** (signed) | Fiduciary to CM-A | Fiduciary-portal withdrawal; CM-A signs the event (4.8) |
| **Basis reference** | Travels with each data message | Consent artefact or lawful-basis code (4.5) |
| **Share artefact and sharing notice** | CM-A, both fiduciaries | One PCA names source and transferee; the notice is metadata only (4.9) |
| **Guardian verification** (method, time, hash) | On the event; evidence stays at the fiduciary | 4.7 |
| **Relay failure statement** (JWS) | CM-B signs; originator keeps | `DISPATCH_FAILED` (4.10) |
| **Continuity bundle** and **`TRANSFERRED` event** | Principal; old and successor CM | 4.11 |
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
Artefacts are JWS with `typ` per kind (`dpdp-pca+jwt`, `dpdp-event+jwt`, `dpdp-ack+jwt`, `dpdp-relay+jwt`, ...). The transport signature (node) proves **who sent the message**; the JWS proves **who issued the artefact**. They are different keys and different jobs.

**Data message** (data leg):
```json
{ "dpdp_ref": { "basis": { "type": "CONSENT", "artefact_id": "..." },
                "subject_ref": { "scheme": "CM_TOKEN", "id": "tok_..." },
                "purpose_code": "..." },
  "payload": { "...business fields..." } }
```
For a use that does not rest on consent, `basis` is `{ "type": "LAWFUL_BASIS", "code": "..." }` (DL-008). A batch (async) is a list of such messages, or one header plus records each carrying `subject_ref`.

### 6.3.1 Service payloads at a glance

Key fields only. Full bodies, schemas, preconditions and error mapping belong to the specification (service bindings). Signed objects travel in `artefacts[]`, never inside `body`. The caller's identity comes from the authenticated channel, not from `body`. Bodies carry no personal data (`ERR_PII_IN_PAYLOAD`).

| Service | `body` (key fields) | `artefacts[]` | Response |
|---|---|---|---|
| `relay.consent.submit` | `handle`, `notice{id, sha256}`, `purposes[]`, `retention` | none | `request_id`, `PENDING` |
| `cm.consent.request` | the same, plus `request_id`, `data_fiduciary` | none | `PENDING`, or an identical refusal for unknown handles |
| `relay.consent.decision` | `request_id`, `outcome` (GRANTED, UPDATED, DENIED) | PCA and event, or denial | node `Delivered` |
| `fid.consent.deliver` | as above | PCA, event, relay attestation | node `Delivered` |
| `relay.erasure.directive` | `erasure_request_id`, `artefact_id`, `opaque_subject_token`, `trigger`, `withdrawn_purposes` | WITHDRAWN event | `ACCEPTED` + relay attestation |
| `fid.erasure.directive` | same | WITHDRAWN event | 2xx = acceptance |
| `fid.lifecycle.event` | `artefact_id`, `event_type` | event (+ new PCA on UPDATED) | node `Delivered` |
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

**Design choices the specification must carry.** (1) A decision returns on the channel (`relay.consent.decision`), so the REST `callback_url` is not carried. (2) The processor acknowledgement returns through `fid.erasure.ack`, not in the push response. (3) CM-B attests the consent path and the receipt path as well as the erasure directive (RLY-004). (4) The authoritative `seq` and `receipt_seq` stay inside the signed JWS only. The sender copies them into a transport header (`DPDP-Seq`) as an ordering hint for the node. The receiver MUST take the sequence from the JWS, so the header cannot disagree with the record. (5) Handlers are idempotent by business id (6.9).

### 6.4 Trust and identity
* **Two key families per node.** *Transport key* (node identity; signs peer messages). *Artefact keys* (CM, fiduciary, processor signing keys; sign JWS). Both are listed in the registry entry; artefact keys as a JWKS with key ids and validity (retired keys stay published, SIG-005).
* **Registry entry.** `node_id`, `role`, `fqdn`, `transport_public_key`, `artefact_jwks`, `status` (`active`, `retiring`, `suspended`, `cancelled`, `retired`), optional `successor_cm_id`, `profile_versions[]`; CM: `cm_id`, `domain` (the handle domain); DF: `intermediary_cm_id` (DIR-007) and optionally its declared processors; DP: none beyond the common fields.
* **Snapshot.** A JWS over the entry list with `issued_at`, `valid_until` (short, default well under 24 h), a signer key id, and a sequence number. Nodes verify, cache, refresh on a schedule, and keep the last good one if refresh fails (until `valid_until`).
* **Status at request time (DIR-005).** Checked against the cached snapshot on every call; the refresh interval bounds how late a suspension is seen.
* **Handle resolution.** CM-B maps `cm_domain` to a CM node through the registry. The `/.well-known/dpdp-cm` fetch of the current spec is replaced by the registry entry (it can remain as an optional cross-check).
* **Node-to-node authentication.** DX per-message signature plus nonce or sequence (existing); target binding; mutual TLS at the connector (SEC-001).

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
* **Data contracts are not profile-derived.** They are authored by the receiving node and invited, but an invitation is allowed only to a registry-active node whose role may take part, and may be auto-accepted when it instantiates an approved template.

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
| DF | `fid.lifecycle.event` | its CM-B | **async, ordered** | UPDATED, EXPIRED and other events; sequence order protects the chain | Changes apply in order, none skipped |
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
DX HTTP statuses carry the transport outcome; the body carries the protocol code (`ERR_*` from spec 8), including `ERR_PII_IN_PAYLOAD`, `ERR_REPLAY_DETECTED`, `ERR_UNKNOWN_CM`, `ERR_CM_SUSPENDED`, `ERR_ROLE_NOT_PERMITTED`, `ERR_PROCESSOR_UNCONFIRMED`, `ERR_BASIS_MISSING`, `ERR_SHARE_NOT_CONSENTED` (a fiduciary-to-fiduciary call with no live share artefact), `ERR_WITHDRAWAL_NOT_AUTHORISED` (a request from a fiduciary not named in the artefact). The mapping table is part of the profile.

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
| Impersonating a node | Registry-bound transport keys, per-message signatures, target binding |
| Forged or replayed artefact | JWS with `iat`/`nbf`/`exp`, chain and receipt verification, RS256 refused |
| Replay of a request | Freshness window, nonce (sync) and sequence (async) |
| Rogue CM carrying personal data | Role lock, no-PII guard, schema allow-list for CM contracts |
| Wrong-role call (fiduciary to CM-A, processor to CM) | Relationship rules in the channel derivation; receiver-side role check |
| Stale trust (suspended CM) | Status at request time; short snapshot validity |
| Registry compromise | Signed, short-lived snapshots; governance of the signers |
| Key compromise | Keys in node custody with a KMS hook, rotation with overlap (SIG-005) |
| Cross-party correlation | Token per principal and fiduciary; handle confined to the CM channel |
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
| CM nodes | 3 | Nidhi, Kaveri, Tapti (as in `demo/`) |
| DF node | 1 to 2 | Deccan Grand Hotels; a second fiduciary shows one principal across fiduciaries |
| DP nodes | 2 | CRM, SMS |
| Role applications | one per node | Reuse `demo/ref` logic, and `tsi-dpdp-cms` as the fiduciary CMS |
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
* **Artefact vectors** (`conformance/`) are transport independent and stay.
* **Behaviour scenarios** (the Simulator's S01 onward) run against the node network and double as acceptance tests.
* **Negative scenarios for the role lock and registry:** CM node creates a data contract; fiduciary calls CM-A; processor calls a CM; node asserts a role not in the registry; suspended CM at request time; expired snapshot; off-profile schema on a CM contract.
* **Scenarios for the newer flows:** withdrawal at the fiduciary (fiduciary stops first; CM-A signs; a request from a fiduciary not named in the artefact is refused; a race at both ends yields one event; CM-A unreachable leaves `CM_RECORD_PENDING`); share between fiduciaries (a call with no live share artefact is refused; the CM never sees the data; withdrawal stops the source); data with no basis is refused and one with a lawful-basis code is accepted; retention holds reported by fiduciary and processor; a failed dispatch yields a signed `DISPATCH_FAILED`; CM exit with `TRANSFERRED` and a successor that verifies and imports the bundle; a guardian consent with verification, and an `ERASURE` request at the fiduciary.
* **Reports** use PASS, FAIL, NOT-TESTABLE-EXTERNALLY, NOT-COVERED-YET. Never an overall "compliant" score.
* A pass says nothing about whether data was actually erased.

## 10. Vendor neutrality (D4) in the design
* Publish the **peer protocol** (C16) so a second implementation is possible; the Simulator's Python actors are the obvious second implementation.
* Keep the **profile** and **conformance** authoritative; the code is *a* reference.
* Separate **registry operator** from **code owner**, or state who signs.
* Withdrawal clause remains: when the Board publishes official standards, this profile is withdrawn in its favour.

Governance principles (contribution policy, maintainers from more than one organisation, naming) are in the [Whitepaper](WHITEPAPER.md), section 9.

## 11. Repository layout

| Item | Content |
|---|---|
| `spec/` | Architecture and flows as services over DX; service bindings (full payloads per service); the data-leg part; the rights and renewal part (RGT-*); roles and registry parts; erasure and relay including the return paths; security |
| `profile/` | Service contracts, role packs, registry entry schema, data-contract template |
| `schemas/` | Envelope, `subject_ref`, registry entry, data-contract template, rights record, `acted_by`, and the signed records |
| `conformance/` | Artefact vectors and behaviour scenarios |
| `demo/ref` | Source of role-application logic |
| `requirements.json`, `TRACEABILITY.md` | Requirement register and its test mapping |

## 12. Summary
The system is a network of role-locked nodes, any implementation that passes the conformance vectors (TSI DX Node is the reference), whose trust and channels come from a signed registry. CMs carry consent, never data; fiduciaries and processors carry data under a consent reference that uses an opaque subject id, never the handle. Sync serves answers needed now; async serves durable, ordered delivery. Evidence is signed JWS verifiable offline, and the same scenarios run on simulated and real nodes. The weave points are the profile, the registry, the role lock and the artefact layer.

## 13. Scope limits

* **Consent gate.** The node never judges consent. DX Node's consent channel only checks that a consent message is well formed. It does not decide whether a consent is valid or whether data may be processed; that is the receiving application's job. In this design, stopping processing on a directive is the **processor application's** duty (DL-004).
* Sector-specific Consent Managers are not addressed.
* **Outside the protocol.** Breach intimation (Rule 7), transfer outside India (Rule 15), a CM's audit reporting and disclosures to the Board (Part B items 11 and 12), the 48-hour warning before inactivity erasure (Rule 8(2)), and the migration of consents given before the network joined. The protocol carries evidence that relates to these where a flow above needs it, and no more.
