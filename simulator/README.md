# Simulator & Verifier (local)

Runs the real reference parties (two Consent Managers, a hotel, two processors, a registry) and draws every message between them. Scenario files in `scenarios/` drive it; each step carries checks tagged with requirement ids, which feed the coverage panel.

> This tool demonstrates and tests interoperable behaviour against a test trust root, with synthetic data and test keys. It does not certify compliance with the DPDP Act or Rules.

```
python3 simulator/serve.py            # UI at http://127.0.0.1:8700
python3 simulator/run.py --list       # headless
python3 simulator/run.py S01 S17      # run some scenarios
python3 simulator/run.py --all        # all of them (about 2 minutes)
```

Needs Python 3 and the packages the demo already uses. Local only: it binds 127.0.0.1. Scenario files are trusted local content (checks are Python expressions).

Scenarios carry an optional `profile` (the purposes, data categories, notice text and statutory-hold categories of an industry) and a `world` (the fiduciary's name, id and domain, the transferee, the processors' contracts, pull-mode processors). Industry scenarios S30 to S40 use them: hospital, lender, school, e-commerce and a voice-channel call. Hold codes for hospital and school records are placeholders; no statute is asserted for them.

UI tabs: **Scenarios** (play or step through, sequence diagram, inspector with JWS decode and schema check, export a run), **Principal screen** (a mock consent app plus the hotel desk), **Parties** (what each party holds, with a check that no Consent Manager holds personal data), **Playground** (send any message, inject clock skew, faults, processor behaviours, registry status), **Verify** (check a captured or pasted bundle offline, or tamper with it first and see the verifier name the broken rule), **Coverage** (requirements exercised by this session's runs; TLS binding is marked not simulated).

Not built: verifying a third-party implementation.
