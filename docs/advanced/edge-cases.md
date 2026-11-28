# Edge cases

The corners of the specification that are easy to get wrong. Each item says what the rule is, why, and where it is written.

## Withdrawal at the fiduciary's portal: how fast?
A fiduciary that accepts a withdrawal at its own portal stops processing the withdrawn purposes "without delay, within a reasonable time", which is the Act's wording in section 6(6). It does not wait for the principal's Consent Manager to confirm (WFD-001, ERQ-001) **[LEGAL-REVIEW]**. The receipt records three times in order: when the fiduciary stopped, when the principal asked, and when the directive arrived. The verifier checks that the fiduciary did not wait: `processing_stopped_at` is no later than `directive_received_at`. The times are the evidence of how long it took. A stricter rule ("at once") was considered and set aside, because a fiduciary that meets the Act must be able to conform.

## One writer for consent state
Only the principal's Consent Manager (CM-A) signs consent events. A withdrawal made at the fiduciary's portal is a signed **request** from the fiduciary, and CM-A signs the `WITHDRAWN` event (WFD-002, WFD-003). The same request sent twice is one event and one directive (WFD-004). A request to withdraw a purpose the principal never granted is refused: a withdrawal can only narrow a consent.

## A refused item has no record
Sometimes a recipient refuses what CM-B relays, such as a guardian's withdrawal with no verification, or a reopened grievance. The recipient stores nothing it refuses. CM-B signs a failure statement with the reason `RECIPIENT_REJECTED`. That statement is evidence of the attempt and of the refusal. It cannot bind to an item in the bundle, because none exists, so the verifier accepts it without one. Any other reason code still needs the item to be present (RLY-005, RLY-002). The statement proves what CM-B says it tried. It does not prove that the recipient was unreachable.

## Honest receipts
A receipt may not say "completed in full" while any processor has not confirmed. After the fiduciary's retries it reports the processor as unconfirmed and raises an escalation. A later receipt, chained from the first by hash, closes the erasure once the processor confirms. After a final receipt nothing may follow (FAN-003, RCP-003).

## Expiry
A fiduciary stops processing at the artefact's expiry time, whether or not it has been told, because the time is in the artefact it holds (EXP-002). CM-A signs `EXPIRED` only at or after that time, allowing for clock skew of at most five minutes (EXP-001, SIG-004). Erasure after expiry is the default under section 8(7) of the Act, unless a law requires the data to be kept or another lawful basis keeps the purpose alive. Stopping without erasing needs a retention reason, which the receipt records as a hold (EXP-003) **[LEGAL-REVIEW]**. The fiduciary starts that erasure itself, so no directive exists, and its receipt carries the trigger `EXPIRY` and the hash of CM-A's event.

## Renewal
A renewal is a new artefact that replaces the old one. It has the same purposes, retention, fiduciary, Consent Manager and principal, and a later expiry. If any term changes, it is a new consent, not a renewal (LCY-001). A request to renew an artefact that belongs to another principal is answered like an unknown handle, so nothing is revealed (LCY-002, SEC-003). The old chain ends in `UPDATED`, naming the new artefact (LCY-003).

## Holds and retention
Data the law requires the fiduciary to keep is isolated, not used, and reported in the receipt with a basis code and a retention date (HLD-001). The minimum one-year retention of logs under Rules 6(1)(e) and 8(3) is reported the same way, by the fiduciary and by each processor in its own signed confirmation (RET-001, RET-002). The basis codes in the specification are illustrative **[LEGAL-REVIEW]**.

## Erasure requested at the fiduciary
If the principal asks the fiduciary to erase, and that ends a purpose, it is a withdrawal. If it does not end a purpose, the fiduciary erases what no purpose in force needs and signs a receipt with the trigger `PRINCIPAL_ERASURE_REQUEST`. No consent event is signed and the consent is untouched (RGT-006).

## Purpose served and inactivity
A fiduciary may erase because a purpose is served, or because the principal has been inactive for the period the Rules set (the Third Schedule classes, each three years). It starts the erasure itself and signs a receipt with the trigger `PURPOSE_SERVED`. The consent state at the Consent Manager does not change (LCY-005, LCY-006). The 48-hour warning to the principal under Rule 8(2) is outside the protocol.

## Someone acting for the principal
When a nominee or guardian acts, the event records who acted as an opaque reference. For a guardian it also records the method, the time and a hash of the verification evidence. The evidence stays with the fiduciary. A guardian with no verification is refused (REP-001, REP-002). Under section 14 of the Act a nominee acts on the principal's death or incapacity. The protocol does not check that condition. It is the fiduciary's check.

## Moving to another Consent Manager
A retiring Consent Manager signs a final `TRANSFERRED` event for each live artefact and names its successor. The bundles travel in chunks. The successor verifies the hash and every bundle offline before it imports anything, then signs an attestation. Nothing earlier is re-signed. Both issuers' events form one chain, and the bundle verifies across both (LCY-007 to LCY-010). Peers follow a `RETIRED` entry to its successor. They never follow a `SUSPENDED` entry's successor, and v0.1 does not follow a `REVOKED` one, which is the conservative reading **[LEGAL-REVIEW]**.

## Processing without consent
Some uses rest on no consent. The data message carries a lawful-basis code in place of a consent artefact. The codes cover the legitimate uses in section 7 of the Act and the grounds in section 17(1) (legal claims, courts and regulators, offence prevention, contracts with persons outside India, court-approved schemes, tracing a defaulter's assets). These messages travel only between the fiduciary and its processor. No Consent Manager sees them (DL-008, `lawful-basis/1`) **[LEGAL-REVIEW]**.

## Time
Verifiers accept clock skew of at most 300 seconds. Receivers remember request ids for 15 minutes and refuse a repeat. A `jti` already seen for an issuer is refused (SIG-004, SEC-002).
