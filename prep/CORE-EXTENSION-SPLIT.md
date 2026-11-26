# Core and extension split (v0.1)

> **Status: approved approach, with three adjustments (below).** Settles which design gaps and requirement families are **Core** (needed by every conforming implementation) and which sit in **extension packs** (optional, advertised, versioned). Decided before schemas are frozen. Companion: [`THREAT-MODEL.md`](THREAT-MODEL.md). Background: [`CORE-AND-THREAT-MODEL.md`](CORE-AND-THREAT-MODEL.md) and `REVISIT.md` (R4).

## Principle

Core is the smallest set of messages and rules with which two independent CMs and fiduciaries can grant, withdraw and erase consent and prove it. Everything else is an extension pack. An implementation claims **Core**, then lists the packs it supports. Core never depends on a pack.

## Adjustments applied

1. **Core boundary.** Offline bundle verification and retired-key retention (CON-001, CON-002) stay in Core. Live multi-chunk migration (`cm.migration.transfer`) moves to an extension. The withdrawal link from DG18 stays in Core (Rule 3 notice).
2. **Packs, not 12 tiny extensions.** Extensions are bundled into a few cohesive packs, to limit fragmentation.
3. **Equivocation is lightweight in v0.1.** See `THREAT-MODEL.md` T3: reserve an optional `chain_head` slot and document the residual risk. No gossip or witness protocol.

## Core

| Area | Contents | Gap | Requirement families |
|---|---|---|---|
| Registry and trust | Registry snapshot, directory entry (role, keys, status), CM discovery, status honoured at request time | | DIR, REG, ROL |
| Consent | Consent request, PCA, grant event, hash-chained lifecycle events, JWS rules | | FLO, STA, EVT, SIG, PRI |
| Notice | `notice_sha256`; itemised data categories, purposes, retention, language; **the withdrawal link** | DG18 (part) | NTC-001 (withdrawal link only) |
| Withdrawal | At the CM, and at the fiduciary's own portal (CM-A remains the only issuer of `WITHDRAWN`) | DG1 | WFD |
| Expiry | `EXPIRED` ends processing; the erasure directive may follow | DG2 (part) | STA, TRG |
| Erasure | Directive, processor ack, chained receipt, legal hold. Trigger codes `WITHDRAWAL` and `EXPIRY` | DG12 (hold basis) | HLD, FAN, ERQ, TRG-001, RET |
| Relay evidence | CM-B attests every hop; signed proof of a failed dispatch | DG9 | RLY-004, RLY-005 |
| CM exit (basic) | Offline-verifiable bundle on the principal's request; retired-key retention; registry `status` and `successor_cm_id`, with handle resolution following it | DG8 (part) | CON-001, CON-002, CON-005 |
| Data leg (minimal) | No data at a CM node; data contract authored by the receiver; every data message carries a consent `artefact_id`, `subject_ref` and `purpose_code` | | DL-001 to DL-007 |
| Security | Transport authentication with certificate-to-registry binding, replay protection, anti-enumeration | | SEC |

## Extension packs

| Pack | Contents | Gaps | Requirement families |
|---|---|---|---|
| `rights-grievance/1` | Correction directive; access requests (machine-readable copy); grievance records with chained status; rights exercised at the fiduciary; the rights and complaint links of the notice; refusal records | DG3, DG4, DG5, DG17, DG18 (rest), DG10 (refusals) | RGT, NTC-001 (other links) |
| `fiduciary-sharing/1` | Share artefact naming both fiduciaries; fiduciary-to-fiduciary data contract; the CM's sharing record | DG11, DG10 (sharing) | SHR, REC (sharing part) |
| `representation/1` | `acted_by {role, ref}` on events and rights records; nominee; guardian evidence for children and persons with a guardian | DG6, DG15 | |
| `lawful-basis/1` | `LAWFUL_BASIS` data-message basis (with its code list); direct consent, evidenced by a fiduciary-issued consent record (issuer role DF) | DG14, DG7 | DL-008 |
| `lifecycle/1` | Renewal and re-consent (`supersedes`, `renews`); inactivity trigger code `PURPOSE_SERVED`; **live CM migration** (`cm.migration.transfer`, `TRANSFERRED` event, import attestation) | DG2 (rest), DG13, DG8 (live part) | TRG (other codes), CON-003, CON-004 |

Five packs. That is one over the 3 to 4 asked for. `lifecycle/1` is the candidate to fold into another pack if one fewer is wanted, but its three parts are all about how a consent or a CM ends or continues.

## Outside the protocol (no pack)

DG16, DG19, DG20 and DG21 are decisions, not spec text, and stay in `GAPS.md` as non-protocol gaps.

## What the split requires from the protocol

1. **Capability advertisement.** The directory entry lists supported packs, e.g. `"extensions": ["rights-grievance/1"]`. Absent means Core only.
2. **Unknown-extension rule.** A receiver that does not support the pack a message belongs to MUST answer with a defined error (e.g. `ERR_EXTENSION_UNSUPPORTED`) and MUST NOT drop it silently. A sender MUST NOT send a pack's message to a peer that did not advertise it.
3. **Versioning.** Core and each pack version independently (`name/major`). Resolves the wire `1.0` against spec `v0.1` mismatch; decide the Core version string when schemas freeze.
4. **Conformance claims.** The Simulator and Verifier report "Core: pass; packs: ...". Requirement ids keep their family prefix, with a pack tag in `requirements.json`.
5. **Independence tests.** A scenario that runs every Core flow with all packs off. A fiduciary that does not support `lifecycle/1` still handles `EXPIRED` (Core).

## Open points

- **Where the Core seams cut.** Expiry is Core but renewal is a pack: confirm that a Core receiver treats a renewal artefact as an ordinary new PCA when it sees one without the pack.
- **CON-003 and CON-004** (not yet in `spec/`) are placed in `lifecycle/1` because they exist only for the live transfer. Without them, a principal moving CMs does so through the Core bundle (CON-001) and a new consent. Confirm that is acceptable for v0.1.
- **DG10** is split between two packs (refusals and sharing). Check that REC-001 still reads sensibly when its sharing part is optional.
- **Rule 3 notice.** Confirm with legal review that only the withdrawal link is Core.

## Follow-up in `GAPS.md`

Done: `GAPS.md` protocol gaps carry a Tier column, Core first.

## Decisions made while implementing the mechanism (26 Nov 2026)

- **Where packs are advertised:** the directory entry only (DIR-008); the registry snapshot stays minimal.
- **How a pack message is marked:** the `DPDP-Extension: name/major` header (EXT-002); an unsupported pack gets 501 `ERR_EXTENSION_UNSUPPORTED`, never silence.
- **Tiers in the tooling:** a requirement belongs to a pack only if its line carries `{pack:name/N}`; the extractor fails if a Core requirement names a pack (EXT-003).
- **Closed schemas:** additive fields are breaking for an older receiver, so a sender must not send a field newer than the peer's listed minor (EXT-004).
- **Still open:** how a Core receiver treats a renewal artefact without `lifecycle/1` (decide with that pack).
