# Consent Manager Interoperability for DPDP: A Federated Network

> **Version 0.1, 25 November 2026.** This paper is not legal advice. It was prepared by a non-lawyer and has had no legal review. Where it states a reading of the Digital Personal Data Protection (DPDP) Act 2023 or the DPDP Rules 2025, that reading is the authors' own. Such points are marked **[LEGAL-REVIEW]**. When the Data Protection Board publishes its own interoperability standards, this specification will be withdrawn in favour of them.
>
> **What this release contains.**
> 1. **The specification:** a protocol for Consent Manager interoperability, the data leg between fiduciary and processor, roles and the registry, with schemas, examples, an offline verifier, conformance vectors and a one-machine demo. All in this repository.
> 2. **The reference implementation:** TSI DX Node, an open-source peer-to-peer node for governed data exchange, with the DPDP profile. TSI, the authors of this paper, build it. The network is defined by the specification, not by DX Node. Anyone may build a compatible node.
> 3. **The tools:** the Scenario Builder and the Simulator & Verifier.

---

## 1. Executive summary

This paper describes a federated network for Consent Manager interoperability. Consent Managers, Data Fiduciaries and Data Processors exchange consent, erasure evidence and personal data directly. Each runs a role-locked open-source node. A signed registry tells the nodes whom to trust. A visual Scenario Builder lets anyone watch the flows. A self-hosted Simulator & Verifier checks that real systems behave as agreed.

The DPDP Rules 2025 provide for registered Consent Managers and expect their platforms to be interoperable. We could not find a published specification that describes how they exchange consent with one another, or how personal data and a later erasure travel between a fiduciary and its processors under that consent.

The design has four parts.

1. **One network, three roles.** Every participant runs a node with exactly one role: Consent Manager, Data Fiduciary or Data Processor. The role is fixed when the node is set up and confirmed by a registry.
2. **Channels from a registry, not handshakes.** A signed registry lists each node, its role, its keys and its status. Each node derives from it whom it may talk to and on which channels. Adding a participant does not require work from anyone else.
3. **Consent and data on separate planes.** Consent Managers carry consent, never personal data. Fiduciaries and processors carry data, each message tied to the consent that allows it by an opaque reference. Erasure travels back with signed proof.
4. **A way to find out whether it works.** A visual Scenario Builder lets any stakeholder watch the flows. A self-hosted Simulator & Verifier checks real systems against the same scenarios. Neither certifies legal compliance.

The network is defined by an open specification, which any party may implement. **TSI DX Node**, built by the authors, is the **reference implementation**. It provides signed node-to-node exchange, reliable delivery, governed data contracts and audit, together with a registry client, a role lock and automatic channels. We invite review of the specification and implementations from others.

## 2. Abbreviations and terminology

This section defines every abbreviation and term used in the paper.

### 2.1 Abbreviations

| Abbreviation | Meaning |
|---|---|
| AA | Account Aggregator. An Indian framework for sharing financial data with consent. Discussed in section 13. |
| API | Application Programming Interface. A defined way for one system to call another. |
| Board | The Data Protection Board of India. |
| CEF | Consent Exchange Format. A JSON format for consent and erasure events between a fiduciary and its processors. |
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
| Four-corner model | Each party connects only to its own access point, and the access points exchange messages directly. Here: principal, CM-A, CM-B, fiduciary. See section 4.4. |
| Federated | Independent parties interoperate directly. No central hub sits in the message path. A registry is used only as a trust anchor. |
| Node | The software each participant runs. It may be the reference implementation (DX Node) or any other node built to the specification. It signs and checks messages, delivers them, governs what crosses the wire and records evidence. |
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

### 2.4 Terminology: the tools

| Term | Meaning in this paper |
|---|---|
| Scenario Builder | A visual tool in which a stakeholder drags parties onto a canvas, wires them, and watches consent and data flow. |
| Simulator & Verifier | The self-hosted test tool. Simulator mode plays missing parties; verifier mode checks real systems. |
| Scenario | One defined test: a sequence of steps and the expected result. |
| Test trust root | A clearly marked set of test keys and a test registry, used only by the tools. |
| Conformance vector | A sample record with a known expected result, valid or invalid. |
| Interoperability | Two systems exchange and act on messages correctly. It is not the same as legal compliance. |
| Compliance | Meeting the Act and Rules. These tools make no claim about it. |

### 2.5 Requirement identifiers

Each rule in the specification has a permanent identifier. The prefix shows the topic. Identifiers are never renumbered.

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
| DL | The data leg |
| ROL | Roles and the role lock |
| REG | Registry entries and trust |

## 3. The problem

Consider an example. A Data Principal, Rohan, stays at a hotel. The hotel asks for his consent to use his data and passes some of it to an SMS service and a CRM provider. Later he withdraws consent.

![The problem in one picture](diagrams/fig-problem.svg)

*Figure 1. Consent and data are both split across parties.*

This is difficult today for five reasons.

1. **Several Consent Managers will exist.** Rohan uses one. The hotel connects to another. The Rules require interoperable platforms. We found no published description of how two different Consent Managers exchange consent **[LEGAL-REVIEW]**.
2. **Integration effort multiplies.** Without a shared protocol, each fiduciary may need to integrate with every Consent Manager, and each pair must onboard by hand. This is costly and creates vendor lock-in.
3. **Withdrawal is hard to prove.** After a withdrawal the hotel must stop processing and delete data. Some data must be kept by law, such as tax invoices. The hotel's processors hold copies too. No standard way exists to prove that the whole chain took place.
4. **Data and consent drift apart.** Even when consent is recorded, nothing ties each later movement of data to that consent, and nothing makes a withdrawal reach the systems holding the data.
5. **A shared data format is not enough.** Two systems may both send valid messages and still disagree on behaviour. Examples are an unreachable processor or a suspended Consent Manager.

## 4. The network

We start with what happens, using Rohan's hotel stay: consent, then withdrawal and erasure, then the movement of data to processors. Sections 4.4 to 4.10 then explain the framework that makes those flows possible: the nodes, roles, registry and lanes. Terms used in the flows are defined in section 2.3.

### 4.1 Consent

![Consent sequence](diagrams/seq-consent.svg)

*Figure 2. Consent: request, decision and delivery.*

1. **The notice.** The hotel shows its consent notice: purposes, data categories, retention, a notice identifier.
2. **The request.** Rohan gives his handle. The hotel asks its Consent Manager (CM-B). CM-B checks the registry and forwards the request to Rohan's Consent Manager (CM-A). Both calls are acknowledged at once. (DIR-001 to DIR-007)
3. **The record.** When Rohan agrees, CM-A issues a signed PCA stating the purposes, data categories and retention, and a signed event. Anyone can verify them. The PCA cannot change. (PCA-001, SIG-001 to SIG-006)
4. **Delivery.** The record travels back through CM-B, which adds a signed statement of when it relayed it. The hotel verifies the signature itself and stores an artefact identifier and an opaque token for Rohan. No name, phone number or email is passed. (FLO-001, BLD-001)
5. **Changes over time.** Grant, update, withdrawal and expiry are separate signed events, each chained to the previous one by hash. (STA-001, EVT-001)

If Rohan refuses, he receives no artefact and the hotel receives a signed denial. (FLO-004)

### 4.2 Withdrawal and erasure

![Erasure sequence](diagrams/seq-erasure.svg)

*Figure 3. Withdrawal and erasure, including relay attestations and the receipt return path.*

1. **The directive.** Rohan withdraws. CM-A signs the event and sends the erasure directive to CM-B, which forwards it to the hotel and returns a signed statement of when it was received and accepted. (ERQ-001, RLY-001 to RLY-003)
2. **The hotel acts.** It stops processing, purges what it may, and isolates what the law requires it to keep, recording the reason. (HLD-001, HLD-002)
3. **The processors.** The hotel instructs each processor to delete, by push or by pull. Each returns a signed acknowledgement. The directive carries an artefact identifier and an opaque token only. (FAN-001 to FAN-008)
4. **The receipt.** The hotel signs a chained receipt that separates what was purged from what is retained under legal hold. It travels back through CM-B to CM-A. (RCP-001 to RCP-003)
5. **Honest status.** If a processor has not confirmed, the receipt must say "incomplete" and an escalation is raised. It may never say "completed in full". A later receipt follows once the processor confirms. (FAN-003, RCP-003)

### 4.3 The data leg

Where service delivery needs real personal data, it moves between a fiduciary and its processors on a defined data leg.

![Data leg sequence](diagrams/seq-data.svg)

*Figure 4. The data leg: per record on the sync lane, bulk on the async lane.*

* **No Consent Manager is involved** and none can be, by the role lock. (DL-001)
* The **receiving node writes the data contract**: which fields it accepts, which personal fields are masked, hashed or tokenised, and which purposes it serves. Both nodes enforce it. (DL-002)
* Every data message carries a **consent reference**: the artefact it relies on, an opaque subject reference and the purpose. A message without one, or for a purpose outside the contract, is refused. (DL-003)
* **The consent handle never appears on the data leg.** It is a cross-fiduciary identifier. Sending it to processors would let them correlate a person across fiduciaries. The subject reference is a token minted for the principal and this fiduciary.
* **Not every principal has a handle.** A principal may give consent directly to the fiduciary's own system. The data leg then carries an id the fiduciary mints, and the same erasure path applies.
* **Withdrawal binds the data.** On receipt of a directive the processor must stop processing and erase under that artefact. (DL-004, FAN-001)
* **Per-record exchange** uses the sync lane. **Bulk files** use the async lane. (DL-006)
* The fiduciary remains accountable for its processors. Signed acknowledgements and receipts are evidence, not a transfer of liability. **[LEGAL-REVIEW]**

The node does not refuse data on the basis of consent state. After a withdrawal, that duty lies with the processor's application, which acts on the erasure directive.

### 4.4 The framework: core idea

There is no central hub. Each participant runs its own node. Nodes find and trust each other through a signed registry and exchange messages directly. Consent flows on one plane, data and erasure on another.

![The network at a glance](diagrams/fig-architecture.svg)

*Figure 5. Role-locked nodes, a registry that is not in the message path, a data-blind consent plane and a data plane.*

The fiduciary connects to one Consent Manager, CM-B. CM-B finds the principal's Consent Manager, CM-A, through the registry. A new Consent Manager or processor can join without any change at any other participant.

The consent plane follows the **four-corner model**, familiar from email and from e-invoicing networks such as Peppol. The four corners are the principal, the principal's access point (CM-A), the fiduciary's access point (CM-B) and the fiduciary. Each end connects only to its own access point. The two access points exchange messages directly, and a registry tells them how to find and trust each other. The data leg between a fiduciary and its processors is direct, node to node.

![The four-corner model](diagrams/fig-fourcorner.svg)

*Figure 6. The four corners: two ends and their two access points. The ends never connect directly, and the registry is not in the message path.*

If the model is new to you: in email, your mail server (your access point) hands a message to the recipient's mail server, and neither of you needs to know how the other's system works. Peppol, a network for business documents, applies the same idea. The wider idea of independent operators interoperating without a central hub is called federation.

The Rules describe one Consent Manager platform with fiduciaries onboarded to it. The use of two separate Consent Managers, and the data leg between fiduciary and processor, are extensions defined here. The Act and Rules do not describe them. **[LEGAL-REVIEW]**

### 4.5 Roles and the role lock

Every node has one role. The role is chosen when the node is set up, cannot be changed, and is also written in the registry. A peer trusts the registry's statement of a node's role, never the node's own claim.

![Role lock](diagrams/fig-rolelock.svg)

*Figure 7. Who may reach whom. Checked when a contract is created, when an invitation is accepted, when a message is sent and when it is received.*

The role lock turns data-blindness from a rule people follow into a property the node enforces. A Consent Manager node cannot create, host or accept a data contract, and every contract it touches carries a guard against personal data in payloads. A fiduciary can call only its own Consent Manager, never another. A processor can call no Consent Manager at all.

![What each node holds](diagrams/fig-holds.svg)

*Figure 8. What each node holds, and never holds.*

The design assumes that one organisation is not both a Consent Manager and a fiduciary. The Rules require a Consent Manager to avoid conflicts of interest with Data Fiduciaries (First Schedule, Part B, items 9 and 10), and we read that as ruling out the dual role **[LEGAL-REVIEW]**. The role lock fits this, because a node has exactly one role.

### 4.6 The registry and automatic channels

Each participant registers once. The registry and role rules derive the channels; nobody invites anybody. A node reads the signed registry and derives its channels as follows:

* A registry entry becomes a trusted partner, with its keys, without a handshake.
* For each service a node offers, the allowed callers are worked out from their roles and relationships. For example, a fiduciary may call the Consent Manager named in its own registry entry, and a processor may call the fiduciaries it serves.
* A suspended or removed entry loses its channels at once, and status is checked when a request arrives.
* Service definitions are versioned. A new version creates new channels; the terms of an old one are never edited under participants.

The registry is a **stand-in**. It is a signed, short-lived snapshot, held by every node and never in the message path. Who signs the real one is a governance decision that this paper does not make. A central registry is a trust anchor. That is a design choice, and it is the point on which we most want review.

### 4.7 Two lanes

A node carries every message on one of two lanes.

* **Sync lane.** The sender waits and gets the answer on the same connection, within a short time (10 seconds by default). Nothing is stored for later.
* **Async lane.** The sender hands the message to its node and carries on. The node signs it, numbers it, delivers it, retries if the receiver is down and keeps a record at both ends. The answer, if any, comes later as a separate message.

**The rule.** Use **sync** when the caller needs an answer now, to decide or to prove something, and the answer is quick. Use **async** when the message must arrive reliably and in order even if the receiver is slow or down, or when the work takes a long time.

The examples below use Rohan and the hotel from section 3.

| What happens | Lane | Why |
|---|---|---|
| The hotel asks its Consent Manager (CM-B) to get Rohan's consent. CM-B passes the request to Rohan's Consent Manager (CM-A). | Sync | Each side only needs an instant reply: "received, pending" or "refused". |
| Rohan approves or refuses on his Consent Manager's app. | Async | It depends on a person, so the time cannot be predicted. It is usually quick, but he may be slow or not answer at all. No system should hold a connection open waiting. The answer arrives whenever he decides and must not be lost. |
| The decision reaches the hotel through CM-B. | Async | It must still get through if the hotel's system is briefly down. |
| Rohan later changes his consent, or it expires. | Async | Each change is sent as a numbered message, so changes are applied in the order they happened and none is skipped. |
| Rohan withdraws. CM-A tells the hotel, through CM-B, to stop using his data and delete it. | Sync | The hotel's "accepted" must come back in the same call. CM-B signs a statement of when it passed the instruction on and when the hotel accepted it. |
| The hotel tells each processor to delete Rohan's data. | Async | A processor may be offline. The message is retried until it gets through, and the hotel's receipt says "incomplete" until the processor confirms. |
| A processor asks the hotel what it still has to delete. | Sync | The processor wants the current list now. |
| A processor confirms that it deleted the data. | Either | A quick confirmation can go sync. A late one goes async. |
| The hotel's erasure receipt travels back to Rohan's Consent Manager. | Async | The trip is slow and must not be lost. A second receipt follows if the first was incomplete. |
| The hotel sends one guest record to a processor. | Sync | The hotel needs to know at once whether the record was accepted. |
| The hotel sends a large file of records to a processor. | Async | A big transfer is staged, retried if it fails and recorded at both ends. |
| The hotel checks the status of an earlier request. | Sync | A quick question with a quick answer. |

Both lanes are needed because the consent decision is the slow step. The request is acknowledged at once, and the decision comes back later as a separate message.

### 4.8 Evidence

* Every consent, event, denial, acknowledgement, receipt and relay statement is a signed record that anyone holding the signers' public keys can verify offline, without calling a server.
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


## 5. DX Node as the reference implementation

The network is defined by the specification, and any party may build a node to it. A reference implementation shows that the specification works and gives other builders something to test against. **TSI DX Node** has this role. TSI, the authors of this paper, builds it. We say so openly so that readers can weigh the specification accordingly.

DX Node is an open-source node for governed data exchange between organisations, with no intermediary. With the DPDP profile it supplies everything the network needs from a node. It is held to the same conformance tests as any other node.

![Inside a node](diagrams/fig-node.svg)

*Figure 9. DX Node supplies trust, channels, governance and delivery; the role application keeps every decision.*

| Need | What DX Node provides |
|---|---|
| Authenticated peers | Each node has an identity key. Every message is signed, time-limited and checked against the sender's registered key. Mutual TLS protects the connection, and identity keys are encrypted at rest. |
| Replay protection | Freshness window, one-time request identifiers (sync) and sequence numbers (async). Receivers suppress duplicates. |
| The two lanes | Sync request and response with a timeout, a deadline carried across nested calls, and a circuit breaker for each partner and service. Async packages with configurable retry, ordering and duplicate suppression. Applications receive async arrivals directly. |
| Governed data | Contracts written by the receiving node. Structure is checked, responses have a stated schema, and personal fields are masked, hashed or tokenised at the sender and verified at the receiver. |
| Signed records | An artefact layer that signs and verifies the specification's signed records (JCS, EdDSA, ES256; RS256 refused). Keys stay in the node, and applications ask it to sign by key reference. The records pass through the node unchanged. |
| Registry-driven trust | A registry client that verifies the signed snapshot, turns each entry into a trusted partner, and re-checks status when a request arrives. |
| Roles and channels | An immutable node role, the role lock enforced at four points, and a profile loader that creates each service channel and derives who may use it. |
| Evidence | Audit trail and transfer log on both nodes, with an export in the Simulator's trace format. |
| Applications | The role application is authenticated on its hop to the node. Handlers are idempotent by business identifier. |
| Self-hosting | Containerised, one node per database. |

**Two contracts.** The `DPDP-ARTEFACTS` contract carries the specification's signed records unchanged. DX Node's earlier consent channel, `CEF-EVENTS`, remains for partners that are not on the specification, and a published mapping lets a consent system that speaks CEF be bridged. The node checks shape and never judges consent.

**Neutrality.** The specification must not depend on DX Node. The node-to-node protocol is published as a document with test vectors, so that other nodes can be built to it. The Simulator's Python actors are a second implementation. Governance of the specification does not rest with one company; see section 9.

## 6. What is in this release

| Item | Location | Content |
|---|---|---|
| Specification | `spec/` | The protocol between Consent Managers, the data leg, roles and the registry. Each rule has a permanent identifier (section 2.5). |
| Data schemas | `schemas/` | JSON Schema for every signed record and message. |
| Profile | `profile/` | The service catalogue, role packs, registry entry format and data-contract template. |
| Example messages | `examples/` | Signed with a public demo key. Some are invalid by design and must be rejected. |
| Offline verifier | `conformance/verify.py` | Checks signed records without a server. Independent of transport. |
| Conformance vectors | `conformance/vectors/` | Valid and invalid samples, each with its expected result. |
| Reference demo | `demo/` | Three CMs, one fiduciary and two processors on one machine. Source of role-application logic. |
| TSI DX Node | separate repository | The reference implementation. Open source. |
| Scenario Builder | this repository | Visual tool. See section 7. |
| Simulator & Verifier | this repository | Self-hosted test tool. See section 7. |
| Automated checks | `.github/workflows/ci.yml` | Runs the verifier, the schema checks and the demo on every change. |

**What the demo shows** (asserted by `demo/run_demo.py`):

* A fiduciary connected to one CM obtains verified consent from principals of two other CMs.
* A tampered record, a replayed request, personal data in a message, a malformed handle, an unregistered CM, a suspended CM, an off-domain callback address and attempts to discover which handles exist are all rejected.
* A withdrawal results in deletion, a legal hold, processor deletion and a signed receipt. When a processor is unreachable the receipt reports "incomplete", and a second receipt follows after recovery.
* The offline verifier detects a tampered chain.

Two real systems can be shown to work together with the tools of section 7, which point the same checks at a live system.

## 7. Scenario Builder and Simulator & Verifier

### 7.1 One scenario, two worlds

![Simulated and real worlds](diagrams/fig-testworld.svg)

*Figure 10. One scenario file runs on simulated actors and on real nodes; the traces are compared.*

* The **Scenario Builder** is for anyone who wants to *see*. A stakeholder drags a principal, Consent Managers, a fiduciary and processors onto a canvas, wires them, edits the data, injects a fault, and presses Play. Every arrow is a real signed message produced by reference actors, and clicking it shows the headers, the decoded record and the rule that applied. A "what does each party hold" view shows data-blindness directly.
* The **Simulator & Verifier** is for anyone who wants to *test*. In **simulator mode** it plays the missing parties against a system under test and can inject faults. In **verifier mode** it observes two real systems and checks each message. Output is a report with one line per requirement.
* Because the real network speaks the same messages, the same scenario runs on **real DX Nodes**. Comparing the simulated and the real trace shows whether the node network is a faithful implementation.

### 7.2 Decisions taken

1. **Self-hosted only.** No hosted or shared service. This keeps this project out of every participant's trust path and avoids any suggestion of sub-contracting under Part B, item 6 of the First Schedule **[LEGAL-REVIEW]**. It also avoids creating a central hub.
2. **No claim of compliance.** The only permitted statement is: "This system passed the Simulator & Verifier suite version X against specification version Y."
3. **A test tool, not a production runtime.** The nodes are the runtime. The tools test and show.
4. **Synthetic data and test keys only.** The tools do not start without a test trust root and cannot be pointed at real principals.
5. **Language is open.** The verifier and demo are in Python. Any language may be used to build a node or a participant's application.

### 7.3 What each participant receives

| Participant | The tools emulate | The tools check that the participant |
|---|---|---|
| Processor | A fiduciary | Verifies the directive, returns a correct signed acknowledgement, rejects replays, honours the data contract and does not expose personal data. |
| Fiduciary or CMS vendor | CMs and processors | Stores the consent binding, stops processing, isolates legal-hold data, retries when a processor is unavailable, tags every data message with a consent reference and never reports completion early. |
| CM-A | A fiduciary and CM-B | Resolves handles, signs records, keeps the chain intact and handles denials. |
| CM-B | CM-A and a fiduciary | Looks up the correct CM, refuses suspended CMs, forwards messages and issues a correct relay attestation. |
| Any two real systems | Nothing. It observes. | All of the above, on real traffic. |

**CMS products.** The specification defines no separate CMS role. It defines the fiduciary. A CMS performs part of that role and is tested as such. A published list states which fiduciary requirements a CMS can meet alone.

### 7.4 Scenario catalogue

Each scenario is a plain file that can be run against the simulated world or against real nodes.

| Area | Scenario | Requirement |
|---|---|---|
| Registry | Resolve a handle through the registry. Reject malformed handles. | DIR-001 to DIR-003 |
| Registry | Reject unregistered, suspended and revoked CMs at request time | DIR-002, DIR-004, DIR-005 |
| Registry | A new CM joins; no fiduciary changes | DIR-001, FLO-003 |
| Roles | A CM node tries to create or accept a data contract | ROL |
| Roles | A fiduciary calls a CM that is not its own; a processor calls a CM | ROL |
| Roles | A node presents a role that is not in the registry | ROL, REG |
| Records | Tampered record, wrong issuer, unknown key, weak algorithm | SIG-001 to SIG-003 |
| Records | Expired record. Clock-skew boundary. | SIG-004 |
| Records | Personal data in a message | PRI-002, BLD-001 |
| Records | Retired key stays published so old records verify | SIG-005 |
| Chain | Hash mismatch, sequence gap, event after withdrawal | EVT-001, STA-001 |
| Transport | Repeated request. Stale timestamp. | SEC-002 |
| Transport | TLS 1.2 or later with mutual authentication | SEC-001 |
| Consent | Principal refuses. Signed denial. No artefact. | FLO-004 |
| Consent | Decision arrives after a long delay (async) | FLO |
| Withdrawal | Directive reaches the fiduciary. Data purged. Processing stops. Legal-hold data isolated. | ERQ-001, HLD-001, HLD-002 |
| Relay | Attestation with wrong signer, wrong directive or impossible times | RLY-001 to RLY-003 |
| Relay | Receipt return path and consent delivery attested | RLY |
| Processors | Push directive and signed acknowledgement | FAN-001, FAN-004, FAN-005 |
| Processors | Processor unreachable. Retry. No "completed in full". | FAN-003 |
| Processors | Pull mode. Each processor sees only its own items. | FAN-006 to FAN-008 |
| Receipts | Incomplete then final. Chain. Nothing after final. | RCP-001 to RCP-003 |
| Receipts | "Completed in full" while legal holds exist | PRI-004, HLD-002 |
| Data leg | A data message without a consent reference, or for a purpose outside the contract | DL-002, DL-003 |
| Data leg | A data message carries the handle instead of the subject reference | DL, PRI-002 |
| Data leg | A processor keeps processing after a directive (reported as a claim; not testable externally) | DL-004 |
| Data leg | Bulk file on the async lane; delivery fails and is retried | DL-006 |
| Multiple fiduciaries | One principal, two fiduciaries | STA-001, EVT-001 |

### 7.5 Report format

The report has one line per requirement. It carries no total score and no "compliant" verdict.

```
Simulator & Verifier 0.x | spec 0.1 | role: processor | system: acme-proc 2.3
Test mode. Synthetic data. Test keys. This is NOT a certification.

FAN-004  Push directive accepted ........................ PASS
FAN-005  Acknowledgement signed and well-formed ......... PASS
SEC-002  Repeated request refused ....................... FAIL  (accepted twice)
HLD-001  Data was physically deleted .................... NOT TESTABLE EXTERNALLY
```

* **PASS, FAIL.** Observed on the wire against a defined scenario.
* **NOT TESTABLE EXTERNALLY.** The requirement depends on internal state. The participant's own statement may be recorded and is labelled as a claim.
* **NOT COVERED YET.** Any requirement for which this version of the suite has no scenario is listed with this status, so that the report never implies coverage it lacks.

### 7.6 Safeguards and limits

* Synthetic principals and tokens only; a test trust root is required to start; reports stay with the participant; every report states the tool version and the specification version; scenarios are plain files that can be re-run and compared.
* The tools cannot prove that data was physically erased. They can show that a receipt is well formed, signed, correctly ordered and honest about status.
* Requirements about internal state (physical purge, audit retention, non-inspection of content) can only be reported as "not testable externally".
* Passing is not the same as meeting the Board's standard. If that standard differs, the scenarios must be rebuilt.
* A scenario list with gaps gives false comfort, so every report states what it does not cover.

## 8. Adopting the network

Each kind of participant starts in a different place.

| You are | Start here |
|---|---|
| **A processor** | Run a processor node. Publish a data contract. Point the Simulator & Verifier, in simulator mode, at your application and work through the processor scenarios of section 7.4. |
| **A fiduciary or CMS vendor** | Run a fiduciary node connected to one Consent Manager. Verify the signed records with the offline verifier, then use the Simulator & Verifier to play the Consent Managers and processors. |
| **A Consent Manager** | Run a CM node, role-locked so that it cannot carry data. Register it. Check handle resolution, signing, chain integrity and relay attestation with the Simulator & Verifier. |
| **A node builder** | Build to the published node-to-node protocol and run its test vectors. Then run the conformance suite against your node alongside DX Node. |
| **A reviewer or regulator** | Open the Scenario Builder, run a scenario, and read the evidence each party holds. |

Existing checks (`conformance/run.py`, `tools/validate.py`, `demo/run_demo.py`) pass on every change.

## 9. Positioning, legal and governance

* **Not a compliance tool.** Part A, item 9 of the First Schedule requires a Consent Manager's interoperable platform to be **independently certified** against standards the Board publishes. These tools cannot provide that. At most they help a participant prepare.
* **The specification is authoritative.** If a tool or a node and the specification disagree, the code is in error. A product built around the specification could become the standard by habit. To limit this: the node-to-node protocol is published as a document with test vectors, scenarios are plain files, a second implementation exists, and conformance, not the code, decides compatibility.
* **Vendor neutrality.** The specification, not any one node, defines compatibility. DX Node is one implementation of it. An open licence is necessary but not enough. The project adds a published protocol, a contribution policy with maintainers from more than one organisation, a naming rule separating the product from the profile, and a registry operator that is separate from the code owner or states plainly who signs.
* **Single-CM operation is the normal case.** The Rules describe one Consent Manager with fiduciaries on it. The network must support that simply. The two-CM path is an extension.
* **Open legal questions.** Is the relay role a form of sub-contracting? Do commercial ties between a CM and a fiduciary create a conflict of interest? Is the data leg consistent with the Rules? May one organisation be both a CM and a fiduciary? What legal weight do signed receipts and relay statements carry? See Part B, items 6, 9 and 10. These are legal questions. The tools test behaviour only. **[LEGAL-REVIEW]**
* **Licences.** Specification: CC-BY-4.0. Schemas and code: Apache-2.0. DX Node is licensed separately in its own repository.
* **Approved wording.** "Passed Simulator & Verifier version X against specification version Y."

## 10. What critics say

A sceptical commentary written by a consent-products vendor before the Rules were final lists objections we answer here. It is an opinion piece with unsourced figures, so we use it as a list of questions and not as facts.

| Objection | Our answer |
|---|---|
| Every Consent Manager must integrate with every fiduciary; there is no "super aggregator". | One fiduciary integration. Channels derive from a registry, so a new Consent Manager joins without any change at the fiduciary. |
| The fiduciary needs its own consent platform anyway, so the CM is optional. | The network supports principals with no handle (direct consent) and treats single-CM operation as normal. |
| What if a Consent Manager exits or stops operating? | The principal's record is a portable bundle that verifies offline, and signed records stay verifiable while the issuer's keys remain published (SIG-005). |
| A person may need several Consent Managers. | One home Consent Manager is the source of truth for each consent. A person with two Consent Managers has two independent records, and a fiduciary sees each as a separate artefact. |

## 11. Risks

| Risk | Response |
|---|---|
| A pass is quoted as proof of legal compliance | Fixed wording. A banner on every report. No total score. |
| A specification built around one product becomes that product | Publish the node protocol, a second implementation, neutral governance, conformance as the arbiter. |
| The network is judged to carry personal data through a Consent Manager | The role lock, a no-PII guard, and negative tests for them. |
| Registry compromise or slow revocation | Signed, short-lived snapshots; multi-signer registry and a faster revocation channel later. |
| The role lock is only as strong as registry onboarding | The registry is a stand-in until the Board publishes one, and says so. |
| Reliability gaps in a lane-based design | Handlers idempotent by business identifier; configurable async retry; a visible failure state that feeds escalation. |
| Thin coverage gives false comfort | Reports state "not covered yet" and "not testable externally". |
| The Board's standard replaces this one | Tie tests to a specification version; keep specification-specific checks in one place. |
| Misuse against real principals | A test trust root is required; synthetic data only. |

## 12. Questions for reviewers

1. Who should operate the registry and sign the snapshot, now and in the long run?
2. What form should neutral governance of the specification and of DX Node take, and who else should maintain them?
3. How should a principal with no handle evidence consent to the fiduciary?
4. The subject token is scoped per principal and fiduciary. Should it be scoped per artefact instead?
5. How long should async retry run before a failure is escalated?
6. Which requirements should be mandatory in the first release of the suite, and which informational?
7. Does the statement "passed suite version X" create an impression of certification? **[LEGAL-REVIEW]**
8. Should work wait for the Board's standard, or keep the protocol layer easy to replace?

## 13. One lesson from the Account Aggregator experience

India's Account Aggregator (AA) framework was a pioneer. It showed that consent-based data sharing can work at national scale, and much of this design builds on ideas it made familiar. As the AA ecosystem grew, participants and the regulator turned to making different aggregators work smoothly together, and in October 2026 the Reserve Bank of India announced interoperability among NBFC Account Aggregators. That work is now under way.

The lesson we take is about timing. **Interoperability is cheaper to design in before participants go live than to add afterwards.** Discovery, onboarding, routing and testing are easiest to agree while few systems exist. Onboarding is a good example: when every pair of participants must agree terms by hand, the effort grows with each new participant. This is why the network makes channels derive from a registry and not from one-by-one agreements (section 4.6), publishes the protocol with test vectors, and offers a self-hosted tool so that participants can check each other before launch (section 7).

This is context and not evidence. It does not compare the two frameworks, and this paper does not claim to avoid problems that others have worked hard to solve.

## 14. Basis and limits

* Statutory references were checked against the Gazette text of the DPDP Rules 2025. The interpretation still requires legal review.
* Account Aggregator points are context, not evidence. The critic's commentary is an opinion source.
* The tools test interoperable behaviour. They do not certify compliance with the Act or Rules, and a pass is not a certification under Part A, item 9 of the First Schedule.
* The registry is a stand-in until the Board publishes a machine-readable one.
* Names and values in the figures are examples.
