# Lessons from the Account Aggregator (AA) retrofit

Why this file exists: India's Account Aggregator ecosystem shipped first and added cross-aggregator interoperability afterwards. This spec tries to start with the pieces AA had to add later. Each lesson below names the AA problem, the spec requirement that answers it, and a check you can run yourself.

> **Status: working note, not normative.** The AA-side facts come from the author's brief and are largely **[UNVERIFIED]**; see [Provenance](#provenance-of-the-aa-claims). The "how we address it" side is checked against this repo: the demo and verifier output is real, and the gaps are listed honestly in each row and in [Open gaps](#open-gaps).

Run everything with:

```bash
python3 -W ignore simulator/run.py --all        # 43 scenarios, every step asserted
python3 -W ignore conformance/run.py      # offline verifier vectors
```

## Summary

| # | AA challenge | Spec answer | Verified by | Strength |
|---|---|---|---|---|
| 1 | Bilateral N×N onboarding | Federated routing: fiduciary integrates with one CM only (§3.1, DIR-001, FLO-003) | demo step 18 | Demonstrated |
| 2 | No cross-aggregator discovery/routing | Handle `alias@cm_domain` + `/.well-known/dpdp-cm` + signed registry snapshot (DIR-001..007) | demo steps 1, 5 (unregistered, suspended, off-domain callback) | Demonstrated |
| 3 | Consent fragmented across AAs | Immutable signed PCA + hash-chained events held by the principal's CM-A (STA-001, EVT-001, FLO-001) | demo step 19, `conformance/` | Demonstrated |
| 4 | Unclear cross-party liability | Signed, timestamped artefacts; replay protection; CM-B relay attestation (SEC-002, SIG-004, RLY-001..003, RCP-001..003, FAN-002) | demo steps 5, 17, 20; `conformance/vectors/*/relay-*` | Demonstrated for the erasure-directive path; receipt return path and consent delivery not yet attested |
| 5 | Erasure vs statutory retention | Erasure protocol: `purged_categories` vs `retained_under_legal_hold` + signed processor acks (§6, HLD-*, FAN-*) | demo steps 3, 4, 17 | Demonstrated |
| 6 | Late retrofit vs day-one readiness | Wire protocol, OpenAPI, schemas, verifier and reference demo published together | CI, `conformance/`, `simulator/parties/` | Partly: v0.1 early draft |

## 1. Bilateral N×N integration

**AA problem.** All AAs spoke the same ReBIT schemas, yet institutions still onboarded to each AA separately (legally and technically), so most connected to only a few.

**Spec answer.** The Data Fiduciary integrates with its own Consent Manager (CM-B) only. CM-B resolves the principal's CM (CM-A) from the handle and relays. Adding a new CM to the ecosystem requires no work from any fiduciary.

**Demonstration (demo step 18).** The fiduciary (Deccan Hotels) is configured with one CM (`/ops/config` returns `["kavericm.example.in"]`). It nonetheless obtains verified PCAs for principals on two *other* CMs: `rohan@nidhicm.example.in` and `meera@tapticm.example.in`. Tapti was added to the demo with no change to the fiduciary's configuration.

**Limit.** In this ecosystem CM-B still needs to be onboarded by each fiduciary, and CM-A↔CM-B trust rests on the registry. That is one relationship per fiduciary, not N.

## 2. Discovery and routing

**AA problem.** No standard way to find another AA's endpoints, which led to a central registry, token service and gateway years later.

**Spec answer.** A handle's domain is a DNS name. CM-B fetches `https://<domain>/.well-known/dpdp-cm`, checks the entry against a signed registry snapshot at most 24 h old (re-checking `status` at request time), then calls CM-A in a single hop. CM-A finds CM-B by `cm_id` through the same registry and rejects callback URLs outside CM-B's domain.

**Demonstration (demo steps 1 and 5).** Every consent request is routed this way. Negative cases, each with its protocol error: unregistered CM, suspended CM (no stale cache), off-domain `callback_url` (FLO-003), anti-enumeration of unknown handles (SEC-003).

**Limit.** The registry is a *stand-in*: DIR-006 defines a signed snapshot because no machine-readable DPBI registry is known to exist **[LEGAL-REVIEW]**. A central registry is still a trust anchor, which is a design choice, not something AA avoided.

## 3. Consent fragmentation and portability

**AA problem.** Users registered handles across several AAs to reach different institutions, so consent history was split.

**Spec answer.** One CM (CM-A) is the principal's single source of truth. A PCA is an immutable JWS bound to an `opaque_subject_token`; its lifecycle (grant, withdrawal) is a hash-chained series of signed events. Any party can verify the artefact without asking a server.

**Demonstration (demo step 19).** For both principals the fiduciary's CM (Kaveri) holds no artefact, event or receipt, while the principal's CM serves a bundle that the offline verifier accepts. Withdrawing at CM-A (Tapti) reaches the fiduciary and processors through the same path as step 3. Step 8 and `conformance/vectors/invalid/` show tampered, gapped or reordered chains being rejected.

**Limit.** The demo has one fiduciary. The claim "one history across many fiduciaries" follows from the design (all artefacts live on CM-A) but is not exercised with two fiduciaries yet. Moving a principal *between* CMs (handle migration) is not specified; PCA `supersedes` covers re-consent, not portability.

## 4. Cross-party liability and SLA accountability

**AA problem.** With two intermediaries in the path, it is unclear who is responsible for a timeout, a failed fetch or a late revocation.

**Spec answer.**
* Every request carries `X-Request-ID` and `X-Timestamp`; duplicates within 15 minutes are rejected `ERR_REPLAY_DETECTED` (SEC-002).
* PCAs, events, denials, receipts and processor acks are signed, with `iat`/`nbf`/`exp` enforced (SIG-004).
* Receipts are hash-chained; an incomplete receipt names the processor that has not confirmed, and nothing may follow a final receipt (RCP-001..003, FAN-002).
* **CM-B relay attestation (§6.5, RLY-001..003).** CM-B never touches CM-A's artefacts. Instead it returns a detached JWS (`typ` `dpdp-relay+jwt`) stating when it received the erasure directive and when the fiduciary accepted it, bound to the exact `WITHDRAWN` event by SHA-256. CM-A verifies it before treating the directive as delivered and keeps it in the audit trail.

**Why a detached attestation and not a re-signed PCA.** CM-A stays the sole system of record; CM-B only vouches for its own handling. Without it there was no cryptographic way to tell whether a late erasure was CM-B sitting on the directive or the fiduciary's endpoint being down.

**Demonstration (demo step 20 and `conformance/`).** For a withdrawal where the SMS processor is down, the offline timeline built only from signed artefacts is

```
+0s  CM-A GRANTED event
+0s  CM-A WITHDRAWN event
+0s  CM-B (Kaveri) attests: directive received from CM-A
+0s  CM-B (Kaveri) attests: fiduciary accepted the directive
+0s  proc_crm_01 signed ack
+1s  fiduciary receipt seq 1: INCOMPLETE_PROCESSOR_UNCONFIRMED [proc_sms_01 UNCONFIRMED]
+1s  proc_sms_01 signed ack
+1s  fiduciary receipt seq 2: PARTIAL_WITH_LEGAL_HOLD
```

The demo asserts that timestamps are causally ordered, that the attestation is bound to the WITHDRAWN event, that the offline verifier checks it, and that a tampered attestation is detected. Step 5 shows a replayed request refused. Six vectors (`relay-wrong-directive`, `relay-event-hash-mismatch`, `relay-dispatched-before-received`, `relay-received-before-withdrawal`, `relay-unknown-signer`, `relay-signed-by-wrong-cm`) must each be rejected.

**Limits (important).**
* **Evidence of ordering, not SLAs.** The protocol does not define deadlines or timeouts. Statutory deadlines and commercial SLAs are policy and **[LEGAL-REVIEW]** matters, as are the legal weight and retention of the attestation.
* **Only the erasure-directive hop is attested.** The receipt's return path (fiduciary → CM-B → CM-A) and the consent-delivery path (CM-A → CM-B → fiduciary) are not, so a delay on those hops is still not provable.
* **A failed dispatch yields no attestation** (RLY-001): CM-A sees an error, but its own record of that failure is not a signed proof.
* Timestamps are one-second resolution from each party's own clock (300 s skew tolerance): they show ordering, not precise latency.

## 5. Downstream deletion and statutory retention

**AA problem.** AA covers data *fetch*, not right-to-erasure; an enterprise must purge marketing/profile data on withdrawal while keeping tax or audit records.

**Spec answer.** An asynchronous erasure protocol (§6): the fiduciary stops processing, purges, fans out to processors, and issues a signed receipt that separates `purged_categories` from `retained_under_legal_hold` (each with a statutory `legal_basis_code` and `retain_until`). A receipt may not claim `COMPLETED_FULL` while holds exist, and a `CONFIRMED` ack must be a verifiable signed processor ack.

**Demonstration (demo steps 3, 4, 17).** Withdrawal fans out Nidhi → Kaveri → Deccan → CRM + SMS; the receipt lists purged categories and the retained `TAX_GST_INVOICE` (`IN_CGST_ACT_2017_SEC_36`); an unreachable processor yields an honest `INCOMPLETE_PROCESSOR_UNCONFIRMED` receipt, an escalation, and a later chained final receipt. Vectors `receipt-full-with-holds`, `receipt-bad-processor-ack`, `receipt-after-final` must be rejected.

**Limit.** The legal basis codes and retention periods are **[LEGAL-REVIEW]**; the demo's GST citation is illustrative.

## 6. Day-one readiness vs retrofit

**AA problem.** Interoperability had to be retrofitted onto live production systems under tight deadlines.

**Spec answer.** Publish the contract, schemas, a verifier and a working reference *before* Consent Managers go live (the enforcement date reported for DPDP is 13 May 2027 **[legal review pending]**).

**Evidence.** `openapi/`, `schemas/`, `examples/`, `conformance/` (verifier + 201 vectors, including those for the relay attestation on every hop), `simulator/parties/` (all parties: two kinds of CM, fiduciary and processors), all wired into CI (`.github/workflows/ci.yml`), which has not yet run on GitHub.

**Limits.** This is **v0.1, an early draft** (the wire protocol string is still `1.0`, `/dpdp/v1`). No CM has implemented it. The demo has no TLS/mTLS (SEC-001) and is not production code. CI has not yet run on GitHub.

## Counter-view: intermediaries add cost and friction

The comparison with AA cuts both ways, and this note should say so. Press reporting on the AA rate card (see [Provenance](#provenance-of-the-aa-claims); not a primary source, and no figures from it are used here) shows the objection a reader may raise against any interoperable intermediary layer.

* **A per-use charge can fall hardest on small-ticket credit.** Lenders of small loans screen several applicants for each loan they fund, so a uniform per-fetch fee is paid many times for each loan that earns revenue. Their concern is thin margins, and possibly higher borrower rates.
* **Data providers bear real costs.** The AA side argues that banks shared data free at the start to build the network, that this was never promised to stay free, and that providers pay to deliver it.
* **Governance of the price matters.** Pricing was set by an industry committee, with a review promised after launch; small-ticket lenders asked for wider consultation.

**What this means for this spec (limits of the lesson, not new requirements).**
* The spec carries **consent and erasure evidence, not data fetches**. There is no data provider whose data is being priced, and verification is offline, so no per-verification toll is built in. That does not mean the network is free to run: someone must fund the registry, the Consent Managers and the nodes.
* The protocol **must not depend on any commercial model**, and must never let a payment lapse strand a principal's consent records (parked: CM lapse and migration).
* The Rules, as we read the Gazette text, say nothing about what a Consent Manager may charge, and require it to act in a fiduciary capacity towards the Data Principal and to avoid conflicts of interest with Data Fiduciaries (First Schedule Part B items 8 to 10). How a CM is paid, and by whom, sits close to that duty. **[LEGAL-REVIEW]**
* Pricing is out of scope for the spec. Internal working notes are kept outside the published documents.

## Open gaps

1. **Attest the other CM-B hops** (lesson 4): the receipt return path and the consent-delivery path.
2. **Legal weight and retention of the relay attestation, and SLA/timeout semantics** (lesson 4): policy, with legal review.
3. **Two fiduciaries on one principal** (lesson 3): extend the demo.
4. **CM migration / handle portability** (lesson 3): not specified.
5. **TLS/mTLS** (SEC-001): not exercised in the demo; the three-CM demo runs over plaintext HTTP on localhost.
6. **Who funds the network, and what happens to records if a CM stops being paid** (see the counter-view above): not specified, deliberately; the protocol must not depend on a commercial model.

## Provenance of the AA claims

AA-side facts in this note are context, not requirements, and no statistic from them is used in the spec. Rule: cite an AA number only if it links to an RBI or Sahamati primary source.

Checked by web search on 2026-11-22:

* **Supported:** AA schema-level interoperability exists through ReBIT while multi-AA onboarding remains the issue ([Sahamati statement, Feb 2025](https://sahamati.org.in/wp-content/uploads/2025/02/20250213-Sahamatis-Official-Statement-on-Addressing-Interoperability-Challenges-in-the-Account-Aggregator-AA-Ecosystem-1-3.pdf)). RBI announced interoperability among NBFC-AAs on 7 October 2026 ([News On Air report](https://newsonair.gov.in/rbi-announces-series-of-developmental-and-regulatory-measures-for-customer-convenience/); analysis: [Vinod Kothari](https://vinodkothari.com/2026/10/one-door-many-aggregators-rbis-interoperability-push-for-nbfc-account-aggregators/)).
* **Secondary source only:** ReBIT API specs on 14 October 2026 and a readiness date of 1 December 2026 against a 31 December 2026 target ([corporateprofessionals.com](https://www.corporateprofessionals.com/?p=11741)).
* **Not confirmed by me, supplied in the brief as primary-sourced:** RBI Press Release 2026-2027/1265, Sahamati circular `Sahamati/Circular/Interop/2026-10/2`, and the August 2026 figures (81 of 176 FIPs, 46%, with three or fewer AAs; 566 million consents; 338 million linked accounts). Link the primary documents before citing any of them.
* **Dropped:** "17 AAs / 170+ institutions", "five years later", and the "November 2026 customer-choice guidelines". No source found.
* **Secondary source only (pricing):** press report on the AA rate card and small-ticket lenders' objections, Elets BFSI, 25 Nov 2026 ([article](https://bfsi.eletsonline.com/sahamati-account-aggregator-fees/)). Used only for the qualitative counter-view above. No figure from it appears in this repo's published documents; find the Sahamati or RBI primary source first.
