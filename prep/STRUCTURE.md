# How the material is organised (v0.1)

Decided 27 Nov 2026. The audience includes government bodies that want compliance done in the simplest possible way. The proposal must not look complex at the front door. Depth is there, but it comes later.

## The reading path

| Step | Material | What the reader gets |
|---|---|---|
| 1. Concept | Whitepaper (`docs/WHITEPAPER.md`) | Anyone can read it and understand the idea. |
| 2. Architecture | System design (`docs/SYSTEM-DESIGN.md`) | A good introduction to how the parts fit. |
| 3. Visualise | Simulator (`simulator/`) | They watch the flows happen, guided, step by step. |
| 4. Confidence | Working prototype with DX Node | They see it run on a real implementation, which raises confidence. |
| 5. Deep dive | Advanced Topics section | Only when they are ready: edge cases, reviewer-level detail. |

## Rules that follow from this

- The front door is Core only. The extension packs are shown as optional and later.
- The simulator and README lead with the Core scenarios. Pack scenarios are labelled as optional extensions.
- Edge-case detail (for example the "without delay" wording, retained-for-purpose, refused-item stamps) goes to Advanced Topics, not into the whitepaper or the system design.
- A working DX Node version is necessary for step 4. It is the next big item.
- Do not add more edge cases for v0.1 unless they affect what the simulator or demo shows.

## To do

- [ ] Create the Advanced Topics section (location to decide, likely `docs/advanced/`) and move edge-case detail there.
- [ ] Write a one-page "Start here": what a Consent Manager and a fiduciary each must do in Core, in about five steps.
- [ ] Reorder the simulator scenario list and README so Core comes first.
- [ ] Working DX Node version (spikes S1–S5; needs the `tsi-dx-node` checkout location).
- [ ] C8: five scenarios end in "Something failed verification". Small fix (recipient-rejected stamp accepted without a bound item) so the simulator does not look like it fails. Awaiting go-ahead on the option.
- [ ] Remaining Act findings AC4–AC9 stay in `prep/GAPS.md` and are not front-door material.

## Takeaways from the reference set (draft, to revisit before publishing)

Drawn from the secondary sources in `spec/09-references.md` §9.3, now including the Mint CIO piece (S. Bagchi, 26 Nov 2026). Working notes, not release text. Check each point against the Act and Rules before any of it reaches the whitepaper.

### The case for CM interoperability (the line to reiterate)

1. **Consent is only as good as its propagation.** Mint's framing: a consent change must show up in applications, databases, cloud platforms and third-party processors, with evidence that it happened. One CM recording a choice is not enough if the choice cannot travel. This is the plainest statement of why interoperable flows matter.
2. **Proof, not a flag.** The burden of proving consent stays with the Data Fiduciary. A record of who agreed, to what purpose and when is needed. This supports signed, portable consent artefacts (PCA) as evidence rather than a database field.
3. **Withdrawal and erasure are the hard part.** Collection is a front-end job; withdrawal and erasure reach the backend and downstream processors. Signed, time-stamped withdrawal receipts and erasure confirmations are named as the way to build an auditable record. This lines up with the erasure and legal-hold protocol (§6).
4. **The market depends on how interoperability is defined and enforced.** Mint quotes the view that providers (discovery, middleware, erasure tools, auditors) will grow around shared CM infrastructure, and that the shape of the interoperability standard decides how. A published, open, tested profile is useful input to that.
5. **The Board standard is coming.** Rules Part A item 9 expects an independently certified interoperable platform against a Board-published standard, and Mint mentions APIs aligned to the Board's interoperability standards. Position this work as a candidate or compatible profile, not the standard, and keep `conformance/` ready as the certification hook.

### What each source adds

| Source | Takeaway for our work |
|---|---|
| Mint CIO (Bagchi) | Propagation plus evidence is the enterprise pain. Tamper-resistant audit trails. Fiduciary keeps the burden whether or not a CM is used. Fiduciaries should secure contractual access to their own copies of consent, refusal and withdrawal records. Distinguish a registered CM from a software vendor. A Chief Data Protection Officer is one speaker's suggestion, not an Act requirement. |
| ET Government (Verma) | A WITHDRAWN event is not an erasure guarantee; some processing continues under legitimate use. Adoption depends on low integration cost and simple withdrawal. |
| AK & Partners | Several CMs, same standards, no pooling of data between them, consent-log portability possible later. Supports CM migration and handle portability as an open topic. |
| OneTrust | Function, not product, decides whether registration is needed. Change of control needs Board approval, which may affect registry status. |
| FRS Labs | Sceptical view, written before the Rules. Useful as the objection list to answer in the FAQ. |
| Elets (AA fees) | Precedent for an interoperable intermediary regime and for adoption friction among smaller fiduciaries. No figures are used. |

### Where this feeds the material

- **Whitepaper (step 1):** one paragraph that opens with propagation and proof as the reason CM interoperability matters. Keep the wording simple and positive; log anything that reads as a missing feature in `prep/WHITEPAPER-GAPS.md`.
- **System design (step 2):** show the evidence trail (artefact, receipt, confirmation) as the thread through the diagrams.
- **Simulator (step 3):** the narration can use "know it, control it, prove it" style plain questions: did the change reach everyone, and is there proof?
- **Advanced Topics (step 5):** denial and sharing records, a principal-facing export, contractual access to records, change-of-control signal.

### Open before publishing

- [ ] Re-read each source once more; the Mint piece was read from pasted text only.
- [ ] Confirm which points can be cited in the whitepaper and which stay internal.
- [ ] Decide whether to quote the Mint "proof" argument directly or paraphrase it with the reference tag `[MINT-CM-ENTERPRISE-2026]`.
- [ ] Add the Mint points to `CM-REGISTRATION-NOTES.md` if we want the same table treatment as ET Government.
