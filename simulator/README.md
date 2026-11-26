# Simulator & Verifier (local)

Runs the real reference parties (two Consent Managers, a hotel, two processors, a registry) and draws every message between them. Scenario files in `scenarios/` drive it; each step carries checks tagged with requirement ids, which feed the coverage panel.

> This tool demonstrates and tests interoperable behaviour against a test trust root, with synthetic data and test keys. It does not certify compliance with the DPDP Act or Rules.

```
python3 simulator/serve.py            # UI at http://127.0.0.1:8700
python3 simulator/run.py --list       # headless
python3 simulator/run.py S01 S17      # run some scenarios
python3 simulator/run.py --all        # all of them (about 2.5 minutes)
```

Needs Python 3 and the packages the demo already uses. Local only: it binds 127.0.0.1. Scenario files are trusted local content (checks are Python expressions).

Scenarios carry an optional `profile` (the purposes, data categories, notice text and statutory-hold categories of an industry) and a `world` (the fiduciary's name, id and domain, the transferee, the processors' contracts, pull-mode processors). Industry scenarios S30 to S40 use them: hospital, lender, school, e-commerce and a voice-channel call. Hold codes for hospital and school records are placeholders; no statute is asserted for them.

The UI is a guided path with a stage rail you can move along freely: **1 Scenario** (pick one), **2 Brief** (who is involved and the journey), **3 Walk** (Next, Next, with the sequence diagram, payloads, signature and schema checks, and the rules each message exercises; the principal's decisions are real clicks on a phone mock beside the diagram, with the scenario's suggested decision pre-filled, a "Decide for me" button and "Play to the end"; a Hotel desk panel shows what the fiduciary does under each purpose, blocked or allowed from the consent it holds; a My rights section lets the principal file a grievance, correct her email, request her record, or have a nominee withdraw, and follow each on a tracker), **4 Verify** (verifies, from the live state, every consent artefact the Consent Managers hold: signatures, consent and notice, the event chain, relay attestations, erasure receipts and holds, rights and sharing, and that no Consent Manager holds personal data; it works mid-journey and marks stages not reached yet; "Tamper, then verify" shows a check fail on purpose), and **5 Explore** (the same world, free-form: principal screen, parties, playground with faults, a bundle verifier, and coverage). Starting another scenario deletes the current session's state.

Not built: verifying a third-party implementation; rewinding or replaying a session (Export run saves the trace); withdrawing a single purpose (the reference fiduciary treats any directive as a full withdrawal); a guardian giving the original consent (REP-004); the fiduciary's signed processor listing for access (RGT-005, optional).
