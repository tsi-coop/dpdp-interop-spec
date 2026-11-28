# Consent Manager registration: notes from secondary sources

> **Status: working note, not normative.** Sources are blogs and trade press (see [spec/09-references.md](../spec/09-references.md) §9.3). Everything marked **[VERIFY]** must be checked against the DPDP Act 2023 and the DPDP Rules 2025 (G.S.R. 846(E)) before it goes anywhere near the spec. Read on 2026-11-23.

## VERIFIED against the Gazette text (G.S.R. 846(E), 13 Nov 2025; `docs/sources/DPDP_Rules_2025_English_only.pdf`)

This section supersedes the **[VERIFY]** marks below. Wording is from the PDF; "Part A/B item n" = First Schedule.

| Provision | Text (short) | Effect on the spec |
|---|---|---|
| Rule 1(3), 1(4) | Rule 4 in force one year after publication (13 Nov 2026); Rules 3, 5-16, 22, 23 at eighteen months (13 May 2027) | Dates confirmed. |
| Rule 4(1)-(2) | Application to the Board on particulars it publishes on its website; Board registers and **publishes the particulars on its website** | DIR-002/006 assumption still holds: a web list, no mandated machine-readable feed. |
| Rule 4(4)-(5) | Board may direct adherence, or after a hearing **suspend or cancel** registration | Maps to `SUSPENDED`/`REVOKED`. |
| Part A items 1, 4 | Indian company; net worth not less than two crore rupees | Confirmed. |
| Part A item 9 | **Independently certified** that the interoperable platform is consistent with **data protection standards and assurance framework published by the Board**, plus technical and organisational measures | The Board will publish an interoperability standard. Watch for it: it may overlap or conflict with this spec. |
| Part B item 1 | Consent can be given to a fiduciary **directly or through another Data Fiduciary** onboarded on the platform (illustration: user routes consent through bank B2 to B1) | Statutory model is **one CM platform with fiduciaries on it**. Our federated cross-CM relay is an extension, not stated in the Rules. |
| Part B item 2 | Sharing must be such that **contents are not readable by the CM** | Confirmed (data-blind). Wording is about content of shared personal data; identity and handle mapping are not addressed. |
| Part B item 3 | Record of (a) consents **given, denied or withdrawn**, (b) notices, (c) **sharing of personal data with a transferee** | **Possible gap.** FLO-004 says denial produces no PCA and no event. Check that CM-A also keeps a record of denials and of sharing. See below. |
| Part B item 4 | Principal gets access to the record and, on request, **machine-readable** copy; kept **at least seven years**, or longer by agreement or law | Seven years confirmed. A principal-facing export is not specified. |
| Part B item 6 | CM **shall not sub-contract or assign** performance of its obligations | Relevant to CM-B relay and processors. Legal review. |
| Part B items 7, 8 | Reasonable security safeguards; **fiduciary capacity** | Confirmed. |
| Part B items 9, 10, 13 | Conflict-of-interest limits (incl. directors holding interests in fiduciaries); **no transfer of control without previous Board approval** | Confirmed. Not modelled in the registry. |
| Part B item 11, 12 | Publish promoters, directors, >2% shareholders; periodic **audit reported to the Board** | Out of protocol scope. |
| Rule 7(2)(b) | **72 hours** detailed breach report to the Board | Applies to the **Data Fiduciary**. Whether a CM counts for this is a legal question. Penalty figures are in the Act's Schedule, not the Rules. |

### Spec items this raises
1. **Denials and sharing records (Part B item 3).** Rule requires a record of consents *denied* and of *sharing*. Our FLO-004 produces a signed denial notice but no event; confirm SIG-006 persistence covers denials and delivery of artefacts to fiduciaries. Likely a clarification, not a wire change.
2. **Sub-contracting (Part B item 6).** CM-B relaying a CM-A erasure directive is not obviously sub-contracting CM-A's obligations, but the spec should say so after legal review.
3. **Principal-facing machine-readable export (Part B item 4(b))** is not specified.
4. **Board-published standards (Part A item 9).** The Rules assume a Board standard and independent certification for interoperability. Our protocol should be positioned as a candidate or a compatible profile, not the standard.
5. **Cross-CM relay is outside the stated model (Part B item 1).** Keep describing federated routing as our extension (already stated in the spec).
6. `[LEGAL-REVIEW]` tags on Rule 4, seven-year retention and the dates can now cite the Gazette instead of being open.

## What the sources say

| Point | Source | Relevance to this spec |
|---|---|---|
| CM = single point of contact to give, manage, review, withdraw consent; accessible, transparent, interoperable platform (s.2(g)) | OneTrust, AK&P | Matches §2 definition. |
| Must be an Indian-incorporated company; foreign entities cannot register, but foreign investment/partnership is not barred | AK&P (Q5), OneTrust | Registry/directory: `domain` and entity are Indian; no spec change. |
| Eligibility in Rules "First Schedule, Part A"; minimum net worth INR 2 crore **[VERIFY]**; technical and operational capacity; fit management; conflict-of-interest controls | AK&P (Q2) | Out of protocol scope (DIR registration-context note). |
| Application to the Board with an **independent certification of interoperability and security**; Board may revoke | AK&P (Q2) | **Candidate learning**: an interoperability certification is a regulator-side hook for our `conformance/` suite. |
| Consent records kept at least **7 years** (longer if agreed or required by law) **[VERIFY]** | OneTrust | Already a `[LEGAL-REVIEW]` item in `prep/GAPS.md`. Our event/PCA retention should not be shorter. |
| Prior Board approval for change of control (merger, sale); Board approval to amend governance provisions; disclosure of promoters/shareholding | OneTrust | **New**: a change of control can alter a CM's `status`. Consider whether registry `SUSPENDED`/`REVOKED` semantics need a "control change pending" signal. Not in spec today. |
| Fiduciary capacity: act in the principal's interest, conflicts resolved in favour of the principal | AK&P (Q4) | Consistent with CM-A accountable to the principal (spec 01). |
| Captive CMs (a bank's or Big Tech's own CM) face strict scrutiny; independent directors, no shared executives | AK&P (Q3) | **New**: a fiduciary that is also owned by CM-B's parent is a conflict. Could be a registry attribute, not currently modelled. |
| Data blindness: CM sees consent metadata and account info, not the content of the data exchanged | AK&P (Q6) | Consistent with PRI-002 / §3.3. AK&P says "by rule" with no citation **[VERIFY]**. |
| Using a CM is optional for principals; fiduciaries need not integrate one but must honour consents and withdrawals routed through a registered CM | AK&P (Q1), OneTrust | **Check**: supports the federated model, but our "fiduciary integrates with one CM only" is an architecture choice, not law. Say so in §3. |
| Selling CMP software does not by itself require CM registration; function is the test | OneTrust | Useful for implementers' FAQ. |
| Multiple CMs, same standards, ideally interoperable; no pooling of data between CMs; consent-log portability "could be a feature in future" | AK&P (Q9) | Matches open gap 4 in AA-lessons.md (CM migration / handle portability). |
| Dates: CM provisions effective 12 months after notification (13 Nov 2026); fiduciary operational provisions at 18 months (13 May 2027) | AK&P (Q10) | Matches dates already in the spec. **Today is past 13 Nov 2026**: check whether the Board has opened applications. |
| Breach: report to Board and users, detailed report within 72 hours; penalties up to INR 250 crore | AK&P (Q7, Q8) | 72h is likely the general fiduciary breach rule, not CM-specific **[VERIFY]**. Our spec has no breach-notification flow. |

## ET Government article (A. Verma, 15 Nov 2026)

| Point | Relevance |
|---|---|
| **MeitY Secretary S. Krishnan launched the CM registration portal on 14 Nov 2026**; the framework took effect 13 Nov. Applications go through `dpbi.gov.in`. | **Answers the open question: registration is live.** The article does not say who has applied. |
| Board examines eligibility and **publishes the names of registered entities** | A published list is not necessarily machine-readable or signed. DIR-002/DIR-006 (signed registry snapshot) still stand until a feed exists. Watch `dpbi.gov.in`. |
| Indian-incorporated, minimum net worth INR 2 crore | **Second source for the figure** (AK&P was the first). Still **[VERIFY]** against Rule 4 / First Schedule. |
| Rules prescribe eligibility, technical safeguards, governance, conflict-of-interest limits; CMs keep records and operate **without access to the personal data** whose permissions they manage | Second source for data-blindness, still uncited. Consistent with PRI-002. |
| Withdrawal does not automatically end every legal basis to retain data; some processing is a "legitimate use" without consent; CMs must explain what withdrawal achieves | **Supports the erasure/legal-hold design (§6, HLD-*)** and PRI-004. Consider a user-facing note that a WITHDRAWN event is not an erasure guarantee. |
| Multilingual, accessible interfaces and simple withdrawal are adoption factors; fiduciaries must integrate without disproportionate cost | Supports the "fiduciary integrates with one CM" design and the Eighth Schedule notice item in prep/NOTES.md. |
| Next milestone **13 May 2027** (individual rights, fiduciary obligations, enforcement) | Matches the spec. |
| Penalty up to INR 250 crore for failing reasonable security safeguards | Same figure as AK&P. |

The article has no rule numbers, no interoperability standard, and no named technical specification. The page text pasted to us also contained an unrelated semiconductor-SEZ article, which was ignored. It is not a source.

## Things the sources do not support (do not cite)
- OneTrust gives no net-worth, audit, data-blindness or timeline detail and cites only s.2(g).
- AK&P cites one rule ("First Schedule, Part A"). Its localisation, fine-size and portability statements are hedged or speculative by its own wording.

## Not yet read
- AK&P's linked guide PDF (`akandpartners.in/_files/ugd/077257_971dfc2631e44aa1a48ede358d07a95f.pdf`), not fetched.

## Primary sources to get next (things you may not have)
1. **DPDP Rules 2025 text**, Rule 4 and First Schedule Parts A and B: the single source for net worth, conflict-of-interest, data-blind, audit and retention wording. Likely resolves most `[LEGAL-REVIEW]` tags. Get the gazette PDF from MeitY / egazette.gov.in.
2. **DPDP Act 2023, s.2(g), s.6(7)-(9)** (consent manager and accountability), plus s.27 (Board powers) and the Schedule of penalties.
3. **Board (DPBI) portal at `dpbi.gov.in`**: the registration portal is live (ET, 14 Nov 2026). Read the actual application form and evidence checklist, any interoperability certification requirement, and whether the published list of registered CMs is machine-readable (DIR-002/DIR-006 assume it isn't).
4. **MeitY FAQs / explanatory notes** on the Rules, if published.
5. **Sahamati and RBI AA material**, already linked in AA-lessons.md: the closest precedent for an independently certified, interoperable intermediary regime.
