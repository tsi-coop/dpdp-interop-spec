# How we will test the reference implementation (DX Node)

Draft 27 Nov 2026. Working note, not release text. Companion to `prep/DX-NODE-CHANGES.md`, which lists what changes; this note says how we know each change works and how we know the node as a whole is a credible reference.

## 1. What the test must show

1. **The node follows the spec.** Same signed artefacts, same errors, same refusals as the vectors say.
2. **The node behaves like the simulated world.** A scenario run on simulated actors and on real nodes gives equivalent traces. This is the proof for step 4 of the reading path.
3. **The node is not special.** A native implementation, the Python reference actors, can take the place of any DX Node in the network and the scenarios still pass. If only DX Node can pass, the spec has leaked into the product.
4. **The node fails safely.** Every refusal case ends in a refusal, a visible failure event, or a fail-closed state. Nothing is swallowed.

A pass says the protocol behaved as specified. It does not say data was actually erased, and it does not certify compliance with the Act or Rules. Reports use PASS, FAIL, NOT-TESTABLE-EXTERNALLY and NOT-COVERED-YET, by tier (Core and each pack). Never an overall "compliant" score. The approved statement stays exact: "Passed Simulator & Verifier version X against specification version Y."

## 2. What we already have, and what is missing

| Asset | Where | Gives us | Gap for DX Node |
|---|---|---|---|
| Artefact and peer vectors | `conformance/vectors/`, `conformance/run.py` | Transport-independent checks of artefacts, bundles and peer rules | Runner is Python; the Java artefact layer must run the same files (C4) |
| Offline verifier | `conformance/verify.py` | Checks an exported audit bundle | Needs DX Node's audit export in a form it can read (C12) |
| Multi-party demo | `demo/run_demo.py` | 23 asserted steps, 98 checks, REST over HTTP | REST binding only; not node-to-node |
| Simulator scenarios | `simulator/scenarios/` (S01 to S40) | Core flows, negatives and industry variants, each check tagged with requirement ids | Runs the Python actors only; **cannot yet drive a third-party or real node** (listed as not built in `simulator/README.md`) |
| DX Node scripts | `tsi-dx-node/examples/scripts/` | Setup, partners, contract, async, sync, negatives, consent channel | Bilateral trust, CEF v1; no registry, roles or JWS |
| Traceability | `tools/traceability.json`, `spec/TRACEABILITY.md` | Requirement to test mapping | Several requirements cite no test (see GAPS B-section) |

The largest missing piece is the **adapter** that lets the Simulator and the vectors talk to a real node. Most of the plan below depends on it.

## 3. Test layers

| Layer | What | Who runs it | Entry point |
|---|---|---|---|
| L0 Spikes | Read-only questions against the node source | Node team, I review | `prep/DX-NODE-SPIKES.md` |
| L1 Unit | Per-change tests inside `tsi-dx-node`, using a mock registry; specified in `prep/DX-NODE-UNIT-TESTS.md`. **Passing the Gate tests there starts conformance (L2 onward)** | Node team | `mvn test` |
| L2 Vectors | Shared artefact and peer vectors run against the Java artefact layer | Node team runs, I check | a Java runner over `conformance/vectors/` |
| L3 Node pair | Two or more real nodes: handshake from registry, sync call, async transfer, refusals | Node team, I review | scripts in the node repo, extended |
| L4 Scenario | The Simulator's scenarios against a network of real nodes | Joint | adapter (section 4) |
| L5 Interchange | Mixed network: some real nodes, some Python reference actors | Joint | same adapter, mixed `world` |
| L6 Resilience | Faults: restart, partition, slow peer, clock skew, key rotation | Joint | fault hooks (section 6) |
| L7 Security review | Role-lock bypass, replay, forged role claim, stale snapshot | Outside reader | threat model `docs/THREAT-MODEL.md` |

Each change in `DX-NODE-CHANGES.md` names which layers prove it (section 7).

## 4. The adapter: running scenarios on real nodes

**Goal.** One scenario file, two worlds, one trace comparison (SD 6.13, figure 10).

**Shape.** A scenario names parties and steps. Today the engine starts Python actors on ports 9100 to 9107. The adapter lets each party be either a local actor or an external node, given as a base URL, a role and a key reference. The engine then drives the principal-side steps through the party's application and reads what happened from the node's exported trace.

**Needed from the node (C12).**
- Audit and transfer export in the Simulator's trace format.
- A way to drive the role application: a small application stub per role, which talks to its own node only, as the design requires. These stubs are Python or Java and are part of the test kit, not the node.
- Test mode: synthetic keys only, banner, refusal against a production-flagged registry.
- A reset call, so scenarios start clean.

**Needed from this repo (mine).**
- Adapter in `simulator/` that takes an external-party map.
- A trace schema and a comparison rule (section 5).
- The test registry (`conformance/registry/`): a signed static snapshot generated by a script, with a test trust root. A service form can follow.

**First target.** Scenario S01 (standard consent and withdrawal), then S04 (erasure with legal hold), S05 (processor unreachable), then the role-lock negatives. Industry scenarios S30 to S40 only rename parties and swap profiles; they come after Core is stable.

## 5. Comparing traces (what "equivalent" means)

Two traces are equivalent when, after normalising what legitimately differs, they agree on:

| Compared | Ignored |
|---|---|
| Ordered list of (from role, to role, service, outcome) | Timestamps, durations, message and request ids |
| Error codes and refusal reasons | Key ids and signature bytes |
| Artefact types and which `typ` appears at each step | Transport headers that carry no protocol meaning |
| Chain properties: sequence continuity, `prev` hash links verify | Port numbers, hostnames |
| Receipt status (`COMPLETED_FULL`, `PARTIAL_WITH_LEGAL_HOLD`, `INCOMPLETE_PROCESSOR_UNCONFIRMED`...) | Free-text descriptions |
| Which requirement ids each check exercises | |

The comparison reports per-step PASS or FAIL with the first difference. Real-node traces are also fed to `conformance/verify.py`, so the signatures and chains are checked independently of the comparison.

## 6. Faults and negative cases

These are the cases that prove the node fails safely. Each has an expected result.

| Case | Expected | Requirement |
|---|---|---|
| CM node creates a data contract | refused, `ERR_ROLE_NOT_PERMITTED` | ROL |
| Fiduciary calls CM-A directly | refused at caller and at receiver | D5 |
| Processor calls a CM | refused | D5 |
| Node claims a role the registry does not list | refused; registry role used | D5 |
| Suspended CM, call after refresh | refused `ERR_CM_NOT_REGISTERED`, no restart | DIR-005 |
| Expired snapshot, no replacement | fail closed | REG |
| Tampered PCA, notice hash swap | `SIG-002`, `ERR_NOTICE_HASH_MISMATCH` | SIG, FLO |
| Replayed request or `jti` | `ERR_REPLAY_DETECTED` | SIG-004 |
| Clock skew over 300 s, stale timestamp | rejected | SIG-004 |
| PII in a CM payload | `ERR_PII_IN_PAYLOAD` | BLD-001 |
| Handle on the data leg | refused | D6 |
| Processor down for the retry horizon | `INCOMPLETE_PROCESSOR_UNCONFIRMED`, then chained final receipt on recovery | FAN-003 |
| Node restart mid-transfer | no loss, no duplicate effect | 6.9 |
| Webhook down, then up | arrival delivered once after acknowledge | C5 |
| Key rotation with overlap | old artefacts still verify; retired key stays published 24 h | SIG-005 |
| Off-domain callback | refused | FLO-003 |
| Unsupported pack header | `ERR_EXTENSION_UNSUPPORTED` | EXT-001 |

Fault hooks needed: stop and start a node, block a route, slow a route, set a node clock offset. In a docker compose test network these are container commands and a small proxy, so the node itself needs no test-only code except the clock offset, which belongs under test mode.

## 7. Which layers prove which change

| Change | L1 | L2 | L3 | L4/L5 | L6 |
|---|---|---|---|---|---|
| C1 registry client | yes | | yes | yes (S10) | snapshot expiry |
| C2 role lock | yes (4 points) | peer vectors | yes | role-lock negatives | |
| C3 profile and reconcile | yes | | yes (add a CM, no fiduciary change) | S12 | |
| C4 artefact layer | yes | **yes** (all vectors) | | S07 | key rotation |
| C5 inbound delivery | yes | | yes | S01 | webhook down |
| C6 retry | yes | | yes | S05, S18 | partition |
| C7 response schema | yes | | yes | | |
| C8 breaker | yes | | yes | | slow peer |
| C9 deadline and trace | yes | | yes (nested) | S13 | |
| C10 responder auth | yes | | yes | | |
| C11 identity keys | yes | | yes | | |
| C12 audit export, test mode | yes | bundle check | | **all** | |
| C13 mTLS, keys at rest | yes | | yes | | cert swap |
| C14 receiver idempotency | yes | | yes | | restart |
| C15 CEF replaced by artefacts | yes | | yes | S01 (artefact script) | |
| C16 peer protocol | | peer vectors | | second implementation | |

## 8. Acceptance for "reference implementation ready"

All of these, reported by tier, with the version of each part named:

1. L2: every artefact and peer vector passes in Java, with the same expected result as the Python runner.
2. L4: S01 to S20 pass on real nodes (Core first; pack scenarios as the packs land), with equivalent traces.
3. L5: the same scenarios pass with one Python reference actor replacing a DX Node in each role in turn (CM, fiduciary, processor). Three runs per scenario at minimum.
4. L3/L6: every case in section 6 gives its expected result.
5. Role-lock negatives all refuse at the right enforcement point (caller side and receiver side tested separately).
6. Audit bundles exported by the nodes pass `conformance/verify.py` offline.
7. Test mode proven: real keys and a production-flagged registry are refused.
8. L7: a second reader has challenged the trust assumptions and the severity of T3, T7 and T10 (threat model), findings logged.
9. Known limits (one process per database, per-process ordering and breaker state, no streaming, whole async package in memory) are stated in the node README.

Not claimed: scale, throughput, regulatory approval, or that any run proves data was erased. If the Board publishes its interoperability standard, the withdrawal clause applies and this plan is re-based on it.

## 9. Order of work

| Step | Who | Output |
|---|---|---|
| 1 | Node team | Spike answers (`DX-NODE-SPIKES.md`) |
| 2 | Me | Trace schema, comparison rule, test registry, ROL and REG requirements and vectors |
| 3 | Node team | Phase 1 changes with L1 tests; Java runner over the vectors (L2) |
| 4 | Me | Verify L1 and L2 results by reading and re-running; report per check |
| 5 | Joint | Docker compose test network (in this repo): DF, DP and CM nodes, registry service, application stubs |
| 6 | Me | Adapter in `simulator/`; first run S01 on real nodes |
| 7 | Joint | Extend to S04, S05, role-lock negatives; start mixed runs (L5) |
| 8 | Joint | Faults (L6), then the remaining scenarios by pack |
| 9 | Outside reader | L7 review |

## 10. Decisions (27 Nov 2026)

1. **The test kit lives in this repo** (`conformance/`, `simulator/`, plus the application stubs, the compose file and the **test registry**, a static signed snapshot with its test trust root and a generator script, at `conformance/registry/`; local and test use only, never a production trust anchor). The node repo holds only the node and its own unit tests.
2. **Application stubs are Python**, like the existing reference actors.
3. **No CI for now.** Layers L1 and L2 are run by hand by the node team and re-run by me when I verify. L4 and up run on demand.
4. **v0.1 contains** the whitepaper, the system design, the specification, the simulator and the reference implementation. So the adapter (section 4) and a DX Node that passes the Core scenarios are in scope for v0.1, not deferred.
5. **Second implementation.** The Python reference actors count as one for L5. An outside implementation would be stronger; the outside-reviewer step stays deferred by the author (GAPS R2).
6. **Still open:** how the Java runner reads the vectors (path, submodule or copy). With the kit in this repo, the simplest answer is a path to a checkout of this repo; confirm with the node team.
