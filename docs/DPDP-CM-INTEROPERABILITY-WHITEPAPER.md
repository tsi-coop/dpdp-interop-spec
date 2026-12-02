# DPDP Consent Managers: A Proposed Interoperability Protocol

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

[Download the PDF](DPDP-CM-INTEROPERABILITY-WHITEPAPER.pdf)

> **Draft v0.1 for discussion.** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific interpretive questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India.
>
> **What this release contains.**
> 1. **The specification:** a protocol for Consent Manager interoperability, the data leg between fiduciary and processor, roles and the registry, with schemas, examples, an offline verifier, conformance vectors and a one-machine demo. All are published together.
> 2. **The tool:** the Simulator & Verifier, specified here, with the offline verifier and conformance vectors available in this release. It checks that a node and its artefacts behave as the specification says.
> 3. **The reference implementation:** TSI DX Node, an open-source, governed peer-to-peer node for consent and data exchange between organisations, with the DPDP profile. TSI Coop, the authors of this paper, build it. The network is defined by the specification, not by DX Node. Anyone may build a compatible node.


---

## 1. Executive summary

Why does Consent Manager interoperability matter? Think about what happens when a Data Principal withdraws consent. The withdrawal only means something if it reaches every system that holds their data. Not just the one where they made the choice. The fiduciary then needs a way to show, later, that it did. A single Consent Manager on its own falls short here. A choice it records does not reach parties it is not connected to. And a flag in a database shows what was recorded, not what happened next. Interoperability fills the gap. Consent Managers pass the change along in a shared format. Signed records show who agreed to what, and when. They also show that each party acted on a withdrawal.

This paper describes one way to make that work. It is a federated network. Consent Managers, Data Fiduciaries and Data Processors exchange consent, erasure evidence and personal data directly. There is no hub in the message path. Each participant runs a node that can play only its own role. A signed registry tells the nodes whom to trust. A self-hosted Simulator & Verifier lets anyone watch the flows and check that real systems behave as agreed.

The DPDP Rules 2025 provide for registered Consent Managers. They expect their platforms to be interoperable. They leave the technical protocol open. There is no agreed standard for how two Consent Managers exchange consent. Also, there is none for how personal data, and a later erasure, would travel between a fiduciary and its processors **[LEGAL-REVIEW]**. This paper and the specification behind it try to fill that gap.

The specification has two layers. The **Core** is what every participant needs: asking for consent, issuing and relaying the signed artefact, withdrawal, and erasure through to the receipt. Five **extension packs** sit on top. Each covers one further duty: representation by a nominee or guardian, lawful basis other than consent, renewal and moving to another Consent Manager, rights and grievance, and sharing between fiduciaries. The split keeps the Core small, so it is quick to build and test. A duty that applies to only some participants, such as a guardian flow for child users, does not burden the rest.

The network is defined by the open specification, and anyone may build to it. **TSI DX Node**, built by the authors, is the **reference implementation**. We welcome review of the specification and of other implementations. This paper is for policy, legal and partner readers. It covers the problem, the idea, a walkthrough, governance and open questions, and it stands on its own.

### The design in four parts

1. **One network, three roles.** Every participant runs a node with exactly one role: Consent Manager, Data Fiduciary or Data Processor. The role is fixed at set-up and confirmed by the registry.
2. **Channels from a registry, not handshakes.** A signed registry lists each node, its role, its keys and its status. Each node works out from it whom it may talk to. Adding a participant needs no work from anyone else. The registry is run by an organisation nominated by the Data Protection Board. It reflects the Board's decisions to register, suspend or cancel a Consent Manager.
3. **Consent and data on separate planes.** Consent Managers carry consent, not personal data. Fiduciaries and processors carry data. Each data message points to the consent that allows it, using an opaque reference. Erasure travels back with signed evidence.
4. **A way to find out whether it works.** A self-hosted Simulator & Verifier plays the parties so that anyone can watch the flows, and checks real systems against the same scenarios. It does not certify legal compliance.

**What each role does.** A Consent Manager registers once, signs each consent and every change to it, relays and attests what passes through it, and stays content-blind. A fiduciary shows a notice with a withdrawal link, keeps an opaque reference to the consent, ties every data message to it, stops when consent ends, and then erases, fans out to its processors and signs a receipt. A processor serves a data contract and, when an erasure instruction arrives, stops, deletes and returns a signed acknowledgement.

The Simulator lets you watch it happen. Start with scenario S01, standard consent and withdrawal. The specification gives the exact rules and the checks, each numbered.

## 2. Key terms

| Term | Meaning in this paper |
|---|---|
| Data Principal, Data Fiduciary, Data Processor | As in the DPDP Act: the individual; the organisation that decides why and how data is processed; an organisation that processes it on the fiduciary's behalf. |
| Consent Manager (CM) | A registered entity through which a Data Principal gives, manages and withdraws consent. **CM-A** is the principal's own; **CM-B** is the one the fiduciary connects to. CM-B relays messages only. |
| Node, role, role lock | The software each participant runs; its single fixed role (CM, fiduciary or processor); and the rule that a node may do only what its role allows. A CM node does not carry personal data. |
| Registry | A signed, short-lived list of every node, each with its role, keys and status. Consent Manager entries follow the Board's decisions to register, suspend or cancel. Fiduciary and processor entries are added by the registry operator, an organisation the Board nominates. Nodes look it up to check whom to trust. Messages do not pass through it. |
| Federated | Independent parties interoperate directly, with no central hub in the message path. |
| Content-blind (data-blind) | A CM does not see the content of personal data held by fiduciaries. It holds principal identity, handle mappings and consent records, as a fiduciary for those records **[LEGAL-REVIEW]**, and its messages carry codes and tokens only. |
| PCA | Portable Consent Artefact: a signed, unchangeable record of a consent. Think of it as a consent sheet that states what the principal agreed to. Each change, such as granting or withdrawing, is stamped on as a dated, signed event. Others that handle it add stamps too. The sheet and its stamps show who did what, and anyone can check them offline. |
| Consent event | The dated, signed stamp on a PCA for a change (granted, updated, withdrawn, expired). Each is chained by hash to the previous one. |
| Data leg | Personal data moving between a fiduciary and a processor under a consent. |
| Consent reference, subject reference | The small header on every data message: the consent relied on, an opaque identifier for the principal (not the consent handle) and the purpose. |
| Erasure receipt | A signed statement by the fiduciary of what was purged, what was retained under legal hold and why, and whether processors confirmed. |
| Relay attestation | A signed statement by CM-B of when it received and forwarded a message. |
| Sync lane, async lane | The two ways a node delivers a message: a request with an immediate answer, or a signed package delivered reliably and in order. |
| Extension pack | An optional part of the specification, with its own messages and version, kept apart from the Core. A participant lists the packs it supports. There are five: representation, lawful basis and direct consent, lifecycle (renewal, inactivity and moving), rights and grievance, and sharing between fiduciaries. A pack does not change the meaning of a Core message. |
| Interoperability, compliance | Interoperability is two systems exchanging and acting on messages correctly. Compliance is meeting the Act and Rules. The tools make no claim about compliance. |

## 3. The problem

Consider an example. A Data Principal, Rohan, stays at a hotel. The hotel asks for his consent to use his data. It passes some of that data to an SMS service and a CRM provider. Later, Rohan withdraws his consent.

![The problem in one picture](diagrams/fig-problem.svg)

*Figure 1. Consent and data are both split across parties. Orange is the consent plane. Teal is the data plane.*

Five things make this hard.

1. **Several Consent Managers will exist.** Rohan uses one. The hotel connects to another. The Rules expect interoperable platforms. But there is no agreed standard for how two different Consent Managers exchange consent **[LEGAL-REVIEW]**.
2. **Integration effort multiplies.** Without a shared protocol, each fiduciary may have to integrate with every Consent Manager. Each pair must also onboard by hand. Take 50 fiduciaries and 6 Consent Managers. That is 50 × 6 = 300 separate onboardings. Every new Consent Manager adds 50 more. This is costly. It also locks people in to a vendor.
3. **Withdrawal is hard to show.** After a withdrawal, the hotel must stop processing and delete data. The exception is what the law requires it to keep, such as tax invoices. Its processors hold copies too. A standard way to show, with evidence, that the whole chain took place does not yet exist.
4. **Data and consent drift apart.** Each later movement of data is not tied to the consent behind it. A withdrawal has no way to reach the systems that hold the data.
5. **A shared data format is not enough.** Two systems can both send valid messages and still disagree on what to do. An example is a processor that is unreachable, or a Consent Manager that is suspended.

## 4. The idea

There is no hub in the message path. Each participant runs its own node. Nodes find and trust each other through a signed registry. They then exchange messages directly. Consent flows on one plane. Data and erasure flow on another.

![The network at a glance](diagrams/fig-architecture.svg)

*Figure 2. Role-locked nodes, a registry that is not in the message path, a content-blind consent plane and a data plane.*

**The four-corner model.** The consent plane follows a model you may know from email. There are four corners. They are the principal, the principal's access point (CM-A), the fiduciary's access point (CM-B) and the fiduciary. Each end connects only to its own access point. The two access points talk to each other directly. Think of email. Your mail server hands a message to the recipient's mail server. Neither side needs to know how the other works. The data leg between a fiduciary and its processors is direct, node to node.

![The four-corner model](diagrams/fig-fourcorner.svg)

*Figure 3. The four corners: two ends and their two access points. The ends do not connect directly, and the registry is not in the message path.*

The Rules describe one Consent Manager platform with fiduciaries onboarded to it. Two separate Consent Managers are an extension defined here. So is the data leg between fiduciary and processor. The Act and Rules do not describe either. **[LEGAL-REVIEW]**

**Register once.** Each participant registers one time. The registry and the role rules then work out the channels.
- A registry entry becomes a trusted partner with no handshake.
- A fiduciary may call only the Consent Manager named in its own entry.
- A processor may call only the fiduciaries it serves.
- A suspended entry loses its channels at once.

A new Consent Manager or processor joins with no change at any other participant. So the effort grows with the number of participants. It does not grow with the number of pairs.

![From pairwise handshakes to register once](diagrams/fig-channels.svg)

*Figure 4. From pairwise handshakes (every fiduciary × every Consent Manager) to registering once: the registry plus role rules derive the channels.*

**One role per node.** The role is chosen at set-up. It is not changed afterwards. It is also written in the registry. A peer trusts the registry's word on a node's role, not the node's own claim. This changes what content-blindness means. It stops being a rule people follow. It becomes something the node enforces. A Consent Manager node does not create, host or accept a data contract. The specification also requires a guard against personal data in its payloads.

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
| Rohan approves or refuses | Async | It depends on a person. A system should not hold a connection open for him, and the answer must not be lost. |
| The withdrawal directive reaches the hotel | Sync | The hotel's "accepted" must come back in the same call, so that it can be attested. |
| The hotel tells each processor to delete | Async | A processor may be offline. The message is retried, and the receipt says "incomplete" until it confirms. |

Both lanes are needed because the consent decision is the slow step. Every other service follows the same rule. The consent request and the withdrawal directive are sync. The decision and the return trip of the receipt are async. So are rights records, sharing notices and the hand-over of a record to another Consent Manager.

## 5. A walkthrough: Rohan's hotel stay

### Consent

![Consent sequence](diagrams/seq-consent-simple.svg)

*Figure 6. Consent: request, decision and delivery.*

1. **The request.** The hotel shows its consent notice. The notice lists the data, the purposes, the retention and the language. It also gives the link where Rohan can withdraw. Where the participants support rights handling, it adds the links to exercise his rights and to complain to the Board. Rohan gives his handle. The hotel asks its Consent Manager (CM-B) and sends the notice with the request. CM-B checks the registry and forwards the request to Rohan's Consent Manager (CM-A). CM-A checks the notice against its hash. It then shows Rohan the withdrawal link.
2. **The record.** Rohan agrees. CM-A issues a signed PCA. It states the purposes, the data categories and the retention. It also signs an event. Anyone can verify both. The PCA does not change.
3. **Delivery.** The record travels back through CM-B. CM-B adds a signed statement of when it relayed the record. The hotel checks the signature itself. It stores an artefact identifier and an opaque token for Rohan. A name, phone number or email is not passed.
4. **Changes over time.** A grant, an update, a withdrawal and an expiry are each a separate signed event. Each event is chained to the one before. A renewal issues a new PCA that supersedes the old one. Expiry ends processing under that consent. If Rohan refuses, the hotel gets a signed denial and no artefact.
5. **Acting for someone else.** A parent, guardian or nominee may act for a principal. Then the consent or event records who acted, as an opaque reference. It also records the guardian verification that the fiduciary carried out.

### Withdrawal and erasure

![Erasure sequence](diagrams/seq-erasure-simple.svg)

*Figure 7. Withdrawal and erasure, including relay attestations and the receipt return path.*

1. **The directive.** Rohan withdraws. CM-A signs the event. It sends the erasure directive through CM-B to the hotel. CM-B returns a signed statement of when the directive was received and accepted.
2. **The hotel acts.** It stops processing. It purges what it may. It isolates what the law requires it to keep, and records the reason.
3. **The processors.** The hotel tells each processor to delete. Each one returns a signed acknowledgement. The directive carries an artefact identifier and an opaque token only.
4. **The receipt.** The hotel signs a chained receipt. It separates what was purged from what is retained under legal hold. It sends the receipt back to CM-A.
5. **Honest status.** A processor may not have confirmed yet. Then the receipt must say "incomplete", and an escalation is raised. It says "completed in full" only after every processor has confirmed. A later receipt follows once the processor confirms.

**Withdrawing at the hotel.** Rohan may also withdraw in the hotel's own portal. The hotel stops processing without delay. It sends a withdrawal request through CM-B to CM-A, with a relay attestation. CM-A stays the only signer of the WITHDRAWN event. So the chain has one writer. The normal directive, erasure and receipt then follow.

**Other triggers and holds.** Erasure also runs when consent expires. It runs too when the purpose is no longer served, for example after a period of inactivity. The hotel stops processing at expiry whether or not it has been told. The expiry is in the artefact it holds. Whether it then erases is its decision under its retention policy. The directive and the receipt carry the trigger code. Some data must be kept by law. This includes the minimum retention of logs. It is reported under a legal-hold basis code, at the processors as well as at the fiduciary.

**If something fails.** CM-B attests every hop it relays. These are the consent delivery, the erasure directive and the receipt return. Suppose it cannot dispatch one. It signs a statement saying so. Then the failure is on record at both ends.

### The data leg

Where service delivery needs real personal data, it moves between the fiduciary and its processors. A Consent Manager is not involved, because the role lock keeps it off the data leg.

* The **receiving node writes the data contract**. The contract says which fields it accepts. It says which personal fields are masked, hashed or tokenised. It says which purposes it serves. Both nodes enforce it.
* Every data message carries a **consent reference**. A message without one is refused. So is a message for a purpose outside the contract.
* **The consent handle does not appear on the data leg.** It is an identifier shared across fiduciaries. If processors saw it, they could correlate a person across fiduciaries.
* **A principal with no handle** may give consent directly to the fiduciary's own system. The fiduciary issues a signed consent record in the same format. The data leg carries an id that the fiduciary mints. The same erasure path applies.
* **Not every use rests on consent.** A data message carries a basis reference. It is either a consent artefact or a code for another lawful basis. A message with neither is refused.
* **Withdrawal binds the data.** A processor receives a directive. It must then stop processing and erase under that artefact.
* The fiduciary stays accountable for its processors. Signed acknowledgements and receipts are evidence. They do not transfer liability. **[LEGAL-REVIEW]**

### Rights, sharing and continuity

The items below are extension packs. Each is a separate part of the specification, kept apart from the Core. They cover rights and grievance, sharing between fiduciaries, and moving to another Consent Manager.

* **Access.** Rohan can get his full record from his Consent Manager. It comes as a machine-readable bundle that verifies offline. The record covers consents given, denied and withdrawn. It covers the notices behind them, and the sharing of his data. A fiduciary can list the processors that hold data under an artefact.
* **Rights at the fiduciary.** Rohan may use his rights directly at the hotel, such as a correction or a complaint. The hotel acts on the request. It then reports the request to his Consent Manager, with the consent it concerns. The Consent Manager keeps it with that consent, so his record stays complete.
* **Correction.** The hotel sends the corrected details to each processor that holds his data, in the same way as an erasure directive. Each processor returns a signed acknowledgement. The corrected details do not pass through the Consent Manager. It only receives a record that a correction took place.
* **Grievance.** A grievance is a short record with no free text. It holds the consent, a category code, a reference and a status. Each Consent Manager on the route adds a signed note that it passed the record on. Each status change is signed and linked to the one before. So the time taken to respond can be shown. The details of the complaint stay in each party's own portal.
* **Sharing between fiduciaries.** Rohan may route his consent so that one fiduciary sends his data to another. For example, his bank may send it to a fiduciary that asks for it. The same consent reference and data-contract rules apply on that leg. His Consent Manager records the sharing.
* **If a Consent Manager exits.** The principal's record is a portable bundle. The retiring Consent Manager's keys stay published. The registry names a successor, and peers route to it. The successor verifies the bundles before it imports them. It returns a signed attestation and answers for the handle. So the principal can move to another Consent Manager without losing the evidence.

### What the network provides, and how each claim is shown

| Claim | How it is shown |
|---|---|
| **Who signed what** | Every consent, event, denial, acknowledgement, receipt and relay statement is a signed record. The verifier takes the signer's key from the signer's own published key set, not from the record, so a forged signer fails. |
| **In what order** | Each event carries a sequence number and the hash of the one before. Removing, reordering or editing one breaks the chain. Receipts are chained the same way. |
| **When** | Each record carries its signer's issue time, checked against a five-minute allowance. CM-B's relay attestation adds a second party's receive and forward times. These are signed claims, not a trusted clock. |
| **Anyone can verify offline** | A bundle holds the consent, events, receipts and the signers' public keys. The offline verifier checks it with no server. The demo shows it catching a tampered chain. |
| **Withdrawal reaches the data** | The directive reaches the fiduciary and each processor. Each processor returns a signed acknowledgement. The receipt says "incomplete" until all have confirmed, and does not say "completed in full" early. |
| **A Consent Manager does not carry personal data** | The role lock is checked at four points: contract creation, invitation, send and receive. The specification requires a personal-data guard on every CM channel. A negative test shows a CM node refused when it tries to create a data contract. |
| **Channels without handshakes** | A node's allowed callers come from its registry entry and the role rules. A suspended entry loses its channels at the next request. |
| **Data moves only under a consent reference** | Every data message carries an artefact id, a subject token and a purpose. The receiving node refuses a message with none, and a purpose outside its contract. |

The network provides **evidence**. That is all. It does not prove that data was physically erased. It does not set statutory deadlines or commercial SLAs. It does not decide whether a consent is valid or whether processing is lawful. It does not make any party compliant with the Act or Rules. Those decisions stay with the participants' own applications.

## 6. TSI DX Node as the reference implementation

The network is defined by the specification, and any party may build a node to it. A reference implementation shows that the specification works. It also gives other builders something to test against. **TSI DX Node** has this role. TSI Coop, the authors of this paper, builds it. We say so openly so that readers can weigh the specification accordingly.

> **A note for node builders.** What is a node? It is a small piece of software that sits between an organisation's own system and the network. It does the shared, tedious work so that each organisation does not have to. It checks who a message is from. It checks that the sender is allowed to send it. It signs what goes out and verifies what comes in. It retries delivery and keeps a record of what happened. The organisation's own application still makes every decision about consent and data. DX Node is one such node. You can use it as it is, or build your own to the specification and prove it with the same tests.

Plain HTTPS and JSON define a message format. They leave every participant to build its own signature checking, replay protection, role enforcement, personal-data guards and audit. DX Node is an open-source node that provides these behind a single endpoint. A participant can place it in front of an existing system. It is held to the same conformance tests as any other node.

It brings the trust layer in one place. It reads the registry and re-checks status on every request. It enforces the role at four points. It builds each service channel from the profile and the registry. It retries async delivery and suppresses duplicates. It protects each partner link with a circuit breaker, and authenticates the hop to the application. It keeps an audit stream, and its test mode accepts synthetic keys only. The specification requires mutual TLS between participants. The reference node does not enforce it yet, so the demo runs in test mode only. The participant's own application holds the signing keys for its records. A shared artefact library signs and verifies them.

**Neutrality.** The specification must not depend on DX Node. The node-to-node protocol is published as a document with test vectors, so that other nodes can be built to it. DX Node is the one implementation so far. The Simulator's Python actors play the other parties for testing.

## 7. Seeing it work: the Simulator & Verifier

![Simulated and real worlds](diagrams/fig-testworld.svg)

*Figure 8. The Simulator plays every party. The four-node demo runs the same story on real nodes. The offline verifier checks the records from both.*

* **Simulator mode** is for anyone who wants to *see*, and for those who build. Reference actors play the principal, the Consent Managers, the fiduciary and the processors. They can also play only the parties missing around a system under test. Every arrow is a real signed message. A stakeholder can step through a scenario. They can open any message to see its headers, the decoded record and the rule that applied. They can edit the data and inject a fault. A "what does each party hold" view shows content-blindness directly.
* **Verifier mode** checks the signed records from a real system with the offline verifier. It produces a report with one line per requirement.
* **Safeguards.** The tool is self-hosted. It refuses to start without a clearly marked test trust root. It uses synthetic data only. Reports state what they do not cover. Requirements about internal state, such as physical purge, are reported as "not testable externally".

The scenarios cover standard and granular consent, a denied required purpose, erasure with legal hold, an unreachable processor, a tampered record, a replay, a suspended Consent Manager, withdrawal at the fiduciary, expiry, a Consent Manager that exits, and each extension pack.

A report gives one line per requirement. Lines are grouped by Core and by each extension pack. Each line is PASS, FAIL, NOT-TESTABLE-EXTERNALLY or NOT-COVERED-YET. There is no overall "compliant" score.

## 8. How each party joins

Each party keeps the system it already runs and adds a small layer between that system and its node. Here is what each one does, in plain steps.

**A Consent Manager**

* Registers once. It may serve its own principals, relay for fiduciaries, or both.
* For its own principals, it shows the notice, records the decision, and signs the consent record and every change to it. It runs expiry, orders erasure on a withdrawal, keeps the audit record, and gives the person a copy.
* For connected fiduciaries, it relays requests and records. It signs a statement for each step it passes on, and a failure statement when it cannot deliver. It does not read or carry personal data.
* A Consent Manager that only relays is a smaller build.
* **Start with:** a CM node, role-locked so that it does not carry data. Register it. Check handle resolution, signing, chain integrity and relay statements.

**A Data Fiduciary, or its CMS vendor**

* Connects to one Consent Manager. That one reaches all the others.
* Asks for consent with a notice. A signed record comes back. It keeps a reference to the consent and an opaque token for the person, not the handle.
* Checks that consent is in force before it uses the data. Every data message to a processor carries the consent reference.
* When consent ends, it stops processing and erases. It tells each processor, collects their signed confirmations, and signs a receipt.
* If the person withdraws at the fiduciary's own portal, it stops first and then tells its Consent Manager.
* It keeps its own customer data, its own consent screens, and its own onboarding and KYC.
* **Start with:** a fiduciary node connected to one Consent Manager. Check the signed records with the offline verifier. Then let the Simulator play the Consent Managers and processors.

**A Data Processor**

* Publishes a data contract that says what it accepts and for which purposes.
* Accepts data only with a consent reference, and files each record under it, so the record can be found and erased.
* When an erasure instruction arrives, it stops, deletes, and signs a confirmation. It reports anything the law makes it keep.
* **Start with:** a processor node and a published data contract. Use the Simulator against your application.

**Node builders, reviewers and regulators**

* A node builder builds to the published node-to-node protocol, runs its test vectors, and then runs the conformance suite alongside DX Node.
* A reviewer or regulator runs a scenario in the Simulator and reads the evidence each party holds.

## 9. Positioning, legal and governance

* **Not a compliance tool.** Part A, item 9 of the First Schedule requires a Consent Manager's interoperable platform to be **independently certified** against standards that the Board publishes. These tools do not provide that. At most they help a participant prepare. The approved wording is: "Passed Simulator & Verifier version X against specification version Y."
* **The specification is authoritative.** A tool or a node may disagree with the specification. Then the code is in error. A product built around a specification could become the standard by habit. So the node-to-node protocol is published with test vectors. Scenarios are plain files. DX Node is the one implementation so far. Conformance, not the code, decides compatibility.
* **Vendor neutrality.** The specification, not any one node, defines compatibility. An open licence is necessary but not enough. TSI Coop, a Section 8 non-profit company, will maintain the specification. The design assumes that an organisation nominated by the Data Protection Board runs the registry and signs the snapshot. Then the registry reflects the Board's registration, suspension and cancellation decisions. The authors of the code do not decide who is trusted **[LEGAL-REVIEW]**.
* **The registry is the one shared trust anchor.** It carries public keys and status. It is never in the message path, so it cannot read or change a record. A node keeps working on its last good snapshot until that snapshot's validity ends, at most 24 hours after it was signed. After that it refuses peer calls until it gets a fresh one.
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

## 11. The Account Aggregator experience

India's Account Aggregator (AA) framework was a pioneer. It showed that consent-based data sharing can work at national scale. Much of this design builds on ideas it made familiar. The Account Aggregator ecosystem has reached the same question. In October 2026 the Reserve Bank of India announced interoperability among NBFC Account Aggregators. Our design addresses the same need for Consent Managers.

## 12. Basis and limits

* Statutory references were checked against the Gazette text of the DPDP Rules 2025. The interpretation still needs legal review.
* The tools test interoperable behaviour. They do not certify compliance with the Act or Rules. A pass is not a certification under Part A, item 9 of the First Schedule.
* The registry is a stand-in until the Board publishes a machine-readable one. Its operator is assumed to be an organisation the Board nominates. The Rules leave that open.
* Names and values in the figures are examples.
