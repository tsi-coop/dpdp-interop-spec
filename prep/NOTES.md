# Prep Notes — dpdp-interop-spec

Last updated: 2026-11-20. Read this first when resuming.

## What this repo is
Vendor-neutral, open wire-level spec for DPDP Act 2023 / DPDP Rules 2025 consent
interoperability: handle routing, signed Portable Consent Artefact (PCA), and
erasure + statutory legal-hold protocol. `tsi-dpdp-cms`
(https://github.com/tsi-coop/tsi-dpdp-cms) is the first implementation, not the
only one. Licences: spec CC-BY-4.0; schemas and code Apache-2.0.

## State of play
- `DPDP-Reference-Implementation-draft.md` (this folder) is the original draft,
  copied unchanged from `/home/tsi/work/DPDP Reference Implentation.md`
  (filename typo fixed).
- The draft is now complete (sections 1-10) and was revised 2026-11-20 for
  findings 1-5 and 7. Handle decision made: DNS domain + `/.well-known/dpdp-cm`.
  PCA is immutable; lifecycle = hash-chained signed Consent Events (4.4).
  Remaining `[LEGAL-REVIEW]` / `[UNVERIFIED]` markers in the draft are finding 6
  and the tsi-dpdp-cms mapping. Open spec gaps: signed registry snapshot format,
  mTLS entity binding, JSON Schemas not yet written.
- `tsi-dpdp-cms` was keyword-searched 2026-11-20 (commit 959eb54): it does NOT
  implement the protocol (no handle/directory/JWKS/signed PCA/mTLS/replay
  headers/signed receipts); only related capabilities (audit hash chain, legal
  holds, purge + webhooks). See spec/TRACEABILITY.md. Demo plan must therefore
  write a protocol adapter or a second CM, not just pin the image.
- Spec split into /spec with 33 permanent requirement IDs; the draft file in
  prep/ was removed (content migrated). CI workflow added (.github/workflows).
- Repo has no commits yet. Nothing has been pushed.

- 2026-11-20: `/schemas`, `/examples` (signed demo vectors + invalid cases),
  `/openapi/dpdp-interop-v1.yaml`, `/tools/{gen_examples,validate}.py` written;
  validate.py passes. Not yet: spec split + MUST IDs, CI, traceability, conformance
  CLI, demo. Schema `$id` host is a placeholder. `format` checks (date-time, uri)
  are not enforced unless extra format libs are installed.

- 2026-11-20: conformance/verify.py (offline; EdDSA/ES256, JCS, chain, state path,
  receipt + processor acks) + 14 vectors + run.py. Not covered: jti replay store,
  directory status (DIR-*), transport (SEC-*), key-rotation overlap (SIG-005),
  fiduciary/processor key discovery (spec gap: receipts/acks have no iss).

- 2026-11-20: demo/ built (registry, 2 CMs, fiduciary, 2 processors, run_demo.py, compose).
  Passes 6/6 local runs and under docker compose. Spec changes made for it: receipt/ack `iss`
  (RCP-002), ERR_INVALID_REQUEST. Gaps found: see demo/README.md (6 items) - to fix in spec.
  Next: fix those gaps, legal review, commit/tag v1.0-draft, then tsi-dpdp-cms adapter.

- 2026-11-20: the 6 demo-found spec gaps are fixed (new reqs DIR-006/007, FLO-002/3/4, FAN-004/5,
  RCP-003; schemas processor-*, consent-denial, registry-snapshot; receipt chain). 42 requirements.
  Remaining: legal review (finding 6), mTLS entity binding, UPDATED/EXPIRED flows untested in demo,
  notice distribution (CM-A cannot verify notice_sha256), tsi-dpdp-cms adapter.

## Review findings to fix in the draft
1. **Handle format**: `rohan@nidhicm` is not a domain but the spec says
   `cm_domain`. DECISION NEEDED: real DNS (`rohan@nidhicm.in` + 
   `/.well-known/dpdp-cm` discovery) vs. a registry-key namespace like UPI PSP
   handles. Drives directory lookup design.
2. **"Zero-PII" overstated**: the CM holds principal identity and alias mapping.
   Reword to "CM has no access to personal data content held by fiduciaries";
   artefacts carry only opaque IDs and hashes.
3. **PCA "immutable" vs "lifecycle state"** contradict. Make the PCA immutable;
   model grant/update/withdraw/expire as separate signed, hash-chained events
   referencing `artefact_id`.
4. **Crypto unspecified**: mandate alg (EdDSA or ES256), `kid` + JWKS discovery,
   key rotation/revocation, RFC 8785 JCS canonicalisation, notice hash =
   SHA-256 over a specific notice version, `jti`/nonce/`iat`/`exp`, clock skew.
5. **Four-corner topology** (principal CM + fiduciary CM) is our extension; the
   Act/Rules only describe principal -> CM -> fiduciary. Say so, and state who
   is accountable to the principal.
6. **Verify against primary legal text** (needs legal review before publishing):
   Rule 4 and s.2(i)/(j)/(k) citations; "seven-year retention" figure; erasure
   notice period and one-year log retention (Rule 8 / Third Schedule); the claim
   that CM registrations were live on dpbi.gov.in on 13 Nov 2026; the 13 May 2027
   enforcement date.
7. Don't claim "validated against" the reference engine until a conformance
   suite exists.

## Plan (spec-first)
1. Resolve handle/discovery decision (finding 1).
2. Write JSON Schemas (source of truth): handle, PCA, event, erasure request,
   erasure receipt; state machines; closed error-code table.
3. Finish spec sections 3.2-10, referencing the schemas. CI validates every
   example in the spec against the schemas.
4. Give every MUST an ID (e.g. `PCA-007`) and keep a traceability table mapping
   it to a schema rule / test / `tsi-dpdp-cms` endpoint. List gaps honestly.
5. Conformance suite: test vectors (valid and invalid PCAs, known signatures)
   + standalone `verify` CLI that checks signatures and the hash chain without
   trusting any server.
6. Demo (`docker compose up`): two CMs (Nidhi, Kaveri), fiduciary (Deccan
   Hotels), two stub processors, directory. Reuse `tsi-dpdp-cms` as a pinned
   container image; write only missing pieces (second CM, stubs) in `/demo`.
7. Publish: README, CONTRIBUTING, CHANGELOG, GitHub Pages render, tag
   `v1.0-draft`. Legal check first.

## Demo scenario (verifier CLI checks each step)
1. rohan@nidhicm consents at Deccan Hotels via Kaveri CM; PCA signed; directory
   lookup resolves.
2. Fiduciary's CM validates consent; CM logs show no personal data.
3. Withdrawal propagates to fiduciary and fans out to both processors.
4. Erasure with legal hold on invoice records; signed receipt lists purged vs
   held, with statutory basis.
5. Negative cases: tampered PCA, replayed event, PII in payload, unreachable
   processor (retry then escalate), each with the right error code.
6. Verifier replays the full audit chain: pass/fail.

## Target repo layout
```
/spec          markdown spec, split per section, versioned
/schemas       JSON Schemas
/conformance   test vectors + verify CLI + runner
/demo          docker compose scenario
/impl          thin services or pin to tsi-dpdp-cms
/prep          this folder; delete once content is migrated
```

## Open questions
- Handle/discovery model (DNS vs registry)? Blocks schemas.
- Final repo-level name/branding is settled: `dpdp-interop-spec`.
- Who does the legal review of statutory citations?

## Suggested next step when resuming
Read `tsi-dpdp-cms` to build the MUST -> endpoint traceability table, then make
the handle decision and start on `/schemas`.
