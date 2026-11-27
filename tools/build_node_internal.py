#!/usr/bin/env python3
"""Regenerate prep/DX-NODE-INTERNAL.md from the three DX-NODE-*.md sources in prep/."""
import re, pathlib
prep = pathlib.Path(__file__).resolve().parent.parent / "prep"
demote = lambda t: re.sub(r'^(#{1,5}) ', lambda m: '#' + m.group(1) + ' ', t, flags=re.M)
body = lambda f: (prep / f).read_text().split('\n', 1)[1]
head = '''# DX Node internal pack (not for the node team)

Version of 27 Nov 2026. Internal bundle of our working notes on DX Node: the changes, the whole-system test plan, the unit tests and the registry snapshot fields. **Do not send this to the node team.** It points into this repo and holds internal notes. What goes to them is `prep/DX-NODE-HANDOFF.md`.

> **Generated file.** Sources: `prep/DX-NODE-CHANGES.md` (Part A), `prep/DX-NODE-TEST-PLAN.md` (Part B) `prep/DX-NODE-UNIT-TESTS.md` (Part C) and `prep/REGISTRY-SNAPSHOT-FIELDS.md` (Part D). Edit those and run `python3 tools/build_node_internal.py`; do not edit this copy.

**Read in this order.**
1. Part A, "What we are trying to achieve" (five minutes).
2. Part A, Part 1: the read-only spikes. Do these before any code.
3. Part A, Part 2: the changes, with acceptance checks.
4. Part C: the unit tests and the mock registry, and Part D: the registry snapshot fields the mock must follow. Build these alongside each change; they are the gate before conformance.
5. Part B: how the whole reference implementation is tested after the gate, and what "ready" means.

**Decisions already taken.** Clean break from 0.3 (no upgrade path, no `LEGACY` role, CEF replaced not bridged). No `DPDP-*` headers on the node binding; `DX-P2P-SIG-V1` unchanged. Registry from a static signed file; the test registry is maintained in the spec repo. The test kit lives in the spec repo and is Python. No CI. v0.1 ships whitepaper, system design, specification, simulator and a reference implementation.

**References** (spec repo `dpdp-interop-spec`): `docs/SYSTEM-DESIGN.md` (section 6, section 8, Appendix A), `docs/WHITEPAPER.md`, `spec/`, `conformance/`, `simulator/`, `prep/GAPS.md` (section A and G2). Requirement ids (SIG-004, DIR-005, FAN-003 and so on) are defined in the system design Appendix A and in `spec/`.

---

# Part A. Change specification
'''
out = head + demote(body("DX-NODE-CHANGES.md")) + "\n\n---\n\n# Part B. Test plan\n" + demote(body("DX-NODE-TEST-PLAN.md")) + "\n\n---\n\n# Part C. Unit test specification\n" + demote(body("DX-NODE-UNIT-TESTS.md")) + "\n\n---\n\n# Part D. Registry snapshot field list\n" + demote(body("REGISTRY-SNAPSHOT-FIELDS.md"))
out = out.replace("specified in `prep/DX-NODE-UNIT-TESTS.md`. **Passing the Gate tests there starts", "specified in Part C. **Passing the Gate tests in Part C starts").replace("`prep/DX-NODE-TEST-PLAN.md` for how it will be tested", "Part B below for how it will be tested").replace("Test approach: `prep/DX-NODE-TEST-PLAN.md`", "Test approach: Part B (whole system) and Part C (unit tests)").replace("Companion to `prep/DX-NODE-CHANGES.md`, which lists", "Companion to Part A, which lists").replace("Companion to `prep/DX-NODE-CHANGES.md` (what changes) and `prep/DX-NODE-TEST-PLAN.md` (how the whole reference implementation is tested)", "Companion to Part A (what changes) and Part B (how the whole reference implementation is tested)").replace("Each change in `DX-NODE-CHANGES.md` names", "Each change in Part A names")
(prep / "DX-NODE-INTERNAL.md").write_text(out)
