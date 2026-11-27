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
