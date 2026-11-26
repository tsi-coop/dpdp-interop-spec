# Gaps to close for v0.1 (release register)

> **Status: the single working list for v0.1.** The whitepaper and system design in `docs/` are written as release text: they describe the network, DX Node, the specification and the tools as complete. This file lists everything that must be done, in the spec, the Scenario Builder, DX Node, the repository and governance, so that the text is true. Tick a line with the evidence (commit, test, demo run).
>
> **Reference keys.** **WP** = `docs/WHITEPAPER.md` (narrative), **SD** = `docs/SYSTEM-DESIGN.md` (mechanism), **SV** = `docs/SIMULATOR-VERIFIER-SPEC.md`. A reference such as "SD 6.6" is the section that makes the claim.
>
> The DX Node items come from its v0.3.0 documentation, **not its source**; check each against the code. Statutory points are **[LEGAL-REVIEW]**.

## How to use this register

1. Each row names the section (WP or SD) that makes the claim, the claim, what is true today, and what closes the gap.
2. When a gap closes, tick it and note the evidence (commit, test, demo run).
3. Before release, re-read the whitepaper and the system design against the ticked rows. Anything unticked is either fixed, or the wording is softened and the change noted here.
4. If a claim cannot be made true, edit the document, not the register.
5. **Order of work.** Items tagged **[DESIGN-GAP DGn]** are flows or rules the design does not yet define. They are settled first (design, then spec text), after the current review and before any implementation. Everything else is implementation or release work, taken one item at a time once the design gaps are closed.

## Design gaps (settle first)

A **protocol gap** is a flow, message or rule the wire protocol does not define. These, and only these, go into the specification (messages, schemas, requirement ids, vectors, a Simulator scenario). A **non-protocol gap** is a legal, governance, process or scope question that the protocol does not need to carry. Those stay on this list as decisions to make or to record as out of scope. Tags in sections B, E, G and I point back here.

### Protocol gaps (specification work)

> **Whitepaper and system design status.** Reconciled with the specification on 26 November 2026 (see the reconciliation record at the end of this file). The protocol gaps below are implemented in `spec/`, `schemas/`, `openapi/`, `conformance/` and the demo, with open items on each row. The node binding in the system design (services, lanes, role lock, registry-derived channels, DX Node) is still ahead of the REST binding that is built; sections A, C and D track it.

> **Tiers.** Set by [`CORE-EXTENSION-SPLIT.md`](CORE-EXTENSION-SPLIT.md): **Core** is needed by every conforming implementation; the named packs are optional, advertised and versioned. **Work order: Core rows first** (DG1, DG8 core part, DG9, DG12, DG2 expiry, DG18 withdrawal link, TM1 to TM6 and EX1 to EX5 below), then packs one at a time.

| Id | Tier | Design gap | What is undecided | Related |
|---|---|---|---|---|
| DG1 | Core | **Withdrawal at the fiduciary's own portal** (consent granted through a CM, withdrawn directly at the fiduciary). **High priority** | Today only CM-A originates a withdrawal. Needed: a fiduciary-to-CM withdrawal request relayed CM-B to CM-A; CM-A stays the only issuer of the WITHDRAWN event; the fiduciary stops processing at once, without waiting for CM-A **[LEGAL-REVIEW]**; then the normal directive, erasure and receipt. Race at both ends, CM-A unreachable, principal authenticated only at the fiduciary | E 1a; SD J5 **Progress 26 Nov 2026 (spec 6.6, schemas, openapi, verifier, vectors, demo):** WFD-001 to WFD-006; `POST /withdrawal/request` (fiduciary to CM-B to CM-A); `withdrawal-request.schema.json`; WITHDRAWN event records `initiated_via` and `requested_at`; a fourth relay hop `WITHDRAWAL_REQUEST`; receipts report `processing_stopped_at`, `withdrawal_requested_at`, `directive_received_at`. Thirteen vectors and a demo step (stop first, CM-A signs, four hops attested, double withdrawal is a no-op, a widening request is refused). **Two deviations from SD 4.8, to reconcile in the design text:** CM-B answers after CM-A accepts (not `PENDING` at once), so the failure statement rides the same response; and there is no `CM_RECORD_PENDING` receipt, because a receipt is keyed by the directive's `erasure_request_id`, which exists only after CM-A records the withdrawal. **Still open:** a CM-A outage is not exercised in the demo; the link between a fiduciary's `iss` and its `fiduciary_id` rests on CM-B's authentication of its fiduciary (SEC-006 reserves `urn:dpdp:fid:`) and on the request holding the subject token, so a malicious CM-B could narrow its own fiduciary's consents (it can already drop erasure); principal authentication stays the fiduciary's own [LEGAL-REVIEW]. |
| DG2 | Core (expiry); `lifecycle/1` (renewal) | **Renewal, re-consent and expiry** | Flow for a new PCA with `supersedes` and `renews`; what `EXPIRED` means for processing and erasure (stop only, or erase unless held; grace period) **[LEGAL-REVIEW]**; `RetentionPolicyExpiry` as an erasure trigger; reminders sit outside the protocol | G1.2; I **Progress 26 Nov 2026 (expiry part: spec 4.4 and 6.7, schemas, openapi, verifier, vectors, demo):** EXP-001 to EXP-004. CM-A signs `EXPIRED` no earlier than `exp` (less skew) and delivers it with `POST /consent/event` (`event-delivery.schema.json`, new relay hop `LIFECYCLE_EVENT`). The fiduciary must stop at `exp` whether or not it is told, because `exp` is in the PCA it holds (EXP-002, verifiable from `processing_stopped_at`). Erasure after expiry is the fiduciary's decision under its retention policy: it needs no directive, mints its own `erasure_request_id`, and its receipt carries trigger `EXPIRY` bound to the EXPIRED event by hash (EXP-003); CM-A accepts such a receipt only against its own event (EXP-004). **Decided:** the protocol sets no grace period and does not say whether to erase [LEGAL-REVIEW]; a fiduciary that stops and keeps the data is a valid outcome (`expiry-stop-only`). **Also changed:** SIG-004 now evaluates `exp` for a terminal record (last event WITHDRAWN or EXPIRED) at its last pre-expiry event, so the audit record of a finished consent stays verifiable; a live chain is still checked at the current time. **Still open:** renewal and `renews` (`lifecycle/1`); EXP-004 has no vector because it needs CM-A state; the demo fiduciary schedules its stop with a timer, where a real one checks `exp` on every use. **Renewal (26 Nov 2026, `lifecycle/1`):** LCY-001 to LCY-004. A renewal is a new PCA that supersedes the old with a later `exp` and identical terms, requested with `renews`; the old chain ends in `UPDATED` naming it; the fiduciary continues under the new artefact with no erasure. A bad `renews` is treated like an unknown handle (SEC-003). Vectors and a demo. |
| DG3 | `rights-grievance/1` | **Correction** | A correction directive on the data leg (`type: CORRECTION` beside erasure), signed ack, metadata-only record to the CM | G1.2; I **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** RGT-004 in spec 13: a correction directive on the data leg (`correction-request.schema.json`, carries the basis reference and the new values), a signed processor acknowledgement (`correction-ack.schema.json`), and only a `CORRECTION` rights record to the CM. Vectors for the exchange; the demo sends a correction and verifies the ack. **Open:** the correction is not tied to a data contract field list; no receipt or retry rules for an unreachable processor. |
| DG4 | `rights-grievance/1` | **Access requests** | Whether the CM's offline bundle meets the machine-readable copy duty (Part B item 4); optional fiduciary service listing processors per artefact | G1.2; I; E 6 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** RGT-005. **Decided (proposed, [LEGAL-REVIEW]):** the CM's audit bundle and principal export are the machine-readable copy of the CM's record (Part B item 4(b)); a fiduciary MAY serve a signed processor listing (`access-listing.schema.json`). **Open:** the listing has a schema and examples but no vector or demo. |
| DG5 | `rights-grievance/1` | **Grievance** | Metadata-only record (artefact, category code, reference id, status), signed receipts per hop, chained status so the 90-day clock can be evidenced, category codes; free text stays in each party's portal. Rule 14(3) applies to CMs **[LEGAL-REVIEW]** | G1.2; I; E 7 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** RGT-001 to RGT-003 and RGT-009: a metadata-only, signed rights record with chained status and legal moves, no free text, no deadline (the signed times are the 90-day evidence). `POST /rights/record`, hop `RIGHTS_RECORD`. Vectors and a demo (a grievance chain; a reopened record is refused). **Open:** the CM-to-fiduciary direction (a grievance made at the CM) is specified but not exercised; `category_code` values are not enumerated in spec 08. |
| DG6 | `representation/1` | **Nominee** | Opaque `acted_by {role, ref}` on events and rights records; whether the CM holds any nomination state (Rule 14(4) points to the fiduciary) | G1.2; I **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** REP-001, REP-003 (`representation/1`): opaque `acted_by {role, ref}` on events, withdrawal requests and rights records; copied verbatim by CM-A. Vectors and a demo (a nominee withdraws). **Open:** whether CM-A holds any nomination state (Rule 14(4) points to the fiduciary) is left to the fiduciary and CM-A's terms. |
| DG7 | `lawful-basis/1` | **Direct consent** (principal with no handle) | How the fiduciary evidences it: a fiduciary-issued consent record (issuer role DF) in the signed format; same erasure path | B6; G1.3; E 5 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** LBS-001 to LBS-005 (`lawful-basis/1`): a fiduciary-issued direct consent artefact (`direct-consent-payload.schema.json`, `typ dpdp-direct+jwt`, `issuer_role DF`, no handle, no CM), a fiduciary-signed event chain, receipts bound to the fiduciary's own event, `FID_ID` subject scheme, and a bundle with `direct_consent_jws`. Vectors and a demo with no CM involved. |
| DG8 | Core (bundle, keys, registry status); `lifecycle/1` (live migration) | **CM exit, failure and migration** | Export, key and JWKS retention, handle rebinding, moving a principal between CMs, what a fiduciary does when the home CM goes away. Highest priority among the CM items | E 1, E 3; G1.17; I **Progress 26 Nov 2026 (Core part: spec 3.5, schemas, verifier, vectors, demo):** CON-001 (`audit-bundle.schema.json`; the verifier checks every bundle against it, so a bundle without its key snapshot or export time fails), CON-002 (a RETIRED CM's keys are read from the registry's `jwks_uri`), CON-005 (`RETIRING`, `RETIRED`, `successor_cm_id`; a RETIRED entry routes to an ACTIVE or RETIRING successor, at most three hops, never from SUSPENDED or REVOKED). Fifteen peer vectors, three bundle vectors, schema examples, and a demo step. **Decided:** `REVOKED` with a Board-named successor is not followed in v0.1 (open, [LEGAL-REVIEW], see DG19). **Still open (extension `lifecycle/1`):** live migration, `TRANSFERRED` event, import attestation, handle rebinding (CON-003, CON-004). **Not tested:** that the registry actually hosts the keys, and the retention period. **Live migration (26 Nov 2026, `lifecycle/1`):** LCY-007 to LCY-010. `TRANSFERRED` event, chunked `POST /migration/transfer`, the successor verifies before import and returns a signed import attestation, the successor's events chain from `TRANSFERRED` under its own issuer, and it answers for the old handles. `bundle_sha256` is not in the event (it would be circular). Vectors and a demo (Tapti to Nidhi). **Open:** a failed or partial transfer is not demonstrated. |
| DG9 | Core | **Attesting the return paths; proof of a failed dispatch** | Relay attestation on the receipt return path and the consent-delivery path; a signed proof when a dispatch fails. **Settled 26 Nov 2026 (SD 6.3.1, 6.7):** CM-B attests the consent-delivery and receipt return paths as well as the erasure directive (RLY-004). Specified ahead of the demo code: the reference CM and fiduciary apps do not yet issue or verify these attestations. | B5; E 4; G1.4 **Progress 26 Nov 2026 (spec, schema, verifier, vectors, demo):** all three hops are attested (`hop`: CONSENT_DELIVERY, ERASURE_DIRECTIVE, RECEIPT_RETURN), RLY-004 and RLY-005 are in spec 6.5, `relay-attestation.schema.json` carries `outcome` and failure fields, the verifier checks hop binding and coverage, and the demo issues and verifies all three. Failed dispatch is demonstrated for the erasure directive only. **Still open:** the failure statement on the consent-delivery and receipt-return responses (openapi, a vector and a demo step for each); `RECEIPT_RETURN` failure is coded in the demo CM-B but untested. |
| DG10 | `rights-grievance/1` (refusals); `fiduciary-sharing/1` (sharing) | **Refusals and sharing records** | Whether refusals and data sharing are also recorded by the CM (Part B item 3), and the machine-readable copy given to the principal (Part B item 4) **[LEGAL-REVIEW]** | E 6 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** REC-001 (CM-A keeps every denial notice and exports it), REC-002 (the principal export), REC-003 (sharing notices kept and exported). A refusal at the fiduciary is a `REFUSAL` rights record. Vectors for the export; demo. **Open:** the sharing-notice field of the export is not exercised. |
| DG11 | `fiduciary-sharing/1` | **Sharing between fiduciaries through a CM** (Part B item 1, Case 2: the principal routes consent so that the fiduciary holding her data, B2, sends it to the requesting fiduciary, B1) | The design covers fiduciary to processor only. Needed: the flow, the source and transferee fiduciary roles, the consent reference on a fiduciary-to-fiduciary leg, and the CM's record of the sharing (Part B item 3(c)) | Rules Part B items 1, 3; DG10 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** SHR-001 to SHR-005 (`fiduciary-sharing/1`): one PCA names the transferee (`data_fiduciary`) and the source (`share.source`); the source gets it through its own CM in a delivery form with no `request_id`; fiduciary-to-fiduciary messages are valid only under a live share artefact (SHR-002); the source's signed, metadata-only sharing notice goes to CM-A (`SHARE_NOTICE` hop). Vectors and a demo with a second fiduciary. **Open:** withdrawal reaching both fiduciaries (two directives, roles on receipts) is specified and has vectors but is not in the demo; the source's name travels in the request because there is no fiduciary registry. |
| DG12 | Core | **Mandatory minimum retention versus erasure** (Rule 8(3), Rule 6(1)(e): personal data, traffic data and logs kept at least one year, including by the processor) | How this appears in the erasure model: a standard legal-hold basis code, whether it binds processors, what the receipt reports, and how it sits with the seven-year CM record (Part B item 4(c)) **[LEGAL-REVIEW]** | Rules 6, 8; HLD **Progress 26 Nov 2026 (spec, schema, verifier, vectors):** RET-001 to RET-003 in spec 6.2, `MIN_RETENTION_LOGS` in spec 08, `legalHold` shared definition, processor acks carry holds, the verifier checks that a processor's hold appears in the receipt (RET-002) and that the hold does not expire before completion (RET-001). **Decided:** the duty binds processors; an erasure that ends `PARTIAL_WITH_LEGAL_HOLD` for logs is a correct outcome. **Demo done (26 Nov 2026):** the fiduciary reports `TRAFFIC_LOGS` and the CRM reports `ACCESS_LOGS`, both `MIN_RETENTION_LOGS`; the receipt includes the processor's hold, and the offline verifier checks RET-001 and RET-002 on it. Erasure now ends `PARTIAL_WITH_LEGAL_HOLD` in every demo case, as spec 6.2 says it normally will. **Still open:** the one-year minimum itself cannot be checked offline (needs the processing date); legal review of the basis code. |
| DG13 | `lifecycle/1` | **Inactivity-based erasure** (Rule 8(1) to (2), Third Schedule) | A third erasure trigger beside withdrawal and expiry. **Protocol part (small):** a trigger code on the erasure directive and its receipt. **Non-protocol part:** the 48-hour warning to the principal and the principal's contact resetting the clock, which are fiduciary-local | Rule 8; DG2 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** LCY-005, LCY-006 (`lifecycle/1`): the fiduciary raises the erasure itself; receipt trigger `PURPOSE_SERVED` with `served_purposes` and an optional `inactivity_code`; CM-A records it and changes no consent state. Inactivity codes follow the three classes of the Third Schedule (illustrative). Vectors and a demo. The 48-hour warning stays the fiduciary's own. |
| DG14 | `lawful-basis/1` | **Processing without consent** (Act s.7, legitimate uses; Act not verified, see note below) | The data leg requires a consent reference. Needed: a non-consent basis reference, and whether the erasure directive applies | Act s.7 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** DL-008 (`lawful-basis/1`): `basis` `LAWFUL_BASIS` with a code, no artefact, no CM, no directive; a receiver without the pack answers `ERR_EXTENSION_UNSUPPORTED`. Vectors and a demo. **Open:** the code list is illustrative and the Act's list of legitimate uses was not verified [LEGAL-REVIEW]. |
| DG15 | `representation/1` | **Children and persons with a lawful guardian** (Rules 10 and 11; Act s.9) | Verifiable parental or guardian consent. **Protocol part:** carrying the guardian evidence and recording a consent given on behalf of another person (overlaps DG6). **Non-protocol part:** verifying the guardian, which the Rules put on the fiduciary | Rules 10, 11 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** REP-002, REP-004: a guardian's `acted_by` carries `verification {method_code, verified_at, evidence_sha256}`; the evidence never enters a CM payload. Vectors and a demo (a guardian without verification is refused). **Open:** how the fiduciary verifies the guardian is outside the protocol; the Fourth Schedule exemptions for children are not modelled. |
| DG17 | `rights-grievance/1` | **Rights exercised directly at the fiduciary** (Rule 14(2); Act s.11 to 13, not verified) | A standalone erasure or correction request that is not a consent withdrawal, made at the fiduciary and not at a CM; what, if anything, reaches the CM (extends DG1, DG3, DG4) | Rule 14 **Progress 26 Nov 2026 (pack spec, schemas, verifier, vectors, demo):** RGT-006: an `ERASURE` rights record opens it; a request that ends a purpose is a withdrawal (6.6); otherwise the fiduciary erases and signs a receipt (trigger `PRINCIPAL_ERASURE_REQUEST`, `rights_record_id`), with no event and no directive. Vectors. **Open:** not in the demo. |
| DG18 | Core (withdrawal link); `rights-grievance/1` (other links) | **What the notice and consent request must carry** (Rule 3) | The notice must itemise the data and purposes, and give the link and the means to withdraw (as easy as giving consent), to exercise rights and to complain to the Board. The consent request has data categories and purposes, but no withdrawal, rights or complaint links. Multilingual notice (Eighth Schedule) | Rule 3; DG1 **Progress 26 Nov 2026 (Core part, the withdrawal link: spec 5.1 and 4.3, schemas, verifier, vectors, demo):** the notice is now a structured document (`notice.schema.json`) that travels in the request as `notice.document`. It must carry `withdrawal_url`, an https link (Rule 3(c)(i)); `notice_sha256` is the SHA-256 of its RFC 8785 serialisation (NTC-001); CM-A verifies the hash and id (`ERR_NOTICE_HASH_MISMATCH`), shows the link, and copies `language` and `withdrawal_url` into the PCA (NTC-002). Before this, CM-A never saw the notice and never checked its hash. Eight peer vectors, schema examples, and demo negatives (a link swapped after hashing is refused). **Still open (pack `rights-grievance/1`):** the rights and complaint links of Rule 3(c)(ii) and (iii), the multilingual notice (Eighth Schedule), and itemised data and purposes inside the notice. **Also:** the link is the fiduciary's own, but nothing ties its host to the fiduciary's identity. **Rest of the links (26 Nov 2026, `rights-grievance/1`):** RGT-008, `rights_url` and `complaint_url` in the notice and copied into the PCA. **Open:** the multilingual notice (Eighth Schedule), and itemised data and purposes inside the notice. |

> **Trigger codes (settled 26 Nov 2026).** Core defines `WITHDRAWAL` for the directive (TRG-001) and `WITHDRAWAL` or `EXPIRY` for the receipt; `EXPIRY` is raised by the fiduciary itself after expiry and carries no directive (EXP-003). `PURPOSE_SERVED` belongs to `lifecycle/1` and `PRINCIPAL_ERASURE_REQUEST` to `rights-grievance/1`. The old names `PRINCIPAL_WITHDRAWAL` and `CONSENT_EXPIRY` are gone.

### Threat-model requirements (Core)

From [`THREAT-MODEL.md`](THREAT-MODEL.md) (section 7). These are protocol gaps like DG1 to DG18 and follow the same rule: closed only with schema, requirement id, valid and invalid vectors and a demo run. Requirement ids are proposed.

| Id | Tier | Gap | What is undecided | Related |
|---|---|---|---|---|
| TM1 | Core | **Certificate binding (SEC-006)** | SEC-001 requires mTLS but not how a client certificate maps to a registry entry. Proposed: the registry id in a SAN URI (e.g. `urn:dpdp:cm:<cm_id>`); the receiver matches it to a registry-active entry of the claimed role, and the JWS `iss` to the same entry. Check the form against what DX Node and common mTLS stacks can issue and verify. Needs a transport scenario (B7) | T1; SEC-001; B7; A13 **Progress 26 Nov 2026 (spec, vectors):** SEC-006 in spec 07: exactly one `urn:dpdp:cm:<cm_id>` SAN, listed ACTIVE, and the sender's own artefact `iss` host equals the entry's domain. Six invalid peer vectors and one valid. **Still open:** the SAN form is unchecked against DX Node and common mTLS stacks; the demo uses plaintext HTTP, so no live transport scenario (B7). |
| TM2 | Core | **Key compromise and revocation (SEC-004)** | A `compromised` key state with a date in the registry: artefacts signed before the date stay valid, after it are rejected. Snapshot re-fetch interval. How this sits with retired-key retention (SIG-005, CON-002) | T9; SIG-005; B9 **Progress:** SEC-004 in spec 07, `jwks.schema.json` (`dpdp_status`, `compromised_since`), SIG-005 amended. **Decided:** a compromised key stays listed; an artefact signed by it is accepted only if a relay attestation under another key places it before `compromised_since` (the artefact's own `iat` is not evidence). Two valid and two invalid vectors. **Still open:** the registry does not yet carry CM-level suspension of a key it cannot reach; the demo has no key-compromise step. |
| TM3 | Core | **Reserved `chain_head` slot (equivocation)** | Optional `{seq, hash}` on artefacts that already travel between parties (candidates: relay attestation, artefact delivery, erasure receipt). Receivers MUST accept it and MAY ignore it in v0.1. Placement to be decided when schemas freeze. Detection is out of scope for v0.1 and the security section says so (mitigations: portable bundles, Board audit; neither detects it alone) | T3; REVISIT R5 **Progress:** `chainHead` in `common.schema.json`; optional `chain_head` on `erasure-request` and on the grant branch of `artefact-delivery` (EVT-002); verifier checks it against the chain; two invalid vectors; the demo sends it and the fiduciary checks it. **Decided:** placement is those two messages; the relay attestation and the receipt do not carry it. Equivocation detection stays out of v0.1 (spec 7.3). |
| TM4 | Core | **Metadata minimisation (SEC-005)** | List of fields CM-B and a relay must not retain beyond the relay record. Confirm which identifier reaches CM-B (opaque `artefact_id` and `subject_token`, not the handle's alias) against spec 05 and SD | T7 **Progress:** SEC-005 in spec 07. **Correction:** CM-B does see the handle while it resolves a request (DIR-001); the rule limits retention, not arrival. **Still open:** nothing asserts that CM-B has dropped the handle (the demo shows no PII in logs and no consent state at CM-B, not handle retention); a test needs a CM-B state inspection hook. |
| TM5 | Core | **Failed-dispatch statement is Core (RLY-005)** | Confirm RLY-005 and its `DISPATCH_FAILED` outcome as Core, with a vector. Same work as DG9 | T4; DG9 **Progress:** RLY-005 is in spec 6.5 with a valid vector (`relay-dispatch-failed`), three invalid vectors and a demo step. Remaining work is the DG9 open item above. **Progress:** see DG9. |
| TM6 | Core | **Security-section text** | Rewrite spec 07 from the threat model: trust assumptions, the equivocation statement, out-of-scope list. Spec 07 is three bullets today | T3; all **Progress:** spec 07 rewritten: trust model, SEC-001 to SEC-006, what the protocol does not do (equivocation, metadata, deadlines, DoS, own systems). It cites CON-001, which is now in spec 3.5. |

### Extension-mechanism requirements (Core)

From [`CORE-EXTENSION-SPLIT.md`](CORE-EXTENSION-SPLIT.md) ("What the split requires from the protocol"). Without these, packs cannot be advertised or refused safely. Same closure rule as above; requirement ids and the error code are proposed.

| Id | Tier | Gap | What is undecided | Related |
|---|---|---|---|---|
| EX1 | Core | **Pack advertisement** | An `extensions` list in the directory entry, e.g. `["rights-grievance/1"]`; absent means Core only. Whether the registry snapshot carries it or only the entry at `/.well-known/dpdp-cm`. A sender MUST NOT send a pack's message to a peer that did not advertise it | A1 to A3; B2 **Progress:** DIR-008, `extensions` in `cm-directory-entry.schema.json`, `extensionId` pattern. **Decided:** the registry snapshot does not carry it; it is read from the directory entry. |
| EX2 | Core | **Unsupported-extension rule** | A receiver that does not support the pack a message belongs to answers with a defined error (proposed `ERR_EXTENSION_UNSUPPORTED`, to add to spec 08) and never drops the message silently, so a withdrawal cannot vanish. Behaviour when a Core receiver sees a renewal artefact without `lifecycle/1` (treated as an ordinary new PCA; confirm) | Spec 08; REVISIT R4 **Progress:** EXT-002, `ERR_EXTENSION_UNSUPPORTED` (501) in spec 08 and `error.schema.json`, `DPDP-Extension` header in openapi, demo step, vectors. **Open:** how a renewal artefact reaches a Core receiver without `lifecycle/1` (decide with that pack). |
| EX3 | Core | **Independent versioning** | Core and each pack version as `name/major`. Decide the Core version string when schemas freeze, which resolves wire `1.0` against spec `v0.1`. Compatibility rule between minor revisions | README status note; openapi `/dpdp/v1` **Progress:** EXT-004: Core is `supported_spec_versions` and `/v1`; packs are `name/major`; minors add optional fields only; a sender must not send a field newer than the peer's listed minor (closed schemas make additive fields breaking otherwise). `v0.1` is draft maturity, `1.0` stays the Core wire version. |
| EX4 | Core | **Conformance claims by tier** | Requirement ids keep their family prefix with a pack tag in `requirements.json`. The Simulator and Verifier report "Core: pass; packs: ...". Rebuild `TRACEABILITY.md` by tier | B1; B13; B17; C2; SV **Progress:** `tier` in `requirements.json` (`{pack:name/N}` tag; default core), Tier column in `TRACEABILITY.md`, `conformance/run.py` prints a result by tier. No pack requirements exist yet, so every row is core and the packs line reads none exercised. |
| EX5 | Core | **Core independence test** | A scenario that runs every Core flow with all packs off, and a check that no Core requirement references a pack. Example: a fiduciary without `lifecycle/1` still handles `EXPIRED` | C4; EX1, EX2 **Progress:** EXT-003 and a lint in `tools/extract_requirements.py` that fails when a Core requirement names a pack (`name/major`). The demo implements Core only and passes. A per-flow test with packs toggled needs the first pack. |

### Non-protocol gaps (decisions, not spec text)

| Id | Design gap | What is undecided | Related |
|---|---|---|---|
| DG16 | **Consent already held before the network** (Act s.5(2); not verified) | Importing or re-confirming existing consents: notice, and what happens when the principal does not respond. A migration process; it becomes protocol only if a `LEGACY` basis on the consent record is wanted | Act s.5 **Proposed decision in `SCOPE-DECISIONS.md`: out of the wire protocol.** Awaiting confirmation. |
| DG19 | **CM duties to the Board, and control transfer** | Audit reporting export for the Board (Part B item 12); disclosure fields (promoters, shareholders over 2 per cent; item 11); Board approval of a change of control (item 13) and how a registry reflects it; what happens to principals' consents when the Board suspends or cancels a CM (the protocol side is DG8). In or out of the protocol | Rule 4, Part B **Proposed decision in `SCOPE-DECISIONS.md`: out of the wire protocol**, with the registry statuses and bundles as the protocol's contribution. Awaiting confirmation. |
| DG20 | **Breach intimation** (Rule 7; Part B item 7) | Not in the protocol. Decide in or out: a signed processor-to-fiduciary breach notice, and a CM breach notice to its principals. **Scope decision** | Rule 7 **Proposed decision in `SCOPE-DECISIONS.md`: out of v0.1; reserve `breach/1`.** Awaiting confirmation. |
| DG21 | **Transfer outside India** (Rule 15) | Whether a data contract or registry entry declares where a processor operates. Low priority. **Scope decision** | Rule 15 **Proposed decision in `SCOPE-DECISIONS.md`: out of v0.1; a data-contract field if ever needed.** Awaiting confirmation. |

> **Basis for DG11 to DG21.** Checked against the Rules text in `docs/sources/DPDP_Rules_2025_English_only.pdf`. The Act itself was **not** verified: the official copies could not be fetched on 26 November 2026 (HTTP 403), so every point marked "Act" above rests on the author's memory of the sections and must be confirmed against the Act text.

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
| A14 | The **`DPDP-ARTEFACTS`** contract carries the spec's JWS unchanged; **CEF-EVENTS** stays for partners not on the spec, with a CEF-to-spec mapping (SD 8) | CEF `principal_id` is unmasked and the document is unsigned; `deadline_at` is required on erasure | Write the contract; E13 (`principal_id` to `subject_token`, bridge); decide `deadline_at` handling | E13 |
| A15 | The subject reference on the data leg is **opaque**, never the handle (WP 5.3 / SD 4.5) | CEF carries a plain business id | Enforce in the data-leg contract and test | D6 |
| A16 | DX Node is released with a named **version** that contains A1 to A15 | v0.3.0 | Tag the release; update section 5 and 6 and the front notice | |
| A17 | **Idempotency by business identifier** in handlers (SD 6.9) | Node does not track `event_id`; the application must | Profile rule plus tests | |
| A18 | **Limits** that matter to multi-node operation (one process per database, per-process ordering and breaker state, no streaming, whole async package in memory) | Present | Decide whether to fix or to document in the node README. Not stated in the whitepaper. | R12 |

**Check first against the source:** CEF behaviour, participant sync, signature scheme, how arrivals reach an application, whether signed records pass L1 and L2 unchanged, whether the node can hold Ed25519 and ES256 keys, whether the system-contract mechanism can take a profile, and what a failed async transfer looks like (the "phase 0" read-only checks the old section 8 described).

## B. Specification and repository

| # | Claim (reference) | State today | To close |
|---|---|---|---|
| B1 | The specification defines the **data leg** (`DL-001` to `DL-006`), **roles** (`ROL`) and the **registry** (`REG`) as numbered requirements (WP 2, WP 5.3 / SD 4.5, SD 6.5, SD 6.6) | Spec v0.1 is a REST protocol between CMs with 48 requirements. No DL, ROL or REG. `BLD-003` still says real data moves out of band | Write the parts; reconcile `BLD-003`; rebuild `requirements.json` and `TRACEABILITY.md` **Update 26 Nov 2026:** the data leg is now in spec 3.6 (DL-001 to DL-007, `data-ref`, `data-contract`) and DL-008 in `lawful-basis/1`. **Still missing:** ROL (roles and the role lock) and REG (registry entries carrying role). These are Core work not covered by any DG row. |
| B2 | A **profile** (service catalogue, role packs, registry entry schema, data-contract template) is published (WP 2, SD 6.6) | Does not exist (`openapi/` is the REST description) | Draft `profile/`; decide its home (this repo, CC-BY, is the working assumption) |
| B3 | The **node-to-node protocol** is published as a document with test vectors (SD 8, WP 9) | Only in DX Node's architecture doc | Write it (E14); add vectors |
| B4 | Flows use the **request, acknowledge, callback** pattern with no callback URLs in payloads (WP 5.1, SD 6.7) | Spec 05 still uses `callback_url` | Rewrite spec 05 **Resolved 26 Nov 2026 by documenting both bindings:** the REST binding keeps `callback_url`, checked against the intermediary CM's domain (FLO-003); the node binding returns the decision on the channel. SD 6.7 maps every node service to its REST operation and SD 6.3.1 states the choice. |
| B5 | **[DG9]** **Relay attestation** also covers the receipt return path and the consent delivery path (WP 5.1, WP 5.2, SV) | Only the erasure directive is attested | Specify, add vectors |
| B6 | **[DG7]** **Direct consent** (a principal with no handle): the fiduciary mints the subject id and the same erasure path applies (WP 5.3 / SD 4.5) | Not specified; how the fiduciary evidences such consent is undecided | Decide and specify |
| B7 | **SEC-001 TLS and mTLS** is tested in the suite (SV) | Not exercised; the demo uses plain HTTP | Add a transport scenario |
| B8 | **SIG-004 clock skew** and **stale timestamp** scenarios (SV) | Expiry exists; skew and stale are new | Add vectors |
| B9 | **SIG-005 retired key stays published** scenario (SV) | Not covered | Add vector |
| B10 | **Revoked CM** rejected at request time (SV) | Suspended and unregistered are tested; revoked is not | Add to demo and vectors |
| B11 | **Pull mode** live check; **retry timing** check (SV) | Examples only; timing not asserted | Add scenarios |
| B12 | **Two fiduciaries on one principal** (SV, WP 10) | Argued on paper, not shown | Add demo step and scenario |
| B13 | The repo counts in the old section 6 and 14 (48 requirements, 15 schemas, 24 vectors) | Stale once B1 lands | Re-count at release. The whitepaper no longer states numbers **Update:** the system design and README now quote the current counts (122 requirements, 32 schemas, 197 vectors, 22 demo steps). Re-count at release. |
| B14 | **CI** runs the checks on GitHub (README) | Workflow written, never run | Run it; fix |
| B15 | The existing checks (`conformance/run.py`, `tools/validate.py`, `demo/run_demo.py`) pass | **Not run for the whitepaper** | Run all three and record the result |
| B16 | `demo/` and `openapi/` fate once the profile is agreed (old open question 9) | Undecided. The whitepaper says the demo supplies role-application logic | Decide; update section 6 |
| B17 | **Traceability** coverage: the old table showed many requirements with no test, schema-only, or demo-only (CM-A 2 untested, CM-B 4, fiduciary 4, shared 7; 3 processor requirements) | Still the case | Close, then regenerate the table if it is shown again |

## C. Simulator & Verifier

| # | Claim (reference) | State today | To close |
|---|---|---|---|
| C1 | **Simulator mode** exists: reference actors play the parties, step through a scenario, inspect messages, edit data, inject faults; every arrow is a real signed message; "what does each party hold" view (WP 7) | Functional spec only (`docs/SIMULATOR-VERIFIER-SPEC.md`). Not built | Build to the functional spec |
| C2 | The **Simulator & Verifier** exists in simulator and verifier mode and produces the report of 7.5 (one line per requirement) | Not built. `conformance/verify.py` is offline and artefact-level only | Build; point the same checks at a live system |
| C3 | **One scenario runs on simulated actors and on real nodes** and the traces are compared (WP 7, WP Fig. 9) | Needs C1, C2 and A12 | Build trace ingestion |
| C4 | The scenario catalogue of 7.4 is implemented, including **ROL** negative scenarios, **DL** scenarios and the async consent-decision scenario | Only the rows that were marked "Exists" in the old catalogue run today | Implement each row; tick per row |
| C5 | The tools **refuse to start without a test trust root** and cannot be pointed at real principals (WP 7) | Not built | Implement |
| C6 | **CMS products** are tested as the fiduciary role, with a published list of which fiduciary requirements a CMS can meet alone (WP 7) | List not written | Write it |
| C7 | The **location** of the tools in the repository is not named in the whitepaper | | Add the path when it exists |

## D. Governance and neutrality

| # | Whitepaper claim (WP 9) | State today | To close |
|---|---|---|---|
| D1 | A **contribution policy with maintainers from more than one organisation** | One organisation | Recruit; publish policy (DCO) |
| D2 | A **second implementation** of the node protocol | None | Python reference actors speaking the peer protocol, or a third-party node |
| D3 | A **naming rule** separating the product (TSI DX Node) from the profile | Not written | Write it |
| D4 | A **registry operator** separate from the code owner, or a plain statement of who signs | Undecided. For the release: who signs the snapshot (old open question 1) | Decide and state |
| D5 | The **home** for code, specification and governance | Undecided | Decide; the whitepaper says it is announced with the release |
| D6 | **Independent review** before any claim beyond a reference deployment | None | Commission |

## E. Further specification gaps

The release text does not list these. Fix each, then confirm no sentence in `docs/` contradicts it.

1. **[DESIGN-GAP DG8] CM exit or failure.** Export, key retention and handle rebinding are not specified. **Highest priority.** The release text says only that the record is an offline-verifiable bundle and that keys stay published under SIG-005.
1a. **[DESIGN-GAP DG1] Withdrawal initiated at the fiduciary's own portal** (consent was granted through a CM, the principal withdraws directly at the fiduciary). **Not specified; high priority.** Today only CM-A originates a withdrawal (`docs/SYSTEM-DESIGN.md` J5; `spec/06`). Needed: a fiduciary-to-CM withdrawal request relayed CM-B to CM-A; CM-A remains the issuer of the signed WITHDRAWN event so the chain stays single-writer; the fiduciary stops processing at once without waiting for CM-A (**[LEGAL-REVIEW]**: the ease-of-withdrawal duty in the Act); then the normal erasure fan-out and receipt; handling of a race (withdrawal at both ends), an unreachable CM-A, and a principal authenticated only at the fiduciary. Add a journey, requirements, vectors and a Simulator scenario.
2. **Retention and legal weight** of a relay attestation are not defined. **[LEGAL-REVIEW]**
3. **[DESIGN-GAP DG8] Moving a principal between CMs** is not specified.
4. **[DESIGN-GAP DG9] A failed dispatch produces no signed proof**; only the sender's own record exists.
5. **[DESIGN-GAP DG7] Direct consent evidence** (also B6).
6. **[DESIGN-GAP DG4, DG10] Questions raised by the Rules:** must refusals and data sharing also be recorded (Part B item 3); machine-readable copy of the record to the principal (Part B item 4); should the registry track Board approval of a change of control (Part B item 13).
7. **[DESIGN-GAP DG2 to DG6] Grievance, correction, nominee, renewal and access flows** (`docs/SYSTEM-DESIGN.md` 4.7; see also I below). Rule 14(3) applies a grievance system to CMs, so the old question row "the Rules give CMs no duty on grievances" was dropped from the whitepaper. The spec has no grievance flow yet.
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

## G. System design (`docs/SYSTEM-DESIGN.md`) written as released

`SYSTEM-DESIGN.md` is now release text like the whitepaper. Everything it removed is recorded here. Its DX Node capabilities C1 to C16 are the same work as A1 to A18 above; the table below only adds what is specific to the design.

### G1. Claims the design makes that are not true yet

| # | Design claim | State today | To close |
|---|---|---|---|
| G1.1 | Section 4.5: `DL-001` to `DL-007` exist, and `BLD-003` is replaced | Not in the spec | B1 |
| G1.2 | **[DG2 to DG6]** Section 4.7: `RGT-001` to `RGT-007`: renewal flow, `acted_by`, access, correction directive (`type: CORRECTION`), grievance and nomination records, signed receipts per hop, rights records in the offline bundle, `RetentionPolicyExpiry` as an erasure trigger | Partly: `UPDATED`, `EXPIRED`, `supersedes` exist. Rest not covered | Specify, schema, vectors, scenarios (also E7) |
| G1.3 | **[DG7]** Section 4.4: direct consent produces a **fiduciary-issued consent record** (issuer role DF) in the signed format | Not designed | B6 |
| G1.4 | **[DG9]** Section 4.3: relay attestations on the receipt return path and the consent-delivery path | Only the erasure directive | B5 |
| G1.5 | Section 6.7: every service in the catalogue, including `relay.rights.*`, `proc.correction.directive` and `*.request.status` | Catalogue is a sketch | Write the profile (B2) |
| G1.6 | Section 6.4: snapshot fields (`valid_until`, sequence number), registry entry fields (`profile_versions[]`, declared processors), `/.well-known/dpdp-cm` replaced by the registry entry | Spec DIR-006 snapshot has `iss`, `iat`, `entries[]` only | Update DIR-006 and the schema |
| G1.7 | Section 6.10: `ERR_ROLE_NOT_PERMITTED` and the HTTP-status-to-error mapping table | Code not in spec 08; table not written | Add code; write table |
| G1.8 | Section 6.6: contract ids are name-based UUIDs of `profile_version + service + owner node_id`; reconcile loop; relationship rules | Design only | Build (A3) and test |
| G1.9 | Section 6.3: message envelope (`dpdp`, `service`, `message_id`, `correlation_id`, `artefacts`, `body`) and data message (`dpdp_ref`, `payload`) | No schema | Add to `schemas/` |
| G1.10 | Section 4.6: "CM holds 0 personal-data content fields (identity and consent records only)" assertion in tests | Not written | Add to conformance |
| G1.11 | Section 7: reference deployment (registry service, 3 CM nodes, 1 to 2 DF nodes, 2 DP nodes, Observer, one database per node) | `demo/` is one machine, REST, no nodes | Build |
| G1.12 | Section 9: negative scenarios (CM creates a data contract; fiduciary calls CM-A; processor calls a CM; role not in registry; suspended CM; expired snapshot; off-profile schema on a CM contract) | Not built | C4 (section C above) |
| G1.13 | Section 6.13: test mode as a node setting: synthetic keys only, banner, refusal to start with a production-flagged registry | Not built | A12 |
| G1.14 | Section 6.11: whether a fiduciary may hold the handle beyond what the CM channel delivered | Marked "confirm" in the old text | Confirm and state |
| G1.15 | Section 5: notice hash verified by CM-A  | Open item | Specify |
| G1.16 | Section 6.12: multi-signer registry and a revocation channel faster than the snapshot; KMS hook for keys | Not built (also in the whitepaper's risks table as "later") | Build, or soften both documents |
| G1.17 | **[DG8]** Section 17: CM lapse or migration (J10) | Not specified | E1, E3 |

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

Decided in the text, so confirm each is right: token scope per principal and fiduciary (old Q1); processors declared in the registry (Q2); relay attestation on the receipt and delivery paths (Q5). Fiduciary CMS as a separate system behind the application (Q3) and registry onboarding evidence (Q7) are unresolved. Fate of REST `/dpdp/v1`, `openapi/` and `demo/ref` (Q8, B16) and the home for spec, profile, node and governance (Q9, D5) are unresolved. Still listed for reviewers in section 13: expiry semantics, nominee state, access scope, grievance codes, retry horizon, registry operator. Whether rights records come before or after the rest (old Q14) is an implementation-order choice, see H5.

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
- [ ] **Re-run the demo with docker compose** (updated for Tapti, not re-run), and re-run `demo/run_demo.py`, `conformance/run.py` and `tools/validate.py` before publishing.
- [ ] **Third-party material.** Confirm the DPDP Rules PDF in `docs/sources/` may be redistributed, or remove it.
- [ ] **Licence follow-ups.** Decide on SPDX headers; confirm the scope of "documentation" under CC-BY-4.0 (`AA-lessons.md`, `CM-REGISTRATION-NOTES.md`, `README.md`, `CONTRIBUTING.md`, `docs/`); decide the licence of the videos and captions.
- [ ] **Videos.** Rebuild the intro and mock-up videos (title, tagline, content-blind wording and notice changes are in the sources, not in the MP4s). Undecided: whether to keep, soften or drop the on-screen "the federated model is our proposal, not mandated by the Act or Rules" disclosure.
- [ ] **`tsi-dpdp-cms` alignment claims.** The earlier code review was a keyword search only (commit 959eb54). Re-run it before any public claim about conformance. README's "Partial" is a traceability reading, not a conformance result.
- [ ] **Traceability.** Update `tools/traceability.json` `test` fields to cite demo steps that already assert behaviour (SEC-002, SEC-003, DIR-005, FAN-003, RCP-003, BLD-001); regenerate `spec/TRACEABILITY.md`.
- [ ] **Published posts.** Decide which corrections to apply to the three published Substack posts (the correction notes were removed from the tree; see git history, `prep/POST-CORRECTIONS.md`), and add the repo link and date.

## I. Specification gaps from the earlier working log (not covered in B or E)

- [ ] **SEC-001 mTLS entity binding:** how a client certificate maps to a registered `cm_id` or fiduciary id (extends B7).
- [ ] **Notice distribution** so CM-A can verify `notice_sha256` (`ERR_NOTICE_HASH_MISMATCH` is unused today).
- [ ] **UPDATED, EXPIRED and supersession flows [DG2]:** spec text exists, but no demo steps or vectors. Also key-rotation overlap (SIG-005, B9) and `jti` replay vectors.
- [ ] **Pull mode (FAN-006 to FAN-008):** a demo processor and vectors for an ack matched to the wrong item, a replayed ack, and an unacknowledged item leaving the receipt INCOMPLETE (extends B11).
- [ ] **Verifier:** full RFC 8785 (floats), ES256 vectors, denial-notice verification.
- [ ] **Statutory SLAs and timings** (erasure deadlines) after legal review; multilingual (Eighth Schedule) notice detail.
- [ ] **[DESIGN-GAP DG8] CM switching, lapse and exit** (see E1): old artefacts stay verifiable after a CM exits (key and JWKS retention), machine-readable export, control transfer, what a fiduciary does when the home CM goes away.
- [ ] **Non-goals:** the protocol must not depend on any commercial model, and a payment lapse must never strand consent records. Decide whether this becomes `SUN-*` requirements.
- [ ] **Sector-specific CMs** (health, insurance): decide whether a registry entry carries a scope. Open question; no field yet.
- [ ] **CM obligations check** against the final Rules in `docs/sources/` (disputes, data-subject requests; Rule 14(3) grievance is confirmed).
- [ ] **[DESIGN-GAP DG2 to DG6] Rights events (RGT-001 to RGT-007):** renewal and expiry (`supersedes`, `renews`, `RetentionPolicyExpiry` as an erasure trigger, meaning of `EXPIRED`); nominee (`acted_by {role, ref}`, no nominee identity in CM-channel payloads); access (offline bundle meets Part B item 4; optional fiduciary service listing processors per artefact); correction directive on the data leg; grievance records (metadata only, signed receipts per hop, category codes, 90-day clock evidence). Add to the spec after the review gate (G4).
- [ ] **`AA-lessons.md`:** add the "CMs add friction, AAs solve a real problem" counter-view to the limits section; verify or keep the "architectural context only" wording for AA facts (no AA numbers as fact).
- [ ] **Cost model (optional for v0.1):** a benchmark script in `tools/` and an illustrative whitepaper section (starting figures, Python, one core, about 800 B payload: sign about 126 µs, verify about 312 µs, SHA-256 about 2.5 µs). No pricing or fee figures.

## J. Simulator & Verifier spec updates (`docs/SIMULATOR-VERIFIER-SPEC.md`)

- [ ] DX Node as a system under test; trace ingestion (E10); role-lock negative scenarios; the content-blind assertion strip.
- [ ] Allow a Fiduciary with **zero** CM wires (change SIM-200 from "exactly one" to "zero or one") and add a no-CM baseline scenario.
- [ ] A scenario for a principal with two CMs (fragmentation; the home-CM model).
- [ ] **Cost meter:** per run and per party, count messages, signatures, verifications and bytes stored; show in the party view and export with the run (new SIM requirement).
- [ ] Rights scenarios once RGT lands: renewal before and after expiry, correction reaching a processor, grievance routed with status updates, nominee acting, PII in a grievance refused.
- [ ] Open decisions: owner of the test trust root and registry snapshot signer; language and packaging (container, Python start); mandatory versus informational requirements in the first suite; whether "passed suite vX against spec vY" implies certification (legal read of the report wording); first step: make the demo checks reusable as scenario files.

## K. Whitepaper and system design text checks

- [ ] Whitepaper: sharpen the answer to "who runs the registry" (DIR-006).
- [ ] Re-derive the requirement-prefix table (BLD, ENU, FLO, STA, EVT meanings were inferred from section titles) from the spec text.

## L. Reconciliation record (26 November 2026)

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
- Statutory points remain **[LEGAL-REVIEW]**, and the Act itself is still unverified.
