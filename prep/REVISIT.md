# Revisit list: approach review (26 November 2026)

> Findings from a review of how the protocol is being developed (not of individual gaps; those are in `GAPS.md`). Plan: implement the spec, schemas, vectors and demo first, then return to fine-tune the whitepaper and system design. Items marked **BEFORE** shape what gets implemented and are done first; items marked **AFTER** wait for the implementation pass.

Detail for R4 and R5: background in [`CORE-AND-THREAT-MODEL.md`](CORE-AND-THREAT-MODEL.md); the approved split is [`CORE-EXTENSION-SPLIT.md`](CORE-EXTENSION-SPLIT.md) (R4) and the first draft threat model is [`THREAT-MODEL.md`](THREAT-MODEL.md) (R5). Both drafts are pending review. `GAPS.md` is re-tiered to match (Tier column) and carries the threat-model requirements (TM1 to TM6) and the extension-mechanism requirements (EX1 to EX5).

## Working rule

A gap in `GAPS.md` is **closed** only when all of these exist: schema, requirement id, valid and invalid conformance vectors, and a demo run. Documents are reconciled to the result afterwards, not the other way round.

## Items

| # | Finding | Action | When |
|---|---|---|---|
| R1 | The whitepaper and system design describe DG1 to DG13 as implemented; `spec/`, `schemas/`, `openapi/`, the demo and vectors contain none of it. Design is unproven by running flows (races, retries, partial failure). | Apply the working rule above. After implementation, reconcile both documents to what was built and what the demo showed. | AFTER |
| R2 | Only one implementation exists, by the same author. DX Node is assessed from its docs, not its source. | Find one outside CM or fiduciary implementer or reviewer who works from the spec text alone. Read the DX Node source (the "check first" list in `GAPS.md` A). | BEFORE (recruit), AFTER (review) |
| R3 | The Act text was never verified (official copies returned HTTP 403). DG14 to DG17 and DG20 rest on memory. Several wire rules depend on legal readings (for example DG1, stop processing at once). | Obtain the Act from another source; verify every point marked "Act"; settle the [LEGAL-REVIEW] items that block wire decisions. | BEFORE |
| R4 | No core and extension split: 14 protocol gaps at similar priority is too large for v0.1. | Define a minimal core (grant, withdrawal, erasure, receipt, registry, CM exit). Make the rest optional extension modules (candidates: DG3 to DG6, DG10, DG11, DG13, DG15). Define extension negotiation, and a versioning and compatibility policy (wire version is `1.0` while the spec is `v0.1`). Re-tier `GAPS.md`. | BEFORE |
| R5 | Security and threat model too thin: spec 07 is 9 lines; SEC-001 certificate-to-entity binding unspecified; a hash chain proves order, not consistency (a CM can show different chains to different parties; no fork detection, witness or transparency log); metadata privacy unanalysed (what the CM and the relay can learn). | Write a short threat model and privacy analysis. Derive requirements from them. Decide on a consistency mechanism or record it as out of scope. | BEFORE |
| R6 | No standards positioning. | One page: what was reused or compared (Kantara Consent Receipt, ISO/IEC 27560, W3C VC, GNAP/OAuth, DEPA and Account Aggregator) and why. Describe a clean mapping layer in case the Board publishes its own standard. | AFTER |
| R7 | Governance is on the critical path: who runs the registry trust anchor, and the rule for admitting, suspending and revoking a CM. Neutrality risk if DX Node is the only node. | Treat as design input. Settle the admission and revocation rule enough for the registry requirements (REG); the rest goes to section D of `GAPS.md`. | BEFORE (rule), AFTER (text) |
| R8 | Document drift: DG9 is "specified ahead of the demo code"; counts and claims go stale as work lands (B13). | At the end of the implementation pass, re-read WP and SD against the ticked rows in `GAPS.md`; re-count requirements, schemas and vectors. | AFTER |

## Suggested order

1. R3 (Act text), then R4 (core and extension split), then R5 (threat model), then the CM exit design (DG8) and the R7 rule.
2. Implement the core: spec text, schemas, openapi, vectors, demo.
3. Extensions, one at a time, each closed by the working rule.
4. R2 external review, R6, R8, and the document fine-tuning pass.

## Status after the extension packs (26 November 2026)

All five packs in `CORE-EXTENSION-SPLIT.md` are specified (`spec/10` to `spec/14`), with schemas, verifier checks, vectors and demo scenarios, and the Core data leg (spec 3.6) that was missing is written. The four non-protocol rows are proposals in [`SCOPE-DECISIONS.md`](SCOPE-DECISIONS.md) awaiting your decision. Open items are listed against each row in `GAPS.md`. Still to do before the document pass: ROL and REG (B1), and reconciling the whitepaper and system design with what was built (R8), including the deviations noted in `GAPS.md` (DG1 and the `DL`, `REC`, `NTC`, `LCY`, `RGT`, `SHR` shapes).
