# Gap register: what the whitepaper and system design claim that is not yet true

> **Status: working register.** Created 2026-11-25. The whitepaper (`WHITEPAPER-DRAFT.md`) and the system design (`SYSTEM-DESIGN.md`, section H) are now written as the **release text**: it describes the network, DX Node, the specification and the tools as complete. This file holds everything the old draft said about what is missing, and every release claim that does not yet match the repository or DX Node. Work through it, tick each line, and cross-check the whitepaper against the result before release.
>
> Sources for the DX Node items: `DX-NODE-POC-ANALYSIS.md`, `DX-NODE-INTEROP-DESIGN.md` (E1 to E14, D1 to D6), `SYSTEM-DESIGN.md`. DX Node facts were taken from its v0.3.0 documentation, **not its source**; every DX Node line below must be checked against the code. Statutory points are **[LEGAL-REVIEW]**.

## How to use this register

1. Each row names the whitepaper section that makes the claim, the claim, what is true today, and what closes the gap.
2. When a gap closes, tick it and note the evidence (commit, test, demo run).
3. Before release, re-read the whitepaper section by section against the ticked rows. Anything unticked is either fixed, or the whitepaper wording is softened and the change noted here.
4. If a claim cannot be made true, edit the whitepaper, not the register.

## A. DX Node (separate repository, `tsi-dx-node`)

Whitepaper section 5 says DX Node provides all of the following.

| # | Whitepaper claim (section 5, 4.5 to 4.8) | State today (v0.3.0 docs) | To close | Ref |
|---|---|---|---|---|
| A1 | A **registry client** turns verified registry entries into trusted partners, with status re-checked when a request arrives (4.6) | Trust is bilateral: invite and accept, one pair at a time | Build E1: verify snapshot, cache, derive partners, re-check status at call time | E1 |
| A2 | A **role and role lock**, immutable, enforced at four points; a CM node cannot create, host or accept a data contract; CM contracts carry a no-PII guard (4.5) | No role concept | Build E2. Negative tests for all four points | E2 |
| A3 | A **profile loader** creates service channels and derives allowed callers from role and relationship; versioned services (4.6) | Contracts and invitations are manual; terms freeze at first invitation | Build E3 | E3 |
| A4 | An **artefact layer** signs and verifies JWS (JCS, EdDSA, ES256, RS256 refused) with keys held by the node (4.8, 5) | Node signs the transport only; CEF documents are plain JSON | Build E4. Must pass `conformance/` vectors in Java too (JCS, ES256, float cases) | E4, R11 |
| A5 | Node identity keys of the artefact families (Ed25519 or ES256) published in the registry | RSA or ECDSA identity keys | Build E6, or document the mapping | E6 |
| A6 | **Reliable async** with configurable retry, and **receiver-side de-duplication** (4.7, 5) | Retry exists on async, but not configurable; duplicate suppression needs checking on the receiver | Build E5 | E5 |
| A7 | Applications **receive async arrivals** by push (5) | The receiver polls the console API | Build the arrival callback | E5/E3 |
| A8 | A **response schema** for sync calls (5) | Responses are anonymised, not schema-checked | Build E11 | E11 |
| A9 | **Per-service fault isolation** (circuit breaker per partner and service) (5) | One breaker per partner | Build E7 | E7 |
| A10 | **Deadline and trace propagation** across nested calls (5) | Not present | Build E9 | E9 |
| A11 | **Authentication on the hop to the application** (5) | Not present (to confirm in source) | Build and document | |
| A12 | **Audit export** in the Simulator's trace format, with a test-mode banner and synthetic-keys-only flag (5, 7.1) | Audit and transfer logs exist; no export format | Build E10 | E10 |
| A13 | **mTLS** at the connector and **encrypted identity keys at rest** (5, SEC-001) | Both on DX Node's own planned list; keys are PEM in the database | Build E12 | E12 |
| A14 | The **`DPDP-ARTEFACTS`** contract carries the spec's JWS unchanged; **CEF-EVENTS** stays for partners not on the spec, with a CEF-to-spec mapping (5) | CEF `principal_id` is unmasked and the document is unsigned; `deadline_at` is required on erasure | Write the contract; E13 (`principal_id` to `subject_token`, bridge); decide `deadline_at` handling | E13 |
| A15 | The subject reference on the data leg is **opaque**, never the handle (4.3) | CEF carries a plain business id | Enforce in the data-leg contract and test | D6 |
| A16 | DX Node is released with a named **version** that contains A1 to A15 | v0.3.0 | Tag the release; update section 5 and 6 and the front notice | |
| A17 | **Idempotency by business identifier** in handlers (11) | Node does not track `event_id`; the application must | Profile rule plus tests | |
| A18 | **Limits** that matter to multi-node operation (one process per database, per-process ordering and breaker state, no streaming, whole async package in memory) | Present | Decide whether to fix or to document in the node README. Not stated in the whitepaper. | R12 |

**Check first against the source:** CEF behaviour, participant sync, signature scheme, how arrivals reach an application, whether signed records pass L1 and L2 unchanged, whether the node can hold Ed25519 and ES256 keys, whether the system-contract mechanism can take a profile, and what a failed async transfer looks like (the "phase 0" read-only checks the old section 8 described).

## B. Specification and repository

| # | Whitepaper claim | State today | To close |
|---|---|---|---|
| B1 | The specification defines the **data leg** (`DL-001` to `DL-006`), **roles** (`ROL`) and the **registry** (`REG`) as numbered requirements (2.5, 4.3, 4.5, 4.6) | Spec v0.1 is a REST protocol between CMs with 48 requirements. No DL, ROL or REG. `BLD-003` still says real data moves out of band | Write the parts; reconcile `BLD-003`; rebuild `requirements.json` and `TRACEABILITY.md` |
| B2 | A **profile** (service catalogue, role packs, registry entry schema, data-contract template) is published (2.3, 4.6) | Does not exist (`openapi/` is the REST description) | Draft `profile/`; decide its home (this repo, CC-BY, is the working assumption) |
| B3 | The **node-to-node protocol** is published as a document with test vectors (5, 9) | Only in DX Node's architecture doc | Write it (E14); add vectors |
| B4 | Flows use the **request, acknowledge, callback** pattern with no callback URLs in payloads (4.1, 4.7) | Spec 05 still uses `callback_url` | Rewrite spec 05 |
| B5 | **Relay attestation** also covers the receipt return path and the consent delivery path (4.1, 4.2, 7.4) | Only the erasure directive is attested | Specify, add vectors |
| B6 | **Direct consent** (a principal with no handle): the fiduciary mints the subject id and the same erasure path applies (4.3) | Not specified; how the fiduciary evidences such consent is undecided | Decide and specify |
| B7 | **SEC-001 TLS and mTLS** is tested in the suite (7.4) | Not exercised; the demo uses plain HTTP | Add a transport scenario |
| B8 | **SIG-004 clock skew** and **stale timestamp** scenarios (7.4) | Expiry exists; skew and stale are new | Add vectors |
| B9 | **SIG-005 retired key stays published** scenario (7.4) | Not covered | Add vector |
| B10 | **Revoked CM** rejected at request time (7.4) | Suspended and unregistered are tested; revoked is not | Add to demo and vectors |
| B11 | **Pull mode** live check; **retry timing** check (7.4) | Examples only; timing not asserted | Add scenarios |
| B12 | **Two fiduciaries on one principal** (7.4, 10) | Argued on paper, not shown | Add demo step and scenario |
| B13 | The repo counts in the old section 6 and 14 (48 requirements, 15 schemas, 24 vectors) | Stale once B1 lands | Re-count at release. The whitepaper no longer states numbers |
| B14 | **CI** runs the checks on GitHub (6) | Workflow written, never run | Run it; fix |
| B15 | The existing checks (`conformance/run.py`, `tools/validate.py`, `demo/run_demo.py`) pass | **Not run for the whitepaper** | Run all three and record the result |
| B16 | `demo/` and `openapi/` fate once the profile is agreed (old open question 9) | Undecided. The whitepaper says the demo supplies role-application logic | Decide; update section 6 |
| B17 | **Traceability** coverage: the old table showed many requirements with no test, schema-only, or demo-only (CM-A 2 untested, CM-B 4, fiduciary 4, shared 7; 3 processor requirements) | Still the case | Close, then regenerate the table if it is shown again |

## C. Scenario Builder and Simulator & Verifier

| # | Whitepaper claim | State today | To close |
|---|---|---|---|
| C1 | The **Scenario Builder** exists: drag, wire, edit data, inject faults, press Play; every arrow is a real signed message; "what does each party hold" view (7.1) | Mock-up videos and `SIMULATOR-FUNCTIONAL-SPEC.md` only. Not built | Build to the functional spec |
| C2 | The **Simulator & Verifier** exists in simulator and verifier mode and produces the report of 7.5 (one line per requirement) | Not built. `conformance/verify.py` is offline and artefact-level only | Build; point the same checks at a live system |
| C3 | **One scenario runs on simulated actors and on real nodes** and the traces are compared (7.1, Figure 10) | Needs C1, C2 and A12 | Build trace ingestion |
| C4 | The scenario catalogue of 7.4 is implemented, including **ROL** negative scenarios, **DL** scenarios and the async consent-decision scenario | Only the rows that were marked "Exists" in the old catalogue run today | Implement each row; tick per row |
| C5 | The tools **refuse to start without a test trust root** and cannot be pointed at real principals (7.2) | Not built | Implement |
| C6 | **CMS products** are tested as the fiduciary role, with a published list of which fiduciary requirements a CMS can meet alone (7.3) | List not written | Write it |
| C7 | The **location** of the tools in the repository is not named in the whitepaper | | Add the path when it exists |

## D. Governance and neutrality

| # | Whitepaper claim (9) | State today | To close |
|---|---|---|---|
| D1 | A **contribution policy with maintainers from more than one organisation** | One organisation | Recruit; publish policy (DCO) |
| D2 | A **second implementation** of the node protocol | None | Python reference actors speaking the peer protocol, or a third-party node |
| D3 | A **naming rule** separating the product (TSI DX Node) from the profile | Not written | Write it |
| D4 | A **registry operator** separate from the code owner, or a plain statement of who signs | Undecided. For the release: who signs the snapshot (old open question 1) | Decide and state |
| D5 | The **home** for code, specification and governance | Undecided | Decide; the whitepaper says it is announced with the release |
| D6 | **Independent review** before any claim beyond a reference deployment | None | Commission |

## E. Specification gaps removed from the whitepaper (old sections 6, 10, 14)

These were listed as "parked" or "remaining weakness". The whitepaper no longer lists them. Fix each, then confirm no release sentence contradicts it.

1. **CM exit or failure.** Export, key retention and handle rebinding are not specified. **Highest priority.** The release text says only that the record is an offline-verifiable bundle and that keys stay published under SIG-005.
2. **Retention and legal weight** of a relay attestation are not defined. **[LEGAL-REVIEW]**
3. **Moving a principal between CMs** is not specified.
4. **A failed dispatch produces no signed proof**; only the sender's own record exists.
5. **Direct consent evidence** (also B6).
6. **Questions raised by the Rules:** must refusals and data sharing also be recorded (Part B item 3); machine-readable copy of the record to the principal (Part B item 4); should the registry track Board approval of a change of control (Part B item 13).
7. **Grievance, correction, nominee, renewal and access flows** (`PENDING-LOG.md` section I, `SYSTEM-DESIGN.md` 4.7). Rule 14(3) applies a grievance system to CMs, so the old critic row "the Rules give CMs no duty on grievances" was dropped from the whitepaper. The spec has no grievance flow yet.
8. **Critic rows:** "the value of the CM must be shown against a no-CM baseline"; "a scenario for a person with two CMs is needed"; "who operates the registry will be pressed".
9. **Cost and funding.** Who funds the registry, the CMs and the nodes, and how a lapse must never strand a principal's records. Qualitative only; **no pricing or fee figures anywhere in the whitepaper or spec** (decision recorded in `PENDING-LOG.md` H).

## F. Text removed from the whitepaper, kept here for reference

* The old front notice ("Draft for internal review. Not for circulation") and the three-tier **status of the work** block (built, exists, proposed-not-built; "No change has been made to the specification or to DX Node").
* The old section 5 paragraph **"What it lacks, and what must change"** (records plain JSON not signed, latest-state not hash-chained, plain customer identifier, required erasure deadline, bilateral trust) and the bulleted list of proposed changes. Now A1 to A15 above.
* The old **section 6 "The gap"** and the role-by-test-status table. Now B17.
* The old **section 8 roadmap** (phase 0 read-only checks, go or no-go test, Figure 11 `fig-phases.svg`). The figure file is kept but no longer referenced; **section 8 is now "Adopting the network"**.
* The old **"Gaps parked for later"** list and critics' "Remaining weakness" column. Now section E.
* The old **risks** "Rewriting the specification is large" and "One maintainer cannot keep pace". Now B1 and D1.
* The old **section 14** statements that nothing was built or tested, DX Node facts came from documentation only, and the demo and suite were not run. Now the header note, A, B15.

## G. Other release checks

* [ ] Front notice date and version number (now 0.1); the legal disclaimer stays (not legal advice; **[LEGAL-REVIEW]** markers stay).
* [ ] Regenerate **diagrams** (`prep/diagrams/build_diagrams.py`); the old section 14 said the figures were illustrations with example names and values. Check that `fig-node.svg` shows the components in A, and that the lane and role-lock figures match the profile.
* [ ] Regenerate `WHITEPAPER-DRAFT.pdf`. Consider renaming the file (the "DRAFT" in the name) at release; links in `NOTES.md` and `PENDING-LOG.md` would follow.
* [ ] Wording rules from the author: keep "CM interoperability"; say nothing about agents; no pricing or fee figures.
* [ ] Approved statement stays exact: "Passed Simulator & Verifier version X against specification version Y."
* [ ] Statutory references re-checked against `prep/DPDP_Rules_2025_English_only.pdf` and the final Gazette text.
* [ ] The Board's interoperability standard: if published before release, the withdrawal clause applies.

## H. System design (`SYSTEM-DESIGN.md`) written as released

`SYSTEM-DESIGN.md` is now release text like the whitepaper. Everything it removed is recorded here. Its DX Node capabilities C1 to C16 are the same work as A1 to A18 above; the table below only adds what is specific to the design.

### H1. Claims the design makes that are not true yet

| # | Design claim | State today | To close |
|---|---|---|---|
| H1.1 | Section 4.5: `DL-001` to `DL-007` exist, and `BLD-003` is replaced | Not in the spec | B1 |
| H1.2 | Section 4.7: `RGT-001` to `RGT-007`: renewal flow, `acted_by`, access, correction directive (`type: CORRECTION`), grievance and nomination records, signed receipts per hop, rights records in the offline bundle, `RetentionPolicyExpiry` as an erasure trigger | Partly: `UPDATED`, `EXPIRED`, `supersedes` exist. Rest not covered | Specify, schema, vectors, scenarios (also E7) |
| H1.3 | Section 4.4: direct consent produces a **fiduciary-issued consent record** (issuer role DF) in the signed format | Not designed | B6 |
| H1.4 | Section 4.3: relay attestations on the receipt return path and the consent-delivery path | Only the erasure directive | B5 |
| H1.5 | Section 6.7: every service in the catalogue, including `relay.rights.*`, `proc.correction.directive` and `*.request.status` | Catalogue is a sketch | Write the profile (B2) |
| H1.6 | Section 6.4: snapshot fields (`valid_until`, sequence number), registry entry fields (`profile_versions[]`, declared processors), `/.well-known/dpdp-cm` replaced by the registry entry | Spec DIR-006 snapshot has `iss`, `iat`, `entries[]` only | Update DIR-006 and the schema |
| H1.7 | Section 6.10: `ERR_ROLE_NOT_PERMITTED` and the HTTP-status-to-error mapping table | Code not in spec 08; table not written | Add code; write table |
| H1.8 | Section 6.6: contract ids are name-based UUIDs of `profile_version + service + owner node_id`; reconcile loop; relationship rules | Design only | Build (A3) and test |
| H1.9 | Section 6.3: message envelope (`dpdp`, `service`, `message_id`, `correlation_id`, `artefacts`, `body`) and data message (`dpdp_ref`, `payload`) | No schema | Add to `schemas/` |
| H1.10 | Section 4.6: "CM holds 0 personal fields" assertion in tests | Not written | Add to conformance |
| H1.11 | Section 7: reference deployment (registry service, 3 CM nodes, 1 to 2 DF nodes, 2 DP nodes, Observer, one database per node) | `demo/` is one machine, REST, no nodes | Build |
| H1.12 | Section 9: negative scenarios (CM creates a data contract; fiduciary calls CM-A; processor calls a CM; role not in registry; suspended CM; expired snapshot; off-profile schema on a CM contract) | Not built | C4 (section C above) |
| H1.13 | Section 6.13: test mode as a node setting: synthetic keys only, banner, refusal to start with a production-flagged registry | Not built | A12 |
| H1.14 | Section 6.11: whether a fiduciary may hold the handle beyond what the CM channel delivered | Marked "confirm" in the old text | Confirm and state |
| H1.15 | Section 5: notice hash verified by CM-A (old reference "NOTES C.8") | Open item | Specify |
| H1.16 | Section 6.12: multi-signer registry and a revocation channel faster than the snapshot; KMS hook for keys | Not built (also in the whitepaper's risks table as "later") | Build, or soften both documents |
| H1.17 | Section 17: CM lapse or migration (J10) | Not specified | E1, E3 |

### H2. Validation spikes (were section 17; read-only, none changes the repos)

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

### H3. Questions the old design left open (now stated as decided or moved to reviewers)

Decided in the text, so confirm each is right: token scope per principal and fiduciary (old Q1); processors declared in the registry (Q2); relay attestation on the receipt and delivery paths (Q5). Fiduciary CMS as a separate system behind the application (Q3) and registry onboarding evidence (Q7) are unresolved. Fate of REST `/dpdp/v1`, `openapi/` and `demo/ref` (Q8, B16) and the home for spec, profile, node and governance (Q9, D5) are unresolved. Still listed for reviewers in section 13: expiry semantics, nominee state, access scope, grievance codes, retry horizon, registry operator. Whether rights records come before or after the rest (old Q14) is an implementation-order choice, see H5.

### H4. Review gate (was section 18): conditions before any change is made

1. Section 1 decisions agreed and section 13 questions answered or deferred.
2. Spikes S1 to S8 show no fatal mismatch (especially S1, S3, S5).
3. The service catalogue (6.7) and role lock (6.5) accepted as the weave point.
4. The fiduciary-and-processor slice judged worth building on its own.
5. A neutrality plan exists (section D), even if its home is undecided.
6. Legal review items logged, not blocking the reference deployment.

Also: do not change `spec/`, `schemas/`, `openapi/`, `demo/`, `conformance/` or `tsi-dx-node` until the whitepaper and system design are agreed.

### H5. Suggested implementation order (was section 12; relative size, no dates)

| Phase | Content | Exit test |
|---|---|---|
| 0 | Agree both documents. Spikes. Draft the profile and the peer protocol. No code | Review gate passed |
| 1 | DX changes C1 to C5 and C7 with a static registry: DF and DP nodes, erasure leg, signed acks, chained receipts, the data leg (sync and async) | Processor-down, legal-hold and role-lock negative scenarios pass on real nodes |
| 2 | CM nodes and handle resolution: consent request, decision, delivery, withdrawal with relay attestation; C6 and C8 to C12 | Full consent-to-erasure run; add a CM with no fiduciary change |
| 3 | Attest the return paths; second fiduciary; renewal and rights records; Simulator on real nodes; trace comparison | Same scenario, simulated and real, equivalent traces |
| 4 | Hardening (C13), peer protocol document and second implementation, spec rewrite, traceability rebuilt | Independent review; conformance report |

Figure `fig-phases.svg` still shows this order and is referenced by neither document.

### H6. Other text removed from the design

* The "Status: draft for review" notice, decision **D9** ("design first; no code or spec change until agreed"), and the "Source" column of the decisions table.
* "Today" notes: no push to applications (C5), async retry of five attempts over about 43 minutes (C6), responder hop relying on network placement (C10), one breaker per partner (C8).
* Old risks: async has no push (R2), short retry window (R3), token scope undefined (R7), direct-consent artefact missing (R8), spec rewrite is large (R10).
* Parked items: placement of spec, profile, node and governance; direct-consent artefact detail; CM lapse and migration; sector-specific CMs; multi-signer registry; faster revocation channel. The consent gate is kept in the design as a **scope limit** (the node never judges consent), not as a parked feature; the data envelope no longer says a gate could attach later.
