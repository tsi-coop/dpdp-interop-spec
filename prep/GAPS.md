# Gaps still open for v0.1 (release register)

> **Status: the single working list of what is left.** Everything closed is recorded, with its evidence, in [`GAPS-FIXED.md`](GAPS-FIXED.md); the decisions waiting on you are in [`SCOPE-DECISIONS.md`](SCOPE-DECISIONS.md). The whitepaper and system design in `docs/` are written as release text, so this file is where anything not yet true is tracked, and the text is not softened to match. Letters and ids (A to K, B7, DG11, TM4 and so on) are kept from the earlier register so references still work; closed rows have moved out and the numbering has gaps.
>
> **Reference keys.** **WP** = `docs/WHITEPAPER.md` (narrative), **SD** = `docs/SYSTEM-DESIGN.md` (mechanism), **SV** = `docs/SIMULATOR-VERIFIER-SPEC.md`. Design documents behind the protocol: [`docs/CORE-EXTENSION-SPLIT.md`](../docs/CORE-EXTENSION-SPLIT.md) and [`docs/THREAT-MODEL.md`](../docs/THREAT-MODEL.md).
>
> The DX Node items come from its v0.3.0 documentation, **not its source**; check each against the code. Statutory points are **[LEGAL-REVIEW]**.

## How to use this register

1. A gap is **closed** only when all of these exist: schema, requirement id, valid and invalid conformance vectors, and a demo or simulator run. Documents are reconciled to the result afterwards, not the other way round.
2. When a gap closes, move its row to `GAPS-FIXED.md` with the evidence (commit, test, demo run).
3. Before release, re-read the whitepaper and the system design against this file and `GAPS-FIXED.md`. Anything open is either fixed, or the wording is softened and the change noted here.
4. If a claim cannot be made true, edit the document, not the register.

## 1. Approach review

Plan: finish the specification, schemas, vectors and demo first, then fine-tune the whitepaper and system design. **BEFORE** items shape what is built; **AFTER** items wait for the implementation pass. R4 (core and extension split) and R5 (threat model) are done.

| # | Finding | Action | When |
|---|---|---|---|
| R1 | The whitepaper and system design describe DG1 to DG13 as implemented. The REST binding and the packs now are (`spec/`, `schemas/`, `openapi/`, `conformance/`, the demo and the simulator; see `GAPS-FIXED.md`). The node binding (envelope, lanes, role lock, DX Node) is design only. | Reconcile both documents to what was built and what the demos showed, as far as the node binding is concerned, once it is built. | AFTER |
| R2 | Only one implementation exists, by the same author. DX Node is assessed from its docs, not its source. | Find one outside CM or fiduciary implementer or reviewer who works from the spec text alone. Read the DX Node source (the "check first" list in `GAPS.md` A). | **Deferred by the author (27 Nov 2026):** will approach an outside reviewer once the open items are ready. AFTER (review) |
| R6 | No standards positioning. | One page: what was reused or compared (Kantara Consent Receipt, ISO/IEC 27560, W3C VC, GNAP/OAuth, DEPA and Account Aggregator) and why. Describe a clean mapping layer in case the Board publishes its own standard. | AFTER |
| R7 | Governance: who runs the registry trust anchor, and the rule for admitting, suspending and revoking a CM. **Assumption taken 27 Nov 2026 (D4):** an organisation nominated by the Data Protection Board runs it, so the Board's registration and cancellation decisions are what the registry reflects. Neutrality risk if DX Node is the only node remains | The admission, suspension and revocation rule for the registry requirements (REG), stated as following the Board's decisions; the rest is section D | BEFORE (rule), AFTER (text) |
| R8 | Document drift: DG9 is "specified ahead of the demo code"; counts and claims go stale as work lands (B13). | At the end of the implementation pass, re-read WP and SD against `GAPS-FIXED.md` and the open rows here; re-count requirements, schemas and vectors. | AFTER |

## 1A. Questions to put to the outside reviewer

Decisions taken on the author's judgement that a reviewer may want to reopen.

| # | Question | Taken now | Reopen if |
|---|---|---|---|
| RV1 | Should a fiduciary have to stop processing "at once" on a withdrawal at its portal (WFD-001, ERQ-001), or "without delay, within a reasonable time"? | The Act's wording (s.6(6): a reasonable time), so a fiduciary that meets the Act can conform. The verifier checks only that the fiduciary did not wait for CM-A (`processing_stopped_at` no later than `directive_received_at`); both times stay in the record as evidence. The reference implementation still stops first | A reviewer prefers the stricter rule, which protects a withdrawn consent from being used while the Consent Manager's round trip completes |

## 2. Protocol and specification: what is left on closed rows

Each line is a part left over from a row that is otherwise in `GAPS-FIXED.md`.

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
| DG14 | The codes follow section 7(a) to (i). The separate exemptions in section 17 have no code (see AC7) **[LEGAL-REVIEW]** |
| DG15 | How the fiduciary verifies the guardian is outside the protocol. The Fourth Schedule exemptions for children, and the Central Government's power under section 9(5) to notify an age above which a fiduciary is exempt, are not modelled |
| DG17 | Rights exercised directly at the fiduciary (RGT-006) are not in the demo |
| DG18 | The multilingual notice (Eighth Schedule); itemised data and purposes inside the notice; nothing ties the withdrawal link's host to the fiduciary's identity. Whether only the withdrawal link is Core under Rule 3 **[LEGAL-REVIEW]** |
| TM1 | The SAN form (`urn:dpdp:cm:<cm_id>`) is unchecked against what DX Node and common mTLS stacks can issue and verify. The demo uses plain HTTP, so there is no live transport scenario (B7) |
| TM2 | The registry does not yet carry CM-level suspension of a key it cannot reach; the demo has no key-compromise step |
| TM4 | Nothing asserts that CM-B has dropped the handle (the demo shows no PII in logs and no consent state at CM-B, not handle retention). A test needs a CM-B state inspection hook, so SEC-005 is not yet testable |
| TM review | A second reader with security experience should challenge the trust assumptions (threat model section 3) and the severity of T3, T7 and T10 |
| EX2 | How a Core receiver treats a renewal artefact when it does not support `lifecycle/1` (treated as an ordinary new PCA; confirm, decide with that pack) |
| EX5 | A per-flow test with every pack switched off, now that the packs exist |

## 2A. Findings from checking the Act (27 November 2026)

Checked against the Gazette text (`docs/sources/DPDP_Act_2023_English.pdf`). **Confirmed with no change:** s.2(g) Consent Manager, s.2(i) to (k), s.6(7) to (9) (a Consent Manager is registered, accountable to the principal and acts on her behalf), s.8(6) breach intimation (the fiduciary's duty), s.8(7) and (8) erasure and the inactivity period, s.9(1) verifiable consent of a parent or lawful guardian, s.13 grievance (a fiduciary **or Consent Manager**), s.16 transfer outside India, and s.27 and the Schedule as cited in `CM-REGISTRATION-NOTES.md`. **Changed on the spot:** a `PUBLIC_HEALTH` lawful-basis code for s.7(g), which the list lacked; the "not verified" notes removed; the Data Principal definition in spec 02. **Closed 27 Nov 2026:** AC1 (withdrawal timing, s.6(6)), AC2 (erasure request, s.12(3)) and AC3 (access listing, s.11(1)(b)); see `GAPS-FIXED.md`. The items below need a decision or a spec edit.

| # | Act | What the Act says | Where the repo differs | Proposed |
|---|---|---|---|---|
| AC4 | s.5(3), s.6(3) | A notice and every consent request must be available in English or any Eighth Schedule language, and carry the contact details of a Data Protection Officer or an authorised person | The notice schema has one `language` and no contact field (DG18 remainder) | Allow several languages per notice or a hash per language; add an optional contact field |
| AC5 | s.5(2) | Pre-commencement consent continues until withdrawn; only a notice is owed | The earlier DG16 recommendation said to re-confirm | Corrected in `SCOPE-DECISIONS.md`: no re-confirmation; a direct consent artefact can evidence the old consent |
| AC6 | s.8(7) | Erase on withdrawal, **or as soon as it is reasonable to assume the purpose is no longer served, whichever is earlier**, unless law requires retention; and cause the processor to erase | EXP-003: after expiry the protocol sets no grace period and does not say whether to erase | Say that, with no other lawful basis, erasure after expiry is the default and a stop-only outcome needs a retention reason. Resolves part of the DG2 [LEGAL-REVIEW] |
| AC7 | s.7 and s.17 | s.7 lists nine legitimate uses (the codes now cover all nine). s.17 separately exempts processing for legal claims, courts and regulators, offence prevention, contracts with persons outside India, schemes of arrangement, and defaulter asset tracing | The `lawful-basis/1` codes cover s.7 only | Decide whether the pack should also carry s.17 grounds |
| AC8 | s.14 | A nominee exercises the principal's rights **in the event of death or incapacity** | `representation/1` records a `NOMINEE` without that condition (the check is the fiduciary's) | Add an informative note to REP-001 |
| AC9 | s.6(10) | The fiduciary must **prove** that notice was given and consent was given | Supports the PCA, the notice hash and the signed event chain | Add a sentence to spec 01 or 4 citing it as the reason for signed, portable evidence |

## 3. Decisions waiting (non-protocol gaps)

Proposals and recommendations are in [`SCOPE-DECISIONS.md`](SCOPE-DECISIONS.md).

| Id | Design gap | What is undecided | Related |
|---|---|---|---|
| DG16 | **Consent already held before the network** (Act s.5(2); see AC5) | Importing or re-confirming existing consents: notice, and what happens when the principal does not respond. A migration process; it becomes protocol only if a `LEGACY` basis on the consent record is wanted | Act s.5 **Proposed decision in `SCOPE-DECISIONS.md`: out of the wire protocol.** Awaiting confirmation. |
| DG19 | **CM duties to the Board, and control transfer** | Audit reporting export for the Board (Part B item 12); disclosure fields (promoters, shareholders over 2 per cent; item 11); Board approval of a change of control (item 13) and how a registry reflects it; what happens to principals' consents when the Board suspends or cancels a CM (the protocol side is DG8). In or out of the protocol | Rule 4, Part B **Proposed decision in `SCOPE-DECISIONS.md`: out of the wire protocol**, with the registry statuses and bundles as the protocol's contribution. Awaiting confirmation. |
| DG20 | **Breach intimation** (Rule 7; Part B item 7) | Not in the protocol. Decide in or out: a signed processor-to-fiduciary breach notice, and a CM breach notice to its principals. **Scope decision** | Rule 7 **Proposed decision in `SCOPE-DECISIONS.md`: out of v0.1; reserve `breach/1`.** Awaiting confirmation. |
| DG21 | **Transfer outside India** (Rule 15) | Whether a data contract or registry entry declares where a processor operates. Low priority. **Scope decision** | Rule 15 **Proposed decision in `SCOPE-DECISIONS.md`: out of v0.1; a data-contract field if ever needed.** Awaiting confirmation. |

> **Basis for DG11 to DG21.** Checked against the Rules text in `docs/sources/DPDP_Rules_2025_English_only.pdf` and, on 27 November 2026, against the Act's Gazette text in `docs/sources/DPDP_Act_2023_English.pdf`. The findings are AC1 to AC9 in section 2A.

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
| C8 | **Scenarios that pass but fail session verification (S17, S24, S27, S37, S41).** Each sends something the recipient refuses (a guardian without verification, a reopened grievance). The Consent Manager signs a `DISPATCH_FAILED` / `RECIPIENT_REJECTED` relay stamp for it. The refused item is rightly not stored, so the verifier cannot bind the stamp to a record in the bundle and reports `RLY-002` | Found 27 Nov 2026. The simulator's Verify screen shows "Something failed verification" at the end of these scenarios | Decide: the verifier accepts a recipient-rejected stamp without a bound item (recommended: the stamp proves the attempt and the refusal), or the bundle carries the refused item. Then add a vector |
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

## F. Other release checks

* [ ] Front notice date and version number (now 0.1); the single Status & Scope Note stays at the top (no repeated "not legal advice" elsewhere; **[LEGAL-REVIEW]** markers stay).
* [ ] Regenerate **diagrams** (`docs/diagrams/build_diagrams.py`); the old section 14 said the figures were illustrations with example names and values. Check that `fig-node.svg` shows the components in A, and that the lane and role-lock figures match the profile.
* [ ] Regenerate the PDFs at release with `python3 docs/build_pdfs.py` (last built 26 November 2026, after the whitepaper was shortened).
* [ ] Wording rules from the author: keep "CM interoperability"; say nothing about agents; no pricing or fee figures.
* [ ] Approved statement stays exact: "Passed Simulator & Verifier version X against specification version Y."
* [ ] Statutory references re-checked against `docs/sources/DPDP_Rules_2025_English_only.pdf` and the final Gazette text.
* [ ] The Board's interoperability standard: if published before release, the withdrawal clause applies.

* [ ] **Counts at release.** Re-count requirements, schemas, vectors and demo steps wherever they are quoted (the README and the system design quote 122 requirements, 32 schemas, 201 vectors, 23 demo steps as of 27 Nov 2026; B13).

## G. System design (`docs/SYSTEM-DESIGN.md`) written as released

### G1. Claims the design makes that are not true yet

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

### G2. Validation spikes (were section 17; read-only, none changes the repos)

Run these against the DX Node source before building. A fatal mismatch means the design or the whitepaper changes.

| # | Check | Decides |
|---|---|---|
| S1 | How does a receiving application get an async arrival today? Client API or console API only? | C5 / A7 |
| S2 | Can a sync responder call its own node's Client API for a nested call within the budget? | The relay pattern |
| S3 | Does L2 on a response touch JWS strings or unknown fields? Does `additionalProperties` block extra fields? | Whether signed records pass governance unchanged |
| S4 | Can the node host and verify Ed25519 or ES256 identity keys, and how are keys stored? | C11, C4 |
| S5 | How are system contracts (`CEF-EVENTS`) created and kept in step (`CefEvents.sync`)? Can the same mechanism take a profile? | Size of C3 |
| S6 | What does a failed async transfer look like after retries, and can it be resent? (Documented today: five attempts over about 43 minutes, then Failed.) | C6, FAN-003 |
| S7 | Do contract schemas allow versioned ids and the frozen-terms rule with derived ids? | 6.6 |
| S8 | Measure a sync round-trip and async delivery on two local nodes | Timeouts and nesting |

### G3. Questions the old design left open (now stated as decided or moved to reviewers)

Decided in the text, so confirm each is right: token scope per principal and fiduciary (old Q1); processors declared in the registry (Q2); relay attestation on the receipt and delivery paths (Q5). Fiduciary CMS as a separate system behind the application (Q3) and registry onboarding evidence (Q7) are unresolved. Fate of REST `/dpdp/v1`, `openapi/` and `simulator/parties/ref` (Q8, B16) and the home for spec, profile, node and governance (Q9, D5) are unresolved. Still listed for reviewers in section 13: expiry semantics, nominee state, access scope, grievance codes, retry horizon, registry operator. Whether rights records come before or after the rest (old Q14) is an implementation-order choice, see H5.

### G4. Review gate (was section 18): conditions before any change is made

1. Section 1 decisions agreed. The reviewer questions were removed from the system design; carry any still open into the specification.
2. Spikes S1 to S8 show no fatal mismatch (especially S1, S3, S5).
3. The service catalogue (6.7) and role lock (6.5) accepted as the weave point.
4. The fiduciary-and-processor slice judged worth building on its own.
5. A neutrality plan exists (section D), even if its home is undecided.
6. Legal review items logged, not blocking the reference deployment.

### G5. Suggested implementation order (was section 12; relative size, no dates)

| Phase | Content | Exit test |
|---|---|---|
| 0 | Agree both documents. Spikes. Draft the profile and the peer protocol. No code | Review gate passed |
| 1 | DX changes C1 to C5 and C7 with a static registry: DF and DP nodes, erasure leg, signed acks, chained receipts, the data leg (sync and async) | Processor-down, legal-hold and role-lock negative scenarios pass on real nodes |
| 2 | CM nodes and handle resolution: consent request, decision, delivery, withdrawal with relay attestation; C6 and C8 to C12 | Full consent-to-erasure run; add a CM with no fiduciary change |
| 3 | Attest the return paths; second fiduciary; renewal and rights records; Simulator on real nodes; trace comparison | Same scenario, simulated and real, equivalent traces |
| 4 | Hardening (C13), peer protocol document and second implementation, spec rewrite, traceability rebuilt | Independent review; conformance report |

Figure `fig-phases.svg` still shows this order and is referenced by neither document.

## H. Release blockers and repository hygiene

- [ ] **Maintainer contact.** `README.md` still says "Add a contact address here before publishing: TODO maintainer". Add a real contact for private security and legal reports.
- [ ] **`CODE_OF_CONDUCT.md`** (`CONTRIBUTING.md` says it is still to be added) and **`CHANGELOG.md`**.
- [ ] **Legal review** of everything tagged `[LEGAL-REVIEW]` in `spec/`, `README.md` and `docs/`: Rule 4, s.2(i)/(j)/(k), First Schedule Part B, seven-year retention, erasure periods, the 13 November 2026 and 13 May 2027 dates, legal-hold codes (`IN_SARFAIS_HOSPITALITY_REG` has no known basis: verify or remove). Decide who owns it.
- [ ] **Permanent spec URL and GitHub org**, so the schema `$id` host can replace the placeholder `spec.dpdp-interop.example`. Decide when to push and tag (suggestion: push as a labelled draft, tag after review).
- [ ] **Push to GitHub and get CI green** (the workflow has never run). Add `rfc3339-validator` and `rfc3987` so `format` checks are enforced.
- [ ] **Run `openapi/` through a real OpenAPI validator** and add it to CI.
- [ ] **Re-run the four-node reference** (`reference/run-demo.sh`; run `reference/preflight.py` first), and re-run `simulator/run.py --all`, `conformance/run.py` and `tools/validate.py` before publishing.
- [ ] **Third-party material.** Confirm the DPDP Rules and Act PDFs in `docs/sources/` (both Gazette texts) may be redistributed, or remove them.
- [ ] **Licence follow-ups.** Decide on SPDX headers; confirm the scope of "documentation" under CC-BY-4.0 (`AA-lessons.md`, `CM-REGISTRATION-NOTES.md`, `README.md`, `CONTRIBUTING.md`, `docs/`); decide the licence of the videos and captions.
- [ ] **Videos.** Rebuild the intro and mock-up videos (title, tagline, content-blind wording and notice changes are in the sources, not in the MP4s). Undecided: whether to keep, soften or drop the on-screen "the federated model is our proposal, not mandated by the Act or Rules" disclosure.
- [ ] **`tsi-dpdp-cms` alignment claims.** The earlier code review was a keyword search only (commit 959eb54). Re-run it before any public claim about conformance. README's "Partial" is a traceability reading, not a conformance result.
- [ ] **Traceability.** Update `tools/traceability.json` `test` fields to cite demo steps that already assert behaviour (SEC-002, SEC-003, DIR-005, FAN-003, RCP-003, BLD-001); regenerate `spec/TRACEABILITY.md`.
- [ ] **Published posts.** Decide which corrections to apply to the three published Substack posts (the correction notes were removed from the tree; see git history, `prep/POST-CORRECTIONS.md`), and add the repo link and date.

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
