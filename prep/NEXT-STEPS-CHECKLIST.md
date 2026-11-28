# Next steps after the DX Node work (v0.1 release checklist)

Drafted 27 Nov 2026. Ordered by dependency: each phase unblocks the next. Items point to their source in `prep/STRUCTURE.md` or `prep/GAPS.md` rather than repeating them. Work inside a phase can run in parallel unless noted.

## Phase 0. Gate: DX Node deliverables in hand

- [ ] Node team's items received and reviewed against `DX-NODE-HANDOFF.md`, `DX-NODE-CHANGES.md` and `DX-NODE-TEST-PLAN.md`.
- [ ] Spikes S1–S5 reported (pass, fail or deferred, each with a note).
- [ ] Location and commit of the `tsi-dx-node` checkout recorded.

## Phase 1. Make the prototype real (reading path step 4)

- [ ] Run `conformance/run.py` against the DX Node and record the result.
- [ ] Fix or log each failure: spec bug, vector bug or node bug (spec and vector bugs come back into this repo).
- [ ] Add the reference implementation to v0.1 as decided; confirm Python stubs still match the node's behaviour.
- [ ] Simulator: DX Node as a system under test (see GAPS, simulator section).
- [ ] Re-run `simulator/run.py --all` (43 scenarios; passed 28 Nov 2026), and `reference/run-demo.sh` from its new folder (the four-node run passed before the move to `reference/`). Run `reference/preflight.py` first.
- [ ] **C8 fix:** five scenarios end in "Something failed verification"; apply the agreed option so the simulator does not look like it fails.
- [ ] Update `tools/traceability.json` `test` fields to cite the demo steps that now assert behaviour; regenerate `spec/TRACEABILITY.md`.
- [ ] Add missing vectors in the lifecycle flows: key-rotation overlap (SIG-005) and `jti` replay (DG2).
- [ ] Decide on the `tsi-dpdp-cms` alignment claim: re-run the code review properly or keep the README at "traceability reading" wording.

## Phase 2. Front door content (reading path steps 1 to 3)

Depends on Phase 1 only for the simulator and prototype wording (items marked *after Phase 1*); the rest can start now. Rules for every item: Core only at the front door, plain wording, no edge cases (they go to Phase 3), no pricing, "CM interoperability" terminology. Anything that reads as a missing feature goes to `prep/GAPS.md`, not the whitepaper.

**Sources first (the next two items gate the whitepaper wording)**

- [ ] Re-read each secondary source once more (Mint was read from pasted text only).
- [ ] Decide which Mint and other reference-set points are cited in the whitepaper and which stay internal; settle quote versus paraphrase with `[MINT-CM-ENTERPRISE-2026]`. Today the tag appears only in `spec/09-references.md`; the whitepaper cites none of it.

**Step 1: whitepaper**

- [x] One paragraph opening with propagation and proof as the reason CM interoperability matters. Place it at the start of section 1 or 3 (currently the executive summary opens with the network design, not the reason).
- [x] State the registry assumption (D4): an organisation nominated by the Board runs the registry and signs the snapshot; the code owner does not. Put it in section 9 "Vendor neutrality", which today says only "separate from the code owner or states plainly who signs", and in the executive summary or section 4 where the registry is introduced. Closes `GAPS.md` K and D4.
- [x] Section 8 uses "Start here" as a table heading; rename it or point it at the new Start here page so the two do not collide.

**Step 2: system design**

- [ ] Show the evidence trail (artefact, receipt, confirmation) as the thread through the diagrams. This needs figure changes, so schedule the diagram rebuild with Phase 6 and do not regenerate twice.

**Start here page**

- [x] **The Core in brief** embedded in the whitepaper (section 1, "The Core in brief"): what a Consent Manager and a fiduciary each do in Core, five steps each. No separate file, and no links from the whitepaper or system design to other documents.
- [x] Link it from the top of `README.md` (to the whitepaper section).

**Step 3: simulator and README**

- [x] The simulator picker already lists Core first, then industry and extension groups (`simulator/ui/app.js`, `vPick`). Check that the labels read as optional and later ("Extension pack: ..." is too neutral), and that the industry group does not sit between Core and the packs.
- [x] Reorder `simulator/README.md` and the root `README.md` scenario text so Core leads and packs read as optional, later. Scenario files keep their ids (S24 to S29 are packs inside the numbering), so do the ordering in the listings, not by renumbering.
- [x] Narration in plain words: "did the change reach everyone, and is there proof?" on the Brief, Walk and Verify screens, and S01's step text. Done for the UI and S01; other scenarios' `narrate` text still uses protocol terms (PCA, directive, attestation). Re-check the final Verify beat after the C8 fix.

**Exit check**

- [ ] A reader who stops after the Start here page, the whitepaper's first two sections and one simulator scenario can say what a CM and a fiduciary must do and why propagation and proof matter. Grep the front-door files for pack, edge-case and pricing wording.

## Phase 3. Advanced Topics (reading path step 5)

- [ ] Decide location (likely `docs/advanced/`) and create the section.
- [ ] Move edge-case detail out of the whitepaper and system design (without-delay wording, retained-for-purpose, refused-item stamps).
- [ ] Add denial and sharing records, principal-facing export, contractual access to records, change-of-control signal.
- [ ] Add the FAQ answering the sceptic objections (FRS Labs) and the "CMs add friction" counter-view in `AA-lessons.md`.
- [ ] Remaining Act findings AC4–AC9 stay in `GAPS.md`; confirm none need to surface here.

## Phase 4. Legal and sourcing

Start early: this has the longest lead time and an external owner.

- [ ] Decide who owns legal review.
- [ ] Review everything tagged `[LEGAL-REVIEW]` (Rule 4, s.2(i)/(j)/(k), First Schedule Part B, retention, erasure periods, 13 Nov 2026 and 13 May 2027 dates, legal-hold codes; verify or remove `IN_SARFAIS_HOSPITALITY_REG`).
- [ ] Re-check statutory references against `docs/sources/` and the final Gazette text.
- [ ] CM obligations check against the final Rules (disputes, data-subject requests).
- [ ] Confirm the Act and Rules PDFs in `docs/sources/` may be redistributed, or remove them.
- [ ] Check whether the Board has published its interoperability standard; if so, the withdrawal clause applies.
- [ ] Confirm "Passed Simulator & Verifier version X against specification version Y" does not imply certification.

## Phase 5. Repository readiness

- [ ] Real maintainer contact in `README.md` (private security and legal reports).
- [ ] Add `CODE_OF_CONDUCT.md` and `CHANGELOG.md`.
- [ ] Decide permanent spec URL and GitHub org; replace the `spec.dpdp-interop.example` `$id` host.
- [ ] Licence follow-ups: SPDX headers, scope of CC-BY-4.0 for documentation, licence for videos and captions.
- [ ] Add `rfc3339-validator` and `rfc3987` so `format` checks are enforced.
- [ ] Run `openapi/` through a real validator and add it to CI.
- [ ] Push as a labelled draft and get CI green (the workflow has never run).

## Phase 6. Release artefacts (last, after content is frozen)

- [ ] Re-run `tools/validate.py`, `conformance/run.py`, `simulator/run.py --all` and `reference/run-demo.sh` one final time.
- [ ] Re-count requirements, schemas, vectors and demo steps wherever quoted (122 / 32 / 201 / 23 as of 27 Nov 2026).
- [ ] Set front notice date and version; keep the single Status & Scope Note at the top.
- [ ] Regenerate diagrams (`docs/diagrams/build_diagrams.py`) and check `fig-node.svg`, lane and role-lock figures.
- [ ] Regenerate PDFs (`python3 docs/build_pdfs.py`).
- [ ] Rebuild the intro and simulator videos (title, tagline, content-blind wording); decide on the on-screen "proposal, not mandated" disclosure.
- [ ] Wording check: "CM interoperability", no pricing or fee figures.
- [ ] Review pass over the whole tree, then tag after review.

## Phase 7. After release (v0.2 backlog, not blockers)

- [ ] Pull mode demo and vectors (FAN-006 to FAN-008).
- [ ] Verifier: full RFC 8785 (floats), ES256 vectors, denial-notice verification.
- [ ] Simulator: zero-CM baseline, principal with two CMs, cost meter, rights scenarios, trace ingestion, role-lock negatives.
- [ ] Open decisions: test trust root owner, packaging, mandatory versus informational requirements in the first suite.
- [ ] Sector-specific CMs: does a registry entry carry a scope?
- [ ] Non-goals as `SUN-*` requirements; optional cost model benchmark.
- [ ] Decide corrections to the three published Substack posts and add the repo link and date.
- [ ] Re-derive the requirement-prefix table from the spec text.
