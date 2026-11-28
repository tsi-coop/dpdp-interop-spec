# Simulator & Verifier (local)

Runs the real reference parties (three Consent Managers, two data fiduciaries, two processors and a registry) as separate local processes and draws every message between them. The fiduciary is whatever the scenario needs: a hotel by default, and a hospital, lender, school, online store or phone-banking line in the industry scenarios, which rename the parties and swap in that industry's purposes, notice and legal holds. The people, processors and Consent Managers are the same reference implementations throughout. Scenario files in `scenarios/` drive it. Start with the Core scenarios (S01 to S23); the extension pack scenarios (S24 to S29) and the industry scenarios (S30 to S43) are optional and come later, and the picker lists them in that order.  each step carries checks tagged with requirement ids, which feed the coverage panel.

> This tool demonstrates and tests interoperable behaviour against a test trust root, with synthetic data and test keys. It does not certify compliance with the DPDP Act or Rules.

```
python3 simulator/serve.py            # UI at http://127.0.0.1:8700
python3 simulator/run.py --list       # headless
python3 simulator/run.py S01 S17      # run some scenarios
python3 simulator/run.py --all        # all of them (about 2.5 minutes)
```

If the simulator is killed without a clean exit, its party processes can be left running on ports 9100 to 9107 and would answer the next run with old records; it now refuses to start and says so. Clear them with `pkill -f simulator/parties/ref/`.

Needs Python 3 and the packages the demo already uses. Local only: it binds 127.0.0.1. Scenario files are trusted local content (checks are Python expressions).

Scenarios carry an optional `profile` (the purposes, data categories, notice text and statutory-hold categories of an industry) and a `world` (the fiduciary's name, id and domain, the transferee, the processors' contracts, pull-mode processors). Industry scenarios S30 to S40 use them: hospital, lender, school, e-commerce and a voice-channel call. Hold codes for hospital and school records are placeholders; no statute is asserted for them.

The UI is a guided path: **1 Scenario** (pick one), **2 Brief** (who is involved and the journey), **3 Walk**, **4 Verify** and **5 Explore**.

**Walk** is two panes with no overlay. The right-hand **Narration pane** is the only thing that drives it: **Next** and **Previous** step through the scenario, and nothing else on the screen moves on its own. Each step begins with who is involved and the person's action; the principal's decision is applied for you using the scenario's own choice, and the phone shows the consent form with **Accept** pressed. Next then reveals the messages between the parties one at a time, each with a plain-English description and its result. The left-hand **Flow pane** shows whatever the current beat needs: the fiduciary's front desk (hotel desk, hospital desk, loan desk, school office...) when the person checks in, the principal's phone when they decide, the Inspector (payload, signature and schema checks, the rules the message exercises) for a message between systems, and the live phone or desk at the end of a step beside the sequence diagram, in which the current message is highlighted. A step ends with the checks it proved. Clicking an arrow in the diagram opens that message in the Inspector until you press Next or Previous. The screen updates only when you press a button; it does not poll while nothing is running. After the last step, Next becomes **Verify the records**.

**Verify** uses the same two panes, with the evidence on the left and the narration on the right. It names the consent artefact it is verifying, then goes stage by stage (signatures and keys, consent and notice, the event chain, relay attestations, erasure receipts and holds, rights and sharing, and that no Consent Manager or the registry holds personal data), showing the real checks that ran with their rule ids and explaining in plain language how each stage is checked. A final **tamper** step alters one flag in a copy of the signed consent without re-signing and shows the verification fail (`SIG-002`, and `RLY-002` for the relay stamps that bind to it). It works mid-journey and skips stages not reached.

The last Verify beat leads to one place: **Explore**. It is the same world, free-form: principal screen, parties, playground with faults, a bundle verifier and coverage. It is where the tool offers **Try another scenario** (which deletes the current session's state) and **Stop and exit**.

Not built: verifying a third-party implementation; rewinding or replaying a session (the trace can be exported through `/api/runs/<id>/export`; there is no button for it in the guided walk); withdrawing a single purpose (the reference fiduciary treats any directive as a full withdrawal); a guardian giving the original consent (REP-004); the fiduciary's signed processor listing for access (RGT-005, optional).
