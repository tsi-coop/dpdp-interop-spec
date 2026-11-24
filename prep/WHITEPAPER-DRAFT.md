# A Proposed Federated Consent Channel for DPDP: an Open Wire Protocol and a Self-Hosted Interop Simulator & Verifier

> **Draft for internal review. Not for circulation.** Prepared 2026-11-24. This paper is not legal advice. It was prepared by a non-lawyer and has had no legal review. Where it states a reading of the Digital Personal Data Protection (DPDP) Act 2023 or the DPDP Rules 2025, that reading is the author's own. Such points are marked **[LEGAL-REVIEW]**. When the Data Protection Board publishes its own interoperability standards, this draft will be withdrawn in favour of them.
>
> **Status of the work.** The specification, schemas, examples, verifier, test vectors and demo exist in this repository. The **Interop Simulator & Verifier is a proposal only. It has not been built.** Wherever this paper says "would", it refers to that proposal.

---

## 1. Executive summary

**In one sentence:** a proposed federated consent channel: an open wire protocol that independent Consent Managers, fiduciaries and processors can implement, with a self-hosted tool to test that they do.

The DPDP Rules 2025 provide for registered Consent Managers and expect their platforms to be interoperable. We could not find a published specification that describes how they exchange consent with one another.

This project proposes one. It is open and free to use. It allows independent Consent Managers to pass consent to each other, to prove that consent, and to prove erasure when a Data Principal withdraws it.

A specification alone does not make systems work together. We therefore also propose a companion tool that each organisation runs on its own infrastructure. The tool checks whether a system behaves as the specification requires. It does not certify legal compliance. It tests interoperability only.

## 2. Abbreviations and terminology

Readers come from law, software, compliance and business backgrounds. This section defines every abbreviation and term used in the paper.

### 2.1 Abbreviations

| Abbreviation | Meaning |
|---|---|
| AA | Account Aggregator. An Indian framework for sharing financial data with consent. Used here as a comparison. |
| API | Application Programming Interface. A defined way for one system to call another. |
| Board | The Data Protection Board of India. |
| CI | Continuous Integration. Automated checks that run when code changes. |
| CM | Consent Manager. A registered entity through which a Data Principal gives, manages and withdraws consent. |
| CM-A | The Data Principal's own Consent Manager. |
| CM-B | The Consent Manager to which the Data Fiduciary is connected. In this protocol it relays messages only. |
| CMS | Consent Management System. Software that a Data Fiduciary uses to handle consent. |
| DPDP | Digital Personal Data Protection. Refers to the Act of 2023 and the Rules of 2025. |
| EdDSA, ES256 | The two digital signature algorithms the specification permits. |
| JCS | JSON Canonicalization Scheme (RFC 8785). A fixed way of writing JSON so that a signature is stable. |
| JSON | JavaScript Object Notation. A common text format for data. |
| JWKS | JSON Web Key Set. A published list of public keys used to check signatures. |
| JWS | JSON Web Signature. A standard format for a signed record. |
| mTLS | Mutual TLS. Both sides of a connection prove their identity. |
| OpenAPI | A standard format for describing an API. |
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
| Intermediary CM | Another name for CM-B when it acts for a fiduciary. It issues no consent record. |
| Participant | Any CM, fiduciary, CMS vendor or processor that implements the protocol. |

### 2.3 Terminology: protocol

| Term | Meaning in this paper |
|---|---|
| Federated | Independent parties interoperate directly. No central hub sits in the message path. A shared registry is used only as a trust anchor. |
| Wire protocol | The exact messages two systems exchange over a network. |
| Consent Handle | A routable address for a Data Principal, in the form `alias@cm_domain`. |
| Directory entry | A public record at `/.well-known/dpdp-cm` that describes a Consent Manager and its endpoints. |
| Registry snapshot | A signed list of registered Consent Managers and their status. It stands in until the Board publishes a machine-readable registry. |
| Opaque subject token | A code that stands for a Data Principal without revealing identity. |
| Consent event | A signed record of a change: granted, updated, withdrawn or expired. |
| Hash chain | Each event carries a fingerprint (hash) of the one before it. Any removal or edit breaks the chain. |
| Digital signature | A cryptographic mark that proves who produced a record and that it has not been altered. |
| Erasure directive | The instruction to delete personal data after a withdrawal. |
| Legal hold | Data that must be kept under law, for example tax records, and is therefore not erased. |
| Processor acknowledgement | A signed reply from a processor confirming its deletion. |
| Erasure receipt | A signed statement by the fiduciary of what was purged, what was retained and why, and whether processors confirmed. |
| Relay attestation | A signed statement by CM-B of when it received a directive and when it forwarded it. |
| Data-blind | A Consent Manager carries codes and tokens only. It does not read the content of personal data. |
| Push mode, pull mode | Two ways to deliver an erasure directive to a processor. In push mode the fiduciary sends it. In pull mode the processor collects it from a queue. |

### 2.4 Terminology: this proposal

| Term | Meaning in this paper |
|---|---|
| Interop Simulator & Verifier | The proposed self-hosted test tool. |
| Simulator mode | The tool emulates the other parties so that a participant can test alone. |
| Verifier mode | The tool observes two real systems and checks their traffic. |
| Scenario | One defined test: a sequence of steps and the expected result. |
| Test trust root | A clearly marked set of test keys and a test registry. Used only by the tool. |
| Conformance vector | A sample record with a known expected result, valid or invalid. |
| Interoperability | Two systems exchange and act on messages correctly. It is not the same as legal compliance. |
| Compliance | Meeting the Act and Rules. This tool makes no claim about it. |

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

## 3. The problem

Consider an example. A Data Principal, Rohan, stays at a hotel. The hotel asks for his consent to use his data. Later he withdraws it.

This is difficult today for four reasons.

1. **Several Consent Managers will exist.** Rohan uses one. The hotel connects to another. The Rules require interoperable platforms. We found no published description of how two different Consent Managers exchange consent **[LEGAL-REVIEW]**.
2. **Integration effort multiplies.** Without a shared protocol, each fiduciary may need to integrate with every Consent Manager. This is costly and creates vendor lock-in.
3. **Withdrawal is hard to prove.** After a withdrawal the hotel must stop processing and delete data. Some data must be kept by law, such as tax invoices. The hotel's processors, for example an SMS service, hold copies too. No standard way exists to prove that the whole chain took place.
4. **A shared data format is not enough.** Two systems may both send valid messages and still disagree on behaviour. Examples are an unreachable processor or a suspended Consent Manager.

## 4. The proposed protocol

The specification is in `spec/`. It is an early draft, version 0.1. The wire version string remains `1.0`. It contains 48 requirements with permanent identifiers.

### 4.1 Core idea

There is no central hub. Each Consent Manager operates independently. They discover each other and exchange messages directly. This is the federated model.

```
Data Principal -> CM-A -> CM-B -> Data Fiduciary -> Data Processors
                 (own CM) (relay)   (e.g. hotel)     (e.g. SMS service)
```

The fiduciary connects to one Consent Manager, CM-B. CM-B finds the Principal's Consent Manager. A new Consent Manager can join without any change at the fiduciary.

The Rules describe one Consent Manager platform with fiduciaries onboarded to it. The use of two separate Consent Managers is an extension proposed by this specification. The Act and Rules do not describe it. The specification states this. **[LEGAL-REVIEW]**

### 4.2 How it works

1. **Discovery.** The handle shows where the Principal's Consent Manager is located. CM-B retrieves the public directory entry at that address. It then checks the signed registry snapshot. It refuses Consent Managers that are suspended or revoked. (DIR-001 to DIR-007)
2. **Consent record.** When the Principal agrees, CM-A issues a signed PCA. It states the purposes, data categories and retention. Anyone can verify the signature. The PCA cannot change. (PCA-001, SIG-001 to SIG-006)
3. **Changes over time.** Grant, update, withdrawal and expiry are separate signed events. Each event is chained to the previous one by hash. (STA-001, EVT-001)
4. **Withdrawal and erasure.** The directive travels back along the same path. The fiduciary purges what it may. It isolates what the law requires it to keep and records the reason. It instructs each processor to delete. Each processor returns a signed acknowledgement. The fiduciary then returns one signed erasure receipt to CM-A. (ERQ-001, HLD-001, HLD-002, FAN-001 to FAN-008, RCP-001 to RCP-003)
5. **Honest status.** If a processor has not confirmed, the receipt must report "incomplete". It may not report "completed in full". A later receipt follows once the processor confirms. (FAN-003, RCP-003)
6. **Relay evidence.** CM-B signs the time it received and forwarded each erasure directive. This closes the gap between the two Consent Managers. At present only the erasure directive is covered. (RLY-001 to RLY-003)
7. **No personal data in transit.** Messages carry codes, tokens and hashes only. The Rules require that a Consent Manager cannot read shared personal data **[LEGAL-REVIEW]**. (PRI-002, BLD-001 to BLD-003)

### 4.3 Design principles

1. One control plane for the Data Principal: one handle, consent across all connected fiduciaries.
2. A data-blind control plane.
3. Cryptographic verifiability: signed, ordered, timestamped evidence that can be checked offline.
4. Separation of legal-hold data, stated honestly in the receipt.
5. Federation, not centralisation. A registry is a trust anchor. That is a design choice.

### 4.4 What the protocol does not do

* It provides **evidence** of who signed what, in what order and when.
* It does not prove that data was physically erased. Only the participant knows that.
* It does not set statutory deadlines or commercial SLAs.
* It does not make any party compliant with the Act or Rules.

## 5. What exists today

| Item | Location | State |
|---|---|---|
| Specification | `spec/` | Sections 00 to 10. Early draft. |
| Data schemas | `schemas/` | 15 JSON Schema files. |
| API description | `openapi/` | OpenAPI 3.1 draft. Not yet run through an OpenAPI validator. |
| Example messages | `examples/` | Signed with a public demo key. Some are invalid by design and must be rejected. |
| Offline verifier | `conformance/verify.py` | Checks signed records without a server. |
| Conformance vectors | `conformance/vectors/` | 24 files: 2 valid and 22 invalid. |
| Reference demo | `demo/` | Three CMs, one fiduciary, two processors. Runs on one machine over plain HTTP. No TLS. |
| Account Aggregator lessons | `AA-lessons.md` | Included as architectural context only. |
| Requirement tracker | `tools/traceability.json` | Maps each requirement to a test. |
| CI | `.github/workflows/ci.yml` | Written. Never run on GitHub. |

**What the demo shows.** Each step is asserted by `demo/run_demo.py`.

* A fiduciary connected to one CM obtains verified consent from Principals of two other CMs.
* These are rejected: a tampered record, a replayed request, personal data in a message and a malformed handle.
* These are also rejected: an unregistered CM, a suspended CM, an off-domain callback address and attempts to discover which handles exist.
* A withdrawal results in deletion, a legal hold, processor deletion and a signed receipt.
* When a processor is unreachable, the receipt reports "incomplete". A second receipt follows after recovery.
* The offline verifier detects a tampered chain.

## 6. The gap

The demo shows that the channel can be built. It does not show that another party's system works with it.

* The **verifier** checks signed records offline. It does not communicate with a live system.
* The **demo** asserts behaviour such as replay rejection, status enforcement and processor retry. It does so only against the bundled demo code. A third party cannot aim those checks at its own product.
* The requirement tracker records fewer demo checks than the demo performs. Apparent coverage is therefore understated.

We grouped the 48 requirements by their primary role. The grouping is the author's own. The figures are indicative.

| Role | Requirements | Offline vector | Schema or example only | Demo only | No test listed |
|---|---|---|---|---|---|
| CM-A | 13 | 1 | 6 | 4 | 2 |
| CM-B | 8 | 1 | 1 | 2 | 4 |
| Fiduciary (including CMS) | 12 | 1 | 6 | 1 | 4 |
| Processor | 3 | 2 | 1 | 0 | 0 |
| Shared (security, privacy) | 12 | 1 | 4 | 0 | 7 |

Fiduciaries and processors are already within the specification. It contains rules for erasure, processor deletion and receipts. Testing these roles does not widen the scope. It makes existing rules testable.

## 7. The proposal: Interop Simulator & Verifier

### 7.1 Description

The tool is a test service. Each participant runs it on its own infrastructure. It has two modes.

* **Simulator mode.** The tool emulates the parties the participant lacks. A processor under test faces an emulated fiduciary. A CM under test faces an emulated fiduciary and an emulated second CM. The tool can also inject faults, such as an invalid signature or a missing reply.
* **Verifier mode.** Two real systems communicate. The tool observes the traffic and checks each message against the specification.

The tool uses synthetic data and test keys only.

### 7.2 Decisions taken

1. **Self-hosted only.** No hosted or shared service will be offered. This keeps this project out of every participant's trust path. It avoids any suggestion of sub-contracting under Part B, item 6 of the First Schedule **[LEGAL-REVIEW]**. It also avoids creating a central hub.
2. **No claim of compliance.** The only permitted statement is: "This system passed the Interop Simulator & Verifier suite version X against specification version Y."
3. **A test tool, not a production runtime.** A runtime that every participant must install was considered and set aside.
4. **Language is open.** The current verifier and demo are in Python. That is a starting point and not a commitment.
5. **One repository for version 0.1.** The tool will live in this repository, in a `simulator/` folder that reuses `conformance/`. This keeps the specification and its runnable proof together and keeps maintenance and CI in one place. It can be split out later if outside contributors adopt it.

### 7.3 What each participant receives

| Participant | The tool emulates | The tool checks that the participant |
|---|---|---|
| Processor | A fiduciary | Verifies the directive, returns a correct signed acknowledgement, rejects replays and does not expose personal data. |
| Fiduciary or CMS vendor | CMs and processors | Stores the consent binding, stops processing, isolates legal-hold data, retries when a processor is unavailable and never reports completion early. |
| CM-A | A fiduciary and CM-B | Resolves handles, signs records, keeps the chain intact, checks callback domains and handles denials. |
| CM-B | CM-A and a fiduciary | Looks up the correct CM, refuses suspended CMs, forwards messages and issues a correct relay attestation. |
| Any two real systems | Nothing. It observes. | All of the above, on real traffic. |

**CMS products.** The specification defines no separate CMS role. It defines the fiduciary. A CMS performs part of that role and would be tested as such. A published list would state which fiduciary requirements a CMS can meet alone and which depend on the deploying fiduciary.

### 7.4 Components

```
 System under test                Interop Simulator & Verifier
 +--------------------+          +---------------------------------+
 | CM-A / CM-B /      | <------> | Scenario runner                 |
 | Fiduciary / CMS /  |   HTTP   | Emulated parties                |
 | Processor          |          | Verifier core (from verify.py)  |
 +--------------------+          | Test registry and test keys     |
                                 | Valid and invalid sample records|
 Verifier mode:                  | Report                          |
 System 1 <--> System 2          +---------------------------------+
 (tool observes in between)
```

| Component | Purpose | Reuse |
|---|---|---|
| Verifier core | Checks signatures, chains, receipts and attestations | `conformance/verify.py` |
| Sample records | Valid and invalid examples | `conformance/vectors/`, `examples/` |
| Emulated parties | Acts as each role and misbehaves on request | `demo/ref` |
| Scenario runner | Runs defined steps and compares results | New. Modelled on `demo/run_demo.py`. |
| Test registry and keys | A test trust root, clearly marked TEST | Demo registry |
| Observer | Sits between two real systems | New |
| Reporter | One result per requirement | New |

### 7.5 Scenario catalogue

"Exists" means the behaviour is already checked in a vector or in the demo. The work is to make the check usable against any system. "New" means no check exists yet.

| Area | Scenario | Requirement | Today |
|---|---|---|---|
| Discovery | Resolve a handle. Reject a malformed handle. | DIR-001 to DIR-003 | Exists (demo) |
| Discovery | Reject unregistered, suspended and revoked CMs | DIR-002, DIR-004, DIR-005 | Exists (demo). Revoked is new. |
| Discovery | Reject a callback address outside the intermediary's domain | FLO-003 | Exists (demo) |
| Discovery | Known and unknown handles give the same response | SEC-003 | Exists (demo) |
| Records | Tampered record, wrong issuer, unknown key, weak algorithm | SIG-001 to SIG-003 | Exists (vectors) |
| Records | Expired record. Clock-skew boundary. | SIG-004 | Expiry exists. Skew is new. |
| Records | Personal data in a message | PRI-002, BLD-001 | Exists |
| Records | Retired key stays published so old records verify | SIG-005 | New |
| Chain | Hash mismatch, sequence gap, event after withdrawal | EVT-001, STA-001 | Exists (vectors) |
| Transport | Repeated request identifier. Stale timestamp. | SEC-002 | Repeat exists. Stale timestamp is new. |
| Transport | TLS 1.2 or later with mutual authentication | SEC-001 | New |
| Withdrawal | Directive reaches the fiduciary. Data is purged. Processing stops. Legal-hold data is isolated. | ERQ-001, HLD-001, HLD-002 | Exists (demo) |
| Relay | Attestation with wrong signer, wrong directive or impossible times | RLY-001 to RLY-003 | Exists (vectors) |
| Processors | Push directive and signed acknowledgement | FAN-001, FAN-004, FAN-005 | Exists (demo) |
| Processors | Processor unreachable. Retry. No "completed in full". | FAN-003 | Exists (demo). Retry timing is new. |
| Processors | Pull mode. Each processor sees only its own items. | FAN-006 to FAN-008 | Examples only. Live check is new. |
| Processors | Bad, missing or forged acknowledgement | FAN-002, FAN-005 | Exists (vector) |
| Receipts | Incomplete then final. Chain. Nothing after final. | RCP-001 to RCP-003 | Exists |
| Receipts | "Completed in full" while legal holds exist | PRI-004, HLD-002 | Exists (vector) |
| Denial | Principal refuses. Signed denial. No artefact. | FLO-004 | Exists (demo) |
| Multiple fiduciaries | One Principal, two fiduciaries | AA lesson 3 | New |

### 7.6 Report format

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

### 7.7 Safeguards

* Synthetic Principals and tokens only. The tool does not start without a test trust root. It therefore cannot be pointed at real Principals by mistake.
* The tool uses its own test keys and test registry.
* The tool does not send data to any outside party. Reports stay with the participant.
* Every report states the tool version and the specification version.
* Scenarios are plain files. They can be re-run and compared.

### 7.8 Limits

1. The tool cannot prove that data was physically erased. It can show that a receipt is well-formed, signed, correctly ordered and honest about status.
2. Some requirements concern internal state: physical purge, audit retention and non-inspection of content. They can only be reported as "not testable externally".
3. Passing this suite is not the same as meeting the Board's standard. If that standard differs, the scenarios must be rebuilt.
4. A scenario list with gaps gives false comfort. Every report therefore states what it does not cover.
5. The tool tests a community draft and nothing more.

## 8. Positioning, legal and governance

* **Not a compliance tool.** Part A, item 9 of the First Schedule requires a Consent Manager's interoperable platform to be **independently certified** against standards the Board publishes. This tool cannot provide that. At most, it helps a participant prepare.
* **The specification is authoritative.** If the tool and the specification disagree, the tool is in error. One tool could become the de facto standard through use. To limit this, scenarios will be published as plain files, and independent verifier implementations are welcome.
* **Single-CM operation is the normal case.** The Rules describe one Consent Manager with fiduciaries on it. The tool must support that configuration simply. The two-CM path is an extension.
* **Open legal questions.** Is the relay role a form of sub-contracting? Do commercial ties between a CM and a fiduciary create a conflict of interest? See Part B, items 6, 9 and 10. These are legal questions. The tool tests behaviour only. **[LEGAL-REVIEW]**
* **Licences.** Specification: CC-BY-4.0. Schemas and code: Apache-2.0. The full texts are in `LICENSE` and `LICENSE-SPEC`.
* **Ownership.** The test trust root and the registry snapshot format need an owner before external use. This is a governance decision.
* **Approved wording.** "Passed Interop Simulator & Verifier version X against specification version Y."

## 9. Lessons and remaining gaps

The Account Aggregator framework launched first. Cross-aggregator interoperability, onboarding, discovery, split consent, liability and erasure had to be addressed later. This specification tries to start with those pieces. Account Aggregator history is included as architectural context only. See `AA-lessons.md`.

The proposed tool adds what a specification cannot provide alone: a way to find out whether implementations agree.

**Gaps in the protocol, parked for later:**

1. Only the erasure directive has a relay attestation. The receipt return path and the consent delivery path do not.
2. The retention period and legal weight of a relay attestation are not defined.
3. Two fiduciaries on one Principal is argued on paper and not shown in the demo.
4. Moving a Principal between Consent Managers is not specified.
5. TLS and mTLS (SEC-001) are not exercised. The demo uses plain HTTP.
6. A failed dispatch produces no signed proof. Only CM-A's own record exists.
7. Questions raised by the Rules:
   * Must refusals and data sharing also be recorded? (Part B, item 3)
   * Should a Principal receive a machine-readable copy of the record? (Part B, item 4)
   * Should the registry track Board approval of a change of control? (Part B, item 13)

## 10. Risks

| Risk | Response |
|---|---|
| A pass is quoted as proof of legal compliance | Fixed wording. A banner on every report. No total score. |
| The tool becomes the standard by habit | The specification is authoritative. Scenarios are plain files. Independent verifiers are invited. |
| Thin coverage gives false comfort | Reports state "not covered yet" and "not testable externally". |
| The Board's standard replaces this one | Tie tests to a specification version. Keep specification-specific checks in one place so they can be replaced. |
| Misuse against real Principals | A test trust root is required. Synthetic data only. |
| Processors were not asked to join | Keep the tool optional, low-cost and self-service. Processor duties arise from contracts with the fiduciary. |
| One maintainer cannot keep pace | Keep the scope narrow. Offer no hosted service. Automate with CI. |

## 11. Proposed next steps

After each step the existing checks must still pass: `conformance/run.py`, `tools/validate.py` and `demo/run_demo.py`.

1. **Make the demo checks reusable.** Convert the demo steps into scenario files. Update the tracker to cite them. Add no new behaviour.
2. **Processor pack.** An emulated fiduciary (push and pull). All processor scenarios. The report. The test trust root.
3. **Fiduciary and CMS pack.** Emulated CMs and processors, including unreachable and slow processors. Publish the list of what a CMS can meet alone.
4. **CM packs.** Discovery, status enforcement, relay attestation, denial and key retirement.
5. **Verifier mode** between two real systems.
6. **Before any external use.** TLS and mTLS scenarios, CI run on GitHub, an independent security review of the tool and a legal review of the report wording.

## 12. Open questions

1. Who owns the test trust root and signs the registry snapshot?
2. ~~Same repository or separate?~~ Decided for version 0.1: the same repository, in `simulator/`. Revisit if outside contributors adopt the tool.
3. What language and packaging should be used? A container image is likely.
4. Which requirements are mandatory in the first release of the suite, and which are informational?
5. How should a CMS be described, given that the specification defines only the fiduciary role?
6. Should work wait for the Board's standard, or keep the protocol layer easy to replace?
7. How can independent verifier implementations be encouraged?
8. Does the statement "passed suite version X" create an impression of certification? **[LEGAL-REVIEW]**

## 13. Basis and verification status

* Repository facts are as of 2026-11-24: 48 requirements, 15 schema files and 24 conformance vectors (2 valid and 22 invalid).
* The role table is drawn from the tracker file and the author's grouping. It understates what the demo checks.
* Statutory references were checked against the Gazette text in `prep/DPDP_Rules_2025_English_only.pdf`. The interpretation still requires legal review.
* Account Aggregator points are context. They are not evidence.
* The demo and the conformance suite were not run for this paper.
* **Nothing in sections 7 and 8 has been built or tested.**
