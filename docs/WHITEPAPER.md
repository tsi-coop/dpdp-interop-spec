# Consent Manager Interoperability for DPDP: A Proposed Federated Protocol Specification

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

> **Status & Scope Note (v0.1, 25 November 2026).** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' engineering interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific statutory questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India.
>
> **What this release contains.**
> 1. **The specification:** a protocol for Consent Manager interoperability, the data leg between fiduciary and processor, roles and the registry, with schemas, examples, an offline verifier, conformance vectors and a one-machine demo. All are published together.
> 2. **The tool:** the Simulator & Verifier, specified here, with the offline verifier and conformance vectors available in this release. It checks that a node and its artefacts behave as the specification says.
> 3. **The reference implementation:** TSI DX Node, an open-source peer-to-peer node for governed data exchange, with the DPDP profile. TSI, the authors of this paper, build it. The network is defined by the specification, not by DX Node. Anyone may build a compatible node.


---

## 1. Executive summary

Why does Consent Manager interoperability matter? Start with what happens after someone changes their mind. Say a Data Principal withdraws consent. The withdrawal only means something if it reaches every system that holds their data. Not just the one where they made the choice. The fiduciary then needs a way to show, later, that it did. A single Consent Manager on its own falls short here. A choice it records cannot travel to parties it is not connected to. And a flag in a database shows what was recorded, not what happened next. Interoperability fills the gap. Consent Managers pass the change along in a shared format. Signed records show who agreed to what, and when. They also show that each party acted on a withdrawal.

This paper describes one way to make that work. It is a federated network. Consent Managers, Data Fiduciaries and Data Processors exchange consent, erasure evidence and personal data directly. There is no hub in the middle. Each participant runs a node that can play only its own role. A signed registry tells the nodes whom to trust. A self-hosted Simulator & Verifier lets anyone watch the flows and check that real systems behave as agreed.

The DPDP Rules 2025 provide for registered Consent Managers. They expect their platforms to be interoperable. We could not find a published description of how two Consent Managers would exchange consent. We also could not find one for how personal data, and a later erasure, would travel between a fiduciary and its processors. This paper and the specification behind it try to fill that gap.

The specification has two layers. The **Core** is the part every participant needs to take part in the network. It covers asking for consent, issuing and relaying the signed artefact, withdrawal, and erasure through to the receipt. Five **extension packs** sit on top. Each pack covers one further duty: representation by a nominee or guardian, lawful basis other than consent, renewal and moving to another Consent Manager, rights and grievance, and sharing between fiduciaries.

The split has three reasons. First, the Core is small enough to build, test and agree on quickly, and most participants need only that to start. Second, a duty that applies to some participants and not others should not burden the rest. A fiduciary with no child users has no use for a guardian flow. Third, each pack has its own version, so one can change without breaking the Core or the others. Which packs a participant needs depends on who it serves and what the Act requires of it. The specification does not decide that. A participant advertises the packs it supports, and the tools report each pack separately. A pack never changes the meaning of a Core message. The network is defined by the open specification, and anyone may build to it. **TSI DX Node**, built by the authors, is the **reference implementation**. We welcome review of the specification and of other implementations.

**Who is this paper for?** Policy, legal and partner readers. It covers the problem, the idea, a walkthrough, governance and open questions. It stands on its own. Wire formats, the full service catalogue and the node's runtime capabilities are in the System Design document and the specification.

### The Core in brief

The design has four parts. Here is each in a sentence or two.

1. **One network, three roles.** Every participant runs a node with exactly one role: Consent Manager, Data Fiduciary or Data Processor. The role is fixed at set-up and confirmed by the registry.
2. **Channels from a registry, not handshakes.** A signed registry lists each node, its role, its keys and its status. Each node works out from it whom it may talk to. Adding a participant needs no work from anyone else. The registry is run by an organisation nominated by the Data Protection Board. It reflects the Board's decisions to register, suspend or cancel a Consent Manager.
3. **Consent and data on separate planes.** Consent Managers carry consent, never personal data. Fiduciaries and processors carry data. Each data message points to the consent that allows it, using an opaque reference. Erasure travels back with signed proof.
4. **A way to find out whether it works.** A self-hosted Simulator & Verifier plays the parties so that anyone can watch the flows, and checks real systems against the same scenarios. It does not certify legal compliance.

Everyone implements the **Core**. A participant adds the extension packs its duties call for. Here is what each role does in the Core, in plain steps.

**A Consent Manager**

1. **It registers once.** It gets a registry entry with its role, keys and status. Others trust the registry, not the Consent Manager's own word.
2. **It records consent as a signed artefact.** When a principal says yes, it signs a Portable Consent Artefact and a "granted" event. A refusal, or a declined required purpose, produces no artefact.
3. **It chains every change.** Withdrawal, update and expiry are each a signed event. Each is linked to the one before. Anyone can check the history offline.
4. **It relays and attests.** As CM-B, it passes messages on. It signs a statement of when it received and forwarded each one. If it cannot deliver, it signs that too.
5. **It stays content-blind and keeps the record.** It holds no personal data. It gives the principal a machine-readable export. It keeps the keys that signed its records.

**A Data Fiduciary**

1. **It shows a notice with a withdrawal link.** The notice goes with the consent request, and the Consent Manager checks its hash.
2. **It keeps the consent reference.** It stores the artefact id and an opaque subject token against its customer record. From then on it uses the token, never the handle.
3. **It ties every data message to the consent.** Each message to a processor carries the artefact it relies on, an opaque subject reference and the purpose.
4. **It stops when consent ends.** This happens on withdrawal, at the Consent Manager or at its own portal, or on expiry.
5. **It erases, fans out and proves it.** It erases what it may. It keeps what the law requires under a named hold. It tells each processor and collects their signed acknowledgements. Then it issues a signed receipt.

A **Data Processor's** part is short. It serves a data contract. When an erasure instruction arrives, it stops, deletes and returns a signed acknowledgement.

The rest of this paper explains the why and the how. The System Design document shows how the parts fit. The Simulator lets you watch it happen. Start with scenario S01, standard consent and withdrawal. The specification gives the exact rules and the checks, each numbered.

## 2. Key terms

| Term | Meaning in this paper |
|---|---|
| Data Principal, Data Fiduciary, Data Processor | As in the DPDP Act: the individual; the organisation that decides why and how data is processed; an organisation that processes it on the fiduciary's behalf. |
| Consent Manager (CM) | A registered entity through which a Data Principal gives, manages and withdraws consent. **CM-A** is the principal's own; **CM-B** is the one the fiduciary connects to. CM-B relays messages only. |
| Node, role, role lock | The software each participant runs; its single fixed role (CM, fiduciary or processor); and the rule that a node may do only what its role allows. A CM node can never carry personal data. |
| Registry | A signed, short-lived list of nodes with role, keys and status. It stands in until the Board publishes a machine-readable one, and is never in the message path. |
| Federated | Independent parties interoperate directly, with no central hub in the message path. |
| Content-blind (data-blind) | A CM never sees the content of personal data held by fiduciaries. It holds principal identity, handle mappings and consent records, as a fiduciary for those records **[LEGAL-REVIEW]**, and its messages carry codes and tokens only. |
| PCA | Portable Consent Artefact: a signed, unchangeable record of a consent. |
| Consent event | A signed record of a change (granted, updated, withdrawn, expired), each chained by hash to the previous one. |
| Data leg | Personal data moving between a fiduciary and a processor under a consent. |
| Consent reference, subject reference | The small header on every data message: the consent relied on, an opaque identifier for the principal (never the consent handle) and the purpose. |
| Erasure receipt | A signed statement by the fiduciary of what was purged, what was retained under legal hold and why, and whether processors confirmed. |
| Relay attestation | A signed statement by CM-B of when it received and forwarded a message. |
| Sync lane, async lane | The two ways a node delivers a message: a request with an immediate answer, or a signed package delivered reliably and in order. |
| Extension pack | A separate part of the specification, with its own messages and version, that a participant advertises in its directory entry. It is not needed to join the network. Whether a duty applies is for the Act and the participant's circumstances. The five packs cover representation by a nominee or guardian, lawful basis and direct consent, lifecycle (renewal, inactivity and moving to another Consent Manager), rights and grievance, and sharing between fiduciaries. A pack never changes the meaning of a Core message. |
| Interoperability, compliance | Interoperability is two systems exchanging and acting on messages correctly. Compliance is meeting the Act and Rules. The tools make no claim about compliance. |

## 3. The problem

Consider an example. A Data Principal, Rohan, stays at a hotel. The hotel asks for his consent to use his data. It passes some of that data to an SMS service and a CRM provider. Later, Rohan withdraws his consent.

![The problem in one picture](diagrams/fig-problem.svg)

*Figure 1. Consent and data are both split across parties. Orange is the consent plane. Teal is the data plane.*

Five things make this hard.

1. **Several Consent Managers will exist.** Rohan uses one. The hotel connects to another. The Rules require interoperable platforms. But we found no published description of how two different Consent Managers exchange consent **[LEGAL-REVIEW]**.
2. **Integration effort multiplies.** Without a shared protocol, each fiduciary may have to integrate with every Consent Manager. Each pair must also onboard by hand. Take 50 fiduciaries and 6 Consent Managers. That is 50 × 6 = 300 separate onboardings. Every new Consent Manager adds 50 more. This is costly. It also locks people in to a vendor.
3. **Withdrawal is hard to prove.** After a withdrawal, the hotel must stop processing and delete data. The exception is what the law requires it to keep, such as tax invoices. Its processors hold copies too. No standard way exists to prove that the whole chain took place.
4. **Data and consent drift apart.** Nothing ties each later movement of data to the consent behind it. Nothing makes a withdrawal reach the systems that hold the data.
5. **A shared data format is not enough.** Two systems can both send valid messages and still disagree on what to do. An example is a processor that is unreachable, or a Consent Manager that is suspended.

## 4. The idea

There is no central hub. Each participant runs its own node. Nodes find and trust each other through a signed registry. They then exchange messages directly. Consent flows on one plane. Data and erasure flow on another.

![The network at a glance](diagrams/fig-architecture.svg)

*Figure 2. Role-locked nodes, a registry that is not in the message path, a content-blind consent plane and a data plane.*

**The four-corner model.** The consent plane follows a model you may know from email. There are four corners. They are the principal, the principal's access point (CM-A), the fiduciary's access point (CM-B) and the fiduciary. Each end connects only to its own access point. The two access points talk to each other directly. Think of email. Your mail server hands a message to the recipient's mail server. Neither side needs to know how the other works. The data leg between a fiduciary and its processors is direct, node to node.

![The four-corner model](diagrams/fig-fourcorner.svg)

*Figure 3. The four corners: two ends and their two access points. The ends never connect directly, and the registry is not in the message path.*

The Rules describe one Consent Manager platform with fiduciaries onboarded to it. Two separate Consent Managers are an extension defined here. So is the data leg between fiduciary and processor. The Act and Rules do not describe either. **[LEGAL-REVIEW]**

**Register once.** Each participant registers one time. The registry and the role rules then work out the channels.
- A registry entry becomes a trusted partner with no handshake.
- A fiduciary may call only the Consent Manager named in its own entry.
- A processor may call only the fiduciaries it serves.
- A suspended entry loses its channels at once.

A new Consent Manager or processor joins with no change at any other participant. So the effort grows with the number of participants. It does not grow with the number of pairs.

![From pairwise handshakes to register once](diagrams/fig-channels.svg)

*Figure 4. From pairwise handshakes (every fiduciary × every Consent Manager) to registering once: the registry plus role rules derive the channels.*

**One role per node.** The role is chosen at set-up. It cannot be changed. It is also written in the registry. A peer trusts the registry's word on a node's role, never the node's own claim. This changes what content-blindness means. It stops being a rule people follow. It becomes something the node enforces. A Consent Manager node cannot create, host or accept a data contract. Every contract it touches carries a guard against personal data in payloads.

![Role lock](diagrams/fig-rolelock.svg)

*Figure 5. Who may reach whom.*

The design assumes that one organisation is not both a Consent Manager and a fiduciary. The Rules require a Consent Manager to avoid conflicts of interest with Data Fiduciaries (First Schedule, Part B, items 9 and 10). We read that as ruling out the dual role **[LEGAL-REVIEW]**.

**Two lanes.** A node carries every message on one of two lanes.
- On the **sync lane**, the sender waits for the answer. It comes within seconds.
- On the **async lane**, the sender hands the message to its node and carries on. The node signs it, numbers it, delivers it and retries it.

The rule is simple. Use sync when the caller needs an answer now, to decide something or to prove something. Use async when the message must arrive reliably and in order, even if the receiver is slow or down.

| What happens | Lane | Why |
|---|---|---|
| The hotel's request reaches Rohan's Consent Manager | Sync | Each side needs only an instant "received, pending" or "refused". |
| Rohan approves or refuses | Async | It depends on a person. No system should hold a connection open for him, and the answer must not be lost. |
| The withdrawal directive reaches the hotel | Sync | The hotel's "accepted" must come back in the same call, so that it can be attested. |
| The hotel tells each processor to delete | Async | A processor may be offline. The message is retried, and the receipt says "incomplete" until it confirms. |

Both lanes are needed because the consent decision is the slow step. Every other service follows the same rule. The consent request and the withdrawal directive are sync. The decision and the return trip of the receipt are async. So are rights records, sharing notices and the hand-over of a record to another Consent Manager.

## 5. A walkthrough: Rohan's hotel stay

### 5.1 Consent

![Consent sequence](diagrams/seq-consent.svg)

*Figure 6. Consent: request, decision and delivery.*

1. **The request.** The hotel shows its consent notice. The notice lists the data, the purposes, the retention and the language. It also gives the link where Rohan can withdraw. Where the participants support rights handling, it adds the links to exercise his rights and to complain to the Board. Rohan gives his handle. The hotel asks its Consent Manager (CM-B) and sends the notice with the request. CM-B checks the registry and forwards the request to Rohan's Consent Manager (CM-A). CM-A checks the notice against its hash. It then shows Rohan the withdrawal link.
2. **The record.** Rohan agrees. CM-A issues a signed PCA. It states the purposes, the data categories and the retention. It also signs an event. Anyone can verify both. The PCA cannot change.
3. **Delivery.** The record travels back through CM-B. CM-B adds a signed statement of when it relayed the record. The hotel checks the signature itself. It stores an artefact identifier and an opaque token for Rohan. No name, phone number or email is passed.
4. **Changes over time.** A grant, an update, a withdrawal and an expiry are each a separate signed event. Each event is chained to the one before. A renewal issues a new PCA that supersedes the old one. Expiry ends processing under that consent. If Rohan refuses, the hotel gets a signed denial and no artefact.
5. **Acting for someone else.** A parent, guardian or nominee may act for a principal. Then the consent or event records who acted, as an opaque reference. It also records the guardian verification that the fiduciary carried out.

### 5.2 Withdrawal and erasure

![Erasure sequence](diagrams/seq-erasure.svg)

*Figure 7. Withdrawal and erasure, including relay attestations and the receipt return path.*

1. **The directive.** Rohan withdraws. CM-A signs the event. It sends the erasure directive through CM-B to the hotel. CM-B returns a signed statement of when the directive was received and accepted.
2. **The hotel acts.** It stops processing. It purges what it may. It isolates what the law requires it to keep, and records the reason.
3. **The processors.** The hotel tells each processor to delete. Each one returns a signed acknowledgement. The directive carries an artefact identifier and an opaque token only.
4. **The receipt.** The hotel signs a chained receipt. It separates what was purged from what is retained under legal hold. It sends the receipt back to CM-A.
5. **Honest status.** A processor may not have confirmed yet. Then the receipt must say "incomplete", and an escalation is raised. It may never say "completed in full". A later receipt follows once the processor confirms.

**Withdrawing at the hotel.** Rohan may also withdraw in the hotel's own portal. The hotel stops processing without delay. It sends a withdrawal request through CM-B to CM-A, with a relay attestation. CM-A stays the only signer of the WITHDRAWN event. So the chain has one writer. The normal directive, erasure and receipt then follow.

**Other triggers and holds.** Erasure also runs when consent expires. It runs too when the purpose is no longer served, for example after a period of inactivity. The hotel stops processing at expiry whether or not it has been told. The expiry is in the artefact it holds. Whether it then erases is its decision under its retention policy. The directive and the receipt carry the trigger code. Some data must be kept by law. This includes the minimum retention of logs. It is reported under a legal-hold basis code, at the processors as well as at the fiduciary.

**If something fails.** CM-B attests every hop it relays. These are the consent delivery, the erasure directive and the receipt return. Suppose it cannot dispatch one. It signs a statement saying so. Then the failure is on record at both ends.

### 5.3 The data leg

Where service delivery needs real personal data, it moves between the fiduciary and its processors. No Consent Manager is involved, and none can be, because of the role lock.

![Data leg sequence](diagrams/seq-data.svg)

*Figure 8. The data leg: per record on the sync lane, bulk on the async lane.*

* The **receiving node writes the data contract**. The contract says which fields it accepts. It says which personal fields are masked, hashed or tokenised. It says which purposes it serves. Both nodes enforce it.
* Every data message carries a **consent reference**. A message without one is refused. So is a message for a purpose outside the contract.
* **The consent handle never appears on the data leg.** It is an identifier shared across fiduciaries. If processors saw it, they could correlate a person across fiduciaries.
* **A principal with no handle** may give consent directly to the fiduciary's own system. The fiduciary issues a signed consent record in the same format. The data leg carries an id that the fiduciary mints. The same erasure path applies.
* **Not every use rests on consent.** A data message carries a basis reference. It is either a consent artefact or a code for another lawful basis. A message with neither is refused.
* **Withdrawal binds the data.** A processor receives a directive. It must then stop processing and erase under that artefact.
* The fiduciary stays accountable for its processors. Signed acknowledgements and receipts are evidence. They do not transfer liability. **[LEGAL-REVIEW]**

### 5.4 Rights, sharing and continuity

The items below are extension packs. A participant that has these duties advertises the pack that covers them. The packs cover rights and grievance, sharing between fiduciaries, and moving to another Consent Manager.

* **Access.** Rohan can get his full record from his Consent Manager. It comes as a machine-readable bundle that verifies offline. The record covers consents given, denied and withdrawn. It covers the notices behind them, and the sharing of his data. A fiduciary can list the processors that hold data under an artefact.
* **Correction.** A correction directive reaches each processor in the same way as an erasure directive. Each processor returns a signed acknowledgement.
* **Grievance.** A grievance is a metadata record. It holds the artefact, a category code, a reference and a status. Each hop adds a relay attestation. The status is chained and signed. So the response period can be evidenced. Free text stays in each party's own portal.
* **Rights at the fiduciary.** Rohan may exercise his rights directly at the hotel. The hotel acts. It then informs his Consent Manager so that the record stays consistent.
* **Sharing between fiduciaries.** Rohan may route his consent so that one fiduciary sends his data to another. For example, his bank may send it to a fiduciary that asks for it. The same consent reference and data-contract rules apply on that leg. His Consent Manager records the sharing.
* **If a Consent Manager exits.** The principal's record is a portable bundle. The retiring Consent Manager's keys stay published. The registry names a successor, and peers route to it. The successor verifies the bundles before it imports them. It returns a signed attestation and answers for the handle. So the principal can move to another Consent Manager without losing the evidence.

### 5.5 What the network provides, and how each claim is shown

| Claim | How it is shown |
|---|---|
| **Who signed what** | Every consent, event, denial, acknowledgement, receipt and relay statement is a signed record over canonical JSON. The verifier takes the signer's public key from the signer's own published key set, never from the record. So a forged signer fails. |
| **In what order** | Each event carries a sequence number and the hash of the previous event. Removing, reordering or editing one breaks the chain. The verifier then rejects it. Receipts are chained the same way. |
| **When** | Each record carries the signer's issue time. It is checked against a five-minute clock allowance. CM-B's signed relay attestation adds a second party's receive and forward times. These are signed claims, not a trusted clock. |
| **Anyone can verify offline** | A bundle holds the consent, the events, the receipts and the signers' public keys. That is enough. The offline verifier published with the specification checks it with no server. The demo shows it catching a tampered chain. |
| **Withdrawal reaches the data** | The directive reaches the fiduciary and each processor. It carries an artefact id and an opaque token. Each processor returns a signed acknowledgement. The receipt says "incomplete" until all have confirmed. It can never say "completed in full" early. |
| **A Consent Manager never carries personal data** | The role lock is checked at four points: when a contract is created, an invitation accepted, a message sent and a message received. Every CM contract has a personal-data guard. A negative test shows a CM node being refused when it tries to create a data contract. |
| **No handshakes between participants** | A registry entry gives a node's role, keys and status. Each node works out its allowed callers from rules. A fiduciary may call only its own Consent Manager. A suspended entry loses its channels at the next request. |
| **Data moves only under a consent reference** | Every data message carries an artefact id, a subject token and a purpose. The receiving node refuses a message with none of these. It also refuses a purpose outside its contract. |

The network provides **evidence**. That is all. It does not prove that data was physically erased. It does not set statutory deadlines or commercial SLAs. It does not decide whether a consent is valid or whether processing is lawful. It does not make any party compliant with the Act or Rules. Those decisions stay with the participants' own applications.

## 6. TSI DX Node as the reference implementation

The network is defined by the specification, and any party may build a node to it. A reference implementation shows that the specification works. It also gives other builders something to test against. **TSI DX Node** has this role. TSI, the authors of this paper, builds it. We say so openly so that readers can weigh the specification accordingly.

Plain HTTPS and JSON define a message format. They leave every participant to build its own signature checking, replay protection, role enforcement, personal-data guards and audit. DX Node is an open-source node that provides these behind a single endpoint. A participant can place it in front of an existing system. It is held to the same conformance tests as any other node. It offers:

* a registry client that verifies the signed snapshot and works out partners from it, re-checking status when a request arrives;
* a role and a role lock, enforced at four points;
* a profile loader that creates each service channel and its allowed callers from the role and the registry;
* an artefact layer that signs and verifies the records, with keys held in the node;
* configurable retry for async delivery, and duplicate suppression at the receiver;
* a circuit breaker per partner and service;
* deadline and trace propagation across nested calls;
* authentication on the hop to the application;
* an audit stream, with a test mode that accepts synthetic keys only;
* mutual TLS, with keys encrypted at rest.

**Neutrality.** The specification must not depend on DX Node. The node-to-node protocol is published as a document with test vectors, so that other nodes can be built to it. The Simulator's Python actors are a second implementation.

## 7. Seeing it work: the Simulator & Verifier

![Simulated and real worlds](diagrams/fig-testworld.svg)

*Figure 9. One scenario file runs on simulated actors and on real nodes; the traces are compared.*

* **Simulator mode** is for anyone who wants to *see*, and for those who build. Reference actors play the principal, the Consent Managers, the fiduciary and the processors. They can also play only the parties missing around a system under test. Every arrow is a real signed message. A stakeholder can step through a scenario. They can open any message to see its headers, the decoded record and the rule that applied. They can edit the data and inject a fault. A "what does each party hold" view shows content-blindness directly.
* **Verifier mode** checks a real system against the same scenarios. It produces a report with one line per requirement.
* **Safeguards.** The tool is self-hosted. It refuses to start without a clearly marked test trust root. It uses synthetic data only. Reports state what they do not cover. Requirements about internal state, such as physical purge, are reported as "not testable externally".

The scenarios cover:
- standard consent and withdrawal, granular consent, and a denied required purpose;
- erasure with legal hold, and an unreachable processor;
- data blindness, a tampered record and a replay;
- an unregistered or suspended Consent Manager;
- withdrawal at the fiduciary, expiry, and a Consent Manager that exits;
- each extension pack.

A report gives one line per requirement. Lines are grouped by Core and by each extension pack. Each line is PASS, FAIL, NOT-TESTABLE-EXTERNALLY or NOT-COVERED-YET. There is never an overall "compliant" score.

## 8. Adopting the network

| You are | Begin with |
|---|---|
| **A processor** | Run a processor node. Publish a data contract. Use the Simulator & Verifier in simulator mode against your application. |
| **A fiduciary or CMS vendor** | Run a fiduciary node connected to one Consent Manager. Verify the signed records with the offline verifier. Then let the Simulator & Verifier play the Consent Managers and processors. |
| **A Consent Manager** | Run a CM node, role-locked so that it cannot carry data. Register it. Check handle resolution, signing, chain integrity and relay attestation. |
| **A node builder** | Build to the published node-to-node protocol and run its test vectors. Then run the conformance suite alongside DX Node. |
| **A reviewer or regulator** | Run a scenario in the Simulator and read the evidence each party holds. |

## 9. Positioning, legal and governance

* **Not a compliance tool.** Part A, item 9 of the First Schedule requires a Consent Manager's interoperable platform to be **independently certified** against standards that the Board publishes. These tools cannot provide that. At most they help a participant prepare. The approved wording is: "Passed Simulator & Verifier version X against specification version Y."
* **The specification is authoritative.** A tool or a node may disagree with the specification. Then the code is in error. A product built around a specification could become the standard by habit. So the node-to-node protocol is published with test vectors. Scenarios are plain files. A second implementation exists. Conformance, not the code, decides compatibility.
* **Vendor neutrality.** The specification, not any one node, defines compatibility. An open licence is necessary but not enough. The project adds four things. It publishes the protocol. It has a contribution policy with maintainers from more than one organisation. It has a naming rule that separates the product from the profile. And it has a registry operator that is separate from the code owner. The design assumes that an organisation nominated by the Data Protection Board runs the registry and signs the snapshot. Then the registry reflects the Board's registration, suspension and cancellation decisions. The authors of the code do not decide who is trusted **[LEGAL-REVIEW]**.
* **Single-CM operation is the normal case.** The Rules describe one Consent Manager with fiduciaries on it. The network supports that simply. The two-CM path is an extension.
* **Open legal questions.** Is the relay role a form of sub-contracting? Do commercial ties between a CM and a fiduciary create a conflict of interest? Is the data leg consistent with the Rules? May one organisation be both a CM and a fiduciary? What legal weight do signed receipts and relay statements carry? See Part B, items 6, 9 and 10. The tools test behaviour only. **[LEGAL-REVIEW]**
* **Licences.** Specification: CC-BY-4.0. Schemas and code: Apache-2.0. DX Node is licensed separately in its own repository.

## 10. Hard questions

These are the questions we expect from Consent Managers, fiduciaries and reviewers.

| Question | Our answer |
|---|---|
| Won't every fiduciary still have to integrate with every Consent Manager, with no "super aggregator" to simplify it? | No. A fiduciary needs one integration. Channels come from a registry. So a new Consent Manager joins without any change at the fiduciary. |
| If a fiduciary already has its own consent system, why would it need a Consent Manager? | It may not need one for every principal. The network supports a principal who consents directly to the fiduciary. The same erasure path applies. A Consent Manager adds value where the principal wants one place to see and withdraw consent across many fiduciaries. |
| What happens if a Consent Manager exits or stops operating? | The principal's record is a portable bundle that verifies offline. Signed records stay verifiable while the issuer's keys remain published. |
| What if a person uses several Consent Managers? | One home Consent Manager is the source of truth for each consent. A person with two has two independent records. A fiduciary sees each as a separate artefact. |

## 11. One lesson from the Account Aggregator experience

India's Account Aggregator (AA) framework was a pioneer. It showed that consent-based data sharing can work at national scale. Much of this design builds on ideas it made familiar. The AA ecosystem grew. Participants and the regulator then turned to making different aggregators work smoothly together. In October 2026 the Reserve Bank of India announced interoperability among NBFC Account Aggregators.

The lesson we take is about timing. **Interoperability is cheaper to design in before participants go live than to add afterwards.** Discovery, onboarding, routing and testing are easiest to agree while few systems exist. Suppose every pair of participants must agree terms by hand. Then the effort grows with each new participant. That is why this network works out channels from a registry and not from one-by-one agreements. It also publishes the protocol with test vectors. And it offers a self-hosted tool, so that participants can check each other before launch.

This is context, not evidence. It does not compare the two frameworks. This paper does not claim to avoid problems that others have worked hard to solve.

## 12. Basis and limits

* Statutory references were checked against the Gazette text of the DPDP Rules 2025. The interpretation still needs legal review.
* Account Aggregator points are context, not evidence.
* The tools test interoperable behaviour. They do not certify compliance with the Act or Rules. A pass is not a certification under Part A, item 9 of the First Schedule.
* The registry is a stand-in until the Board publishes a machine-readable one. Its operator is assumed to be an organisation the Board nominates. The Rules leave that open.
* Names and values in the figures are examples.
