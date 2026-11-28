# v0.1 release plan

> **One working document.** It holds the decisions, the open gaps and the next steps. What was closed, with its evidence, is in [`RELEASE-LOG.md`](RELEASE-LOG.md). Older DX Node working notes are in [`archive/dx-node/`](archive/dx-node/). Background notes: [`AA-lessons.md`](AA-lessons.md) and [`CM-REGISTRATION-NOTES.md`](CM-REGISTRATION-NOTES.md).
>
> The whitepaper and system design in `docs/` are written as release text. Anything not yet true is tracked here, and the text is not softened to match. Ids from the earlier registers (R, DG, TM, AC, A to K) are kept so old references still work. Closed rows have moved to the log, so the numbering has gaps.
>
> **Reference keys.** **WP** = `docs/WHITEPAPER.md`, **SD** = `docs/SYSTEM-DESIGN.md`, **SV** = `docs/SIMULATOR-VERIFIER-SPEC.md`. Design documents behind the protocol: `docs/CORE-EXTENSION-SPLIT.md` and `docs/THREAT-MODEL.md`. Statutory points are **[LEGAL-REVIEW]**.
>
> **Last updated 28 Nov 2026.** Checked that day: `simulator/run.py --all` passes 43 of 43; `conformance/run.py` passes Core and all five packs; the four-node reference (`reference/`) ran end to end and its offline verification passed.

**Contents:** 1. Decisions · 2. Gaps · 3. Next steps · Appendix: what the reference set says

**How to use it**
1. A gap is **closed** only when its schema, requirement id, valid and invalid conformance vectors, and a simulator or demo run exist. Documents are reconciled to the result afterwards.
2. When a gap closes, move its row to `RELEASE-LOG.md` with the evidence (commit, test, run).
3. Before release, re-read the whitepaper and system design against this file and the log. Anything open is either fixed, or the wording is softened and the change noted here.
4. If a claim cannot be made true, edit the document, not this file.

---

# 1. Decisions

## 1.1 Decided

| Date | Decision | Notes |
|---|---|---|
| 27 Nov | **Reading path:** whitepaper, system design, Simulator, working prototype on DX Node, then Advanced Topics. The front door is Core only; extension packs are shown as optional and later. | The audience includes government bodies that want compliance done simply, so the front door must not look complex. Edge-case detail (the "without delay" wording, retained-for-purpose, refused-item stamps) goes to Advanced Topics. No more edge cases for v0.1 unless they change what the Simulator or demo shows. |
| 27 Nov | **Registry operator (D4, R7):** an organisation nominated by the Data Protection Board runs the registry and signs the snapshot. The code owner does not. | Stated in WP section 9 and in the registry text. |
| 27 Nov | **Independent reviewer (R2):** the author will approach one once the open items are ready. | Not a blocker. |
| 27 Nov | **The Act** was checked against the Gazette text in `docs/sources/`. | Statutory readings stay **[LEGAL-REVIEW]**. |
| 27 Nov | **Withdrawal timing (AC1):** "without delay, within a reasonable time" (Act s.6(6)), not "at once". | Reopen only per RV1 in 1.3. |
| 27 Nov | **DX Node scope:** the test kit lives in the spec repo; stubs are Python; no CI for the node; v0.1 ships whitepaper, system design, specs, Simulator **and** a reference implementation. The phase 1 registry is a static signed file. | The node team has no access to the spec repo. Never write into the `tsi-dx-node` repo. |
| 27 Nov | **Certificates:** self-signed now, a CA later. The registry is the trust anchor (the certificate public key is pinned to the registry's `transport_public_key`). | Production CA undecided. |
| 28 Nov | **UT-REL-12** (idempotency by business id) is not a Gate test for the node. It moves to the reference application and demo (A17). | Approved 28 Nov. |
| 28 Nov | **White-labelling:** nodes show their own name through `TSI_DX_NODE_BRAND_NAME`. | Added by the node team; used in `reference/`. |
| 28 Nov | **Layout:** the reference implementation is `reference/`; the reference parties are `simulator/parties/`; working notes are in `prep/`. **Videos and their build scripts are kept outside the repo**, in `~/work/dpdp-spec/`. | The old `demo/` is gone. |
| 28 Nov | **Scope: DG16, DG19, DG20 and DG21 stay out of the wire protocol for v0.1.** DG16 (consent held before the network) is a migration process; DG19 (CM duties to the Board, control transfer) is the Board's and the registry's business; DG20 (breach intimation) is out, with the name `breach/1` reserved; DG21 (transfer outside India) is out, and `processing_regions` on the data contract is the route if ever needed. | Reasoning is kept in 1.2. |
| 28 Nov | **Act findings AC4 to AC9: proposals accepted** (AC7 decided separately, below). Spec edits done 28 Nov (Phase 1). | AC5 needs no edit: no re-confirmation of pre-commencement consent. |
| 28 Nov | **AC7: the `lawful-basis/1` pack carries the section 17(1) exemptions.** Six `EXEMPT_` codes, one for each ground in s.17(1)(a) to (f). Built and verified the same day: spec 08 and 11, the system design, `conformance/peer.py`, the reference processor, vector `dl008-section17-exemption-accepted` and a step in Simulator S25. | These messages travel on the data leg between the fiduciary and its processor only, so no Consent Manager sees them. Section 17(2) (notified State instrumentalities; research, archiving and statistics) is not covered. Tags stay **[LEGAL-REVIEW]**. |
| Standing | Keep the wording **"CM interoperability"**. Stay flexible on agents and add nothing about them to the documents. | |
| Standing | **No pricing or fee figures** anywhere in the whitepaper or spec. Qualitative cost and funding only. | |
| Standing | **The whitepaper is release text.** Missing-feature wording goes in section 2 of this file. Write it as an explainer in short, simple sentences. No links from the whitepaper or system design to other documents. | |
| Standing | The demo and Simulator run in **test mode with synthetic data** and never claim compliance. | |

## 1.2 Reasoning and what is still open

### Scope decisions (decided 28 Nov 2026: all four out)

DG16, DG19, DG20 and DG21 are scope questions, not spec text. Each gives what the Act and Rules say, what the protocol already provides, the recommendation (accepted) and what would change if the decision is reopened. **All four are out of the wire protocol for v0.1.** Statutory points rest on `docs/sources/DPDP_Rules_2025_English_only.pdf` and `docs/sources/DPDP_Act_2023_English.pdf`.

| Id | Question | Decision |
|---|---|---|
| DG16 | Consent already held before the network (Act s.5(2)) | Out of the wire protocol. Treat it as a migration process. |
| DG19 | Consent Manager duties to the Board, and control transfer (Rule 4, Part B items 11 to 13) | Out of the wire protocol. The registry reflects the Board's decisions. |
| DG20 | Breach intimation (Rule 7) | Out of v0.1. Reserve the name `breach/1`. |
| DG21 | Transfer of personal data outside India (Rule 15) | Out of v0.1, low priority. |

#### DG16: consent already held before the network

**Question.** What happens to consents a fiduciary already holds when it joins a network of Consent Managers (Act s.5(2), checked against the Gazette text).

**What the Act says.** Section 5(2): where consent was given before the Act commenced, the fiduciary gives the principal a notice as soon as reasonably practicable (the data and purpose, how to exercise the rights in s.6(4) and s.13, how to complain to the Board), and **may continue to process until the principal withdraws**. Nothing requires the fiduciary to ask again.

**What the protocol gives.** A fiduciary can ask for consent in the ordinary way (5.1) with a notice (NTC-001). A principal who gives it gets a PCA and a chain like any other. A pre-commencement consent can also be recorded as a direct consent artefact (`lawful-basis/1`, LBS-001), which the fiduciary signs itself.

**Recommendation: out of the wire protocol for v0.1.** Treat it as a migration process. The Act does not require re-confirmation, so the fiduciary may keep serving the old consent and give the s.5(2) notice; a principal who wants to manage it through a Consent Manager can give an ordinary consent, and a fiduciary that wants the old consent evidenced in the same signed format can record it as a direct consent artefact (LBS-001). There is no wire need, and a `LEGACY` basis would assert something about an Act provision this draft has not read. If a legacy basis is wanted later, it fits as a lawful-basis code in the `lawful-basis/1` pack (Section 8), not as a Core change.

**If you decide otherwise.** Add `LEGACY_CONSENT` to the lawful-basis codes and say what a fiduciary must do when the principal does not respond.

#### DG19: Consent Manager duties to the Board, and control transfer

**What the Rules say** (First Schedule, Part B). Item 11: publish information about promoters, directors, shareholders over 2 per cent and others. Item 12: have audit mechanisms and report their outcome to the Board periodically and when asked. Item 13: no transfer of control without the Board's previous approval. Rule 4: the Board registers, suspends and cancels.

**What the protocol gives.**
- Evidence an auditor can use: offline-verifiable audit bundles and the principal export (CON-001, REC-002), signed events, receipts and attestations.
- The Board's actions as registry statuses (`SUSPENDED`, `REVOKED`, `RETIRING`, `RETIRED`), honoured by every peer at request time (DIR-005, CON-005).

**Recommendation: out of the wire protocol.** Item 11 is website content; item 12 is the Consent Manager's own audit process and its reporting channel to the Board; item 13 is an approval the Board gives. None needs a message between Consent Managers and fiduciaries. The registry reflects the Board's decisions; how the registry operator learns of them is governance.

**Open and needs your view.**
- When the Board cancels a Consent Manager and names a successor, should peers route to it? v0.1 does not (`REVOKED` is never followed), which is the conservative reading and is marked **[LEGAL-REVIEW]**.
- Whether the Board's audit reporting should be able to ask a Consent Manager for a principal's chain in the equivocation sense of `docs/THREAT-MODEL.md` (T3) is a Board-process question.

#### DG20: breach intimation

**What the Act says.** Section 8(6): on a personal data breach the fiduciary gives the Board and each affected principal intimation in the prescribed form and manner. It is the fiduciary's duty, not a Consent Manager's.

**What the Rules say.** Rule 7: the fiduciary intimates each affected principal (description, consequences, mitigation, safety measures, contact) and the Board (immediately, and in detail within 72 hours). Part B item 7: the Consent Manager takes reasonable security safeguards. A Consent Manager acts in a fiduciary capacity for the principal (item 8).

**What the protocol gives.** Nothing: it carries no breach message.

**Recommendation: out of v0.1.** Rule 7 runs from the fiduciary to its principals and to the Board, over the fiduciary's own channels and the Board's portal, not through a Consent Manager. Adding a message would put breach detail near a data-blind control plane. If it is wanted later, the candidates are (a) a signed notice from a processor to its fiduciary, so the fiduciary can evidence when it was told, and (b) a Consent Manager's notice to its own principals. Reserve the name `breach/1`.

**If you decide otherwise.** (a) is small and fits the data leg; (b) needs a principal-facing channel the protocol does not have.

#### DG21: transfer of personal data outside India

**What the Act says.** Section 16: the Central Government may, by notification, restrict transfer to notified countries or territories. It is a restriction by notice, not a general permit, and a law with a higher degree of protection still applies (s.16(2)).

**What the Rules say.** Rule 15: personal data may be transferred outside India subject to requirements the Central Government specifies for making it available to a foreign State or an entity under its control.

**What the protocol gives.** Nothing. A data contract (DL-002) names purposes and field handling but not where the receiver operates.

**Recommendation: out of v0.1, low priority.** The duty is the fiduciary's and depends on orders that have not been published. If it becomes necessary, the natural place is a field in the data contract (the receiver declares the regions it processes in), which stays on the data leg and never reaches a Consent Manager.

**If you decide otherwise.** Add an optional `processing_regions` list to `data-contract.schema.json`; no Core change.


### Choices made while building the packs (please confirm)

These were judgement calls, recorded against their rows.


These were judgement calls, recorded in this file against their rows.

| Choice | Where | Alternative |
|---|---|---|
| Expiry: the protocol sets no grace period and does not say whether to erase | EXP-002, EXP-003 (DG2) | A fixed grace period, or erasure as a duty |
| A renewal extends from the current expiry and must have identical terms; changed terms are a new consent | LCY-001 | Let a renewal change terms |
| A move transfers live artefacts only; ended artefacts stay with the principal's export | LCY-009 | Transfer ended records too |
| Handle rebinding after a move is implicit: the successor answers for the handles of principals it imported | LCY-010 | An explicit rebinding message |
| A guardian's verification is carried as method, time and an evidence hash; the evidence stays with the fiduciary | REP-002 | Carry no verification and rely on the fiduciary |
| Rights records are metadata only; there is no free text anywhere | RGT-001 | Allow a short free-text field |
| An erasure that does not end a purpose leaves the consent untouched and signs no event | RGT-006 | Treat any erasure request as a withdrawal |
| The source's name travels in the consent request so the PCA can name it | SHR-001 | A registry of fiduciaries |


### Findings from checking the Act (AC4 to AC9): proposals accepted 28 Nov 2026

The "Proposed" column is now the decision. AC7 was decided separately: the pack carries the s.17(1) grounds (see 1.1).

Checked against the Gazette text (`docs/sources/DPDP_Act_2023_English.pdf`). **Confirmed with no change:** s.2(g) Consent Manager, s.2(i) to (k), s.6(7) to (9) (a Consent Manager is registered, accountable to the principal and acts on her behalf), s.8(6) breach intimation (the fiduciary's duty), s.8(7) and (8) erasure and the inactivity period, s.9(1) verifiable consent of a parent or lawful guardian, s.13 grievance (a fiduciary **or Consent Manager**), s.16 transfer outside India, and s.27 and the Schedule as cited in `CM-REGISTRATION-NOTES.md`. **Changed on the spot:** a `PUBLIC_HEALTH` lawful-basis code for s.7(g), which the list lacked; the "not verified" notes removed; the Data Principal definition in spec 02. **Closed 27 Nov 2026:** AC1 (withdrawal timing, s.6(6)), AC2 (erasure request, s.12(3)) and AC3 (access listing, s.11(1)(b)); see `RELEASE-LOG.md`. The items below need a decision or a spec edit.

| # | Act | What the Act says | Where the repo differs | Proposed |
|---|---|---|---|---|
| AC4 | s.5(3), s.6(3) | A notice and every consent request must be available in English or any Eighth Schedule language, and carry the contact details of a Data Protection Officer or an authorised person | The notice schema has one `language` and no contact field (DG18 remainder) | Allow several languages per notice or a hash per language; add an optional contact field **Done 28 Nov.** |
| AC5 | s.5(2) | Pre-commencement consent continues until withdrawn; only a notice is owed | The earlier DG16 recommendation said to re-confirm | Corrected in section 1.2: no re-confirmation; a direct consent artefact can evidence the old consent |
| AC6 | s.8(7) | Erase on withdrawal, **or as soon as it is reasonable to assume the purpose is no longer served, whichever is earlier**, unless law requires retention; and cause the processor to erase | EXP-003: after expiry the protocol sets no grace period and does not say whether to erase | Say that, with no other lawful basis, erasure after expiry is the default and a stop-only outcome needs a retention reason. Resolves part of the DG2 [LEGAL-REVIEW] **Done 28 Nov.** |
| AC7 | s.7 and s.17 | s.7 lists nine legitimate uses (the codes now cover all nine). s.17 separately exempts processing for legal claims, courts and regulators, offence prevention, contracts with persons outside India, schemes of arrangement, and defaulter asset tracing | The `lawful-basis/1` codes cover s.7 only | Decide whether the pack should also carry s.17 grounds **Decided and built 28 Nov: s.17(1) codes added.** |
| AC8 | s.14 | A nominee exercises the principal's rights **in the event of death or incapacity** | `representation/1` records a `NOMINEE` without that condition (the check is the fiduciary's) | Add an informative note to REP-001 **Done 28 Nov.** |
| AC9 | s.6(10) | The fiduciary must **prove** that notice was given and consent was given | Supports the PCA, the notice hash and the signed event chain | Add a sentence to spec 01 or 4 citing it as the reason for signed, portable evidence **Done 28 Nov.** |


### Other open questions

| Id | Question | Where |
|---|---|---|
| B16 | What becomes of the REST binding, `openapi/` and `simulator/parties/` once the profile is agreed. | Section 2, B |
| D5 | The home for code, specification and governance. The whitepaper says it is announced with the release. | Section 2, D |
| DG19 | When the Board cancels a Consent Manager and names a successor, should peers route to it? v0.1 does not follow `REVOKED`, the conservative reading. **[LEGAL-REVIEW]** | 1.2 above |
| Q3 | Whether the fiduciary CMS is a separate system behind the application. | SD |
| Q7 | Registry onboarding evidence. | SD, section 2 D |

## 1.3 For the outside reviewer

Decisions taken on the author's judgement that a reviewer may want to reopen.

| # | Question | Taken now | Reopen if |
|---|---|---|---|
| RV1 | Should a fiduciary have to stop processing "at once" on a withdrawal at its portal (WFD-001, ERQ-001), or "without delay, within a reasonable time"? | The Act's wording (s.6(6): a reasonable time), so a fiduciary that meets the Act can conform. The verifier checks only that the fiduciary did not wait for CM-A (`processing_stopped_at` no later than `directive_received_at`); both times stay in the record as evidence. The reference implementation still stops first. | A reviewer prefers the stricter rule, which protects a withdrawn consent from being used while the Consent Manager's round trip completes. |

Also for the reviewer: expiry semantics, nominee state, access scope, grievance codes, retry horizon, and who operates the registry (R2, TM review).

---

# 2. Gaps

Each row says what is claimed, what is true today and what closes it.

## 2.1 Approach review

Plan: finish the specification, schemas, vectors and demo first, then fine-tune the whitepaper and system design. **BEFORE** items shape what is built; **AFTER** items wait for the implementation pass. R4 (core and extension split) and R5 (threat model) are done.

| # | Finding | Action | When |
|---|---|---|---|
| R1 | The whitepaper and system design describe DG1 to DG13 as implemented. The REST binding and the packs now are (`spec/`, `schemas/`, `openapi/`, `conformance/`, the demo and the simulator; see `RELEASE-LOG.md`). The node binding (envelope, lanes, role lock, DX Node) is design only. | Reconcile both documents to what was built and what the demos showed, as far as the node binding is concerned, once it is built. | AFTER |
| R2 | Only one implementation exists, by the same author. DX Node is assessed from its docs, not its source. | Find one outside CM or fiduciary implementer or reviewer who works from the spec text alone. Read the DX Node source (the "check first" list in this file A). | **Deferred by the author (27 Nov 2026):** will approach an outside reviewer once the open items are ready. AFTER (review) |
| R6 | No standards positioning. | One page: what was reused or compared (Kantara Consent Receipt, ISO/IEC 27560, W3C VC, GNAP/OAuth, DEPA and Account Aggregator) and why. Describe a clean mapping layer in case the Board publishes its own standard. | AFTER |
| R7 | Governance: who runs the registry trust anchor, and the rule for admitting, suspending and revoking a CM. **Assumption taken 27 Nov 2026 (D4):** an organisation nominated by the Data Protection Board runs it, so the Board's registration and cancellation decisions are what the registry reflects. Neutrality risk if DX Node is the only node remains | The admission, suspension and revocation rule for the registry requirements (REG), stated as following the Board's decisions; the rest is section D | BEFORE (rule), AFTER (text) |
| R8 | Document drift: DG9 is "specified ahead of the demo code"; counts and claims go stale as work lands (B13). | At the end of the implementation pass, re-read WP and SD against `RELEASE-LOG.md` and the open rows here; re-count requirements, schemas and vectors. | AFTER |

## 2.2 Protocol and specification: what is left on closed rows

Each line is a part left over from a row that is otherwise in `RELEASE-LOG.md`.

| Ref | Still open |
|---|---|
| DG1 | A CM-A outage is not exercised in the demo. The link between a fiduciary's `iss` and its `fiduciary_id` rests on CM-B's authentication of its fiduciary (SEC-006 reserves `urn:dpdp:fid:`) and on the request holding the subject token, so a malicious CM-B could narrow its own fiduciary's consents (it can already drop erasure). Principal authentication stays the fiduciary's own **[LEGAL-REVIEW]** |
| DG2 | EXP-004 has no vector (it needs CM-A state). The demo fiduciary schedules its stop with a timer, where a real one checks `exp` on every use. The protocol sets no grace period and does not say whether to erase **[LEGAL-REVIEW]** |
| DG3 | The correction is not tied to a data contract field list; no receipt or retry rules for an unreachable processor |
| DG5 | The CM-to-fiduciary direction (a grievance made at the CM) is specified but not exercised; `category_code` values are not enumerated in spec 08 |
| DG6 | Whether CM-A holds any nomination state (Rule 14(4) points to the fiduciary) is left to the fiduciary and CM-A's terms **[LEGAL-REVIEW]** |
| DG8 | A failed or partial transfer is not demonstrated. That the registry actually hosts retired keys, and the retention period, are untested. `REVOKED` with a Board-named successor is not followed in v0.1 **[LEGAL-REVIEW]** (see DG19) |
| DG9 | The failure statement on the consent-delivery and receipt-return responses: openapi, a vector and a demo step for each. `RECEIPT_RETURN` failure is coded in the demo CM-B but untested |
| DG10 | The sharing-notice field of the principal export is not exercised |
| DG11 | Withdrawal reaching both fiduciaries (two directives, roles on receipts) has vectors but is not in the demo. The source's name travels in the request because there is no fiduciary registry |
| DG12 | The one-year minimum itself cannot be checked offline (it needs the processing date). Legal review of the basis code **[LEGAL-REVIEW]** |
| DG14 | The codes follow section 7(a) to (i), and the section 17(1) grounds now have `EXEMPT_` codes (AC7). Section 17(2) is not covered **[LEGAL-REVIEW]** |
| DG15 | How the fiduciary verifies the guardian is outside the protocol. The Fourth Schedule exemptions for children, and the Central Government's power under section 9(5) to notify an age above which a fiduciary is exempt, are not modelled |
| DG17 | Rights exercised directly at the fiduciary (RGT-006) are not in the demo |
| DG18 | The multilingual notice (Eighth Schedule); itemised data and purposes inside the notice; nothing ties the withdrawal link's host to the fiduciary's identity. Whether only the withdrawal link is Core under Rule 3 **[LEGAL-REVIEW]** |
| TM1 | The SAN form (`urn:dpdp:cm:<cm_id>`) is unchecked against what DX Node and common mTLS stacks can issue and verify. The demo uses plain HTTP, so there is no live transport scenario (B7) |
| TM2 | The registry does not yet carry CM-level suspension of a key it cannot reach; the demo has no key-compromise step |
| TM4 | Nothing asserts that CM-B has dropped the handle (the demo shows no PII in logs and no consent state at CM-B, not handle retention). A test needs a CM-B state inspection hook, so SEC-005 is not yet testable |
| TM review | A second reader with security experience should challenge the trust assumptions (threat model section 3) and the severity of T3, T7 and T10 |
| EX2 | How a Core receiver treats a renewal artefact when it does not support `lifecycle/1` (treated as an ordinary new PCA; confirm, decide with that pack) |
| EX5 | A per-flow test with every pack switched off, now that the packs exist |

## A. DX Node (separate repository, `tsi-dx-node`)

The system design (section 8, and whitepaper section 6) says DX Node provides all of the following.

| # | Claim (reference) | State today (v0.3.0 docs) | To close | Ref |
|---|---|---|---|---|
| A1 | A **registry client** turns verified registry entries into trusted partners, with status re-checked when a request arrives (SD 6.6) | Trust is bilateral: invite and accept, one pair at a time | Build E1: verify snapshot, cache, derive partners, re-check status at call time | E1 |
| A2 | A **role and role lock**, immutable, enforced at four points; a CM node cannot create, host or accept a data contract; CM contracts carry a no-PII guard (SD 6.5) | No role concept | Build E2. Negative tests for all four points | E2 |
| A3 | A **profile loader** creates service channels and derives allowed callers from role and relationship; versioned services (SD 6.6) | Contracts and invitations are manual; terms freeze at first invitation | Build E3 | E3 |
| A4 | An **artefact layer** signs and verifies JWS (JCS, EdDSA, ES256, RS256 refused) with keys held by the node (SD 6.12, SD 8) | Node signs the transport only; CEF documents are plain JSON | Build E4. Must pass `conformance/` vectors in Java too (JCS, ES256, float cases) | E4, R11 |
| A5 | Node identity keys of the artefact families (Ed25519 or ES256) published in the registry | RSA or ECDSA identity keys | Build E6, or document the mapping | E6 |
| A6 | **Reliable async** with configurable retry, and **receiver-side de-duplication** (SD 6.7, SD 8) | Retry exists on async, but not configurable; duplicate suppression needs checking on the receiver | Build E5 | E5 |
| A7 | Applications **receive async arrivals** by push (SD 8) | The receiver polls the console API | Build the arrival callback | E5/E3 |
| A8 | A **response schema** for sync calls (SD 8) | Responses are anonymised, not schema-checked | Build E11 | E11 |
| A9 | **Per-service fault isolation** (circuit breaker per partner and service) (SD 8) | One breaker per partner | Build E7 | E7 |
| A10 | **Deadline and trace propagation** across nested calls (SD 8) | Not present | Build E9 | E9 |
| A11 | **Authentication on the hop to the application** (SD 8) | Not present (to confirm in source) | Build and document | |
| A12 | **Audit export** in the Simulator's trace format, with a test-mode banner and synthetic-keys-only flag (SD 8, WP 7) | Audit and transfer logs exist; no export format | Build E10 | E10 |
| A13 | **mTLS** at the connector and **encrypted identity keys at rest** (SD 8, SEC-001) | Both on DX Node's own planned list; keys are PEM in the database | Build E12 | E12 |
| A14 | The **`DPDP-ARTEFACTS`** contract carries the spec's JWS unchanged; **CEF-EVENTS** is retired, no bridge or mapping (superseded by DX Node change C15, 27 Nov 2026) | CEF `principal_id` is unmasked and the document is unsigned; `deadline_at` is required on erasure | Write the contract; E13 (`principal_id` to `subject_token`, bridge); decide `deadline_at` handling | E13 |
| A15 | The subject reference on the data leg is **opaque**, never the handle (WP 5.3 / SD 4.5) | CEF carries a plain business id | Enforce in the data-leg contract and test | D6 |
| A16 | DX Node is released with a named **version** that contains A1 to A15 | v0.3.0 | Tag the release; update section 5 and 6 and the front notice | |
| A17 | **Idempotency by business identifier** in handlers (SD 6.9) | Node does not track `event_id`; the application must | Profile rule plus tests. UT-REL-12 is no longer a node Gate test (approved 28 Nov 2026); build it in the reference application and demo | |
| A18 | **Limits** that matter to multi-node operation (one process per database, per-process ordering and breaker state, no streaming, whole async package in memory) | Present | Decide whether to fix or to document in the node README. Not stated in the whitepaper. | R12 |

**Check first against the source:** CEF behaviour, participant sync, signature scheme, how arrivals reach an application, whether signed records pass L1 and L2 unchanged, whether the node can hold Ed25519 and ES256 keys, whether the system-contract mechanism can take a profile, and what a failed async transfer looks like (the "phase 0" read-only checks the old section 8 described).

> **Status note (28 Nov 2026).** Rows A1 to A18 were written from the v0.3.0 documentation. The node team has since delivered v0.4, and `reference/` ran on it. In that run the registry client (A1), role lock (A2) and profile loader (A3) worked, and applications received async arrivals by polling (A7, see F3). Re-check every other row against v0.4 and the node team's unit-test results before closing it.

### Findings from the four-node reference (F1 to F6)

Found while building `reference/` on v0.4. None blocked the demo. F1 and F2 change what the profile can say, so settle them before the profile is published.

| # | Finding | To close | Owner |
|---|---|---|---|
| F1 | **A sync profile service cannot be answered.** A profile contract is read-only, and a sync contract needs `metadata.sync_responder_url`, which cannot be set on a profile contract. Every service in the draft profile is therefore async. The sync-lane table in the whitepaper (consent request and withdrawal directive) cannot run on this node yet. | Let a profile contract carry a responder URL, or change the whitepaper's lane table. | Node team, spec author |
| F2 | **`request_schema` is applied to the whole envelope, not to `body`.** `docs/design/profile-format.md` implies the body. The node refused a schema that described the body only. The draft profile wraps each body schema in an envelope schema (`envelope_schema()` in `reference/lib/dpdp_profile.py`). | Decide: node checks `body` only, or the profile format says "envelope". | Node team, spec author |
| F3 | **An arrival carries no payload.** `collect` returns metadata; the application reads the message with `view_forensic_payload`. It works, but the name suggests an investigation tool. | Name or document the normal receive path. | Node team |
| F4 | **The registry JWK needs `alg` and `use`.** The node accepts an artefact key without them, but `schemas/jwks.schema.json` requires them (CON-001 failed in the offline verifier until they were added). | Say so in the registry field list. | Spec author |
| F5 | **No `update_app`.** An application's contract list is fixed at creation, so accepting a contract later means deleting and recreating the application. `provision.py` orders its stages to avoid this. | Add an update call. | Node team |
| F6 | **Nodes do not sign artefacts.** The application holds the key the registry lists, so the application key and the node's registry entry must be kept in step. This is as the architecture notes say. | Document it in the profile; decide whether a node signing API is wanted (A4). | Spec author |

## B. Specification and repository

| # | Claim (reference) | State today | To close |
|---|---|---|---|
| B1 | **Roles** (`ROL`) and the **registry** (`REG`) as numbered requirements (WP 2, SD 6.5, SD 6.6). The data leg (`DL-001` to `DL-008`) is done | Described in the system design and whitepaper, not in `spec/` | Write the ROL and REG requirements, schemas and vectors |
| B2 | A **profile** (service catalogue, role packs, registry entry schema, data-contract template) is published (WP 2, SD 6.6) | Does not exist (`openapi/` is the REST description) | Draft `profile/`; decide its home (this repo, CC-BY, is the working assumption) |
| B3 | The **node-to-node protocol** is published as a document with test vectors (SD 8, WP 9) | Only in DX Node's architecture doc | Write it (E14); add vectors |
| B7 | **SEC-001 TLS and mTLS** is tested in the suite (SV) | Not exercised; the demo uses plain HTTP | Add a transport scenario |
| B8 | **SIG-004 clock skew** and **stale timestamp** (SV) | Simulator scenarios move a clock and send a stale request; no conformance vector for skew or stale | Add vectors |
| B9 | **SIG-005 retired key stays published** (SV) | CON-002 has key vectors; `TRACEABILITY.md` cites no test for SIG-005 | Add a SIG-005 vector or cite the CON-002 ones |
| B10 | **Revoked CM** rejected at request time (SV) | A simulator scenario covers it; DIR-005 cites no test in `TRACEABILITY.md` | Add to the demo and vectors |
| B11 | **Pull mode** live check; **retry timing** (SV) | Pull-mode simulator scenarios exist; retry timing not asserted | Add scenarios and an assertion |
| B12 | **Two fiduciaries on one principal** (SV, WP 10) | The sharing scenarios use a second fiduciary; two independent fiduciaries for one principal are not shown as such | Confirm against the scenarios; add one if missing |
| B14 | **CI** runs the checks on GitHub (README) | `.github/workflows/ci.yml` runs every check including all 43 simulator scenarios; no run has been confirmed green | Run it; fix |
| B16 | `simulator/parties/` (the REST reference parties) and `openapi/` fate once the profile is agreed (old open question 9) | Undecided. The whitepaper says the reference supplies role-application logic; `reference/` now has a working application on real nodes | Decide; update section 6 |
| B17 | **Traceability** coverage | 15 of 122 requirements cite no test, vector or demo step in `spec/TRACEABILITY.md`: PRI-001, DIR-001, DIR-002, DIR-005, BLD-002, BLD-003, SIG-005, SIG-006, HLD-001, RET-003, FAN-001, FAN-003, SEC-002, SEC-003, ENU-001. Several are exercised by simulator scenarios that `tools/traceability.json` does not cite | Cite them, or add vectors; regenerate the table |

## C. Simulator & Verifier

| # | Claim (reference) | State today | To close |
|---|---|---|---|
| C2 | The **Simulator & Verifier** produces the report of SV 7.5 (one line per requirement) and points the same checks at a live system | Built: the offline verifier, session verification from the live state, a tamper test, a coverage panel. Not built: the report as an export; running the checks against a third-party system | Build the export; the third-party mode needs C3 |
| C3 | **One scenario runs on simulated actors and on real nodes** and the traces are compared (WP 7, WP Fig. 9) | Needs the verifier mode, trace ingestion and A12 | Build trace ingestion |
| C4 | The scenario catalogue of SV 7.4 is implemented, including **ROL** negative scenarios and the async consent-decision scenario | 43 scenarios run and pass. ROL negatives need B1 | Implement the remaining rows |
| C5 | The tools **refuse to start without a test trust root** and cannot be pointed at real principals (WP 7) | The simulator binds 127.0.0.1 and shows a disclaimer; there is no trust-root check | Implement |
| C6 | **CMS products** are tested as the fiduciary role, with a published list of which fiduciary requirements a CMS can meet alone (WP 7) | List not written | Write it |
| C7 | The location of the tools is not named in the whitepaper | They are in `simulator/` | Add the path to the whitepaper |
| C8 | **Scenarios that passed but failed session verification (S17, S24, S27, S37, S41).** Each sends something the recipient refuses (a guardian without verification, a reopened grievance). The Consent Manager signs a `DISPATCH_FAILED` / `RECIPIENT_REJECTED` relay stamp. The refused item is rightly not stored, so the verifier could not bind the stamp and reported `RLY-002` | **Fixed 28 Nov 2026.** `conformance/verify.py` accepts a `RECIPIENT_REJECTED` statement without a bound item (the stamp is evidence of the attempt and the refusal); every other reason code still needs the item. RLY-005 text, vectors `valid/relay-recipient-rejected-unbound` and `invalid/relay-unreachable-unbound`, and the traceability row are in. Session verification passes for the five scenarios | Move this row to the log once committed; re-check the final Verify beat's wording (Phase 2) |
| C9 | The simulator's Explore area is hotel-only, and the recorded videos show the old title and screens | Explore uses the default world; videos not re-rendered | Make Explore follow the scenario's industry; re-render the videos |

## D. Governance and neutrality

| # | Whitepaper claim (WP 9) | State today | To close |
|---|---|---|---|
| D1 | A **contribution policy with maintainers from more than one organisation** | One organisation | Recruit; publish policy (DCO) |
| D2 | A **second implementation** of the node protocol | None | Python reference actors speaking the peer protocol, or a third-party node |
| D3 | A **naming rule** separating the product (TSI DX Node) from the profile | Not written | Write it |
| D4 | A **registry operator** separate from the code owner, or a plain statement of who signs | **Assumed (27 Nov 2026):** an organisation nominated by the Data Protection Board operates the registry and signs the snapshot; the code owner does not. The Board registers, suspends and cancels Consent Managers (Rules, Rule 4) and the registry reflects it | State the assumption in the whitepaper and in the registry requirements (K); name how the operator learns of Board decisions (SCOPE-DECISIONS DG19); keep a test trust root for the simulator and verifier |
| D5 | The **home** for code, specification and governance | Undecided | Decide; the whitepaper says it is announced with the release |
| D6 | **Independent review** before any claim beyond a reference deployment | None | Commission |

## E. Further specification gaps

The release text does not list these. Fix each, then confirm no sentence in `docs/` contradicts it.

2. **Retention and legal weight** of a relay attestation are not defined. **[LEGAL-REVIEW]**
8. **Hard-question rows (whitepaper section 10):** "the value of the CM must be shown against a no-CM baseline"; "a scenario for a person with two CMs is needed"; "who operates the registry will be pressed".
9. **Cost and funding.** Who funds the registry, the CMs and the nodes, and how a lapse must never strand a principal's records. Qualitative only; **no pricing or fee figures anywhere in the whitepaper or spec** (standing decision).

## G. System design claims that are not true yet (`docs/SYSTEM-DESIGN.md`)

| # | Design claim | State today | To close |
|---|---|---|---|
| G1.5 | Section 6.7: every service in the catalogue, including `relay.rights.*`, `proc.correction.directive` and `*.request.status` | Catalogue is a sketch | Write the profile (B2) |
| G1.6 | Section 6.4: snapshot fields (`valid_until`, sequence number), registry entry fields (`profile_versions[]`, declared processors), `/.well-known/dpdp-cm` replaced by the registry entry | Spec DIR-006 snapshot has `iss`, `iat`, `entries[]` only | Update DIR-006 and the schema |
| G1.7 | Section 6.10: `ERR_ROLE_NOT_PERMITTED` and the HTTP-status-to-error mapping table | Code not in spec 08; table not written | Add code; write table |
| G1.8 | Section 6.6: contract ids are name-based UUIDs of `profile_version + service + owner node_id`; reconcile loop; relationship rules | Design only | Build (A3) and test |
| G1.9 | Section 6.3: message envelope (`dpdp`, `service`, `message_id`, `correlation_id`, `artefacts`, `body`) and data message (`dpdp_ref`, `payload`) | No schema | Add to `schemas/` |
| G1.10 | Section 4.6: "CM holds 0 personal-data content fields (identity and consent records only)" assertion in tests | Not written | Add to conformance |
| G1.11 | Section 7: reference deployment (registry service, 3 CM nodes, 1 to 2 DF nodes, 2 DP nodes, Observer, one database per node) | `simulator/parties/` is one machine, REST, no nodes; `reference/` runs one CM-A, CM-B, DF and DP node (no Observer, one registry file, test mode) | Extend: 3 CM nodes, 1 to 2 DF nodes, 2 DP nodes, Observer, real registry service |
| G1.12 | Section 9: negative scenarios (CM creates a data contract; fiduciary calls CM-A; processor calls a CM; role not in registry; suspended CM; expired snapshot; off-profile schema on a CM contract) | Not built | C4 (section C above) |
| G1.13 | Section 6.13: test mode as a node setting: synthetic keys only, banner, refusal to start with a production-flagged registry | Not built | A12 |
| G1.14 | Section 6.11: whether a fiduciary may hold the handle beyond what the CM channel delivered | Marked "confirm" in the old text | Confirm and state |
| G1.16 | Section 6.12: multi-signer registry and a revocation channel faster than the snapshot; KMS hook for keys | Not built (also in the whitepaper's risks table as "later") | Build, or soften both documents |

## I. Specification gaps from the earlier working log

* [ ] **DL-003 wording (from DX Node Q&A, 27 Nov 2026).** State that a handle in `subject_ref` is refused with `ERR_INVALID_REQUEST` (it fails the `opaqueSubjectToken` pattern), and add a conformance vector for it. The node already behaves this way (positive scheme and token check; 146 tests pass).
* [ ] **CSV data contracts.** The spec does not say how a CSV data leg carries the basis reference. The node does not check CSV contracts (behaves as in 0.3). Decide: define a header or sidecar in the spec, or leave data-leg format to the node. Not for the whitepaper.


- [ ] **Pull mode (FAN-006 to FAN-008):** a demo processor and vectors for an ack matched to the wrong item, a replayed ack, and an unacknowledged item leaving the receipt INCOMPLETE (extends B11).
- [ ] **Verifier:** full RFC 8785 (floats), ES256 vectors, denial-notice verification.
- [ ] **Statutory SLAs and timings** (erasure deadlines) after legal review; multilingual (Eighth Schedule) notice detail.
- [ ] **Non-goals:** the protocol must not depend on any commercial model, and a payment lapse must never strand consent records. Decide whether this becomes `SUN-*` requirements.
- [ ] **Sector-specific CMs** (health, insurance): decide whether a registry entry carries a scope. Open question; no field yet.
- [ ] **CM obligations check** against the final Rules in `docs/sources/` (disputes, data-subject requests; Rule 14(3) grievance is confirmed).
- [ ] **`AA-lessons.md`:** add the "CMs add friction, AAs solve a real problem" counter-view to the limits section; verify or keep the "architectural context only" wording for AA facts (no AA numbers as fact).
- [ ] **Cost model (optional for v0.1):** a benchmark script in `tools/` and an illustrative whitepaper section (starting figures, Python, one core, about 800 B payload: sign about 126 µs, verify about 312 µs, SHA-256 about 2.5 µs). No pricing or fee figures.
- [ ] **Vectors still missing from the lifecycle flows [DG2]:** key-rotation overlap (SIG-005, B9) and `jti` replay.

## J. Simulator & Verifier spec updates (`docs/SIMULATOR-VERIFIER-SPEC.md`)

- [ ] DX Node as a system under test; trace ingestion (E10); role-lock negative scenarios; the content-blind assertion strip.
- [ ] Allow a Fiduciary with **zero** CM wires (change SIM-200 from "exactly one" to "zero or one") and add a no-CM baseline scenario.
- [ ] A scenario for a principal with two CMs (fragmentation; the home-CM model).
- [ ] **Cost meter:** per run and per party, count messages, signatures, verifications and bytes stored; show in the party view and export with the run (new SIM requirement).
- [ ] Rights scenarios once RGT lands: renewal before and after expiry, correction reaching a processor, grievance routed with status updates, nominee acting, PII in a grievance refused.
- [ ] Open decisions: owner of the test trust root and registry snapshot signer; language and packaging (container, Python start); mandatory versus informational requirements in the first suite; whether "passed suite vX against spec vY" implies certification (legal read of the report wording); first step: make the demo checks reusable as scenario files.

## K. Whitepaper and system design text checks

- [x] Whitepaper: state the registry assumption (D4: an organisation nominated by the Data Protection Board runs it) as the answer to "who runs the registry" (DIR-006).
- [ ] Re-derive the requirement-prefix table (BLD, ENU, FLO, STA, EVT meanings were inferred from section titles) from the spec text.


---

# 3. Next steps

Ordered by dependency: each phase unblocks the next. Rules for the front door: Core only, plain wording, no pricing, "CM interoperability" wording, and anything that reads as a missing feature goes to section 2, not the whitepaper.

## Phase 0. DX Node deliverables

- [x] Node team's hand-back received; the Gate was met on 28 Nov 2026 (UT-REL-12 moved out of the Gate).
- [ ] Spike results (S1 to S5) confirmed, or recorded as deferred with a note.
- [ ] Record the `tsi-dx-node` commit that `reference/` was tested against (image `tsi-dx-node:v0.4-brand`, built from the `branding` commit).

## Phase 1. Make the prototype real (reading path step 4)

- [x] Four-node reference built and verified end to end, with an evaluator guide (`reference/`).
- [ ] Settle F1 and F2 with the node team (section 2, A). Package the draft profile (`reference/lib/dpdp_profile.py`) for them if they ask.
- [ ] Build UT-REL-12 (idempotency by business id) in the reference application and demo (A17).
- [ ] Run `conformance/run.py` against the DX Node and record the result.
- [ ] Fix or log each failure: spec bug, vector bug or node bug (spec and vector bugs come back here).
- [ ] Simulator: DX Node as a system under test (J, C3).
- [x] **C8 fix** (28 Nov 2026): a recipient-rejected stamp is accepted without a bound item; spec text, two vectors and traceability updated.
- [ ] Update `tools/traceability.json` `test` fields to cite the Simulator scenarios that assert behaviour (B17: SEC-002, SEC-003, DIR-005, FAN-003, RCP-003, BLD-001); regenerate `spec/TRACEABILITY.md`.
- [x] **Spec edits from the accepted Act findings** (done 28 Nov 2026):
  - AC4: the notice schema, the PCA's `notice` and the direct-consent `notice` carry optional `languages` and `contact_url`; NTC-001 and NTC-002 say so; vectors `notice-languages-and-contact`, `notice-pca-contact-differs`, `notice-contact-not-https`; the reference fiduciary and CM use them. The notice is still hashed as one document, so one hash covers all languages.
  - AC6: EXP-003 now says erasure after expiry is the default (Act s.8(7)); stopping without erasing needs a retention reason recorded as a hold. Not machine-checkable offline, so there is no vector.
  - AC8: informative note in REP-001 that a nominee acts on death or incapacity (s.14) and the check is the fiduciary's.
  - AC9: a paragraph in spec 01 citing s.6(10) as the reason for signed, portable evidence.
- [ ] Add vectors for key-rotation overlap (SIG-005) and `jti` replay (DG2).
- [ ] Decide on the `tsi-dpdp-cms` alignment claim. Re-run the code review properly (the last was a keyword search only, commit 959eb54) or keep the README at "traceability reading" wording.
- [ ] Re-run the reference on a clean machine (Linux and macOS) following `reference/EVALUATOR-GUIDE.md`.

## Phase 2. Front door content (reading path steps 1 to 3)

Done: the opening paragraph and "The Core in brief" in the whitepaper, the registry assumption (D4), Core-first order and optional labels in the Simulator and READMEs, and plain narration on the Brief, Walk and Verify screens and in S01.

- [ ] Re-read each secondary source once more (the Mint piece was read from pasted text only).
- [ ] Decide which reference-set points the whitepaper cites and which stay internal; settle quote or paraphrase for `[MINT-CM-ENTERPRISE-2026]` (today only `spec/09-references.md` carries the tag).
- [x] Explainer tone carried through whitepaper sections 3 to 12 (28 Nov 2026): short sentences, plain openers, all legal tags, figures and tables kept. The system design got a lighter pass (14 long sentences split, the purpose and coverage statements simplified); it stays a dense engineering document, with requirement text and tables unchanged.
- [ ] System design: show the evidence trail (artefact, receipt, confirmation) as the thread through the diagrams. Schedule with the Phase 6 diagram rebuild so the figures are not regenerated twice.
- [x] Simulator: plain narration for the Core scenarios S02 to S23 (28 Nov 2026), in the same question style as S01; all 22 still pass. The last Verify screen needs no change after the C8 fix (it shows "Everything verified" for S17, S24, S27, S37 and S41).
- [ ] Simulator: the same narration for the pack and industry scenarios, S24 to S43 (optional, later).
- [ ] Label S41 to S43 sensibly (they currently read as "INDUSTRY: Rights").
- [ ] Exit check: a reader who stops after the whitepaper's first section and one Simulator scenario can say what a CM and a fiduciary must do, and why propagation and proof matter. Grep the front-door files for pack, edge-case and pricing wording.

## Phase 3. Advanced Topics (reading path step 5)

- [ ] Decide the location (likely `docs/advanced/`) and create the section.
- [ ] Move edge-case detail out of the whitepaper and system design.
- [ ] Add denial and sharing records, the principal-facing export, contractual access to records, and the change-of-control signal.
- [ ] Add the FAQ answering the sceptic objections (FRS Labs) and the "CMs add friction" counter-view (`AA-lessons.md`). Verify or keep the "architectural context only" wording for AA facts; no AA numbers as fact.
- [ ] Confirm that none of AC4 to AC9 need to surface here.

## Phase 4. Legal and sourcing

Start early: this has the longest lead time and an external owner.

- [ ] Decide who owns legal review.
- [ ] Review everything tagged **[LEGAL-REVIEW]** (Rule 4, s.2(i) to (k), First Schedule Part B, seven-year retention, erasure periods, the 13 Nov 2026 and 13 May 2027 dates, legal-hold codes). Verify or remove `IN_SARFAIS_HOSPITALITY_REG`, which has no known basis.
- [ ] Re-check statutory references against `docs/sources/` and the final Gazette text. Check CM obligations against the final Rules (disputes, data-subject requests).
- [ ] Confirm the Act and Rules PDFs in `docs/sources/` may be redistributed, or remove them.
- [ ] Check whether the Board has published its interoperability standard. If so, the withdrawal clause applies.
- [ ] Keep the approved statement exact: "Passed Simulator & Verifier version X against specification version Y." Confirm it does not imply certification.
- [x] Scope questions DG16, DG19, DG20, DG21 decided (out of v0.1) and AC4 to AC9 accepted, 28 Nov 2026.
- [x] AC7: `lawful-basis/1` carries the s.17(1) grounds (decided and built 28 Nov 2026).

## Phase 5. Repository readiness

- [ ] Real maintainer contact in `README.md` (private security and legal reports).
- [ ] Add `CODE_OF_CONDUCT.md` and `CHANGELOG.md`.
- [ ] Decide the permanent spec URL and GitHub org; replace the `spec.dpdp-interop.example` `$id` host.
- [ ] Licence follow-ups: SPDX headers, the scope of CC-BY-4.0 for documentation, and the licence for videos and captions.
- [ ] Add `rfc3339-validator` and `rfc3987` so `format` checks are enforced.
- [ ] Run `openapi/` through a real validator and add it to CI.
- [ ] Push as a labelled draft and get CI green (the workflow has never run on GitHub).

## Phase 6. Release artefacts (last, after content is frozen)

- [ ] Re-run `tools/validate.py`, `conformance/run.py`, `simulator/run.py --all` and `reference/run-demo.sh` one final time (run `reference/preflight.py` first).
- [ ] Re-count requirements, schemas, vectors and scenarios wherever they are quoted (122, 32, 201 and 43 as of 28 Nov 2026).
- [ ] Set the front notice date and version (now 0.1). Keep the single Status & Scope Note at the top, with no repeated "not legal advice" elsewhere.
- [ ] Regenerate diagrams (`docs/diagrams/build_diagrams.py`); check that `fig-node.svg` shows the components in A and that the lane and role-lock figures match the profile. The figures are illustrations with example names and values.
- [ ] Regenerate PDFs (`python3 docs/build_pdfs.py`; last built 26 Nov 2026).
- [ ] Rebuild the intro and Simulator videos (they now live outside the repo, in `~/work/dpdp-spec/`; title, tagline, content-blind wording and notice changes are in the sources, not in the MP4s). Decide whether to keep, soften or drop the on-screen "the federated model is our proposal, not mandated by the Act or Rules" disclosure. Decide whether the four-node recording ships with the release.
- [ ] Wording check: "CM interoperability", no pricing or fee figures, nothing about agents.
- [ ] Review pass over the whole tree, then tag after review.

## Phase 7. After release (v0.2 backlog, not blockers)

- [ ] Pull mode demo and vectors (FAN-006 to FAN-008).
- [ ] Verifier: full RFC 8785 (floats), ES256 vectors, denial-notice verification.
- [ ] Simulator: zero-CM baseline, a principal with two CMs, cost meter, rights scenarios, trace ingestion, role-lock negatives (section 2, J).
- [ ] Open decisions: the test trust root owner, packaging, mandatory versus informational requirements in the first suite.
- [ ] Sector-specific CMs: does a registry entry carry a scope?
- [ ] Non-goals as `SUN-*` requirements; optional cost-model benchmark (no pricing figures).
- [ ] Decide the corrections to the three published Substack posts, and add the repo link and date.
- [ ] Re-derive the requirement-prefix table from the spec text (K).

---

# Appendix. What the reference set says

Working notes drawn from the secondary sources in `spec/09-references.md` §9.3, including the Mint CIO piece (S. Bagchi, 26 Nov 2026). Check each point against the Act and Rules before any of it reaches the whitepaper.

**The case for CM interoperability**
1. **Consent is only as good as its propagation.** A consent change must show up in applications, databases, cloud platforms and processors, with evidence that it happened.
2. **Proof, not a flag.** The burden of proving consent stays with the Data Fiduciary. This supports signed, portable consent artefacts as evidence.
3. **Withdrawal and erasure are the hard part.** They reach the backend and downstream processors. Signed, time-stamped receipts are the auditable record.
4. **The market depends on how interoperability is defined and enforced.** An open, tested profile is useful input.
5. **The Board standard is coming** (Rules Part A item 9). Position this work as a candidate or compatible profile, not the standard, and keep `conformance/` ready as the certification hook.

| Source | Takeaway |
|---|---|
| Mint CIO (Bagchi) | Propagation plus evidence is the enterprise pain. The fiduciary keeps the burden whether or not a CM is used. Fiduciaries should secure contractual access to their own copies of consent, refusal and withdrawal records. Distinguish a registered CM from a software vendor. A Chief Data Protection Officer is one speaker's suggestion, not an Act requirement. |
| ET Government (Verma) | A WITHDRAWN event is not an erasure guarantee; some processing continues under legitimate use. Adoption depends on low integration cost and simple withdrawal. |
| AK & Partners | Several CMs, same standards, no pooling of data, consent-log portability possible later. Supports CM migration and handle portability. |
| OneTrust | Function, not product, decides whether registration is needed. A change of control needs Board approval, which may affect registry status. |
| FRS Labs | Sceptical view, written before the Rules. Useful as the objection list for the FAQ. |
| Elets (AA fees) | Precedent for an interoperable intermediary regime, and for adoption friction among smaller fiduciaries. No figures are used. |

Optional: add the Mint points to `CM-REGISTRATION-NOTES.md` in the same table form as the ET Government article.
