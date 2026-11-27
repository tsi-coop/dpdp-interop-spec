# Scope decisions for the non-protocol gaps (DG16, DG19, DG20, DG21)

> **Status: proposals. Nothing here is decided.** These four rows in `GAPS.md` are scope questions, not spec text. Each section gives what the Rules say, what the protocol already provides, a recommendation and what would change if you disagree. Statutory points rest on the Rules text in `docs/sources/DPDP_Rules_2025_English_only.pdf` and, since 27 November 2026, on the Act's Gazette text in `docs/sources/DPDP_Act_2023_English.pdf`.

## DG16: consent already held before the network

**Question.** What happens to consents a fiduciary already holds when it joins a network of Consent Managers (Act s.5(2), checked against the Gazette text).

**What the Act says.** Section 5(2): where consent was given before the Act commenced, the fiduciary gives the principal a notice as soon as reasonably practicable (the data and purpose, how to exercise the rights in s.6(4) and s.13, how to complain to the Board), and **may continue to process until the principal withdraws**. Nothing requires the fiduciary to ask again.

**What the protocol gives.** A fiduciary can ask for consent in the ordinary way (5.1) with a notice (NTC-001). A principal who gives it gets a PCA and a chain like any other. A pre-commencement consent can also be recorded as a direct consent artefact (`lawful-basis/1`, LBS-001), which the fiduciary signs itself.

**Recommendation: out of the wire protocol for v0.1.** Treat it as a migration process. The Act does not require re-confirmation, so the fiduciary may keep serving the old consent and give the s.5(2) notice; a principal who wants to manage it through a Consent Manager can give an ordinary consent, and a fiduciary that wants the old consent evidenced in the same signed format can record it as a direct consent artefact (LBS-001). There is no wire need, and a `LEGACY` basis would assert something about an Act provision this draft has not read. If a legacy basis is wanted later, it fits as a lawful-basis code in the `lawful-basis/1` pack (Section 8), not as a Core change.

**If you decide otherwise.** Add `LEGACY_CONSENT` to the lawful-basis codes and say what a fiduciary must do when the principal does not respond.

## DG19: Consent Manager duties to the Board, and control transfer

**What the Rules say** (First Schedule, Part B). Item 11: publish information about promoters, directors, shareholders over 2 per cent and others. Item 12: have audit mechanisms and report their outcome to the Board periodically and when asked. Item 13: no transfer of control without the Board's previous approval. Rule 4: the Board registers, suspends and cancels.

**What the protocol gives.**
- Evidence an auditor can use: offline-verifiable audit bundles and the principal export (CON-001, REC-002), signed events, receipts and attestations.
- The Board's actions as registry statuses (`SUSPENDED`, `REVOKED`, `RETIRING`, `RETIRED`), honoured by every peer at request time (DIR-005, CON-005).

**Recommendation: out of the wire protocol.** Item 11 is website content; item 12 is the Consent Manager's own audit process and its reporting channel to the Board; item 13 is an approval the Board gives. None needs a message between Consent Managers and fiduciaries. The registry reflects the Board's decisions; how the registry operator learns of them is governance.

**Open and needs your view.**
- When the Board cancels a Consent Manager and names a successor, should peers route to it? v0.1 does not (`REVOKED` is never followed), which is the conservative reading and is marked **[LEGAL-REVIEW]**.
- Whether the Board's audit reporting should be able to ask a Consent Manager for a principal's chain in the equivocation sense of `docs/THREAT-MODEL.md` (T3) is a Board-process question.

## DG20: breach intimation

**What the Act says.** Section 8(6): on a personal data breach the fiduciary gives the Board and each affected principal intimation in the prescribed form and manner. It is the fiduciary's duty, not a Consent Manager's.

**What the Rules say.** Rule 7: the fiduciary intimates each affected principal (description, consequences, mitigation, safety measures, contact) and the Board (immediately, and in detail within 72 hours). Part B item 7: the Consent Manager takes reasonable security safeguards. A Consent Manager acts in a fiduciary capacity for the principal (item 8).

**What the protocol gives.** Nothing: it carries no breach message.

**Recommendation: out of v0.1.** Rule 7 runs from the fiduciary to its principals and to the Board, over the fiduciary's own channels and the Board's portal, not through a Consent Manager. Adding a message would put breach detail near a data-blind control plane. If it is wanted later, the candidates are (a) a signed notice from a processor to its fiduciary, so the fiduciary can evidence when it was told, and (b) a Consent Manager's notice to its own principals. Reserve the name `breach/1`.

**If you decide otherwise.** (a) is small and fits the data leg; (b) needs a principal-facing channel the protocol does not have.

## DG21: transfer of personal data outside India

**What the Act says.** Section 16: the Central Government may, by notification, restrict transfer to notified countries or territories. It is a restriction by notice, not a general permit, and a law with a higher degree of protection still applies (s.16(2)).

**What the Rules say.** Rule 15: personal data may be transferred outside India subject to requirements the Central Government specifies for making it available to a foreign State or an entity under its control.

**What the protocol gives.** Nothing. A data contract (DL-002) names purposes and field handling but not where the receiver operates.

**Recommendation: out of v0.1, low priority.** The duty is the fiduciary's and depends on orders that have not been published. If it becomes necessary, the natural place is a field in the data contract (the receiver declares the regions it processes in), which stays on the data leg and never reaches a Consent Manager.

**If you decide otherwise.** Add an optional `processing_regions` list to `data-contract.schema.json`; no Core change.

## Choices made while building the packs that you should confirm

These were judgement calls, recorded in `GAPS.md` against their rows.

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
