# A Proposed Federated Network for DPDP Consent and Data Exchange: Registry-Governed, Role-Locked Nodes and a Self-Hosted Interop Simulator & Verifier

> **Draft for internal review. Not for circulation.** Prepared 2026-11-25, revising the 2026-11-24 draft. This paper is not legal advice. It was prepared by a non-lawyer and has had no legal review. Where it states a reading of the Digital Personal Data Protection (DPDP) Act 2023 or the DPDP Rules 2025, that reading is the author's own. Such points are marked **[LEGAL-REVIEW]**. When the Data Protection Board publishes its own interoperability standards, this draft will be withdrawn in favour of them.
>
> **Status of the work.** Three different things are described, and they are at different stages.
> 1. **Built:** the specification v0.1 (a REST protocol between Consent Managers), schemas, examples, an offline verifier, test vectors and a one-machine demo. All in this repository.
> 2. **Exists, third-party to this paper:** TSI DX Node v0.3.0, an open-source peer-to-peer node for governed data exchange, with a consent channel. It is a separate repository.
> 3. **Proposed, not built:** the network described in sections 4 and 5 (the specification re-based on DX Node, a registry, role-locked nodes, the data leg), the Scenario Builder and the Interop Simulator & Verifier. They are at **design stage**. A system design is under review. **No change has been made to the specification or to DX Node.** Wherever this paper says "would" or "proposed", it refers to this third group.

---

## 1. Executive summary

**In one sentence:** a proposed federated network in which independent Consent Managers, Data Fiduciaries and Data Processors exchange consent, erasure evidence and personal data directly, through role-locked open-source nodes that find and trust each other through a signed registry, with a self-hosted tool to test that implementations behave as agreed.

The DPDP Rules 2025 provide for registered Consent Managers and expect their platforms to be interoperable. We could not find a published specification that describes how they exchange consent with one another, or how personal data and a later erasure travel between a fiduciary and its processors under that consent.

The proposal has four parts.

1. **One network, three roles.** Every participant runs a node with exactly one role: Consent Manager, Data Fiduciary or Data Processor. The role is fixed when the node is set up and confirmed by a registry.
2. **Channels from a registry, not handshakes.** A signed registry lists each node, its role, its keys and its status. Each node derives from it whom it may talk to and on which channels. Adding a participant does not require work from anyone else.
3. **Consent and data on separate planes.** Consent Managers carry consent, never personal data. Fiduciaries and processors carry data, each message tied to the consent that allows it by an opaque reference. Erasure travels back with signed proof.
4. **A way to find out whether it works.** A visual Scenario Builder lets any stakeholder watch the flows. A self-hosted Simulator & Verifier checks real systems against the same scenarios. Neither certifies legal compliance.

We propose building the network on **TSI DX Node**, which already provides signed node-to-node exchange, reliable delivery, governed data contracts and audit, and adding a registry client, a role lock and automatic channels to it. We ask for review of the design before anything is changed.

## 2. Abbreviations and terminology

Readers come from law, software, compliance and business backgrounds. This section defines every abbreviation and term used in the paper.

### 2.1 Abbreviations

| Abbreviation | Meaning |
|---|---|
| AA | Account Aggregator. An Indian framework for sharing financial data with consent. Used here as a comparison. |
| API | Application Programming Interface. A defined way for one system to call another. |
| Board | The Data Protection Board of India. |
| CEF | Consent Exchange Format. The JSON format DX Node v0.3.0 uses for consent and erasure events between a fiduciary and its processors. |
| CI | Continuous Integration. Automated checks that run when code changes. |
| CM | Consent Manager. A registered entity through which a Data Principal gives, manages and withdraws consent. |
| CM-A | The Data Principal's own Consent Manager. |
| CM-B | The Consent Manager to which the Data Fiduciary is connected. It relays messages only. |
| CMS | Consent Management System. Software that a Data Fiduciary uses to handle consent. |
| DF, DP | Data Fiduciary, Data Processor (used as node roles). |
| DPDP | Digital Personal Data Protection. Refers to the Act of 2023 and the Rules of 2025. |
| EdDSA, ES256 | The two digital signature algorithms the specification permits for signed records. |
| JCS | JSON Canonicalization Scheme (RFC 8785). A fixed way of writing JSON so that a signature is stable. |
| JSON | JavaScript Object Notation. A common text format for data. |
| JWKS | JSON Web Key Set. A published list of public keys used to check signatures. |
| JWS | JSON Web Signature. A standard format for a signed record. |
| L1, L2 | DX Node's two governance layers: L1 checks structure, L2 handles personal data fields (mask, hash or tokenise). |
| mTLS | Mutual TLS. Both sides of a connection prove their identity. |
| PCA | Portable Consent Artefact. A signed, unchangeable record of a consent. |
| PII | Personally identifiable information. |
| SLA | Service Level Agreement. A commercial commitment on time or quality. |
| SUT | System Under Test. The system a participant tests with the tool. |
| TLS | Transport Layer Security. Encryption for a network connection. |

### 2.2 Terminology: parties

| Term | Meaning in this paper |
|---|---|
| Data Principal | The individual to whom the personal data relates. |
| Data Fiduciary (fiduciary) | The organisation that decides why and how personal data is processed. |
| Data Processor (processor) | An organisation that processes personal data on behalf of a Data Fiduciary. |
| Consent Manager | See CM above. A role defined in the DPDP Rules. |
| Registry operator | The party that verifies participants and signs the registry. It is not a participant and is never in the message path. |
| Participant | Any CM, fiduciary, CMS vendor or processor that joins the network. |
| Observer | The Scenario Builder and the Simulator & Verifier, which read evidence and, in test mode, play missing parties. |

### 2.3 Terminology: the network

| Term | Meaning in this paper |
|---|---|
| Federated | Independent parties interoperate directly. No central hub sits in the message path. A registry is used only as a trust anchor. |
| Node (DX Node) | The software each participant runs. It signs and checks messages, delivers them, governs what crosses the wire and records evidence. |
| Role | CM, DF or DP. One per node, fixed at set-up and confirmed by the registry. |
| Role lock | The rule that a node may only do what its role allows. In particular, a CM node can never carry a data contract. |
| Role application | The participant's own software on top of a node. It makes every decision about consent and data. |
| Registry, registry snapshot | A signed, short-lived list of nodes with their role, keys and status. It stands in until the Board publishes a machine-readable registry. |
| Profile | A versioned, machine-readable description of the services each role offers, who may call them and on which lane. |
| Service, channel | A defined interaction a node offers (for example "deliver a consent decision"). A channel is the contract that carries it. |
| Sync lane, async lane | Two delivery modes of a node. Sync: one request, one answer, within seconds. Async: a signed package delivered reliably and in order. |
| Data contract | The agreement, written by the receiving node, on what data fields are accepted and how personal fields are handled. |
| Data leg | Personal data moving between a fiduciary and a processor under a consent. |
| Consent handle | A routable address for a Data Principal at a Consent Manager, `alias@cm_domain`. Used on the CM channel only. |
| Subject reference | An opaque identifier for the principal on the data leg. Either a token minted by the CM for this principal and fiduciary, or an id the fiduciary mints for a principal who has no handle. |
| Consent reference | The small header on every data message: artefact id, subject reference and purpose code. |
| Consent event | A signed record of a change: granted, updated, withdrawn or expired. |
| Hash chain | Each event carries a fingerprint (hash) of the one before it. Any removal or edit breaks the chain. |
| Erasure directive | The instruction to delete personal data after a withdrawal. |
| Legal hold | Data that must be kept under law, for example tax records, and is therefore not erased. |
| Processor acknowledgement | A signed reply from a processor confirming its deletion. |
| Erasure receipt | A signed statement by the fiduciary of what was purged, what was retained and why, and whether processors confirmed. |
| Relay attestation | A signed statement by CM-B of when it received and forwarded a message. |
| Data-blind | A Consent Manager carries codes and tokens only. It does not read the content of personal data. |

### 2.4 Terminology: this proposal

| Term | Meaning in this paper |
|---|---|
| Scenario Builder | A visual tool in which a stakeholder drags parties onto a canvas, wires them, and watches consent and data flow. |
| Interop Simulator & Verifier | The proposed self-hosted test tool. Simulator mode plays missing parties; verifier mode checks real systems. |
| Scenario | One defined test: a sequence of steps and the expected result. |
| Test trust root | A clearly marked set of test keys and a test registry, used only by the tools. |
| Conformance vector | A sample record with a known expected result, valid or invalid. |
| Interoperability | Two systems exchange and act on messages correctly. It is not the same as legal compliance. |
| Compliance | Meeting the Act and Rules. These tools make no claim about it. |

### 2.5 Requirement identifiers

Each rule in the specification has a permanent identifier. The prefix shows the topic. Identifiers are never renumbered. Prefixes marked "new" are proposed by this paper and do not yet exist in the specification.

| Prefix | Topic |
|---|---|
| PRI | Design principles |
| DIR | Directory, discovery and routing |
| BLD | Data-blindness |
| STA, EVT | Consent state and consent events |
| PCA | Portable Consent Artefact |
| SIG | Signing, keys and freshness |
| FLO | End-to-end flows |
| ERQ, HLD | Erasure request and legal hold |
| FAN | Fan-out to processors |
| RCP | Erasure receipts |
| RLY | Relay attestation |
| SEC | Security controls |
| ENU | Enumerations |
| DL (new) | The data leg |
| ROL (new) | Roles and the role lock |
| REG (new) | Registry entries and trust |

## 3. The problem

Consider an example. A Data Principal, Rohan, stays at a hotel. The hotel asks for his consent to use his data and passes some of it to an SMS service and a CRM provider. Later he withdraws consent.

![The problem in one picture](diagrams/fig-problem.svg)

*Figure 1. Consent and data are both split across parties.*

This is difficult today for five reasons.

1. **Several Consent Managers will exist.** Rohan uses one. The hotel connects to another. The Rules require interoperable platforms. We found no published description of how two different Consent Managers exchange consent **[LEGAL-REVIEW]**.
2. **Integration effort multiplies.** Without a shared protocol, each fiduciary may need to integrate with every Consent Manager, and each pair must onboard by hand. This is costly and creates vendor lock-in. India's Account Aggregator ecosystem met the same problem.
3. **Withdrawal is hard to prove.** After a withdrawal the hotel must stop processing and delete data. Some data must be kept by law, such as tax invoices. The hotel's processors hold copies too. No standard way exists to prove that the whole chain took place.
4. **Data and consent drift apart.** Even when consent is recorded, nothing ties each later movement of data to that consent, and nothing makes a withdrawal reach the systems holding the data.
5. **A shared data format is not enough.** Two systems may both send valid messages and still disagree on behaviour. Examples are an unreachable processor or a suspended Consent Manager.

## 4. The proposed network

### 4.1 Core idea

There is no central hub. Each participant runs its own node. Nodes find and trust each other through a signed registry and exchange messages directly. Consent flows on one plane, data and erasure on another.

![The network at a glance](diagrams/fig-architecture.svg)

*Figure 2. Role-locked nodes, a registry that is not in the message path, a data-blind consent plane and a data plane.*

The fiduciary connects to one Consent Manager, CM-B. CM-B finds the principal's Consent Manager, CM-A, through the registry. A new Consent Manager or processor can join without any change at any other participant.

The Rules describe one Consent Manager platform with fiduciaries onboarded to it. The use of two separate Consent Managers, and the data leg between fiduciary and processor, are extensions proposed here. The Act and Rules do not describe them. **[LEGAL-REVIEW]**

### 4.2 Roles and the role lock

Every node has one role. The role is chosen when the node is set up, cannot be changed, and is also written in the registry. A peer trusts the registry's statement of a node's role, never the node's own claim.

![Role lock](diagrams/fig-rolelock.svg)

*Figure 3. Who may reach whom. Checked when a contract is created, when an invitation is accepted, when a message is sent and when it is received.*

The role lock turns data-blindness from a rule people follow into a property the node enforces. A Consent Manager node cannot create, host or accept a data contract, and every contract it touches carries a guard against personal data in payloads. A fiduciary can call only its own Consent Manager, never another. A processor can call no Consent Manager at all.

![What each node holds](diagrams/fig-holds.svg)

*Figure 4. What each node holds, and never holds.*

An organisation that is both a Consent Manager and a fiduciary would run two nodes **[LEGAL-REVIEW]**.

### 4.3 The registry and automatic channels

In a peer-to-peer network, every pair of parties normally agrees a channel by hand. That is the "N by M" onboarding that slowed the Account Aggregator ecosystem. Here a node reads the signed registry and **derives** its channels:

![From handshakes to register once](diagrams/fig-channels.svg)

*Figure 5. The registry and role rules derive the channels; nobody invites anybody.*

* A registry entry becomes a trusted partner, with its keys, without a handshake.
* For each service a node offers, the allowed callers are worked out from their roles and relationships. For example, a fiduciary may call the Consent Manager named in its own registry entry, and a processor may call the fiduciaries it serves.
* A suspended or removed entry loses its channels at once, and status is checked when a request arrives.
* Service definitions are versioned. A new version creates new channels; the terms of an old one are never edited under participants.

The registry is a **stand-in**. It is a signed, short-lived snapshot, held by every node and never in the message path. Who signs the real one is a governance decision that this paper does not make. A central registry is a trust anchor, which is a design choice and not something the Account Aggregator ecosystem avoided.

### 4.4 Two lanes

A node carries every message on one of two lanes.

![Two lanes](diagrams/fig-lanes.svg)

*Figure 6. The sync lane for answers needed now, the async lane for durable, ordered delivery.*

A principal may take hours to decide a consent request, so the request is acknowledged at once and the decision comes back later by a separate message. That is why both lanes are needed.

### 4.5 Consent

![Consent sequence](diagrams/seq-consent.svg)

*Figure 7. Consent: request, decision and delivery.*

1. **The notice.** The hotel shows its consent notice: purposes, data categories, retention, a notice identifier.
2. **The request.** Rohan gives his handle. The hotel asks its Consent Manager (CM-B). CM-B checks the registry and forwards the request to Rohan's Consent Manager (CM-A). Both calls are acknowledged at once. (DIR-001 to DIR-007)
3. **The record.** When Rohan agrees, CM-A issues a signed PCA stating the purposes, data categories and retention, and a signed event. Anyone can verify them. The PCA cannot change. (PCA-001, SIG-001 to SIG-006)
4. **Delivery.** The record travels back through CM-B, which adds a signed statement of when it relayed it. The hotel verifies the signature itself and stores an artefact identifier and an opaque token for Rohan. No name, phone number or email is passed. (FLO-001, BLD-001)
5. **Changes over time.** Grant, update, withdrawal and expiry are separate signed events, each chained to the previous one by hash. (STA-001, EVT-001)

If Rohan refuses, he receives no artefact and the hotel receives a signed denial. (FLO-004)

### 4.6 Withdrawal and erasure

![Erasure sequence](diagrams/seq-erasure.svg)

*Figure 8. Withdrawal and erasure, including relay attestations and the receipt return path.*

1. **The directive.** Rohan withdraws. CM-A signs the event and sends the erasure directive to CM-B, which forwards it to the hotel and returns a signed statement of when it was received and accepted. (ERQ-001, RLY-001 to RLY-003)
2. **The hotel acts.** It stops processing, purges what it may, and isolates what the law requires it to keep, recording the reason. (HLD-001, HLD-002)
3. **The processors.** The hotel instructs each processor to delete, by push or by pull. Each returns a signed acknowledgement. The directive carries an artefact identifier and an opaque token only. (FAN-001 to FAN-008)
4. **The receipt.** The hotel signs a chained receipt that separates what was purged from what is retained under legal hold. It travels back through CM-B to CM-A. (RCP-001 to RCP-003)
5. **Honest status.** If a processor has not confirmed, the receipt must say "incomplete" and an escalation is raised. It may never say "completed in full". A later receipt follows once the processor confirms. (FAN-003, RCP-003)

### 4.7 The data leg

The specification so far says that where service delivery needs real personal data, it moves out of band (BLD-003). The proposal replaces that with a defined data leg.

![Data leg sequence](diagrams/seq-data.svg)

*Figure 9. The data leg: per record on the sync lane, bulk on the async lane.*

* **No Consent Manager is involved** and none can be, by the role lock. (DL-001)
* The **receiving node writes the data contract**: which fields it accepts, which personal fields are masked, hashed or tokenised, and which purposes it serves. Both nodes enforce it. (DL-002)
* Every data message carries a **consent reference**: the artefact it relies on, an opaque subject reference and the purpose. A message without one, or for a purpose outside the contract, is refused. (DL-003)
* **The consent handle never appears on the data leg.** It is a cross-fiduciary identifier. Sending it to processors would let them correlate a person across fiduciaries. The subject reference is a token minted for the principal and this fiduciary.
* **Not every principal has a handle.** A principal may give consent directly to the fiduciary's own system. The data leg then carries an id the fiduciary mints, and the same erasure path applies. How the fiduciary evidences such consent is a design question not yet settled.
* **Withdrawal binds the data.** On receipt of a directive the processor must stop processing and erase under that artefact. (DL-004, FAN-001)
* **Per-record exchange** uses the sync lane. **Bulk files** use the async lane. (DL-006)
* The fiduciary remains accountable for its processors. Signed acknowledgements and receipts are evidence, not a transfer of liability. **[LEGAL-REVIEW]**

A node-level "consent gate" that would refuse data after a withdrawal has been considered and **parked**. In the proposal that duty lies with the processor's application.

### 4.8 Evidence

* Every consent, event, denial, acknowledgement, receipt and relay statement is a signed record that anyone can verify offline, without calling a server.
* The node's own signature proves who sent a message. The signed record proves who issued the artefact. They are different keys and different jobs.
* Both ends of every exchange keep an audit record, and every message can be exported as a trace.

### 4.9 Design principles

1. One control plane for the Data Principal: one handle, consent across all connected fiduciaries.
2. A data-blind control plane, enforced by the node and not only by convention.
3. Cryptographic verifiability: signed, ordered, timestamped evidence that can be checked offline.
4. Legal-hold data kept separate and reported honestly in the receipt.
5. Federation, not centralisation. A registry is a trust anchor and nothing more.
6. Channels derived from facts (role, relationship, status), not negotiated one by one.
7. A single role per node, so that a node's capabilities can be known from the registry.

### 4.10 What the network does not do

* It provides **evidence** of who signed what, in what order and when.
* It does not prove that data was physically erased. Only the participant knows that.
* It does not set statutory deadlines or commercial SLAs.
* It does not decide whether a consent is valid or whether processing is lawful. Those decisions stay with the participants' own applications.
* It does not make any party compliant with the Act or Rules.

## 5. Why build on TSI DX Node

TSI DX Node is an open-source node for governed data exchange between organisations, with no intermediary. Version 0.3.0 adds a consent channel. Its documentation describes what the proposal needs as a foundation.

![Inside a node](diagrams/fig-node.svg)

*Figure 10. DX Node supplies trust, channels, governance and delivery; the role application keeps every decision.*

| Need | What DX Node already provides (from its documentation) |
|---|---|
| Authenticated peers | Each node has an identity key. Every message is signed, time-limited and checked against the sender's registered key. |
| Replay protection | Freshness window, one-time request identifiers (sync) and sequence numbers (async). |
| The two lanes | Sync request and response with a timeout and circuit breaker; async packages with retry, ordering and duplicate suppression. |
| Governed data | Contracts written by the receiving node. Structure is checked and personal fields are masked, hashed or tokenised at the sender and verified at the receiver. |
| Evidence | Audit trail and transfer log on both nodes. |
| A consent channel | A built-in channel carrying consent and erasure events between a fiduciary and its processors. |
| Self-hosting | Containerised, one node per database. |

**What it lacks, and what must change.** The consent channel is a good start but is not the specification's model: its records are plain JSON rather than signed artefacts, it keeps the latest state of a consent where the specification keeps an immutable record with a hash-chained history, it uses a plain customer identifier where we want an opaque reference, and it requires a deadline on erasure where the specification sets none. Trust is also bilateral: partners must invite and accept one by one.

The proposed changes, to be validated against the code, are:

* a **registry client** that turns verified registry entries into trusted partners;
* a **node role and role lock** enforced at four points;
* a **profile loader** that creates the service channels and derives who may use them;
* an **artefact layer** that signs and verifies the signed records, with keys held by the node;
* a **way for applications to receive async arrivals** (today the receiver polls the console API);
* **longer, configurable async retry**, a **response schema** for sync calls, per-service fault isolation, deadline and trace propagation, authentication on the hop to the application, and an audit export for the Simulator;
* mutual TLS and encrypted keys at rest, both already on DX Node's own planned list.

A second area of change is **neutrality**. DX Node must be made vendor neutral: its node-to-node protocol should be published as a document with test vectors so that a second implementation is possible, the Simulator's Python actors could be that second implementation, and governance should not rest with one company. The home for the code, the specification and the governance is undecided. See section 9.

## 6. Where things stand

| Item | Location | State |
|---|---|---|
| Specification v0.1 | `spec/` | Early draft: a REST protocol between Consent Managers. 48 requirements. To be re-based on the node network **if the design is accepted**. |
| Data schemas | `schemas/` | 15 JSON Schema files. Mostly reusable. |
| API description | `openapi/` | OpenAPI 3.1 draft. Would be replaced by profile files. |
| Example messages | `examples/` | Signed with a public demo key. Some are invalid by design and must be rejected. |
| Offline verifier | `conformance/verify.py` | Checks signed records without a server. Independent of transport, so it stays. |
| Conformance vectors | `conformance/vectors/` | 24 files: 2 valid and 22 invalid. |
| Reference demo | `demo/` | Three CMs, one fiduciary, two processors, over plain HTTP on one machine. Would become the source of role-application logic. |
| TSI DX Node | separate repository | v0.3.0, open source. Not modified. |
| System design | `prep/SYSTEM-DESIGN.md` | Draft under review. No spec or code change until agreed. |
| Scenario Builder | videos and `prep/SIMULATOR-FUNCTIONAL-SPEC.md` | Mock-up videos and a functional specification. **Not built.** |
| Interop Simulator & Verifier | same | **Not built.** |
| Account Aggregator lessons | `AA-lessons.md` | Context only. |
| CI | `.github/workflows/ci.yml` | Written. Never run on GitHub. |

**What the demo shows today** (against the REST protocol, asserted by `demo/run_demo.py`):

* A fiduciary connected to one CM obtains verified consent from principals of two other CMs.
* A tampered record, a replayed request, personal data in a message, a malformed handle, an unregistered CM, a suspended CM, an off-domain callback address and attempts to discover which handles exist are all rejected.
* A withdrawal results in deletion, a legal hold, processor deletion and a signed receipt. When a processor is unreachable the receipt reports "incomplete", and a second receipt follows after recovery.
* The offline verifier detects a tampered chain.

**The gap.** The demo shows the channel can be built. It does not show that another party's system works with it. The verifier checks records offline and does not talk to a live system. The behaviours the demo asserts are checked only against the bundled demo code. We grouped the 48 requirements by primary role. The grouping is the author's own and the figures are indicative; they understate what the demo checks.

| Role | Requirements | Offline vector | Schema or example only | Demo only | No test listed |
|---|---|---|---|---|---|
| CM-A | 13 | 1 | 6 | 4 | 2 |
| CM-B | 8 | 1 | 1 | 2 | 4 |
| Fiduciary (including CMS) | 12 | 1 | 6 | 1 | 4 |
| Processor | 3 | 2 | 1 | 0 | 0 |
| Shared (security, privacy) | 12 | 1 | 4 | 0 | 7 |

## 7. Scenario Builder and Interop Simulator & Verifier

### 7.1 One scenario, two worlds

![Simulated and real worlds](diagrams/fig-testworld.svg)

*Figure 11. One scenario file runs on simulated actors and on real nodes; the traces are compared.*

* The **Scenario Builder** is for anyone who wants to *see*. A stakeholder drags a principal, Consent Managers, a fiduciary and processors onto a canvas, wires them, edits the data, injects a fault, and presses Play. Every arrow is a real signed message produced by reference actors, and clicking it shows the headers, the decoded record and the rule that applied. A "what does each party hold" view shows data-blindness directly.
* The **Interop Simulator & Verifier** is for anyone who wants to *test*. In **simulator mode** it plays the missing parties against a system under test and can inject faults. In **verifier mode** it observes two real systems and checks each message. Output is a report with one line per requirement.
* Because the real network speaks the same messages, the same scenario can run on **real DX Nodes**. Comparing the simulated and the real trace shows whether the node network is a faithful implementation.

### 7.2 Decisions taken

1. **Self-hosted only.** No hosted or shared service. This keeps this project out of every participant's trust path and avoids any suggestion of sub-contracting under Part B, item 6 of the First Schedule **[LEGAL-REVIEW]**. It also avoids creating a central hub.
2. **No claim of compliance.** The only permitted statement is: "This system passed the Interop Simulator & Verifier suite version X against specification version Y."
3. **A test tool, not a production runtime.** The nodes are the runtime. The tools test and show.
4. **Synthetic data and test keys only.** The tools do not start without a test trust root and cannot be pointed at real principals.
5. **Language is open.** The current verifier and demo are in Python. That is a starting point and not a commitment.

### 7.3 What each participant receives

| Participant | The tools emulate | The tools check that the participant |
|---|---|---|
| Processor | A fiduciary | Verifies the directive, returns a correct signed acknowledgement, rejects replays, honours the data contract and does not expose personal data. |
| Fiduciary or CMS vendor | CMs and processors | Stores the consent binding, stops processing, isolates legal-hold data, retries when a processor is unavailable, tags every data message with a consent reference and never reports completion early. |
| CM-A | A fiduciary and CM-B | Resolves handles, signs records, keeps the chain intact and handles denials. |
| CM-B | CM-A and a fiduciary | Looks up the correct CM, refuses suspended CMs, forwards messages and issues a correct relay attestation. |
| Any two real systems | Nothing. It observes. | All of the above, on real traffic. |

**CMS products.** The specification defines no separate CMS role. It defines the fiduciary. A CMS performs part of that role and would be tested as such. A published list would state which fiduciary requirements a CMS can meet alone.

### 7.4 Scenario catalogue

"Exists" means the behaviour is already checked in a vector or in the demo. "New" means no check exists yet. Items marked "new in this proposal" arise from the node network.

| Area | Scenario | Requirement | Today |
|---|---|---|---|
| Registry | Resolve a handle through the registry. Reject malformed handles. | DIR-001 to DIR-003 | Exists (demo) |
| Registry | Reject unregistered, suspended and revoked CMs at request time | DIR-002, DIR-004, DIR-005 | Exists (demo). Revoked is new. |
| Registry | A new CM joins; no fiduciary changes | AA lesson 1 | Exists (demo). Real nodes: new in this proposal. |
| Roles | A CM node tries to create or accept a data contract | ROL | New in this proposal |
| Roles | A fiduciary calls a CM that is not its own; a processor calls a CM | ROL | New in this proposal |
| Roles | A node presents a role that is not in the registry | ROL, REG | New in this proposal |
| Records | Tampered record, wrong issuer, unknown key, weak algorithm | SIG-001 to SIG-003 | Exists (vectors) |
| Records | Expired record. Clock-skew boundary. | SIG-004 | Expiry exists. Skew is new. |
| Records | Personal data in a message | PRI-002, BLD-001 | Exists |
| Records | Retired key stays published so old records verify | SIG-005 | New |
| Chain | Hash mismatch, sequence gap, event after withdrawal | EVT-001, STA-001 | Exists (vectors) |
| Transport | Repeated request. Stale timestamp. | SEC-002 | Repeat exists. Stale timestamp is new. |
| Transport | TLS 1.2 or later with mutual authentication | SEC-001 | New |
| Consent | Principal refuses. Signed denial. No artefact. | FLO-004 | Exists (demo) |
| Consent | Decision arrives after a long delay (async) | FLO | New in this proposal |
| Withdrawal | Directive reaches the fiduciary. Data purged. Processing stops. Legal-hold data isolated. | ERQ-001, HLD-001, HLD-002 | Exists (demo) |
| Relay | Attestation with wrong signer, wrong directive or impossible times | RLY-001 to RLY-003 | Exists (vectors) |
| Relay | Receipt return path and consent delivery attested | RLY | New in this proposal |
| Processors | Push directive and signed acknowledgement | FAN-001, FAN-004, FAN-005 | Exists (demo) |
| Processors | Processor unreachable. Retry. No "completed in full". | FAN-003 | Exists (demo). Retry timing is new. |
| Processors | Pull mode. Each processor sees only its own items. | FAN-006 to FAN-008 | Examples only. Live check is new. |
| Receipts | Incomplete then final. Chain. Nothing after final. | RCP-001 to RCP-003 | Exists |
| Receipts | "Completed in full" while legal holds exist | PRI-004, HLD-002 | Exists (vector) |
| Data leg | A data message without a consent reference, or for a purpose outside the contract | DL-002, DL-003 | New in this proposal |
| Data leg | A data message carries the handle instead of the subject reference | DL, PRI-002 | New in this proposal |
| Data leg | A processor keeps processing after a directive | DL-004 | Cannot be tested from outside; reported as a claim |
| Data leg | Bulk file on the async lane; delivery fails and is retried | DL-006 | New in this proposal |
| Multiple fiduciaries | One principal, two fiduciaries | AA lesson 3 | New |

### 7.5 Report format

The report has one line per requirement. It carries no total score and no "compliant" verdict.

```
Interop Simulator & Verifier 0.x | spec 0.1 | role: processor | system: acme-proc 2.3
Test mode. Synthetic data. Test keys. This is NOT a certification.

FAN-004  Push directive accepted ........................ PASS
FAN-005  Acknowledgement signed and well-formed ......... PASS
SEC-002  Repeated request refused ....................... FAIL  (accepted twice)
SEC-001  Mutual TLS ..................................... NOT COVERED YET
HLD-001  Data was physically deleted .................... NOT TESTABLE EXTERNALLY
```

* **PASS, FAIL.** Observed on the wire against a defined scenario.
* **NOT TESTABLE EXTERNALLY.** The requirement depends on internal state. The participant's own statement may be recorded and is labelled as a claim.
* **NOT COVERED YET.** This version of the suite has no scenario for it.

### 7.6 Safeguards and limits

* Synthetic principals and tokens only; a test trust root is required to start; reports stay with the participant; every report states the tool version and the specification version; scenarios are plain files that can be re-run and compared.
* The tools cannot prove that data was physically erased. They can show that a receipt is well formed, signed, correctly ordered and honest about status.
* Requirements about internal state (physical purge, audit retention, non-inspection of content) can only be reported as "not testable externally".
* Passing is not the same as meeting the Board's standard. If that standard differs, the scenarios must be rebuilt.
* A scenario list with gaps gives false comfort, so every report states what it does not cover.

## 8. Roadmap

![Phasing](diagrams/fig-phases.svg)

*Figure 12. The first slice proves the data leg and the erasure leg on real nodes.*

**Before any change** (phase 0), the design is reviewed and a small set of read-only checks is run against DX Node's documentation and example scripts. The checks answer questions such as: how does an application receive an async arrival; do signed records pass through the governance layers unchanged; can the node hold the required key types; can the existing system-contract mechanism take a profile; what does a failed async transfer look like.

**The go or no-go test** is that the decisions and open questions are settled or consciously deferred, the checks show no fatal mismatch, the service catalogue and role lock are accepted, the first slice is judged worth building on its own, and a plan for neutrality exists.

Existing checks (`conformance/run.py`, `tools/validate.py`, `demo/run_demo.py`) must still pass after every step.

## 9. Positioning, legal and governance

* **Not a compliance tool.** Part A, item 9 of the First Schedule requires a Consent Manager's interoperable platform to be **independently certified** against standards the Board publishes. These tools cannot provide that. At most they help a participant prepare.
* **The specification is authoritative.** If a tool or a node and the specification disagree, the code is in error. A product built around the specification could become the standard by habit. To limit this: the node-to-node protocol is published as a document with test vectors, scenarios are plain files, a second implementation is sought, and conformance, not the code, decides compatibility.
* **Vendor neutrality of DX Node.** An open licence is necessary but not enough. The proposal adds a published protocol, a contribution policy with maintainers from more than one organisation, a naming rule separating the product from the profile, and a registry operator that is separate from the code owner or states plainly who signs. The governance home is undecided.
* **Single-CM operation is the normal case.** The Rules describe one Consent Manager with fiduciaries on it. The network must support that simply. The two-CM path is an extension.
* **Open legal questions.** Is the relay role a form of sub-contracting? Do commercial ties between a CM and a fiduciary create a conflict of interest? Is the data leg consistent with the Rules? May one organisation be both a CM and a fiduciary? What legal weight do signed receipts and relay statements carry? See Part B, items 6, 9 and 10. These are legal questions. The tools test behaviour only. **[LEGAL-REVIEW]**
* **Licences.** Specification: CC-BY-4.0. Schemas and code: Apache-2.0. DX Node is licensed separately in its own repository.
* **Approved wording.** "Passed Interop Simulator & Verifier version X against specification version Y."

## 10. Lessons and what critics say

The Account Aggregator framework launched first. Cross-aggregator interoperability, onboarding, discovery, split consent, liability and erasure had to be addressed later. This proposal tries to start with those pieces. Account Aggregator history is context, not evidence. See `AA-lessons.md`.

A sceptical commentary written by a consent-products vendor before the Rules were final lists objections we should answer. It is an opinion piece with unsourced figures, so we use it as a list of questions and not as facts.

| Objection | Our answer | Remaining weakness |
|---|---|---|
| Every Consent Manager must integrate with every fiduciary; there is no "super aggregator". | One fiduciary integration. Channels derived from a registry. | Who operates the registry is the point critics will press. |
| The fiduciary needs its own consent platform anyway, so the CM is optional. | The network supports principals with no handle (direct consent) and treats single-CM operation as normal. | The value of the CM must be shown against a no-CM baseline. |
| What if a Consent Manager exits or stops paying? | Not yet specified. Old signed records stay verifiable only if keys stay published. | **Gap:** export, key retention and handle rebinding. Highest-priority open item. |
| A person may need several Consent Managers. | One home CM is the source of truth. | A scenario for a person with two CMs is needed. |
| The Rules give CMs no duty on grievances or data-subject requests. | Not addressed. | To be checked against the final Rules. |

**Gaps parked for later:**

1. The relay attestation covers the erasure directive. The proposal extends it to the receipt return path and the consent delivery path; this is not yet specified.
2. The retention period and legal weight of a relay attestation are not defined.
3. Two fiduciaries on one principal is argued on paper and not shown in the demo.
4. Moving a principal between Consent Managers is not specified.
5. TLS and mTLS (SEC-001) are not exercised. The demo uses plain HTTP.
6. A failed dispatch produces no signed proof; only the sender's own record exists.
7. How a fiduciary evidences direct consent, for principals with no handle.
8. Questions raised by the Rules: must refusals and data sharing also be recorded (Part B, item 3); should a principal receive a machine-readable copy of the record (Part B, item 4); should the registry track Board approval of a change of control (Part B, item 13).

## 11. Risks

| Risk | Response |
|---|---|
| A pass is quoted as proof of legal compliance | Fixed wording. A banner on every report. No total score. |
| A specification built around one product becomes that product | Publish the node protocol, seek a second implementation, neutral governance, conformance as the arbiter. |
| The network is judged to carry personal data through a Consent Manager | The role lock, a no-PII guard, and negative tests for them. |
| Registry compromise or slow revocation | Signed, short-lived snapshots; multi-signer registry and a faster revocation channel later. |
| The role lock is only as strong as registry onboarding | Say plainly that the PoC registry is a stand-in. |
| Reliability gaps in a lane-based design | Handlers idempotent by business identifier; configurable async retry; a visible failure state that feeds escalation. |
| Thin coverage gives false comfort | Reports state "not covered yet" and "not testable externally". |
| The Board's standard replaces this one | Tie tests to a specification version; keep specification-specific checks in one place. |
| Misuse against real principals | A test trust root is required; synthetic data only. |
| Rewriting the specification is large | Do it only after the design is agreed. |
| One maintainer cannot keep pace | Keep scope narrow, offer no hosted service, automate with CI. |

## 12. Open questions

1. Who operates the registry and signs the snapshot, for the proof of concept and in the long run?
2. Where do the specification, the profile, DX Node and the governance live? Undecided.
3. What form should neutral governance of DX Node take, and who else would maintain it?
4. How should a principal with no handle evidence consent to the fiduciary? In or out of the first proof of concept?
5. Is the subject token scoped per principal and fiduciary, or per artefact? We recommend per principal and fiduciary.
6. Should a fiduciary declare its processors in the registry, or invite each one?
7. How long should async retry run before a failure is escalated?
8. Is the receipt return path attested in the first proof of concept, or later?
9. What becomes of the REST protocol, `openapi/` and the demo once the profile is agreed?
10. Which requirements are mandatory in the first release of the suite, and which informational?
11. Does the statement "passed suite version X" create an impression of certification? **[LEGAL-REVIEW]**
12. Should work wait for the Board's standard, or keep the protocol layer easy to replace?

## 13. Basis and verification status

* Repository facts are as of 2026-11-24: 48 requirements, 15 schema files and 24 conformance vectors (2 valid and 22 invalid).
* **DX Node facts come from its documentation (v0.3.0), not from its code.** Every proposed change to DX Node is to be validated against the source before any commitment.
* The role table is drawn from the tracker file and the author's grouping. It understates what the demo checks.
* Statutory references were checked against the Gazette text in `prep/DPDP_Rules_2025_English_only.pdf`. The interpretation still requires legal review.
* Account Aggregator points are context, not evidence. The critic's commentary is an opinion source.
* The demo and the conformance suite were not run for this paper.
* **Nothing in sections 4 (the node-based network), 5, 7 and 8 has been built or tested.** The figures are illustrations of a proposal; names and values in them are examples. They are generated by `prep/diagrams/build_diagrams.py`.
