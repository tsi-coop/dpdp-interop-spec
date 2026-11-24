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

## Log

| Date | Entry |
|---|---|
| 2026-11-24 | Log started. Wrote `prep/NODE-SOFTWARE-ANALYSIS.md` and `prep/WHITEPAPER-DRAFT.md`. Added `LICENSE` and `LICENSE-SPEC`. Edited `README.md` and `CONTRIBUTING.md` to point to them. Nothing committed. |
