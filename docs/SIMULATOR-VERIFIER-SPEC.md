**DPDP Consent Managers: A Proposed Interoperability Protocol**

# Simulator & Verifier

**Functional specification (draft)**

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

> **Scope for v0.1:** the tool that ships is the Simulator & Verifier. The drag-and-drop Scenario Builder (section 18) is a possible later front end and is **not part of v0.1**. Sections 7.1 to 7.9 (diagram, inspector, party view, data editor, plugins, faults, coverage) are the run views, and scenarios are plain files (7.5).
>
> Working draft, not normative. Status: **local build working (26 Nov 2026)**: 44 scenario files, including pull-mode erasure, the role lock, eleven industry scenarios (hospital, lender, school, e-commerce, voice) and three rights scenarios (grievance, correction, access), run the real reference parties, with a sequence diagram, inspector, party view, guided path (brief, a two-pane walk driven by Next and Previous with the principal's decisions applied for the person, and a two-pane verification from the live state that explains each stage and a tamper test), principal phone, playground and coverage panel; verifying a third-party implementation is not built. Decisions taken: local only, a principal screen, a one-line disclaimer, scenario files drive the tool, polling rather than server-sent events, and faults injected inside the parties. Written 2026-11-24. Supersedes the "report-first" framing in `DPDP-CM-INTEROPERABILITY-WHITEPAPER.md` section 7: the simulator is now the first deliverable and the verifier builds on it. No compliance claim anywhere in the tool.

## 1. Purpose

Let anyone **see** the DPDP interop protocol work, with real signed messages and real data, then **try** to break it, then **plug their own system in**. If people can watch a consent travel Principal → CM-A → CM-B → Fiduciary → Processors and see what each party can and cannot see, they will move on to technical testing by themselves.

Three jobs, in this order:

| Job | Audience | Outcome |
| :-- | :-- | :-- |
| **Explore** | Architects, product, legal, regulators | Understand the flow, the data-blindness rule and the failure behaviour without reading the spec |
| **Experiment** | Engineers | Change data, parties and faults; see exactly which rule triggers which error |
| **Verify** (phase 4) | Implementers | Plug a real processor, CMS or CM in as the system under test (SUT) and get a per-requirement result |

One engine, two front ends: **Explore mode** (interactive) and **Verify mode** (scripted, report). Scenarios, message recorder and checks are shared.

## 2. Non-goals

* Not a production consent manager, not a compliance tool, not a certification. No claim that a run "proves" conformance or legal compliance.
* Not a hosted public service in v0.1 (self-hosted, local). Hosting is a separate decision.
* No real personal data. The tool ships synthetic data only and warns if a real-looking value is typed (see 7.3).
* No TLS / mTLS in v0.1 (SEC-001 is shown as `NOT SIMULATED`).
* Does not replace `simulator/parties/` or `conformance/`; reuses both.

## 3. Principles

1. **Real, not animated.** Every arrow in the diagram is a real HTTP message with real signatures, produced by the reference actors. The UI never fakes a step.
2. **Show the evidence.** Every message is clickable: headers, body, decoded JWS, schema used, validation result, requirement IDs.
3. **Data blindness is visible.** A per-party "what this party holds" view is a first-class feature, not a footnote.
4. **Every failure names its rule.** Error code, requirement ID, spec section, one-line reason.
5. **Honest limits on screen.** A permanent banner: demonstrator, plaintext HTTP, test keys, heuristic PII guard.
6. **Deterministic and replayable.** A run is a seed + scenario + inputs; the same inputs reproduce the same trace. Runs export to a file and re-open.

## 4. Users and primary journeys

| # | Journey | Steps |
| :-- | :-- | :-- |
| J1 | "Show me the flow" | Open app → pick *Standard consent and withdrawal* → Begin the walk → press Next to follow each action and each message in the narration pane, then Verify |
| J2 | "What does the CM actually see?" | During/after a run, switch the *Party view* to CM-A, CM-B, Fiduciary, CRM; compare what each holds |
| J3 | "Can personal data leak?" | Pick *Data blindness* → edit the consent request → paste an email in a purpose description → see `ERR_PII_IN_PAYLOAD` and which rule fired |
| J4 | "What if a processor is down?" | Pick a processor behaviour (flaky/down) → run withdrawal → see retries, escalation, `INCOMPLETE_PROCESSOR_UNCONFIRMED`, later a chained final receipt |
| J5 | "Try an attack" | Pick *Tampered PCA* / *Replay* / *Off-domain callback* / *Suspended CM* → run → see the exact refusal |
| J6 | "Use my processor" | Add a processor by URL or plugin file → run *Erasure with legal hold* → see its acks judged (phase 3 explore, phase 4 verify) |
| J7 | "Share what I saw" | Export the run (`.dpdp-run.json`) → a colleague opens it and replays it, offline |

## 5. Concepts

| Term | Meaning |
| :-- | :-- |
| **World** | The set of running actors for a run: registry, CMs, fiduciary, processors, fault proxy |
| **Actor** | One simulated party (reference implementation from `simulator/parties/ref/`) or an external one (SUT / plugin) |
| **Scenario** | A named, data-defined script: world, inputs, steps, expected outcomes, requirement IDs |
| **Run** | One execution of a scenario with chosen inputs; produces a **trace** and an **audit bundle** |
| **Trace** | Ordered list of every message and internal event, with timestamps, parties, payloads, results |
| **Party view** | What one actor stores or has received, derived from the trace and actor state |
| **Plugin** | A processor (later CMS/CM) not built into the simulator: built-in behaviour, Python file or URL |
| **Fault** | A deliberate disturbance injected at the proxy or an actor (delay, drop, replay, skew, down, suspend) |

## 6. Architecture

```
 Browser UI (single page, plain HTML/JS)
   │  REST (control)            ▲ Server-Sent Events (live trace)
   ▼                            │
 Controller (Python stdlib http.server, simulator/serve.py)
   ├─ Scenario engine   loads scenarios/*.yaml|json, drives steps, evaluates expectations
   ├─ World manager     starts/stops actors, assigns ports/domains, seeds keys and clock
   ├─ Trace bus         collects events from every actor (see 6.2), serves SSE + export
   ├─ Fault proxy       optional hop in front of any actor: delay / drop / dup / replay / skew
   ├─ Party-view builder, Verifier adapter (calls conformance/verify.py), Exporter
   ▼
 Actors (existing simulator/parties/ref/*.py, run as subprocesses): registry, cm (x N), fiduciary, processor (x N)
 + external actors (SUT/plugins) reached by URL
```

### 6.1 Reuse
* Actors: `simulator/parties/ref/registry.py`, `cm.py`, `fiduciary.py`, `processor.py`, plus `common.py` (signing, PII guard, replay check, HTTP app).
* Offline checks: `conformance/verify.py`. Schemas: `schemas/`. Examples: `examples/`.
* The demo's existing control endpoints become the controller's levers: `/ops/checkin`, `/ops/checkin-raw`, `/ops/retry-erasure` (fiduciary); `/admin/respond`, `/admin/withdraw`, `/admin/pending`, `/admin/bundle` (CM); `/admin/down` (processor); `/admin/status` (registry).

### 6.2 Required changes to the reference actors (small)
1. **Trace emission.** `App._do` already appends to `app.log`; extend it to also POST `{actor, direction, method, path, headers, body, status, response, t}` to `DPDP_TRACE_URL` if set. Do the same in the outbound `call()` so both ends of every hop are recorded. No-op when the variable is unset, so `simulator/run.py --all` is unchanged.
2. **Correlation.** Add `X-Trace-ID` (simulator-only header) propagated by actors so a hop can be linked to its cause. Not part of the protocol.
3. **Injectable clock.** `now()` reads `DPDP_CLOCK_OFFSET` (seconds) so skew and expiry can be tested without waiting.
4. **Processor behaviours** (section 8) selected by `--behaviour` or `/admin/behaviour`.
5. **State dump.** Each actor exposes `GET /admin/state` (processor already does) returning what it stores, for the party view.

### 6.3 Technology
Python 3 standard library for the controller (no framework), `jsonschema` and `cryptography` already required, plain HTML/CSS/JS with inline SVG for the UI (no build step, no CDN, works offline). One command: `python3 simulator/serve.py` → `http://127.0.0.1:8700`. Docker image later.

## 7. Functional requirements

IDs `SIM-*`, MUST/SHOULD for the simulator's own behaviour (not protocol requirements).

### 7.1 Live sequence diagram
* **SIM-001** The UI MUST draw a lane per actor and one arrow per real message, in arrival order, animated as the run proceeds.
* **SIM-002** Controls: **Next** and **Previous** only, in a narration pane beside the flow pane. Each press moves one beat: the start of a step (who is involved and the person's action), then each message in turn, then the step's checks. The flow pane shows the logical view for the beat (front desk, principal's phone, inspector, live state) and the sequence diagram highlights the current message. The screen changes only on a press. At the end Next becomes Verify. Play, Pause, Speed and Restart are not offered in the guided walk.
* **SIM-003** Each arrow MUST show a short label (for example `POST /consent/request`, `PCA`, `erasure directive`, `signed ack`) and a status colour: green accepted, red refused (with error code), amber retried, grey internal.
* **SIM-004** Clicking an arrow MUST open the **message inspector** (7.2). Hovering shows the requirement IDs the message exercises.
* **SIM-005** Time-gap markers ("two weeks later") and the scenario's phase bands MUST be shown, matching the 14-step flow used in the intro video.
* **SIM-006** A step list beside the diagram MUST narrate each step in one plain sentence, linked to the spec section.

### 7.2 Message inspector
* **SIM-010** Show: sender, receiver, method/path, headers (`X-Request-ID`, `X-Timestamp`), body (pretty JSON), HTTP status, response body.
* **SIM-011** For JWS values: show decoded header and payload, the `kid`, the `typ`, the signer's `iss`, and the signature check result against the signer's JWKS.
* **SIM-012** Show the schema applied and the validation result; for refusals, the error code and the requirement ID.
* **SIM-013** "Why was this refused?" panel: error code → spec section → one sentence.
* **SIM-014** Copy as `curl` / copy JSON, so an engineer can reproduce the call against their own system.

### 7.3 Data and inputs
* **SIM-020** The **data editor** MUST let the user edit, per scenario: principal alias and CM; fiduciary; purposes (description, data categories, retention); which purposes the principal grants or denies; the personal data held by the fiduciary (name, email, phone, invoice record); legal-hold basis.
* **SIM-021** Provide **data presets**: *Clean* (opaque tokens only), *Leaky* (email in a purpose description), *Extra field* (unknown property), *Phone in free text*, *Bad handle*, *Large categories list*. Presets can be edited after loading.
* **SIM-022** All shipped data MUST be synthetic. If the user types something that looks like a real email/phone/Aadhaar-like number, show a warning "use synthetic data only"; the tool MUST NOT persist or transmit it outside the local run.
* **SIM-023** The user MUST be able to send a **raw request** (edit JSON before sending) to any protocol endpoint of any actor, with valid or invalid signatures, to see the response.
* **SIM-024** Data types supported at launch: consent request (purposes/retention), PCA payload, consent event, erasure request, processor directive, processor ack, receipt, directory entry, registry snapshot, denial notice. Each has a schema-aware editor with live validation against `schemas/`.

### 7.4 Party view (data blindness)
* **SIM-030** A **Party view** switcher (Principal, CM-A, CM-B, Fiduciary, each processor, Registry) MUST show, for the current step, what that party **holds** (state) and **has received** (messages).
* **SIM-031** Each field shown MUST be tagged: `personal data`, `opaque token`, `public/protocol metadata`, `signature`. Personal data appearing at a CM or the registry MUST be flagged in red (it never should).
* **SIM-032** A **Compare** view shows the same moment for two or more parties side by side, for example CM-A vs Fiduciary vs CRM.
* **SIM-033** A data-blindness **assertion strip** MUST show live: "CM-A holds 0 personal-data content fields (identity and consent records only)", "CM-B holds 0 consent records", "CRM holds data only under token tok_...". Counts come from actor state, not from the UI.
* **SIM-034** The strip's wording MUST say "observed in this run", never "guaranteed" (the PII guard is a heuristic: see 12).

### 7.5 Scenario library
* **SIM-040** Scenarios are data files in `simulator/scenarios/` (format in section 9), listed in a picker with title, one-line goal, requirement IDs and difficulty tag (Basics, Failure, Attack).
* **SIM-041** Launch catalogue (all derivable from the existing demo steps):

| ID | Scenario | Shows | Requirements (examples) |
| :-- | :-- | :-- | :-- |
| S01 | Standard consent and withdrawal | Full 14-step flow, signed PCA, events, fan-out, signed receipt | FLO, EVT, FAN, RCP |
| S02 | Granular consent | KYC granted, marketing denied; only granted purposes reach processors | FLO-002 |
| S03 | Denial of a required purpose | Signed denial notice, no PCA | FLO-004 |
| S04 | Erasure with legal hold | `PARTIAL_WITH_LEGAL_HOLD`, purged vs retained with basis code | RCP, HLD |
| S05 | Processor unreachable | Retry, `ERR_PROCESSOR_UNREACHABLE`, `INCOMPLETE`, later chained final receipt | FAN-003, RCP-003 |
| S06 | Data blindness | Leaky/extra-field payloads refused; CMs hold no personal-data content (identity and consent records only) | PRI-002, BLD-001 |
| S07 | Tampered PCA | `ERR_INVALID_JWS_SIGNATURE` | SIG-003 |
| S08 | Replay | duplicate `X-Request-ID` / stale timestamp → `ERR_REPLAY_DETECTED` | SEC-002, SIG-004 |
| S09 | Invalid handle / unknown handle | `ERR_INVALID_HANDLE_FORMAT`; anti-enumeration | SEC-003 |
| S10 | Unregistered or suspended CM | `ERR_CM_NOT_REGISTERED`, no stale cache | DIR-004, DIR-005 |
| S11 | Off-domain callback | Rejected | DIR-007, FLO-003 |
| S12 | Many CMs, one integration | Fiduciary with one CM obtains PCAs from two others | DIR |
| S13 | Delay attribution | Relay attestation and timeline pin the delay on the failing hop | RLY-001..003 |
| S14 | Offline audit | Export bundle; verifier replays chain; tamper detected | conformance |
| S15 | Pull-mode processor | (needs new demo step, see 13) | FAN-006..008 |
| S16 | Notice and withdrawal link | A notice whose link was swapped after hashing is refused; the PCA carries the fiduciary's link | NTC-001, NTC-002 |
| S17 | Withdrawal at the fiduciary's portal | The fiduciary stops first; CM-A signs; four hops attested; the same request twice is one event; a widening request is refused | WFD-001..006 |
| S18 | Failed dispatch | CM-B cannot reach the fiduciary and returns a signed `DISPATCH_FAILED`; CM-A records `ESCALATED` | RLY-004, RLY-005 |
| S19 | Expiry | The fiduciary stops at `exp` before any event reaches it; CM-A refuses to sign `EXPIRED` early; the receipt (trigger `EXPIRY`) binds to the event | EXP-001..004 |
| S20 | An unsupported extension | A message for a pack the receiver does not advertise is refused with 501, never ignored | EXT-001, EXT-002, DIR-008 |
| S21 | The data leg | A processor refuses no basis, a purpose outside its contract, and the handle as the subject | DL-001..003 |
| S22 | Retention holds | Fiduciary and processor report `MIN_RETENTION_LOGS`; the verifier checks the receipt includes the processor's hold | RET-001, RET-002 |
| S23 | CM exit routing | A `RETIRING` CM is served, a `RETIRED` one routes to its successor, `SUSPENDED` is never followed; the bundle verifies offline | CON-001, CON-002, CON-005 |
| S24 | Representation (pack) | A nominee withdraws; a guardian without verification is refused | REP-001..003 |
| S25 | Lawful basis and direct consent (pack) | A consent with no CM, signed by the fiduciary; a lawful-basis data message accepted by one processor and refused by one that lacks the pack | LBS-001..005, DL-008 |
| S26 | Renewal and purpose served (pack) | A renewal supersedes the old PCA; another principal's artefact cannot be renewed; a served purpose is erased on the fiduciary's initiative | LCY-001..006 |
| S27 | Rights and grievance (pack) | A chained grievance; a reopened record refused; a correction on the data leg; the principal export | RGT-001..008, REC-001, REC-002 |
| S28 | Sharing between fiduciaries (pack) | One PCA names source and transferee; the source sends data directly and relays a signed notice; a stranger is refused | SHR-001..005 |
| S29 | Moving to another CM (pack) | `TRANSFERRED`, a chunked hand-over verified before import, the successor's events chaining from it | LCY-007..010 |

*S16 to S29 correspond to steps of the current demo and are derivable from them; S24 to S29 exercise extension packs and need a world whose actors advertise them.*

* **SIM-042** Each scenario has: a plain-language goal, the cast, the steps, **expected outcome**, and a "what to notice" box. After a run the UI shows PASS/FAIL against the scenario's expectations (Explore mode: informational; Verify mode: the report).

### 7.6 Actors and plugins
* **SIM-050** The **World builder** lets the user choose: number of Consent Managers (names, `cm_id`, domain), principals per CM, fiduciaries, processors (1..N), and which actor is the SUT (none in Explore mode).
* **SIM-051** **Built-in processor behaviours** (select per processor, switchable mid-run):

| Behaviour | Effect |
| :-- | :-- |
| `good` | Erases, returns a correct signed ack |
| `slow` | Responds after a configurable delay |
| `flaky` | Fails N times, then succeeds |
| `down` | Returns 503 until switched back (existing `/admin/down`) |
| `no-ack` | Erases but returns no ack |
| `bad-ack-token` | Ack bound to the wrong item |
| `bad-ack-signature` | Ack signed with an unregistered key |
| `unsigned-ack` | Plain JSON status instead of a signed ack (the pattern the spec replaced) |
| `leaky` | Stores or echoes personal data it should not hold |
| `pull` | Pull-mode processor polling `GET .../processor/erasure/pending` (needs new demo support) |

* **SIM-052** **Plugin by file:** a Python file implementing the processor interface (`on_store`, `on_erasure(directive) -> ack_or_error`, `jwks()`), loaded in a sandboxed subprocess with a timeout and no network except the simulated world. A template is generated by "New processor".
* **SIM-053** **Plugin by URL:** register an external service by base URL and JWKS URL; the simulator routes directives to it through the fault proxy. This is the bridge to Verify mode.
* **SIM-054** Plugin registration adds the processor to the test registry/fiduciary config for that run only. Nothing is stored beyond the run unless exported.
* **SIM-055** Later phases: CMS plugin (fiduciary role) and CM plugin, same two mechanisms.

### 7.7 Fault injection
* **SIM-060** Fault panel (per actor or per hop): add latency, drop request, drop response, duplicate request, replay a past request, corrupt a signature byte, shift an actor's clock, take an actor down, suspend a CM in the registry.
* **SIM-061** Faults can be applied live (buttons) or scripted in a scenario at a named step.
* **SIM-062** Every fault appears in the trace as its own marked event, so cause and effect are visible.

### 7.8 Evidence, export, replay
* **SIM-070** Export a run as `.dpdp-run.json`: seed, scenario id, inputs, trace, party snapshots, audit bundles, versions of spec/schemas/simulator.
* **SIM-071** Import re-opens it read-only in the same UI (diagram, inspector, party view) with no actors running.
* **SIM-072** "Verify offline" runs `conformance/verify.py` on the audit bundle in the UI and lists the checks (signatures, hash chain, receipt, acks, attestation) with requirement IDs; "Tamper and re-verify" shows detection.
* **SIM-073** Export also offers: the trace as Mermaid sequence-diagram text, and a single-page HTML snapshot for sharing.

### 7.9 Requirement coverage panel
* **SIM-080** A panel lists the requirement IDs of `spec/requirements.json` (136 at the time of writing), grouped by tier: Core, and each extension pack (`representation/1`, `lawful-basis/1`, `lifecycle/1`, `rights-grievance/1`, `fiduciary-sharing/1`). Each is marked `exercised in this run`, `exercised, refused as expected`, `not exercised`, or `not simulated` (for example SEC-001). Clicking opens the spec text.
* **SIM-081** This panel is the seed of the Verify-mode report. It never uses the words "compliant" or "certified". A result is reported by tier, as `conformance/run.py` does: `core: PASS; lifecycle/1: PASS; packs not exercised: ...`. A system under test is judged on Core and on the packs it advertises in its directory entry, and never on a pack it does not advertise.

### 7.10 Verify mode (phase 4, outline)
* **SIM-090** Same scenarios, with the SUT in a chosen role; the runner asserts the scenario's expectations on the SUT's responses, outbound calls and audit bundle.
* **SIM-091** Output: JSON + HTML report with per-requirement `PASS / FAIL / NOT TESTED` and a result for Core and for each pack, evidence (message, rule), suite and spec versions, and the disclaimer "test result against a test trust root; not a certificate or compliance claim".
* **SIM-092** CLI: `python3 simulator/run.py --scenario S04 --sut-url ... --role processor --out report/`; usable in CI.

### 7.11 Non-functional
* **SIM-100** Runs offline on Linux/macOS/Windows with Python 3.10+; no external services.
* **SIM-101** Cold start under 5 s; a scenario run under 15 s; UI handles traces up to 2,000 messages.
* **SIM-102** The controller binds to `127.0.0.1` by default; a visible flag is needed to bind elsewhere. No authentication in v0.1, so it MUST NOT be exposed publicly.
* **SIM-103** Plugin files run in a subprocess with CPU/time limits; plugins cannot read the controller's files or keys.
* **SIM-104** Accessibility: keyboard stepping, colour-blind-safe status marks (icon plus colour), readable at 1280 px.
* **SIM-105** Every screen shows the demonstrator banner (section 12).

## 8. Screens (low-fidelity)

```
┌ DPDP Interop Simulator ───────────────  [Scenario ▾ S01]  [Data ▾]  [World]  [Faults]  [Export] ┐
│ ⚠ Demonstrator: plaintext HTTP, test keys, synthetic data, heuristic PII guard. │
├───────────────────────────────────────────────┬──────────────────────────────────────────────────┤
│  Sequence diagram                              │  Right panel (tabs)                              │
│  Principal  CM-A   CM-B  Fiduciary  CRM  SMS   │   • Step narration                               │
│     │        │      │       │        │    │    │   • Message inspector (headers/body/JWS/schema)  │
│     │──1────▶│      │       │        │    │    │   • Party view  [CM-A ▾]  (holds / received)     │
│     │        │──2──▶│──3───▶│        │    │    │   • Requirement coverage                         │
│     ⋮                                          │                                                  │
├───────────────────────────────────────────────┴──────────────────────────────────────────────────┤
│ ▶ Play  ⏸  ⏭ Step  ⏮ Back  Speed 1x   ── timeline ─────●───────────  Content-blind: CM-A 0 content fields │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Other screens: **Data editor** (schema-aware JSON with presets and live validation), **World builder** (actors, domains, SUT, plugins), **Faults** (per hop), **Compare** (party views side by side), **Coverage** (48 requirements), **Export/Import**.

## 9. Scenario file format (draft)

```yaml
id: S06
title: Data blindness
goal: Show that personal data cannot ride in protocol payloads and is never held by CMs
level: Failure
requirements: [PRI-002, BLD-001, SEC-003]
world:
  cms: [{name: Nidhi, role: principal_cm}, {name: Kaveri, role: fiduciary_cm}]
  fiduciary: Deccan
  processors: [{id: crm, behaviour: good}, {id: sms, behaviour: good}]
inputs:                      # defaults for the data editor
  principal: rohan@nidhicm.example.in
  purposes: [{id: kyc, grant: true}, {id: marketing, grant: false}]
  personal_data: {email: rohan.test@example.in, phone: "+91 90000 00000"}   # synthetic
steps:
  - id: 1
    do: fiduciary.consent_request
    with: {preset: clean}
    expect: {status: 202}
    notice: "Request carries purposes and tokens only"
  - id: 2
    do: fiduciary.consent_request_raw
    with: {preset: leaky}               # email inside a purpose description
    expect: {status: 400, error: ERR_PII_IN_PAYLOAD, requirement: BLD-001}
  - id: 3
    do: assert.party_holds
    with: {party: nidhi, personal_fields: 0}
    expect: {ok: true}
```

Step verbs (initial): `fiduciary.consent_request[_raw]`, `principal.respond`, `principal.withdraw`, `fiduciary.retry_erasure`, `processor.set_behaviour`, `fault.apply`, `registry.set_status`, `clock.shift`, `wait`, `assert.message`, `assert.party_holds`, `assert.receipt_status`, `assert.verifier_ok`. Each verb maps to an existing demo endpoint or a trace query.

## 10. Controller API (draft)

| Method / path | Purpose |
| :-- | :-- |
| `GET /api/scenarios`, `GET /api/scenarios/{id}` | List and read scenarios |
| `POST /api/runs` `{scenario, inputs, world, plugins, seed}` | Create and start a run |
| `POST /api/runs/{id}/control` `{play|pause|step|back|speed}` | Playback control |
| `GET /api/runs/{id}/events` (SSE) | Live trace stream |
| `GET /api/runs/{id}/trace`, `/party/{actor}?at=n`, `/coverage`, `/bundle` | Query results |
| `POST /api/runs/{id}/fault` | Inject a fault live |
| `POST /api/runs/{id}/raw` `{actor, method, path, headers, body}` | Raw request |
| `POST /api/runs/{id}/verify` | Run `conformance/verify.py`, optionally tamper first |
| `GET /api/runs/{id}/export`, `POST /api/import` | Export / import |
| `POST /api/plugins` | Register processor plugin (file or URL) |

## 11. Repository layout (proposed)

```
simulator/
  serve.py            controller (stdlib)
  engine.py           scenario engine, world manager, trace bus, party-view builder
  proxy.py            fault proxy
  scenarios/*.yaml    S01 … S15
  presets/*.json      data presets
  plugins/template_processor.py
  ui/index.html, app.js, style.css
  README.md
```
`simulator/parties/ref/` stays the single set of reference actors; changes there are limited to 6.2 and keep `simulator/run.py --all` green.

## 12. Honest limits (shown in the UI)

* Demonstrator, not a production implementation; plaintext HTTP; throwaway keys; in-memory state.
* The PII guard is closed schemas plus e-mail/phone-like patterns. It will miss other personal data. "0 personal-data content fields" means "none detected by this heuristic in this run".
* Synthetic data only; the tool cannot judge whether a SUT is lawful.
* Spec is an early draft with open legal review; a pass here is not compliance, certification or endorsement by any authority.
* Several areas are not simulated yet: mTLS (SEC-001), UPDATED/EXPIRED/supersession, key rotation, notice distribution (`notice_sha256`), failed-dispatch proof, receipt/consent-path attestation.

## 13. Gaps in the current demo that this spec needs filled

| Need | Today | Work |
| :-- | :-- | :-- |
| Trace bus | `app.log` only, per actor, in memory | Section 6.2 (1, 2) |
| Clock offset | `now()` real time | 6.2 (3) |
| Processor behaviours beyond `down` | Only `/admin/down` | Add behaviours in `processor.py` |
| Pull-mode processor | Specified (FAN-006..008) but no demo step | New actor mode + scenario S15 + vectors |
| Fault proxy | None | New `proxy.py` |
| Party state endpoints | Processor only | Add `/admin/state` to CM, fiduciary, registry |
| Plaintext personal-data check on CMs | Implicit | Explicit field-tagging function used by the strip (SIM-031/033) |
| Mutual TLS | None | Out of scope for v0.1 |

## 14. Phasing

| Phase | Deliverable | Acceptance |
| :-- | :-- | :-- |
| **0** | Trace bus, clock offset, state endpoints in `simulator/parties/ref/`; `simulator/run.py --all` still green | Trace of S01 captured to a file |
| **1** | Controller + UI: live diagram, inspector, step/play, S01 and S04, party view | A non-engineer can run S01 and explain who sees what |
| **2** | Data editor and presets, scenario library S02, S03, S06 to S11, coverage panel, export/import | J1 to J3, J5, J7 work |
| **3** | Processor behaviours, plugin by file and by URL, fault panel and proxy, S05, S13 | J4 and J6 work |
| **4** | Verify mode: assertions, report, CLI, CI example | A third-party processor gets a per-requirement report |
| **5** | Fiduciary and CM plugins, pull mode, TLS/mTLS | Per roadmap |

## 15. Risks

| Risk | Mitigation |
| :-- | :-- |
| People read a green run as "compliant" | Banner, wording rules (SIM-034, SIM-081), no certificate language, legal read of every report string |
| Scope creep before anyone sees it | Phase 1 is deliberately two scenarios; ship, then widen |
| Heuristic PII guard overclaims | Label as observed-in-run; invite better detectors as a plugin point |
| Plugins execute untrusted code | Subprocess, time and CPU limits, loopback-only network, no access to keys; URL plugins preferred |
| Simulator drifts from the spec | Scenarios cite requirement IDs; CI runs every scenario; `gen_traceability.py` ties scenarios to `TRACEABILITY.md` |
| Controller exposed on a network | Loopback default, no auth, documented warning |

## 16. Open questions

1. Local-only (`python3 simulator/serve.py`) or also a hosted public instance? Changes packaging, auth and abuse handling.
2. Plugin trust: allow Python file plugins at all in v0.1, or URL only?
3. Do we show the Principal as an actor with a mock app screen (consent dashboard, notice, withdraw button) so non-technical viewers see the human side?
4. Language of the UI and scenario text (English only for v0.1; Eighth Schedule languages later).
5. How much of the verifier report wording needs legal review before Verify mode ships?
6. Where does the simulator live in licensing terms (Apache-2.0 code; scenario text CC-BY)?
7. Should scenarios be the same files the spec's examples/vectors are generated from, to avoid two sources of truth?

## 17. Out-of-scope for this document
Detailed UI visual design, authentication for a hosted instance, performance tuning, and the report template (phase 4).

## 18. Scenario Builder (later front end, not in v0.1)

Replaces "pick a scenario, press play" with "build the ecosystem, wire it, run it".

### 18.1 Node types (palette)

| Node | Properties | Maps to |
| :-- | :-- | :-- |
| **Data Principal** | alias, handle (alias@cm_domain), home CM (by wire), choices per purpose (grant/deny), withdrawal timing | principal record in `simulator/parties/ref/cm.py` (`--principal`) |
| **Data Fiduciary** | name, fiduciary ID, domain, notice, **consent definition**: purposes (code, description, data categories, required), retention, statutory hold categories | `fiduciary.py` (needs refactor: consent definition is hard-coded today) |
| **Consent Manager** | name, `cm_id`, domain, role (principal's CM / fiduciary's CM), registry status | `cm.py` |
| **Data Processor** | ID, domain, mode (push / pull), behaviour (good, slow, flaky, down, no-ack, unsigned-ack, ...), or external URL | `processor.py` + behaviours (7.6) |
| **Data Store** (UI label for a system of record such as CRM or ERP; subtitle "system of record") | name, operated by (fiduciary or processor), personal-data fields held, keyed by (guest id or opaque token) | **new actor**; today processors keep the data themselves |
| **Registry** | added automatically, one per canvas; entries and status derived from CM nodes | `registry.py` |

"Data Store" is deliberately not called a processor: a processor is a legal role, a store is a technical system.

### 18.2 Wires

| Wire | Between | Meaning |
| :-- | :-- | :-- |
| **consent link** | Fiduciary to its CM; Principal to its home CM | Consent requests, notices, PCAs, withdrawals, receipts |
| **erasure link** | Fiduciary to Processor | Directives, signed acks, pull queue |
| **data link** | Fiduciary to Data Store; Processor to Data Store | Personal data held and copied; erased on directive |
| *auto (registry)* | CM to CM, CM to Registry | Drawn by the tool; resolution and snapshot, not user-wired |

### 18.3 Wiring rules (enforced on drop, each refusal cites its requirement)

* **SIM-200** A Fiduciary has exactly one CM wire (intermediary CM). A Principal has exactly one home CM wire.
* **SIM-201** A Principal MUST NOT be wired to a Fiduciary, Processor or Data Store (PRI-002, data blindness). A CM MUST NOT be wired to a Data Store or Processor.
* **SIM-202** A Processor attaches only to a Fiduciary (erasure link) and to Data Stores (data link).
* **SIM-203** Every CM needs a domain and `cm_id`; the registry entry is generated from them. Duplicate domains or IDs are refused.
* **SIM-204** The graph is saved as a scenario file (section 9 gains `graph: {nodes, wires, properties}`), and compiled to a world config for the engine.

### 18.4 Compile and run

1. Validate the graph (SIM-200 to SIM-203, schemas for every property group).
2. Compile: one actor per node, ports and `DPDP_HOSTS` mapping per run, registry entries from CM nodes, `--principal`/`--processor`/`--cm-*` arguments from wires. Properties not expressible as arguments go in a JSON config file passed to the actor.
3. Run: scripted by the principal's choices and timings (grant, withdraw after N days on the injected clock), or driven by buttons (Run, Withdraw now).
4. Visualise: animated dots travel along wires; each wire is clickable (inspector 7.2); the party view (7.4) applies to every node; the Data Store node shows what it holds and what was erased or retained under hold.

### 18.5 What changes in the reference actors

| Change | Why |
| :-- | :-- |
| Fiduciary reads its consent definition (purposes, categories, retention, hold categories, notice) from a config file | Builder properties |
| New `datastore.py` actor with `/store`, `/erase`, `/admin/state`; fiduciary and processor call it | Data Store node |
| Multiple fiduciaries and principals per CM, per-instance ports | Arbitrary graphs (check the parked "two fiduciaries on one principal" gap first) |
| Processor behaviours; trace bus; clock offset; state endpoints | As 6.2 |
| Principal scripting (grant/deny map, withdrawal time) | Principal node properties |

### 18.6 UI technology and size

Plain JS + inline SVG canvas (drag, drop, pan, zoom, wire, property forms generated from JSON Schema), no build step, no CDN. Estimate 1,000 to 1,500 lines for the canvas and forms. Property forms reuse `schemas/` where a property group is a protocol object (for example the consent request purposes).

### 18.7 Phasing (replaces 14 where they differ)

| Phase | Deliverable |
| :-- | :-- |
| **B0** | Canvas, palette, properties, wiring rules, save/load, compile to JSON. No run |
| **B1** | Configurable fiduciary and Data Store actor; run the compiled graph; animated wires; log |
| **B2** | Wire inspector, party view, fault buttons, processor behaviours, presets S01 to S15 as graphs |
| **B3** | External node by URL or file; Verify mode and report on the same canvas |

### 18.8 Risks and questions (additional)

* A graph that looks like a real deployment may be read as a design tool for real systems: keep the banner and wording; no "export to production".
* Scope: palette of six node types and three wire types only; no general workflow features.
* Open: should the Principal node also open a mock consent-dashboard screen (notice, toggles, withdraw)? Are Data Stores shared between fiduciary and processor allowed (a shared database)? Does a CM node need a "unregistered" state to demo `ERR_CM_NOT_REGISTERED`?
