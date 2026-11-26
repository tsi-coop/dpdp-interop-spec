# Core and extension split; threat model (working notes)

> Notes behind items R4 and R5 in `REVISIT.md`. Both are done **before** implementation: the split decides what is built, and the threat model decides how the core messages are shaped (for example, checkpointing chain heads changes the event schema and would be costly to retrofit). Suggested order: re-tier the register into core and extensions first, so the threat model only has to cover the core.

## 1. Core and extension split

**Idea.** The core is the smallest set of messages and rules where two independent CMs and fiduciaries can still do the central DPDP job: grant, withdraw and erase consent, and prove it. Everything else is an optional module. An implementation claims "core" and lists which extensions it supports.

**Why.** About 14 protocol gaps sit at similar weight. Without a split, v0.1 cannot ship until all are done, and every legal doubt on a minor feature delays the main flow. It also lets an outside implementer (R2) conform to something small.

### Proposed core

| Core | Why it cannot be optional |
|---|---|
| Registry, directory entry, CM discovery | Trust anchor for everything |
| Consent request, PCA, grant event | The product |
| Withdrawal, including DG1 (withdrawal at the fiduciary's portal) | A statutory right; if the protocol cannot carry it, the consent record is wrong |
| Erasure directive, processor ack, receipt, legal hold | The verifiable end of the lifecycle |
| Relay attestation (DG9) | Evidence that the CM passed the directive on |
| CM exit and migration (DG8) | If a CM disappears, every key, handle and chain breaks; a trust property, not a feature |
| Expiry (the stop-processing part of DG2) | The lifecycle must terminate |
| DG12 hold basis code | Erasure semantics are wrong without it |
| Minimal data-leg consent reference (DL) | Ties data movement to a consent |

### Proposed extensions

Each is its own module, with its own requirement prefix, schemas and vectors.

- Renewal and re-consent (rest of DG2)
- Correction (DG3)
- Access requests (DG4)
- Grievance (DG5)
- Nominee (DG6) together with guardians (DG15), since both use `acted_by`
- Direct consent (DG7)
- Refusal and sharing records (DG10)
- Fiduciary-to-fiduciary sharing (DG11)
- Inactivity erasure trigger (DG13)
- Non-consent basis (DG14)
- Rights at the fiduciary (DG17, built on DG1, DG3, DG4)
- Richer notice fields (DG18). **Borderline:** withdrawal links arguably belong in core; decide when re-tiering.

### What the split needs from the protocol

1. **Capability advertisement.** The directory entry lists supported extensions, e.g. `"extensions": ["grievance/1", "correction/1"]`.
2. **Unknown-extension rule.** A receiver rejects, or explicitly ignores, a message that needs an extension it does not support. Must be specified, or a withdrawal can be silently dropped.
3. **Versioning.** Core and each extension version independently. This also resolves the wire version `1.0` against spec `v0.1` mismatch.
4. **Conformance claims.** The Simulator and Verifier report "core: pass; extensions: X, Y".
5. **Independence tests.** Core never depends on an extension; a core flow must run with every extension off.

**Trade-off.** Negotiation adds complexity, and CMs supporting different extension sets can fragment interoperability. Keep the extension count small and the core firm.

## 2. Threat model

**Idea.** A short document (a few pages) answering: who might attack or fail us, what do they want, and which requirement stops them. Requirements come from it rather than being added after the flows are designed. Spec 07 today holds three bullets of ordinary API hygiene (mTLS, replay, enumeration), not the output of this analysis.

### Structure

1. **Assets.** Principal identity and handle mapping; the record of which fiduciaries the principal deals with; consent integrity (that it was granted, and its scope); evidence of withdrawal and erasure; registry integrity; signing keys.
2. **Actors and trust assumptions.** For each, what it is and is not trusted to do: honest-but-curious CM; malicious CM; compromised fiduciary; lazy or lying processor; relay CM that drops or delays messages; registry operator; external network attacker; the principal (for example false withdrawal claims).
3. **Threats** (STRIDE or similar), see the table below.
4. **Privacy analysis.** For each party, the metadata it learns on every flow. The CM is data-blind to content but sees identity, handle, fiduciary and timing. Decide what is accepted and what needs minimising.
5. **Out of scope, stated explicitly.** Statutory deadlines, commercial SLAs, content-level breach. An explicit list prevents implied guarantees.
6. **Trace to requirements.** Each threat maps to a requirement id or to "accepted risk", so nothing is unaddressed by accident.

### Design-specific threats

| Threat | Example | Candidate control |
|---|---|---|
| Spoofing | Someone claims to be a registered CM | mTLS binding to the registry entry (the SEC-001 binding is currently unspecified) |
| Tampering | Edited consent event | JWS plus hash chain (exists) |
| **Equivocation** | A CM shows fiduciary A a chain with the grant and fiduciary B a chain without the withdrawal | **Not covered.** Options: witness or gossip of chain heads; periodic signed checkpoints to the registry; or an explicit out-of-scope statement |
| Repudiation | CM denies it received a withdrawal | Relay attestation (DG9) |
| **Suppression** | CM-B receives a withdrawal and never dispatches it | Signed proof of failed dispatch; timers; fiduciary-side check on the pull path |
| Replay | Resend an old directive | SEC-002 |
| Information disclosure | Relay or CM infers the principal's activity (who, which fiduciary, when) | Opaque ids and subject tokens (exist); analysis of what remains |
| Denial of service | Flooding withdrawals | Rate rules; probably out of scope for the wire spec |
| **Key compromise and rotation** | A CM key leaks; the retired key must still verify old artefacts | SIG-005, plus a revocation procedure |
| **Registry compromise** | Attacker injects a CM entry | Signed snapshots; status re-check at call time; governance (R7) |
| Elevation | A CM node creating data contracts, or a PCA carrying lifecycle status | Role lock (exists in the design) |

### Likely spec changes

- An answer on equivocation (the most substantive gap in the current design)
- The SEC-001 certificate binding
- A proof-of-failed-dispatch rule
- The key-revocation procedure
- A metadata-minimisation list
