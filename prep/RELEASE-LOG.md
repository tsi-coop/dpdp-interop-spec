# Gaps fixed (release log)

> **What this is.** The record of gaps that were closed, with the evidence. The open items are in [`RELEASE-PLAN.md`](RELEASE-PLAN.md). A gap is closed when its schema, requirement ids, valid and invalid conformance vectors and a demo or simulator run exist (the working rule in `RELEASE-PLAN.md`). Where a row closed with a part left over, the evidence is here and the leftover is a line in `RELEASE-PLAN.md`.
>
> Written 27 November 2026 from the register as it stood on 26 November 2026. **Reference keys.** **WP** = `docs/WHITEPAPER.md`, **SD** = `docs/SYSTEM-DESIGN.md`, **SV** = `docs/SIMULATOR-VERIFIER-SPEC.md`. Verified 27 November 2026: `conformance/run.py` (Core and all five packs pass), `tools/validate.py` and `simulator/run.py --all` pass; the simulator ran all 43 scenarios to PASS.

## Protocol gaps

| Id | Tier | Gap | Related; what closed it |
|---|---|---|---|
| DG1 | Core | **Withdrawal at the fiduciary's own portal** (consent granted through a CM, withdrawn directly at the fiduciary). **High priority** | E 1a; SD J5 WFD-001 to WFD-006; `POST /withdrawal/request` (fiduciary to CM-B to CM-A); `withdrawal-request.schema.json`; WITHDRAWN event records `initiated_via` and `requested_at`; a fourth relay hop `WITHDRAWAL_REQUEST`; receipts report `processing_stopped_at`, `withdrawal_requested_at`, `directive_received_at`. Thirteen vectors and a demo step (stop first, CM-A signs, four hops attested, double withdrawal is a no-op, a widening request is refused). **Two deviations from SD 4.8, to reconcile in the design text:** CM-B answers after CM-A accepts (not `PENDING` at once), so the failure statement rides the same response; and there is no `CM_RECORD_PENDING` receipt, because a receipt is keyed by the directive's `erasure_request_id`, which exists only after CM-A records the withdrawal. |
| DG2 | Core (expiry); `lifecycle/1` (renewal) | **Renewal, re-consent and expiry** | G1.2; I EXP-001 to EXP-004. CM-A signs `EXPIRED` no earlier than `exp` (less skew) and delivers it with `POST /consent/event` (`event-delivery.schema.json`, new relay hop `LIFECYCLE_EVENT`). The fiduciary must stop at `exp` whether or not it is told, because `exp` is in the PCA it holds (EXP-002, verifiable from `processing_stopped_at`). Erasure after expiry is the fiduciary's decision under its retention policy: it needs no directive, mints its own `erasure_request_id`, and its receipt carries trigger `EXPIRY` bound to the EXPIRED event by hash (EXP-003); CM-A accepts such a receipt only against its own event (EXP-004). **Decided:** the protocol sets no grace period and does not say whether to erase [LEGAL-REVIEW]; a fiduciary that stops and keeps the data is a valid outcome (`expiry-stop-only`). **Also changed:** SIG-004 now evaluates `exp` for a terminal record (last event WITHDRAWN or EXPIRED) at its last pre-expiry event, so the audit record of a finished consent stays verifiable; a live chain is still checked at the current time. **Renewal (26 Nov 2026, `lifecycle/1`):** LCY-001 to LCY-004. A renewal is a new PCA that supersedes the old with a later `exp` and identical terms, requested with `renews`; the old chain ends in `UPDATED` naming it; the fiduciary continues under the new artefact with no erasure. A bad `renews` is treated like an unknown handle (SEC-003). Vectors and a demo. |
| DG3 | `rights-grievance/1` | **Correction** | G1.2; I RGT-004 in spec 13: a correction directive on the data leg (`correction-request.schema.json`, carries the basis reference and the new values), a signed processor acknowledgement (`correction-ack.schema.json`), and only a `CORRECTION` rights record to the CM. Vectors for the exchange; the demo sends a correction and verifies the ack. |
| DG4 | `rights-grievance/1` | **Access requests** | G1.2; I; E 6 RGT-005. **Decided (proposed, [LEGAL-REVIEW]):** the CM's audit bundle and principal export are the machine-readable copy of the CM's record (Part B item 4(b)); a fiduciary MAY serve a signed processor listing (`access-listing.schema.json`). |
| DG5 | `rights-grievance/1` | **Grievance** | G1.2; I; E 7 RGT-001 to RGT-003 and RGT-009: a metadata-only, signed rights record with chained status and legal moves, no free text, no deadline (the signed times are the 90-day evidence). `POST /rights/record`, hop `RIGHTS_RECORD`. Vectors and a demo (a grievance chain; a reopened record is refused). |
| DG6 | `representation/1` | **Nominee** | G1.2; I REP-001, REP-003 (`representation/1`): opaque `acted_by {role, ref}` on events, withdrawal requests and rights records; copied verbatim by CM-A. Vectors and a demo (a nominee withdraws). |
| DG7 | `lawful-basis/1` | **Direct consent** (principal with no handle) | B6; G1.3; E 5 LBS-001 to LBS-005 (`lawful-basis/1`): a fiduciary-issued direct consent artefact (`direct-consent-payload.schema.json`, `typ dpdp-direct+jwt`, `issuer_role DF`, no handle, no CM), a fiduciary-signed event chain, receipts bound to the fiduciary's own event, `FID_ID` subject scheme, and a bundle with `direct_consent_jws`. Vectors and a demo with no CM involved. |
| DG8 | Core (bundle, keys, registry status); `lifecycle/1` (live migration) | **CM exit, failure and migration** | E 1, E 3; G1.17; I CON-001 (`audit-bundle.schema.json`; the verifier checks every bundle against it, so a bundle without its key snapshot or export time fails), CON-002 (a RETIRED CM's keys are read from the registry's `jwks_uri`), CON-005 (`RETIRING`, `RETIRED`, `successor_cm_id`; a RETIRED entry routes to an ACTIVE or RETIRING successor, at most three hops, never from SUSPENDED or REVOKED). Fifteen peer vectors, three bundle vectors, schema examples, and a demo step. **Decided:** `REVOKED` with a Board-named successor is not followed in v0.1 (open, [LEGAL-REVIEW], see DG19). **Live migration (26 Nov 2026, `lifecycle/1`):** LCY-007 to LCY-010. `TRANSFERRED` event, chunked `POST /migration/transfer`, the successor verifies before import and returns a signed import attestation, the successor's events chain from `TRANSFERRED` under its own issuer, and it answers for the old handles. `bundle_sha256` is not in the event (it would be circular). Vectors and a demo (Tapti to Nidhi). |
| DG9 | Core | **Attesting the return paths; proof of a failed dispatch** | B5; E 4; G1.4 all three hops are attested (`hop`: CONSENT_DELIVERY, ERASURE_DIRECTIVE, RECEIPT_RETURN), RLY-004 and RLY-005 are in spec 6.5, `relay-attestation.schema.json` carries `outcome` and failure fields, the verifier checks hop binding and coverage, and the demo issues and verifies all three. Failed dispatch is demonstrated for the erasure directive only. |
| DG10 | `rights-grievance/1` (refusals); `fiduciary-sharing/1` (sharing) | **Refusals and sharing records** | E 6 REC-001 (CM-A keeps every denial notice and exports it), REC-002 (the principal export), REC-003 (sharing notices kept and exported). A refusal at the fiduciary is a `REFUSAL` rights record. Vectors for the export; demo. |
| DG11 | `fiduciary-sharing/1` | **Sharing between fiduciaries through a CM** (Part B item 1, Case 2: the principal routes consent so that the fiduciary holding her data, B2, sends it to the requesting fiduciary, B1) | Rules Part B items 1, 3; DG10 SHR-001 to SHR-005 (`fiduciary-sharing/1`): one PCA names the transferee (`data_fiduciary`) and the source (`share.source`); the source gets it through its own CM in a delivery form with no `request_id`; fiduciary-to-fiduciary messages are valid only under a live share artefact (SHR-002); the source's signed, metadata-only sharing notice goes to CM-A (`SHARE_NOTICE` hop). Vectors and a demo with a second fiduciary. |
| DG12 | Core | **Mandatory minimum retention versus erasure** (Rule 8(3), Rule 6(1)(e): personal data, traffic data and logs kept at least one year, including by the processor) | Rules 6, 8; HLD RET-001 to RET-003 in spec 6.2, `MIN_RETENTION_LOGS` in spec 08, `legalHold` shared definition, processor acks carry holds, the verifier checks that a processor's hold appears in the receipt (RET-002) and that the hold does not expire before completion (RET-001). **Decided:** the duty binds processors; an erasure that ends `PARTIAL_WITH_LEGAL_HOLD` for logs is a correct outcome. **Demo done (26 Nov 2026):** the fiduciary reports `TRAFFIC_LOGS` and the CRM reports `ACCESS_LOGS`, both `MIN_RETENTION_LOGS`; the receipt includes the processor's hold, and the offline verifier checks RET-001 and RET-002 on it. Erasure now ends `PARTIAL_WITH_LEGAL_HOLD` in every demo case, as spec 6.2 says it normally will. |
| DG13 | `lifecycle/1` | **Inactivity-based erasure** (Rule 8(1) to (2), Third Schedule) | Rule 8; DG2 LCY-005, LCY-006 (`lifecycle/1`): the fiduciary raises the erasure itself; receipt trigger `PURPOSE_SERVED` with `served_purposes` and an optional `inactivity_code`; CM-A records it and changes no consent state. Inactivity codes follow the three classes of the Third Schedule (illustrative). Vectors and a demo. The 48-hour warning stays the fiduciary's own. |
| DG14 | `lawful-basis/1` | **Processing without consent** (Act s.7, legitimate uses) | Act s.7 DL-008 (`lawful-basis/1`): `basis` `LAWFUL_BASIS` with a code, no artefact, no CM, no directive; a receiver without the pack answers `ERR_EXTENSION_UNSUPPORTED`. Vectors and a demo. |
| DG15 | `representation/1` | **Children and persons with a lawful guardian** (Rules 10 and 11; Act s.9) | Rules 10, 11 REP-002, REP-004: a guardian's `acted_by` carries `verification {method_code, verified_at, evidence_sha256}`; the evidence never enters a CM payload. Vectors and a demo (a guardian without verification is refused). |
| DG17 | `rights-grievance/1` | **Rights exercised directly at the fiduciary** (Rule 14(2); Act s.11 to 13) | Rule 14 RGT-006: an `ERASURE` rights record opens it; a request that ends a purpose is a withdrawal (6.6); otherwise the fiduciary erases and signs a receipt (trigger `PRINCIPAL_ERASURE_REQUEST`, `rights_record_id`), with no event and no directive. Vectors. |
| DG18 | Core (withdrawal link); `rights-grievance/1` (other links) | **What the notice and consent request must carry** (Rule 3) | Rule 3; DG1 the notice is now a structured document (`notice.schema.json`) that travels in the request as `notice.document`. It must carry `withdrawal_url`, an https link (Rule 3(c)(i)); `notice_sha256` is the SHA-256 of its RFC 8785 serialisation (NTC-001); CM-A verifies the hash and id (`ERR_NOTICE_HASH_MISMATCH`), shows the link, and copies `language` and `withdrawal_url` into the PCA (NTC-002). Before this, CM-A never saw the notice and never checked its hash. Eight peer vectors, schema examples, and demo negatives (a link swapped after hashing is refused). **Rest of the links (26 Nov 2026, `rights-grievance/1`):** RGT-008, `rights_url` and `complaint_url` in the notice and copied into the PCA. |

> **Trigger codes (settled 26 Nov 2026).** Core defines `WITHDRAWAL` for the directive (TRG-001) and `WITHDRAWAL` or `EXPIRY` for the receipt; `EXPIRY` is raised by the fiduciary itself after expiry and carries no directive (EXP-003). `PURPOSE_SERVED` belongs to `lifecycle/1` and `PRINCIPAL_ERASURE_REQUEST` to `rights-grievance/1`.

## Threat-model requirements (Core)

From [`docs/THREAT-MODEL.md`](../docs/THREAT-MODEL.md) section 7.

| Id | Tier | Gap | Related; what closed it |
|---|---|---|---|
| TM1 | Core | **Certificate binding (SEC-006)** | T1; SEC-001; B7; A13 SEC-006 in spec 07: exactly one `urn:dpdp:cm:<cm_id>` SAN, listed ACTIVE, and the sender's own artefact `iss` host equals the entry's domain. Six invalid peer vectors and one valid. |
| TM2 | Core | **Key compromise and revocation (SEC-004)** | T9; SIG-005; B9 SEC-004 in spec 07, `jwks.schema.json` (`dpdp_status`, `compromised_since`), SIG-005 amended. **Decided:** a compromised key stays listed; an artefact signed by it is accepted only if a relay attestation under another key places it before `compromised_since` (the artefact's own `iat` is not evidence). Two valid and two invalid vectors. |
| TM3 | Core | **Reserved `chain_head` slot (equivocation)** | T3; R5 `chainHead` in `common.schema.json`; optional `chain_head` on `erasure-request` and on the grant branch of `artefact-delivery` (EVT-002); verifier checks it against the chain; two invalid vectors; the demo sends it and the fiduciary checks it. **Decided:** placement is those two messages; the relay attestation and the receipt do not carry it. Equivocation detection stays out of v0.1 (spec 7.3). |
| TM4 | Core | **Metadata minimisation (SEC-005)** | T7 SEC-005 in spec 07. **Correction:** CM-B does see the handle while it resolves a request (DIR-001); the rule limits retention, not arrival. |
| TM5 | Core | **Failed-dispatch statement is Core (RLY-005)** | T4; DG9 RLY-005 is in spec 6.5 with a valid vector (`relay-dispatch-failed`), three invalid vectors and a demo step. Remaining work is the DG9 open item above. see DG9. |
| TM6 | Core | **Security-section text** | T3; all spec 07 rewritten: trust model, SEC-001 to SEC-006, what the protocol does not do (equivocation, metadata, deadlines, DoS, own systems). It cites CON-001, which is now in spec 3.5. |

## Extension-mechanism requirements (Core)

From [`docs/CORE-EXTENSION-SPLIT.md`](../docs/CORE-EXTENSION-SPLIT.md).

| Id | Tier | Gap | Related; what closed it |
|---|---|---|---|
| EX1 | Core | **Pack advertisement** | A1 to A3; B2 DIR-008, `extensions` in `cm-directory-entry.schema.json`, `extensionId` pattern. **Decided:** the registry snapshot does not carry it; it is read from the directory entry. |
| EX2 | Core | **Unsupported-extension rule** | Spec 08; R4 EXT-002, `ERR_EXTENSION_UNSUPPORTED` (501) in spec 08 and `error.schema.json`, `DPDP-Extension` header in openapi, demo step, vectors. |
| EX3 | Core | **Independent versioning** | README status note; openapi `/dpdp/v1` EXT-004: Core is `supported_spec_versions` and `/v1`; packs are `name/major`; minors add optional fields only; a sender must not send a field newer than the peer's listed minor (closed schemas make additive fields breaking otherwise). `v0.1` is draft maturity, `1.0` stays the Core wire version. |
| EX4 | Core | **Conformance claims by tier** | B1; B13; B17; C2; SV `tier` in `requirements.json` (`{pack:name/N}` tag; default core), Tier column in `TRACEABILITY.md`, `conformance/run.py` prints a result by tier. Packs now exist; `conformance/run.py` reports each tier. |
| EX5 | Core | **Core independence test** | C4; EX1, EX2 EXT-003 and a lint in `tools/extract_requirements.py` that fails when a Core requirement names a pack (`name/major`). The demo implements Core only and passes. |

## Approach review

| # | Finding | What closed it |
|---|---|---|
| R4 | No core and extension split: 14 protocol gaps at similar priority is too large for v0.1 | Core and five packs, decided and implemented: [`docs/CORE-EXTENSION-SPLIT.md`](../docs/CORE-EXTENSION-SPLIT.md), spec 10 to 14, schemas, verifier checks, vectors, demo and simulator scenarios. Extension mechanism EX1 to EX5 above |
| R3 | The Act text was never verified (official copies returned HTTP 403) | The Gazette text of the Act (11 Aug 2023) is in `docs/sources/DPDP_Act_2023_English.pdf`. Checked 27 Nov 2026: every point the repo takes from the Act was confirmed or corrected. Nine findings (AC1 to AC9) are open in `RELEASE-PLAN.md` section 2A. The legal readings themselves stay **[LEGAL-REVIEW]** |
| R5 | Security and threat model too thin | [`docs/THREAT-MODEL.md`](../docs/THREAT-MODEL.md); spec 07 rewritten (trust model, SEC-001 to SEC-006, what the protocol does not do); TM1 to TM6 above |

## Specification and repository

| # | What | What closed it |
|---|---|---|
| B1 (data leg) | The specification defines the data leg as numbered requirements (WP 2, SD 4.5) | DL-001 to DL-008 in the spec (DL-008 in `lawful-basis/1`). The role (ROL) and registry (REG) families are not in the spec and stay open in `RELEASE-PLAN.md` |
| B4 | Request, acknowledge, callback pattern with no callback URLs in payloads (WP 5.1, SD 6.7) | Resolved 26 Nov 2026 by documenting both bindings: the REST binding keeps `callback_url`, checked against the intermediary CM's domain (FLO-003); the node binding returns the decision on the channel. SD 6.7 maps every node service to its REST operation and SD 6.3.1 states the choice |
| B5 | Relay attestation covers the receipt return path and the consent-delivery path (DG9) | See DG9 |
| B6 | Direct consent for a principal with no handle (DG7) | See DG7 |
| B15 | The existing checks pass | Run on 27 Nov 2026: `conformance/run.py` (Core: 39 requirements exercised, all five packs pass), `tools/validate.py` (examples, signatures and hash chain) and `simulator/run.py --all` ("ALL STEPS PASSED") |

## Simulator & Verifier

| # | What | What closed it |
|---|---|---|
| C1 | Simulator mode: reference actors play the parties, step through a scenario, inspect messages, inject faults; every arrow is a real signed message; "what does each party hold" view (WP 7) | Built in `simulator/`: the real reference parties as local processes, 43 scenarios (`python3 simulator/run.py --all`, all PASS), a two-pane guided walk (narration pane with Next and Previous, flow pane showing the desk, the principal's phone or the Inspector), a Verify screen that checks every record the Consent Managers hold from the live state and explains each stage, a tamper test, and an Explore area (principal screen, party view, playground with fault injection, bundle verifier, coverage). Details: `simulator/README.md` |

## System design claims now true (from G1)

| # | Claim | What closed it |
|---|---|---|
| G1.1 | Section 4.5: `DL-001` to `DL-007` exist | In the spec (B1 above) |
| G1.2 | Section 4.7: renewal, `acted_by`, access, correction, grievance and nomination records, signed receipts per hop, rights records in the offline bundle, expiry as an erasure trigger | DG2 to DG6, DG13; spec 10 to 14 |
| G1.3 | Section 4.4: direct consent produces a fiduciary-issued consent record | DG7 |
| G1.4 | Section 4.3: relay attestations on the receipt return path and the consent-delivery path | DG9 |
| G1.15 | Section 5: notice hash verified by CM-A | DG18 (NTC-001, NTC-002, `ERR_NOTICE_HASH_MISMATCH`) |
| G1.17 | Section 17: CM lapse or migration | DG8 |

## Specification gaps from the earlier working log, and further gaps (E, I)

| # | What | What closed it |
|---|---|---|
| E1, E3, I (CM exit) | CM exit, failure, and moving a principal between CMs | DG8 |
| E1a | Withdrawal at the fiduciary's own portal | DG1 |
| E4 | A failed dispatch produces no signed proof | DG9 (RLY-005) |
| E5 | Direct consent evidence | DG7 |
| E6 | Refusals, sharing records, machine-readable copy | DG4, DG10 |
| E7, I (rights events) | Grievance, correction, nominee, renewal and access flows | DG2 to DG6 |
| I | Notice distribution so CM-A can verify `notice_sha256` | DG18 |
| I | UPDATED, EXPIRED and supersession flows have no demo steps or vectors | DG2: vectors and demo for expiry and renewal. Key-rotation overlap and `jti` replay vectors remain open in `RELEASE-PLAN.md` |
| I | SEC-001 mTLS entity binding | SEC-006 (TM1). The live transport scenario remains open |

## Reconciliation record (26 November 2026)

The whitepaper (WP), system design (SD), Simulator and Verifier specification (SV), READMEs, lessons and video source references were brought into line with what was built.

**Changed to match the built protocol.**
- **Structure.** The Core and the five extension packs, advertised in the directory entry and marked by `DPDP-Extension` (WP 1, 2; SD 0, 4.3). The REST and node bindings and the mapping table between them (SD 0, 6.7).
- **Requirement identifiers.** SD 4.7 to 4.11 rewritten with the built IDs: expiry EXP, renewal and move LCY, representation REP, lawful basis LBS and DL-008, rights RGT and REC, sharing SHR. The design's earlier RGT-001 to RGT-008, CON-003 and CON-004 no longer exist under those meanings.
- **Withdrawal at the fiduciary (SD 4.8).** CM-B answers after CM-A accepts, not at once; there is no `CM_RECORD_PENDING` receipt (a receipt is keyed by the directive's `erasure_request_id`), so the evidence is the signed request, the stop record and the failure statement; receipts report three times.
- **Sharing (SD 4.9).** `data_fiduciary` is the transferee and `share.source` the source; a delivery form with no `request_id` for the source; no fiduciary registry, so SHR-002 names the sender and receiver in the artefact; `fiduciary_role` on receipts.
- **Triggers and failure evidence (SD 4.10).** Core `WITHDRAWAL` and receipt-only `EXPIRY`; `PURPOSE_SERVED` and `PRINCIPAL_ERASURE_REQUEST` belong to packs; RLY-004 covers seven hops; RLY-005 reason codes and the statement returned in the failing response.
- **Notice (SD 4.3, WP 5.1).** A document that travels in the request, hashed over RFC 8785; Core carries the withdrawal link only; the rights and complaint links are RGT-008.
- **Exit (SD 4.11, WP 5.4).** Registry statuses `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED`; peers follow `successor_cm_id`; no registry rebinding of the handle; `bundle_sha256` only in the transfer.
- **Errors, security, conformance (SD 6.10, 6.12, 9).** The closed REST error set and how the node codes map; SEC-004 to SEC-006 and the equivocation statement; reports by tier.
- **Spec text.** `BLD-003` rewritten to agree with the data leg; front matter, conventions (2.3) and the table of contents cover the packs.
- **Counts and references.** README, demo README, SD, SV, lessons and the video source references quote current counts and demo step numbers.
- **Self-contained.** The whitepaper and the system design contain no hyperlinks, file paths or "see the other document" hand-offs, because they are read as PDFs. Where a pointer carried content, the content is now in the text: the DX Node capabilities and the simulator scenarios in the whitepaper; the lawful-basis, legal-hold and inactivity codes, the pack requirements (EXP, LCY, REP, LBS, RGT, REC) and Appendix A (24 base requirements) in the system design. Keep it so: do not add links or paths to either document.
- **Rebuilt.** `docs/WHITEPAPER.pdf` and `docs/SYSTEM-DESIGN.pdf`.

**Differences that remain on purpose.**
- The SD's node binding (envelope, lanes, role lock, registry entry with node and transport keys, DX Node capabilities) describes the design that is not built. The REST binding is what the demo and vectors exercise. Rows A1 to A18, C1 to C7 and D track the difference.
- ROL and REG are described in the SD and the WP and are not in `spec/` (B1).
- The WP claims about the role lock (a CM node refused when it tries to create a data contract) depend on DX Node (A2); the demo shows data-blindness by other checks.
- The diagrams (`docs/diagrams/`) show the Core flows and were not changed; they do not show the packs.
- Video narration and the rendered videos were not changed.
- Statutory points remain **[LEGAL-REVIEW]**. The Act itself was checked on 27 November 2026 (see below).

## Status after the extension packs (26 November 2026)

All five packs in `docs/CORE-EXTENSION-SPLIT.md` are specified (`spec/10` to `spec/14`), with schemas, verifier checks, vectors and demo scenarios, and the Core data leg (spec 3.6) is written. The four non-protocol rows (DG16, DG19, DG20, DG21) are proposals in `SCOPE-DECISIONS.md` awaiting a decision.

## Act check (27 November 2026)

The Act's text was read against every statutory point the repo takes from it. Confirmed: s.2(g), 2(i) to (k), 5(2), 6(7) to (9), 7, 8(6) to (8), 9, 13, 14, 16, 27 and the Schedule. Applied: the `PUBLIC_HEALTH` code for s.7(g) in spec 08, `conformance/peer.py`, `simulator/parties/ref/processor.py` and the system design; the Data Principal definition in spec 02; removal of the "not verified" notes. Conformance, validation and the demo pass after the change.

## Act findings closed (27 November 2026)

| # | Act | What closed it |
|---|---|---|
| AC2 | s.12(3) | RGT-006 reworded: the fiduciary erases unless retention is necessary for the specified purpose or for compliance with law. The receipt gains `retained_for_purpose` (data category and the purpose that needs it) and the status `PARTIAL_PURPOSE_RETAINED`, allowed only on a `PRINCIPAL_ERASURE_REQUEST` receipt and not with a legal hold or on a completed-in-full receipt (schema rules). The verifier checks that each retained purpose is granted in the artefact, lists that category, and that the consent is still live (RGT-006). One valid and two invalid vectors, one valid and four invalid schema examples. Not in the demo (DG17 leftover) |
| AC3 | s.11(1)(b) | `access-listing.schema.json` now lists the other Data Fiduciaries as well as the processors, each with its purposes and the categories of data. RGT-005 states the s.11(2) exception and that the summary of data in s.11(1)(a) is the fiduciary's own response. The demo fiduciary serves a signed listing built from what it actually sent (processors for an ordinary consent, the transferee for a shared one); demo step 17 verifies both. Valid example, five invalid examples. This also closes the DG4 leftover |
| AC1 | s.6(6) | Option B (author's decision, 27 Nov 2026): WFD-001 and ERQ-001 now say "without delay, within a reasonable time (Act s.6(6))" instead of "at once", in spec 06, the system design and the whitepaper. WFD-001 still forbids waiting for CM-A: the verifier checks `processing_stopped_at` is no later than `directive_received_at` (it used to compare with the request time). Vectors: `wfd-stopped-shortly-after-request` (valid) and `wfd-processing-stopped-after-directive` (invalid), replacing `wfd-processing-stopped-after-request`. Reopen as RV1 in `RELEASE-PLAN.md` if a reviewer prefers the stricter rule |

