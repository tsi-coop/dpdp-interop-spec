**DPDP Consent Managers: A Proposed Interoperability Protocol**

# System design

**DPDP consent and data interoperability on a registry-governed network of role-locked nodes**

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

[Download the PDF](DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.pdf)

> This document describes the system as released: the functional design (what the network does and guarantees) and the technical design (how a conforming node is built on a signed registry). The design is vendor-neutral: any implementation that passes the conformance vectors takes part, and TSI DX Node is the reference implementation.
>
> **Draft v0.1 for discussion.** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review. Any legal reading stated here is the authors' own. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India.

## 1. Summary

The DPDP Rules expect Consent Managers to operate interoperable platforms. They leave the technical protocol open, and there is no agreed standard for how two Consent Managers exchange consent. This design proposes one way.

The network is made of nodes. Each node is a Consent Manager, a data fiduciary or a data processor, and keeps that one role for life. A signed registry says who is who. Nodes find each other from the registry, so a new participant needs one registration and no pairwise set-up. Consent Managers carry consent and evidence, not personal data. Data moves only between a fiduciary and its processors, under a consent the fiduciary can prove. Every record is signed and can be checked offline.

The specification has a **Core** that every implementation supports. Five optional packs add rights and grievances, guardians and nominees, renewal and moving between Consent Managers, sharing between fiduciaries, and uses that do not rest on consent. On the wire a pack is named and versioned as `name/major`, for example `lifecycle/1`. The contract is plain REST with JSON Schemas for every message. TSI DX Node carries the same messages on role-locked nodes with two delivery lanes. Any implementation that passes the test vectors takes part.

Much of it runs today: 136 requirements, 33 schemas, an offline verifier with test vectors, a Simulator with 44 asserted scenarios, and a four-node demo on DX Node.

Read this once, in order. It tells the design through one person's consent and leaves the detail to the specification. It ends with how to run it. Names and values in the figures are examples.

## 2. Key decisions

Eleven choices shape everything that follows.

* **The data leg is in scope.** The spec defines how a fiduciary and its processors exchange data under consent, not only how consent moves.
* **The spec is the standard, not a node.** The wire contract is transport-agnostic. Any implementation that passes the vectors conforms, native or on TSI DX Node. DX Node is the reference runtime and is kept vendor neutral.
* **One role per node, locked.** A node is a CM, a fiduciary or a processor, and keeps that role.
* **The data leg uses an opaque id, not the handle.** Not every principal has a handle. The handle stays on the CM channel.
* **Federated, no hub.** The message path has no central party. The registry is a signed snapshot that says who is who.
* **Self-hosted, no compliance claim.** The best a participant can say is "passed conformance version X".
* **Register once, no invitations.** Channels are derived from the registry and the role rules. N×M pairwise onboardings become N+M registrations.
* **Two lanes.** Sync when the caller needs an answer now. Async when delivery must be reliable, ordered and evidenced.
* **One writer for consent state.** Only CM-A signs consent events. A withdrawal at the fiduciary's portal is requested by the fiduciary and signed by CM-A. The fiduciary stops first.
* **Every data message names its basis.** A consent artefact, or a lawful-basis code. A message with neither is refused.
* **Records outlive CMs.** A principal's record is a portable bundle that verifies offline. A CM can retire without re-signing anything.

**Why a reference node at all?** Plain HTTPS and JSON leave every participant to build signature checks, replay protection, role enforcement, PII guards and audit chaining. DX Node supplies that layer behind one responder URL, so it can sit in front of a legacy system. TSI Coop builds DX Node and also authored this design. We say so, so the design can be weighed accordingly. The specification, not the node, defines compatibility.

> **Note for node builders: how DX Node is put together.** A node is a role-locked runtime that sits between a participant's application and its peers. It has five parts.
>
> * **Registry client.** It verifies and caches the signed registry snapshot and re-checks a party's status on every request. The registry is the trust anchor, and it also supplies each party's endpoints and keys.
> * **Profile loader.** A profile is the set of service contracts for a domain. Each service names the callers allowed, the lane (sync or async), and a request schema that describes the whole message envelope and closes its `body`. The node loads the DPDP profile, then derives each channel from the profile and the registry. Nobody configures partner links one by one.
> * **Enforcement path.** The node enforces its role at four points. It checks signatures and replay on arrival. Each partner link has a circuit breaker. The specification requires mutual TLS on every hop (SEC-001). The reference node does not enforce it yet, so the demo runs over plain HTTP and relies on per-message signatures. The hop to the application is authenticated. A test mode accepts synthetic keys only.
> * **Two lanes.** On the sync lane the node calls the peer's responder URL and returns the answer within a timeout and a shared time budget. On the async lane it stores, retries, orders and de-duplicates, and the application collects arrivals by polling or by a hook.
> * **Application boundary.** The node hands each validated message to the participant's application and takes replies back. The application holds the signing keys for its records and signs artefacts with the shared artefact library. The node never judges consent. It checks that a message is well formed and that the sender may send it. Keys are encrypted at rest, and the node exports an audit stream.
>
> Each node service maps to one REST operation in the contract, so a native build and a DX Node build exchange the same messages. A builder starts from the checklist in section 8, runs the vectors, and then runs the conformance suite against a live node. The `reference/` demo shows four nodes working together.

What the design leaves out is listed near the end.

## 3. Purpose and scope

The design does two things. It lets any registered Consent Manager, Data Fiduciary and Data Processor interoperate without bilateral onboarding, with signed evidence at every step that anyone can verify. And it lets personal data flow between a fiduciary and a processor under the consent that was recorded, without any Consent Manager seeing it.

It covers registry-based trust; consent request, grant and denial; lifecycle events; withdrawal; erasure with legal hold; processor fan-out; the data leg; evidence and audit; and conformance and simulation on the same network.

It is not a certification or compliance product, because the Board's certification (Rules, First Schedule Part A item 9) is separate. It is not a hosted service. It has no principal-facing product beyond what is needed to show the flows. It is not a payments, KYC or business-process engine. And its registry is a stand-in until the Board publishes a machine-readable one. Who operates the real one is a governance question.

## 4. Roles

Every node has exactly one role.

* **Consent Manager (CM).** A registered Consent Manager. For its own principals it acts as **CM-A**: it holds their identity, handles and consent records, issues the consent artefacts and events, and orchestrates withdrawal and erasure. For the fiduciaries that connect to it, it acts as **CM-B**, a relay between Consent Managers. It does not hold, read or carry personal data content (First Schedule Part B item 2), or a data contract.
* **Data Fiduciary (DF).** The fiduciary and its consent management system. It shows notices, asks its own Consent Manager for consent, stores the artefacts, decides and processes, sends data to its processors, fans out erasure and issues receipts. It calls only its own Consent Manager, and does not act as one.
* **Data Processor (DP).** It receives data and directives from the fiduciaries that use it, deletes on instruction and returns signed acknowledgements. It does not call a Consent Manager.

### Who may call whom

The role decides who may call whom. Each node works it out from the registry alone and refuses any other call, at the caller and again at the receiver (ROL-001 to ROL-011 in the specification). The registry entries it reads are defined in DIR-009 to DIR-011.

| Caller | May call | Only when |
|---|---|---|
| CM | Another CM | Both are registered |
| CM | A fiduciary | The fiduciary names that CM as its own (`intermediary_cm_id`) |
| DF | A CM | It is the fiduciary's own CM. A fiduciary calls no other |
| DF | A processor | The processor is registered. Any registered processor will do |
| DP | A fiduciary | The fiduciary lists the processor in its `declared_processors` |
| DF | Another fiduciary | A live share artefact covers the call (the sharing pack) |

Nothing else is allowed. A CM never calls a processor, and a processor never calls a CM. Whether a processor may receive a particular fiduciary's data is a matter for the data contract that the processor writes and the fiduciary accepts.

Three more parties are not node roles. The **registry operator** maintains the signed snapshot, onboards and signs entries and publishes status changes. It is a stand-in for the Board's list, and it is not in the message path. The **principal** gives, changes and withdraws consent through a Consent Manager, or directly to a fiduciary. The **observer**, the Simulator and Verifier, reads evidence and plays missing parties in test mode, with synthetic data only.

We read the Rules as keeping the Consent Manager and fiduciary roles apart. An organisation that is both runs two nodes.

### Terms used here

* **Consent artefact (PCA).** The signed, unchangeable record of a consent.
* **Event.** A signed, dated change to a consent: granted, updated, withdrawn, expired. Each is chained to the one before.
* **Handle.** The address a principal is known by at their Consent Manager, such as `rohan@nidhi`. It stays on the Consent Manager channel.
* **Subject token.** The opaque id that stands for a principal, minted per principal and fiduciary. The data leg uses it instead of the handle.
* **Erasure directive, acknowledgement, receipt.** The order to erase, each processor's signed confirmation, and the fiduciary's chained, signed account of what was and was not erased.
* **Relay attestation.** CM-B's signed statement of when it received and forwarded a message.

## 5. The network in brief

The core flow has five moves. A participant **joins** by registering. A fiduciary **asks** a Consent Manager for a person's consent. The person **decides**, and the answer comes back as a signed record the fiduciary can verify. The fiduciary and its processors then **use the data** under that consent. If the person **withdraws**, the fiduciary stops, erases, and signs a receipt that says what was erased and what the law made it keep. Every record along the way is signed and can be checked offline.

Everything else is a variation on that flow.

### Special cases

* **Without a handle.** Not every person has a handle at a Consent Manager. Then the fiduciary obtains consent through its own system and signs a consent record the way a Consent Manager signs one. The data leg works the same. The handle stays on the Consent Manager channel, because it identifies a person across fiduciaries and would let processors correlate them. The data leg uses an opaque id instead (lawful-basis pack).
* **Without consent.** Some uses rest on a legal duty or another lawful ground. The data message then carries a lawful-basis code in place of a consent record. A Consent Manager is not involved, and erasure follows the fiduciary's retention rules (lawful-basis pack).
* **Acting for someone else.** A parent or guardian consents for a child or a person with a lawful guardian. A nominee may act under Rule 14(4). The record carries an opaque `acted_by` and, for a guardian, a hash of the verification evidence. The evidence stays with the fiduciary (representation pack).
* **Sharing between fiduciaries.** One consent names a source and a transferee. Data moves between them under a contract the transferee writes. The source sends its Consent Manager a signed, metadata-only notice. A withdrawal reaches both (fiduciary-sharing pack). This supports First Schedule Part B item 1.

### Over time

* **Withdrawal at the fiduciary's portal.** Only the person's Consent Manager signs consent events. But a withdrawal made in the fiduciary's own portal must be honoured without delay. So the fiduciary **stops first and asks second**. It sends a signed request, the Consent Manager signs the withdrawal, and the usual directive and receipt follow. The request proves that a fiduciary holding the person's token asked. It does not prove that the person did. As we read the Rules, verifying the person is the fiduciary's duty.
* **Expiry and renewal.** The fiduciary stops when consent expires, whether or not it has been told. A renewal is a new consent record that supersedes the old one, with no erasure (lifecycle pack).
* **Erasure outcomes.** A receipt says what triggered it: a withdrawal, an expiry, a purpose served, or the person's own request. The law requires some data and logs to be kept for at least a year (Rules 6(1)(e) and 8(3)). So an erasure usually ends `PARTIAL_WITH_LEGAL_HOLD`, and that is a correct outcome, not a failure.
* **Rights and grievances.** The **fiduciary executes** a right over data. The **Consent Manager records, relays and evidences** it, and gives the person one place to see every request. Data does not cross a Consent Manager. A correction rides the data leg. Each request is a signed record with chained statuses and no free text, because free text can carry personal data. The protocol sets no deadlines, but the signed times can evidence the 90-day clock (rights-grievance pack).
* **A Consent Manager leaves.** A person's record is a bundle that verifies offline, with a snapshot of the issuers' keys. A retiring Consent Manager names a successor and signs a final `TRANSFERRED` event for each live consent. The successor imports the bundles and continues the chain. Earlier records are not re-signed. If the Board suspends or cancels a Consent Manager (Rule 4(5)), peers refuse it at once. Whether peers follow a successor the Board names is open, and version 0.1 does not.

Out of scope throughout: executing a right (finding or correcting the data), identifying a person at the fiduciary, deciding whether a nominee is valid, and statutory deadlines.

### Guarantees

* **Content-blind.** A Consent Manager holds identity, handles and consent records, as we read the Rules, acting as a fiduciary for those records. It does not hold personal data content. The role lock enforces it. The specification also requires a no-PII guard, and the Simulator checks for it.
* **Evidence stands alone.** Every record is signed, timestamped and verifiable offline. Retention is seven years, as we read the Rules.
* **Honest.** A receipt says "complete" only when every processor has confirmed and no hold exists. A down peer becomes a visible, retried, escalated state, not silent loss.
* **Replay-safe.** Signed messages, a freshness window, nonces or sequences, and idempotent handlers.
* **Open to newcomers.** Adding a participant needs no change at any other.
* **Observable.** Every message and decision is recorded at both ends and can be exported as a trace.
* **Safe to try.** Test mode uses synthetic data and test keys only and refuses to start against a production registry.

## 6. How it works

Follow one person through the network. Rohan stays at the Deccan hotel. The hotel wants his consent. His Consent Manager is Nidhi. The hotel uses another, Kaveri. The hotel passes some of his data to a CRM provider. Later Rohan withdraws. Each step below adds one idea.

### Nodes and applications

![Figure 1. The network at a glance: role-locked nodes, a registry that is not in the message path, a content-blind consent plane and a data plane.](diagrams/fig-architecture.svg)

*Figure 1. The network at a glance: role-locked nodes, a registry that is not in the message path, a content-blind consent plane and a data plane.*

Every party runs a **node**. The node handles identity, signed messages, delivery and audit. Beside it sits the party's own **application**, which makes the business decisions. The application talks to its own node only. A shared **artefact library** signs and verifies the consent records, so every party checks evidence the same way.

![Figure 2. Inside a node: the node supplies trust, channels, governance and delivery; the role application keeps every decision.](diagrams/fig-node.svg)

*Figure 2. Inside a node: the node supplies trust, channels, governance and delivery; the role application keeps every decision.*

The split matters. The node does not judge consent. It checks that a message is well formed, from a trusted sender, and allowed on this channel. Whether consent is valid, and whether data may be used, stays with the application.

### The registry and trust

Before Rohan does anything, Nidhi, Kaveri, the hotel and the CRM provider each join. A **registry operator** verifies the entity and its role, and adds an entry: a role, the node's keys and a status. The registry is published as a signed **snapshot**. Every node fetches it, checks the signature, and caches it. The snapshot is short-lived, well under a day, and a node keeps the last good one if a refresh fails, until its validity ends (at most 24 hours after signing, DIR-010). After that the node refuses peer calls until it has a fresh one.

The registry is not in the message path. It only says who is who. A node checks a peer's status **at the moment of each call**. So when the Board suspends a Consent Manager, peers refuse it as soon as they refresh. Trust does not rest on an old answer.

Each party holds two kinds of key. A **transport key** is the node's identity and signs peer messages. **Artefact keys** sign the consent records themselves, and the party's application holds them. The first proves who sent a message. The second proves who issued a record. Both are listed in the registry entry.

### Channels

The hotel does not set up a connection with Nidhi, and no participant sets up connections pair by pair. A versioned **profile** says, for each role, which services it offers and which roles may call them. Each node reads the profile and the registry. It creates its own service channels, and it opens a channel to every registered peer that may call it or that it may call. When the registry changes, the channels change with it.

This is why adding a participant costs one registration. With N fiduciaries and M Consent Managers, N×M pairwise onboardings become N+M registrations. A new Consent Manager is reachable at once, and no fiduciary changes anything.

Data contracts are the one exception. The node that **receives** data writes the contract and invites the sender. So whoever holds the data decides what shape it arrives in.

### Role lock

![Figure 3. Role lock: who may reach whom.](diagrams/fig-rolelock.svg)

*Figure 3. Role lock: who may reach whom.*

Each node has **one role**, chosen at set-up and fixed. The registry records it, and a peer trusts the registry's word, not the sender's claim. Both ends of every call enforce it.

* A **Consent Manager** hosts only the consent services. It does not create or accept a data contract.
* A **fiduciary** calls its own Consent Manager, its processors, and no other fiduciary, except under a live sharing consent.
* A **processor** calls no Consent Manager at all.

The specification also requires a guard on every Consent Manager channel that rejects payloads that look like personal data. The reference node does not enforce that guard yet. The promise that a Consent Manager is content-blind rests first on structure, not on good behaviour: the role lock, closed schemas and no free text.

### Sync and async

![Figure 4. The two lanes and what each carries.](diagrams/fig-lanes.svg)

*Figure 4. The two lanes and what each carries.*

Every message travels on one of two lanes. Use **sync** when the caller needs an answer now, to decide or to prove something. Use **async** when the message must arrive eventually, in order and with evidence, and the caller should not wait.

The hotel's consent request is sync. The hotel needs an instant "received, pending". Rohan's decision is async. It waits on a person, and it must not be lost. The erasure directive is sync for a subtler reason. The Consent Manager that relays it signs a **relay attestation** that the fiduciary accepted it, and that proof must come back in the same call.

### Consent exchange

![Figure 5. Consent: request, decision and delivery.](diagrams/seq-consent.svg)

*Figure 5. Consent: request, decision and delivery.*

The hotel shows its notice and asks Kaveri, its own Consent Manager, for Rohan's consent. It names Rohan by his **handle**, such as `rohan@nidhi`. Kaveri checks the hotel's status and that the message holds no personal data. It finds Nidhi through the registry and passes the request on. Nidhi answers "pending", and Kaveri answers the hotel "pending".

Nidhi asks Rohan. That part is outside the protocol. When he approves, Nidhi signs a **consent artefact** (the PCA) and a first event, and sends them back through Kaveri. Kaveri verifies, signs its relay attestation and delivers to the hotel. The hotel verifies it offline and stores two things: the artefact id, and an **opaque token** for Rohan. It does not learn the handle.

If Rohan refuses, the hotel gets a signed denial instead.

### Withdrawal and erasure

![Figure 6. Withdrawal and erasure, including relay attestations and the receipt return path.](diagrams/seq-erasure.svg)

*Figure 6. Withdrawal and erasure, including relay attestations and the receipt return path.*

Rohan withdraws at Nidhi. Nidhi signs a `WITHDRAWN` event and sends an **erasure directive** to Kaveri, which relays it to the hotel. The hotel stops processing and answers. Kaveri signs the attestation and returns it to Nidhi.

The hotel then tells its processors. Each deletes what it can, keeps what the law requires, and signs an **acknowledgement**. The hotel assembles a chained **receipt**. If a processor has not confirmed in time, the receipt says so: `INCOMPLETE_PROCESSOR_UNCONFIRMED`. An escalation follows, and a later receipt replaces it. The receipt travels back to Nidhi. Rohan can see it. It separates what was purged from what is held under a legal duty.

If Rohan withdraws in the hotel's own portal instead, the hotel **stops first and asks second**. It tells Kaveri, Nidhi signs the event, and the same directive and receipt follow. Only Nidhi ever signs a consent event.

### Data exchange

![Figure 7. The data leg: per record on the sync lane, bulk on the async lane.](diagrams/seq-data.svg)

*Figure 7. The data leg: per record on the sync lane, bulk on the async lane.*

While consent is in force, the hotel sends records to its CRM provider. Each message names the artefact it rests on, Rohan's opaque token, and the purpose. The CRM provider's contract says what fields it takes and how each is handled. A message with no basis, or a purpose outside the contract, is refused. A Consent Manager does not see any of it.

For a use that does not rest on consent, such as a legal duty, the message carries a **lawful-basis code** in place of an artefact. A principal with no handle at all gets a fiduciary-signed consent record. The data leg works the same either way. The fiduciary stays accountable for its processors. The signed acknowledgements and receipts are evidence of what happened, not a transfer of liability.

### Fault tolerance

A down peer must become a visible event, not a silent loss.

* **Sync calls** have a timeout, a circuit breaker and a shared time budget. A relay acknowledges quickly and forwards on its own clock.
* **Async messages** retry with backoff, arrive in order and are de-duplicated. "Delivered" means the receiving node stored the message, not that its application acted. The acknowledgement or receipt carries that proof.
* **Every handler is idempotent** on a business id, so a double delivery is harmless.
* **A relay that cannot deliver** signs a `DISPATCH_FAILED` statement and returns it to the sender, who treats the item as escalated. The statement proves what the relay tried. It does not prove the recipient was down.
* **A receipt is honest.** It says "complete" only when every processor has confirmed and no hold exists.

### Storage

![Figure 8. What each node holds, and what it does not.](diagrams/fig-holds.svg)

*Figure 8. What each node holds, and what it does not.*

A Consent Manager holds identities, handles, consent records and evidence, and no personal data content. A fiduciary holds its own customer data, copies of the artefacts and the receipts. A processor holds the data it was sent and its own acknowledgements, and not an artefact or a handle.

### Threats

The main threats and what answers them:

* **A node pretends to be another.** Registry-bound keys, signed messages, and a certificate that names exactly one registry entry.
* **A forged or replayed record.** Signed artefacts with time limits, verified chains, a freshness window, and a nonce or sequence.
* **A rogue Consent Manager carrying data.** Role lock, closed schemas and no free text. The no-PII guard is a backstop.
* **A suspended party still trusted.** Status checked at request time, and a short snapshot life.
* **A compromised signing key.** The key stays listed as compromised. An artefact it signed counts only if a relay attestation under another key places it before the compromise.
* **Correlating a person across parties.** One token per principal and fiduciary, and the handle stays on the Consent Manager channel.
* **A Consent Manager showing different histories to different parties.** Not detected in v0.1. A hash chain proves order within one view. An optional `chain_head` is reserved for a later check.

## 7. Testing and conformance

Three things back the design.

**Vectors.** Valid and invalid signed bundles check the artefacts offline, with no server. A second set checks the rules between peers: certificate binding, extension handling, routing to a successor, and data-leg refusals.

**Scenarios.** The Simulator runs the whole network, with every party as a real process. Each scenario is a story with asserted outcomes. The four-node demo runs the same story on real nodes, and the offline verifier checks the records from both. The set includes the failures that matter: a Consent Manager that tries to create a data contract, a fiduciary that calls the wrong Consent Manager, a suspended peer, a withdrawal at both ends at once, a relay that cannot deliver.

**Reports.** Each check ends PASS, FAIL, NOT-TESTABLE-EXTERNALLY or NOT-COVERED-YET. There is no overall "compliant" score. A claim is made by tier: Core, and each pack the implementation supports. A pass says nothing about whether data was actually erased, and it is not a certification.

Test mode is a node setting. It allows synthetic data and test keys only, shows a banner, and refuses to start against a production registry.

## 8. Openness

The design should survive its authors. Four choices serve that.

* **The wire contract is the standard, not any node.** A party that builds natively and passes the vectors conforms. TSI DX Node is the reference enforcement runtime, for parties that prefer not to build the trust layer themselves. It is one implementation, and TSI Coop builds it, which you should weigh.
* **Two bindings, one contract.** The contract is defined as REST operations with JSON Schemas for every body. DX Node carries the same messages as services on role-locked nodes with the two lanes. Each node service maps to one REST operation. Where the mechanism differs, such as a callback URL against a return on the channel, the content of the message is the same.
* **Stewardship in the open.** The specification will be maintained by TSI Coop, a Section 8 non-profit company.
* **A withdrawal clause.** When the Board publishes official standards, this profile is withdrawn in their favour.

What a node must do to take part is short: verify and cache the registry; enforce the role at four points; load the profile and derive channels; sign and verify artefacts with the shared library; deliver to the application with retries and a circuit breaker; authenticate the hop to the application; encrypt keys at rest; enforce mutual TLS and bind each certificate to its registry entry (SEC-001, SEC-006); and export an audit stream. These are the checklist for anyone building natively and the build items for DX Node. The reference node does not enforce mutual TLS yet.

Everything is published as one package so that an implementer can build and test: the specification and its requirement register, the OpenAPI descriptions, the JSON Schemas, examples, the offline verifier with its vectors, the reference demo and the Simulator.

## 9. Integrations

Most parties already have a system: a Consent Manager platform, a consent management system at the fiduciary, a CRM at the processor. Each keeps its system and puts a small **adapter** between its node and that system. The adapter is the application the node fronts. It speaks the network's services to the node, and the system's own API to the system. This section lists what an integration has to do.

### Every integration

* **Talk to your own node only.** Call out through the node's Client API. Receive sync calls on a responder URL. Receive async arrivals by polling or by a hook.
* **Verify every inbound message.** Check the sender's role against the registry, validate the schema, and drop a duplicate. Act once per business id, such as `request_id` or `erasure_request_id`.
* **Send through an outbox.** Write outbound messages to a queue. A sender delivers them with the retry schedule from the profile.
* **Hold the signing keys.** The node authenticates and routes, but it does not sign records. The adapter signs, publishes its key set, and keeps the private keys in a KMS or HSM.
* **Have a registry entry.** It carries the role, the node's transport key, the artefact key set and the status. A Consent Manager adds its `cm_id` and handle domain. A fiduciary adds its Consent Manager and its processors.
* **Fail closed.** If the registry is staler than its limit, refuse to route.

### Consent Manager

It receives `cm.consent.request` and `cm.erasure.receipt` from its fiduciaries. It exchanges the `relay.*` services with other Consent Managers. To build this:

1. **Principal channel.** Issue and resolve handles without revealing whether one exists. Show the notice. Take grant, decline, update and withdraw.
2. **Consent core.** Record the decision. Build and sign the consent record, then each event, and chain them. Run expiry and renewal.
3. **Signing service.** The only holder of keys. Canonicalise, sign, publish the key set, rotate, and handle a compromise.
4. **Erasure and rights orchestrator.** Build the directive, track the relay statement and the receipt, show the person an open chain, and track rights records.
5. **Relay.** Resolve the other Consent Manager through the registry. Refuse a suspended one. Pass records on unchanged. Sign a statement for each hop. Sign `DISPATCH_FAILED` when delivery fails.
6. **Audit store.** Keep the signed records and chains. Produce a bundle or an export on request.

A relay-only Consent Manager needs only the relay, the audit store, the registry client, and the checking half of the signing service.

### Data Fiduciary

The reference profile has the fiduciary call `cm.consent.request`, `cm.erasure.receipt` and `proc.erasure.directive`. It receives `fid.consent.delivery`, `fid.erasure.directive` and `fid.processor.ack`. To build this:

1. **Notice builder.** Assemble the notice from the live policy, hash it, and send it with the request.
2. **Consent store.** Verify the signed record offline, then map the artefact id and opaque token to your customer record.
3. **Check before use.** Expose one question to your applications: may this token be used for this purpose? Return the consent reference, or a refusal.
4. **Withdrawal handler.** Verify the directive, stop at once, purge, and fan out to processors through the outbox.
5. **Receipt signer.** Verify each processor's acknowledgement. Sign a chained receipt that separates purged data from held data. Report complete only when everything is confirmed.
6. **Portal path and expiry.** On a withdrawal at your own portal, stop first, then send the signed request. At the expiry time, stop whether or not you were told.

### Data Processor

It receives `proc.erasure.directive`. It sends `fid.processor.ack`. To build this:

1. **Intake gate.** Check each data message for its contract, basis, purpose and subject reference. Refuse the rest.
2. **Basis-keyed store.** File every record under its artefact id, token and purpose, in every place the data goes.
3. **Erasure engine.** On a directive, freeze use at once, erase or isolate, and report what the law makes you keep. Make it safe to run twice.
4. **Acknowledgement signer.** Sign the confirmation with the processor's own key and return it.

### Order of work

1. Run the Simulator and watch the scenarios for your role.
2. Build the checking half first. Verify the signed records with the offline verifier.
3. Connect to a node, or to the reference demo.
4. Pass the conformance vectors, then the scenarios.
5. Add an extension pack only when a duty calls for it.

The services each role offers are in the specification's OpenAPI descriptions. The four-node demo shows the pattern with one small reference application per role.

## 10. Limits

The node does not judge consent. DX Node's consent channel only checks that a consent message is well formed. Whether a consent is valid, and whether data may be processed, is for the receiving application. Stopping processing on a directive is the processor application's duty.

Sector-specific Consent Managers are not addressed.

Some matters sit outside the protocol: breach intimation (Rule 7), transfer outside India (Rule 15), a Consent Manager's audit reporting and disclosures to the Board (Part B items 11 and 12), the 48-hour warning before inactivity erasure (Rule 8(2)), and the migration of consents given before the network joined. Where a flow needs it, the protocol carries evidence that relates to these, and no more.

## 11. Try it

The network is role-locked nodes whose trust and channels come from a signed registry. CMs carry consent, not data. Fiduciaries and processors carry data under a consent reference that uses an opaque subject id, not the handle. Evidence is signed and verifies offline. The specification is a Core plus optional packs, and any implementation that passes the conformance vectors takes part. The points where it all joins are the profile, the registry, the role lock and the artefact layer.

Reading is the slow way to judge a design like this. Run it:

1. **Simulator (a few minutes, Python only).** `python3 simulator/serve.py`, then open http://127.0.0.1:8700. Pick a scenario and follow the guided path: brief, walk, verify, explore. Start with the standard consent and withdrawal flow (S01), then break something in Explore and watch the system refuse it or report the failure honestly.
2. **Four real nodes (two minutes, needs the DX Node image).** In `reference/`, run `python3 preflight.py` and then `./run-demo.sh`. It provisions a Consent Manager pair, a fiduciary and a processor from scratch, runs one principal's consent and withdrawal, and ends with the offline verifier and a tamper test. `reference/EVALUATOR-GUIDE.md` has the setup.
3. **Check it yourself.** Take the signed records from either run and verify them offline with `conformance/verify.py`. Change a byte and see it fail.

Then read the specification for the rules behind what you saw.
