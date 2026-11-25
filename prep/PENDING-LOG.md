# Pending log: to do before we publish

> Working list. Not normative. Started 2026-11-24. Add new items at the end of the right section. Tick an item with `[x]` and add the date when it is done. Items marked **(NOTES)** also appear in `prep/NOTES.md`; that file has the detail. Delete `prep/` only after every item here is closed.

## A. Must finish before the repo goes public

- [ ] **Maintainer contact.** `README.md` still says "Add a contact address here before publishing: **TODO maintainer**". Add a real contact for private security and legal reports.
- [ ] **CODE_OF_CONDUCT.md.** `CONTRIBUTING.md` says it is still to be added.
- [ ] **CHANGELOG.md.** Not yet created. (NOTES B.4)
- [ ] **Legal review** of everything tagged `[LEGAL-REVIEW]` in `spec/`, `README.md`, the whitepaper and the notes. Decide who owns it. (NOTES A.1)
- [ ] **Permanent spec URL / GitHub org**, so the schema `$id` host can replace the placeholder `spec.dpdp-interop.example`. (NOTES A.2)
- [ ] **Decide when to push and tag.** Recommendation in NOTES: push as a clearly labelled draft, tag after review. (NOTES A.3)
- [ ] **Push to GitHub and get CI green.** The workflow has never run. Add `rfc3339-validator` and `rfc3987` so `format` checks are enforced. (NOTES B.5)
- [ ] **Run OpenAPI through a real validator**, and add it to CI. (NOTES B.6)
- [ ] **Re-run the demo with docker compose.** The compose file was updated for Tapti and was not re-run. Also re-run `demo/run_demo.py` and `conformance/run.py` once more before publishing.
- [ ] **Decide on `prep/`.** Delete it or keep selected files. It holds the Gazette PDF, internal notes and draft posts.

## B. Licensing follow-ups (files added 2026-11-24)

Done: `LICENSE` (Apache-2.0), `LICENSE-SPEC` (CC-BY-4.0); `README.md`, `CONTRIBUTING.md` and the whitepaper now point to them.

- [ ] **Licence headers or SPDX tags.** None added. Optional. Decide yes or no.
- [ ] **Scope of "documentation" under CC-BY-4.0.** `AA-lessons.md`, `CM-REGISTRATION-NOTES.md`, `README.md`, `CONTRIBUTING.md` and `prep/` fall under it by the README's wording. Confirm that is intended. State the split per folder in `README.md` (for example, `spec/` and docs: CC-BY; everything else: Apache).
- [ ] **Videos and images** in `videos/`. Decide the licence for `dpdp-interop-intro.mp4`, captions and `blog-images/`.
- [ ] **Update `prep/NOTES.md`.** It still says "LICENSE files not yet added" (summary and item B.4).
- [ ] **Third-party material.** Confirm the DPDP Rules PDF in `prep/` may be redistributed, or remove it before publishing.

## C. Content tidy-up before external readers see it

- [ ] **Whitepaper banner.** `prep/WHITEPAPER-DRAFT.md` says "Draft for internal review. Not for circulation." Change it when we decide to share.
- [ ] **Whitepaper section 6.** The sentence about the tracker recording fewer demo checks than the demo performs is internal. Reword or remove. Better: fix the tracker (next item) and delete the sentence.
- [ ] **Update `tools/traceability.json` `test` fields** to cite the demo steps that already assert behaviour (SEC-002, SEC-003, DIR-005, FAN-003, RCP-003, BLD-001). Then regenerate `spec/TRACEABILITY.md`. This changes the spec folder, so do it deliberately. Re-check the role table in the whitepaper afterwards.
- [ ] **Stale counts in `prep/NOTES.md`.** It says 45 requirement IDs (now 48) and 14 schemas (now 15).
- [ ] **Check the requirement-prefix table** in whitepaper section 2.5. Some meanings were inferred from section titles (BLD, ENU, FLO, STA, EVT).
- [ ] **Check the role grouping** of the 48 requirements (whitepaper section 6). It is the author's judgment. Re-derive it from the spec text before publishing the numbers.
- [ ] **Account Aggregator facts.** Verify or keep the "architectural context only" wording. Do not publish AA numbers as fact. (`AA-lessons.md` Provenance)
- [ ] **Post corrections.** `prep/POST-CORRECTIONS.md` and `prep/post-revisions.html` list fixes to the three published posts. Decide which to apply, and add `[date]` and `[repo link]`.
- [ ] **`tsi-dpdp-cms` alignment claims.** The earlier code review was a keyword search only (commit 959eb54). Re-run it before any public claim about conformance. (NOTES D.12)

## D. Interop Simulator & Verifier (proposal, not built)

**Update 2026-11-24:** the simulator is now the first deliverable (interactive, explore then verify). Functional spec: `prep/SIMULATOR-FUNCTIONAL-SPEC.md` (phases 0 to 5, open questions in its section 16). Primary UI is now the drag-and-drop Scenario Builder (its section 18; video `videos/dpdp-scenario-builder-mockup.mp4`).

Decided: self-hosted only; no compliance claim; test tool, not a runtime; one repo for v0.1 under `simulator/`, reusing `conformance/`. See `prep/NODE-SOFTWARE-ANALYSIS.md` and the whitepaper, sections 7 and 8.

- [ ] **Owner of the test trust root** and of the registry snapshot signer.
- [ ] **Language and packaging.** Container image likely. Python is the starting point.
- [ ] **Mandatory vs informational requirements** in the first suite release.
- [ ] **How to describe a CMS** (implementation of the fiduciary role) and publish what a CMS alone can meet.
- [ ] **Legal read of the report wording.** Does "passed suite vX against spec vY" imply certification?
- [ ] **Roadmap steps 1 to 6** in whitepaper section 11. Step 1 first: make the demo checks reusable as scenario files.
- [ ] **Decide whether to wait for the Board's standard** before investing beyond the processor pack.

## E. Spec gaps parked for later (also in `AA-lessons.md` and NOTES)

- [ ] Attest the receipt return path and the consent delivery path (only the erasure directive has a relay attestation).
- [ ] Legal weight and retention of the relay attestation; SLA and timeout policy.
- [ ] Demo with two fiduciaries on one principal.
- [ ] CM migration and handle portability.
- [ ] TLS and mTLS (SEC-001), including how a client certificate maps to a registered `cm_id` (NOTES C.7).
- [ ] Signed proof for a failed dispatch.
- [ ] Denials and sharing records (Part B item 3); principal-facing machine-readable export (Part B item 4); registry modelling of control-transfer approval (Part B item 13).
- [ ] Notice distribution so CM-A can verify `notice_sha256` (NOTES C.8).
- [ ] UPDATED, EXPIRED and supersession flows; key-rotation overlap; `jti` replay vectors (NOTES C.9).
- [ ] Pull mode (FAN-006 to FAN-008): demo step and conformance vectors (NOTES C.11a).
- [ ] Full RFC 8785 (floats), ES256 vectors, denial-notice verification in the verifier (NOTES C.10).

## F. From the FRS Labs post (added 2026-11-24; revisit)

Source: `[FRS-CM-2025]` in `spec/09-references.md` §9.3. Vendor opinion piece, pre-final Rules, several unsourced figures: use as a list of objections, not as facts.

- [ ] **CM switching, lapse and exit (raise priority of the parked CM migration and handle portability items).** Settle: old signed artefacts stay verifiable after a CM exits (key/JWKS retention); machine-readable export of a principal's records; control transfer; what the fiduciary does when the home CM is gone; handle rebinding (old handle to new). See the discussion in the log below. Candidate scenario S16 "CM lapse and migration".
- [ ] **State non-goals:** the protocol must not depend on any commercial model (who pays the CM); a payment lapse must never be a cliff for consent records. Decide whether this becomes `SUN-*` requirements.
- [ ] **Fragmentation for a principal with several CMs.** Add a simulator scenario; check what the "home CM as source of truth" model says when a person uses two.
- [ ] **Scenario Builder: allow a Fiduciary with zero CM wires** (change SIM-200 from "exactly one" to "zero or one") and add a no-CM baseline scenario to compare with the federated flow. Ties to "what a CMS alone can meet" (section D).
- [ ] **Sector-specific CMs** (health, insurance): decide whether a CM node/registry entry carries a scope. Park as an open question; no registry field yet.
- [ ] **AI agents acting for the principal:** add one sentence to the whitepaper that the protocol runs between CMs and is neutral on the principal's app or agent.
- [ ] **CM obligations check:** the post says the (draft) Rules gave CMs no duty on disputes, data-subject requests or grievances. Check against the final Rules (Gazette PDF in `prep/`). The spec has no grievance flow either.
- [ ] **Account Aggregator counter-view:** add the post's "CMs add friction, AAs solve a real problem" argument to the limits section of `AA-lessons.md`.
- [ ] **Whitepaper:** sharpen the answer to "who runs the registry" (DIR-006), since the post's strongest point is the absence of a super-aggregator.
- [ ] **Simulator "cost meter".** For each run, count messages, signatures, verifications and bytes stored per party (and per hop), shown in the party view and exported with the run. Gives measured numbers per scenario in place of estimates. Add to the simulator spec (new SIM requirement) and to builder phase B2.
- [ ] **Whitepaper cost model section** (illustrative, labelled as such), with a benchmark script in `tools/`. Starting figures from 2026-11-24 (Python, one core, ~800 B payload): sign ~126 µs (~8,000/s), verify ~312 µs (~3,200/s), SHA-256 ~2.5 µs; stored per consent ~4.5 KB raw / ~6 KB as signed tokens (from `examples/`). Assumption sketch: 100M principals x 20 fiduciaries is ~12 TB of history; 1B lifecycle events a year is ~32/s average, ~1,600/s at a 50x peak. Real costs are integration, compliance and ops (24x7 availability, key custody), principal-facing product, liability, and seven-year retention, not compute or storage. Re-measure with a production-grade stack before publishing any number. Note that per-consent marginal cost is near zero, which bears on monetisation: keep that out of the spec.

## G. DX Node as the PoC substrate (added 2026-11-25; see `DX-NODE-INTEROP-DESIGN.md`)

- [ ] Review `SYSTEM-DESIGN.md` (functional and technical design), settle its section 14 questions and run spikes S1 to S8 (section 17) before any change. Older: settle the open questions in section 13 of `DX-NODE-INTEROP-DESIGN.md` (bulk data, token vs handle, consent gate, gate state, one role per node, profile location, REST binding, neutral home, registry onboarding).
- [ ] Draft `profile/`: service catalogue, role packs, registry entry schema, data-contract template.
- [ ] Draft the DX peer protocol document (headers, signature base string, functions, error mapping) with vectors (neutrality, E14).
- [ ] Add the data-leg requirements (`DL-*`) and reconcile `BLD-003`.
- [ ] Read the DX Node source and check every "DX Node change" in the note against it.
- [ ] Decide the fate of REST `/dpdp/v1`, `openapi/` and `demo/ref` once the profile is agreed; rebuild `requirements.json` and `TRACEABILITY.md` afterwards.
- [ ] Update the Scenario Builder spec: DX Node as a system under test, trace ingestion (E10), role-lock negative scenarios.

## H. Notes captured from the author (2026-11-25)

- [ ] **AA rate card (secondary source, read 2026-11-25).** Source: BFSI Network (Elets BFSI), *"Sahamati Defends Account Aggregator Fees as Lenders Push Back"*, 25 Nov 2026, https://bfsi.eletsonline.com/sahamati-account-aggregator-fees/ . The article says the CEO of Sahamati, B.G. Mahesh, spoke to Moneycontrol. Not a primary source (no RBI or Sahamati document), so no figure goes into the spec or whitepaper yet; link the primary first (rule in `AA-lessons.md`). Added as `[ELETS-AA-FEES-2026]` in `spec/09-references.md`.
  * **Fees as reported:** 13-month statement INR 8.64 to 9.60 per account before GST; 7-month statement INR 5.88 to 6.55; two or three accounts for one applicant about INR 23 to 34 including GST. The wording in your paste is slightly different from the page in two places: the page says lenders "may evaluate eight to ten applications" per loan (attributed to Jatinder Handoo, Chief Executive of the Unified Fintech Forum; "formerly DLAI" is not on the page), and the review is described as a committee that "will study industry feedback six months after launch and may revise the pricing", which is softer than a promise.
  * **Structure:** the fee-using party (a bank, NBFC or fintech lender) pays per successful data pull. Three parts: a digital public infrastructure fee for the AA, a fee for the data provider (usually the bank), and an ecosystem management fee for Sahamati. No amounts per part and no split are given. It does not replace what lenders already pay technology service providers.
  * **Other facts:** effective 1 December 2026 (first due 1 November, deferred after participants asked); tied to the AA interoperability deadline of 1 December. Model came from a three-year process by an Economic Model Committee set up in October 2023 under Sahamati's governing council. About 207 million users; Sahamati raised INR 50 crore from more than 30 institutions in April 2026. The article names no regulator for the fees; it says Sahamati gave "the regulator" a written commitment that its own share would fall if it became highly profitable.
  * **The two arguments:** small-ticket lenders say a uniform per-fetch fee could squeeze margins on loans of INR 10,000 to 50,000 and may raise borrower rates; Handoo says wider consultation across ticket sizes could have given a more balanced structure. Mahesh says banks shared data free at the start to build traction, with "never a promise to keep it free", because data providers bear delivery costs; and AA data is also used in insurance, investments and pensions.
  * **The big question (from the author):** can AA stay affordable for small-ticket credit while paying banks for the data they share? For our design: who pays whom is a model the protocol must not hard-wire. Keep monetisation out of the spec (non-goal in section F), but record that a consent and erasure network also has a cost question: who funds the registry, the Consent Managers and fiduciary-side nodes, and how a lapse in payment must never strand a principal's consent records. Feeds the whitepaper cost-model section and the simulator cost meter.
  * **Done 2026-11-25:** qualitative counter-view added to `AA-lessons.md` (no figures) with a provenance entry; fuller analysis and likely Q&A in `prep/AA-PRICING-ANALYSIS.md`. **Decision: none of this goes into the whitepaper** (internal knowledge, for answering pricing questions after release).

## I. Lifecycle and rights events (added 2026-11-25; see `SYSTEM-DESIGN.md` 4.7)

Gazette basis (author's reading, **[LEGAL-REVIEW]**): Rule 14(2) and 14(4): access, correction and nomination are exercised with the fiduciary. Rule 14(3): fiduciary **and CM** publish a grievance system, response within 90 days. First Schedule Part B items 3 and 4: CM keeps the consent record seven years, gives access, provides it machine-readable.

- [ ] **Renewal and expiry.** Write the flow: new PCA with `supersedes`, `renews` on the request, reminders (outside the protocol). Decide what `EXPIRED` means for processing and erasure (Q10). Add `RetentionPolicyExpiry` as an erasure trigger. (Overlaps section E: UPDATED, EXPIRED and supersession flows.)
- [ ] **Nominee.** Add opaque `acted_by {role, ref}` to events and rights records. Decide whether the CM holds any nomination state (Q11). No nominee identity in CM-channel payloads.
- [ ] **Access.** CM side: confirm the offline bundle meets Part B item 4 (machine-readable). Fiduciary side: optional service listing processors per artefact (Q12).
- [ ] **Correction.** Add a correction directive on the data leg (type `CORRECTION` beside erasure), signed ack, metadata-only record to the CM. Not in the spec today.
- [ ] **Grievance.** Metadata-only record (artefact, category code, reference id, status), signed receipts per hop, chained status, so the 90-day clock can be evidenced. Choose category codes (Q13). Free text stays in each party's own portal.
- [ ] **Rights record schema and requirements RGT-001 to RGT-007** (proposed in 4.7). Add to the spec only after the design review gate.
- [ ] **Simulator scenarios:** renewal before and after expiry; correction reaching a processor; grievance routed with status updates; nominee acting; PII in a grievance refused.
- [ ] Decide whether rights records are in the PoC (Q14); suggestion: after phase 3.
- [x] **Correction to section F:** the FRS post said the (draft) Rules gave CMs no grievance duty. Rule 14(3) of the final Rules applies a grievance system to Consent Managers. The spec still has no grievance flow. (Still check the rest of the "CM obligations" item against the final Rules.)

## J. Whitepaper written as the release text (2026-11-25)

- [ ] `WHITEPAPER-DRAFT.md` and `SYSTEM-DESIGN.md` now describe DX Node, the spec and the tools as complete. Every claim that is not yet true is tracked in `WHITEPAPER-GAPS.md`. Close the gaps, then cross-check the whitepaper against that register before release.

## Log

| Date | Entry |
|---|---|
| 2026-11-24 | Log started. Wrote `prep/NODE-SOFTWARE-ANALYSIS.md` and `prep/WHITEPAPER-DRAFT.md`. Added `LICENSE` and `LICENSE-SPEC`. Edited `README.md` and `CONTRIBUTING.md` to point to them. Nothing committed. |
| 2026-11-24 | Added section F (FRS Labs post takeaways). Added `[FRS-CM-2025]` to `spec/09-references.md`. Nothing committed. |
| 2026-11-24 | Added two cost items to section F (simulator cost meter; whitepaper cost model with benchmark figures). Nothing committed. |
| 2026-11-25 | Added `prep/DX-NODE-POC-ANALYSIS.md` and `prep/DX-NODE-INTEROP-DESIGN.md`; added section G. Nothing committed. |
| 2026-11-25 | Added `prep/SYSTEM-DESIGN.md` (functional and technical design). Parked the consent gate. Nothing committed. |
| 2026-11-25 | Added section H: AA rate card note from the author; source link read and recorded. Nothing committed. |
| 2026-11-25 | Added AA pricing counter-view to `AA-lessons.md` (qualitative) and `prep/AA-PRICING-ANALYSIS.md` (internal). Not for the whitepaper. Nothing committed. |
| 2026-11-25 | Added section I and `SYSTEM-DESIGN.md` 4.7 (renewal, nominee, access, correction, grievance). Nothing committed. |
| 2026-11-25 | Rewrote `WHITEPAPER-DRAFT.md` as release text (no draft banner, nothing described as missing). Added `prep/WHITEPAPER-GAPS.md` with the gaps removed from it. Nothing committed. |
| 2026-11-25 | Rewrote `SYSTEM-DESIGN.md` as release text (v0.1). Spikes, review gate, phasing, open questions and parked items moved to `WHITEPAPER-GAPS.md` section H. Nothing committed. |
