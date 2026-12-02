# FAQ

[Policy and legal](#policy-and-legal) · [Engineers](#engineers) · [Implementation teams](#implementation-teams) · [DPOs and support teams](#dpos-and-support-teams)

## Policy and legal

**What gap does this fill?**
The DPDP Rules expect Consent Managers to be interoperable. They leave the technical protocol open. There is no agreed standard for how two Consent Managers exchange consent. Also, there is none for how a withdrawal reaches every system that holds a person's data. This specification proposes one.

**Is this a standard or a compliance tool?**
It is an open draft, not a standard and not a compliance tool. The tools check that systems behave as the specification says. They do not check compliance with the Act. The First Schedule (Part A, item 9) requires a Consent Manager's platform to be certified against standards the Board publishes. These tools cannot give that. If the Board publishes its own standard, we will align with it or withdraw ours.

**Who runs the registry, and who maintains the specification?**
We assume an organisation the Board nominates runs the registry. It follows the Board's decisions to register, suspend or cancel a Consent Manager. The Rules leave this open. TSI Coop, a Section 8 non-profit company, will maintain the specification.

**Can a Consent Manager see personal data?**
A Consent Manager holds identity, handles and consent records. It does not hold or carry the personal data a fiduciary keeps. The node enforces this. It is not left to good behaviour.

**Could one or two Consent Managers take over the market?**
The design has no hub in the message path. The specification is open, and anyone can build a node. Records are portable, so a person can move to another Consent Manager. The design lowers the cost of switching. It cannot stop a market from concentrating.

**Which legal questions are still open?**
Whether the relay role counts as sub-contracting. Whether commercial ties between a Consent Manager and a fiduciary create a conflict of interest. Whether the data leg fits the Rules. Whether one organisation may be both. What legal weight signed receipts carry. The specification marks each as an open question.

**Does every use of data need consent?**
Not always. Some uses rest on a legal duty or another lawful ground, such as the legitimate uses in section 7 of the Act and the grounds in section 17(1). The data message then carries a lawful-basis code instead of a consent record. These messages go only between the fiduciary and its processor. A Consent Manager does not see them. This uses the lawful-basis pack.

**Did the Account Aggregator framework face the same problem?**
It showed that consent-based sharing works at national scale. In October 2026 the Reserve Bank of India announced interoperability among NBFC Account Aggregators. That is the same question this protocol addresses for Consent Managers.

## Engineers

**How does a consent request travel?**
The fiduciary sends it to its own Consent Manager. That one finds the principal's Consent Manager through the registry and passes the request on. The principal decides there. The signed answer comes back the same way. The two Consent Managers talk directly, with no hub. \[[DIR-001](../../spec/03-cross-cm-interoperability-architecture.md), [FLO-001](../../spec/05-end-to-end-consent-exchange-flows.md), [FLO-003](../../spec/05-end-to-end-consent-exchange-flows.md), [RLY-004](../../spec/06-standardised-erasure-legal-hold-protocol.md)\]

**What does the registry do? Is it a single point of failure?**
It is a signed list of every node, with its role, keys and status. It is not in the message path. Each node caches it and keeps the last good copy if a refresh fails. A cached copy may be up to 24 hours old. Status is checked on every request. \[[DIR-005](../../spec/03-cross-cm-interoperability-architecture.md), [DIR-006](../../spec/03-cross-cm-interoperability-architecture.md), [CON-005](../../spec/03-cross-cm-interoperability-architecture.md)\]

**How is evidence checked without a server?**
Every record is signed, and each event carries the hash of the one before. A verifier takes the signer's key from the signer's own published key set. It checks the signatures and the chain offline. The repository includes an offline verifier and test vectors. \[[SIG-001 to SIG-004](../../spec/04-portable-consent-artefact-pca-specificat.md), [EVT-001](../../spec/04-portable-consent-artefact-pca-specificat.md), [CON-001](../../spec/03-cross-cm-interoperability-architecture.md)\]

**What stops a Consent Manager from carrying personal data?**
The role lock. A Consent Manager node does not create, host or accept a data contract. Both ends of every call enforce it. A guard on every Consent Manager channel also rejects payloads that look like personal data. \[[BLD-001 to BLD-003](../../spec/03-cross-cm-interoperability-architecture.md), [DL-001](../../spec/03-cross-cm-interoperability-architecture.md), [PRI-002](../../spec/01-purpose-architectural-positioning.md)\]

**Which signature algorithms and transport are required?**
Records use EdDSA or ES256. RS256, `none` and symmetric algorithms are rejected. Calls between parties use TLS 1.2 or later with mutual authentication. The local demos run over plain HTTP, and are for testing only. \[[SIG-001](../../spec/04-portable-consent-artefact-pca-specificat.md), [SEC-001](../../spec/07-security-privacy-audit-controls.md)\]

**When do you use the sync lane, and when the async lane?**
Use sync when the caller needs an answer now. Use async when the message must arrive reliably and in order, and the caller should not wait. A consent request is sync. The principal's decision is async, because it waits on a person.

**Who may sign consent events? What if a withdrawal arrives twice?**
Only the principal's Consent Manager signs them. A withdrawal made on a fiduciary's portal is a signed request, and the Consent Manager signs the event. The same request sent twice gives one event and one directive. A request to withdraw a purpose that was never granted is refused. A withdrawal can only narrow a consent. \[[WFD-002 to WFD-004](../../spec/06-standardised-erasure-legal-hold-protocol.md), [WFD-006](../../spec/06-standardised-erasure-legal-hold-protocol.md)\]

**What happens if a recipient refuses what a relay passes on?**
The recipient stores nothing it refuses. The relay signs a failure statement with the reason `RECIPIENT_REJECTED`. It proves what the relay tried and that the recipient refused. It does not prove the recipient was unreachable. A verifier accepts it without a matching item, because none exists. Other reason codes still need the item. \[[RLY-002](../../spec/06-standardised-erasure-legal-hold-protocol.md), [RLY-005](../../spec/06-standardised-erasure-legal-hold-protocol.md)\]

**How are clocks and replays handled?**
A verifier accepts clock skew of at most 300 seconds. A receiver remembers request ids for 15 minutes and refuses a repeat. A signed token id already seen for an issuer is refused. \[[SIG-004](../../spec/04-portable-consent-artefact-pca-specificat.md), [SEC-002](../../spec/07-security-privacy-audit-controls.md)\]

**What does the design not detect?**
A Consent Manager that shows different parties different histories. A hash chain proves order within one view. It does not compare views. Version 0.1 does not detect this. An optional `chain_head` field is reserved for a later check. \[[EVT-002](../../spec/04-portable-consent-artefact-pca-specificat.md)\]

## Implementation teams

**Where do I start?**
Run the Simulator and watch scenario S01. Then pick your role. A fiduciary connects to one Consent Manager. A processor publishes a data contract and signs acknowledgements. A Consent Manager acts as the principal's Consent Manager and as a relay for the fiduciaries that connect to it.

**Do I need to rebuild my system?**
You do not have to. Put a small adapter between a node and your existing system. The adapter speaks the network's services on one side and your system's API on the other. It also holds the signing key and the mapping to your own records.

**Must I use TSI DX Node?**
You do not have to. You can build natively to the wire specification. Any implementation that passes the conformance vectors takes part. DX Node is one reference implementation. It gives you signing checks, replay protection, role enforcement and audit out of the box.

**What do I build first?**
The Core. It covers consent, withdrawal and erasure through to the receipt. Add an extension pack only when a duty calls for it. The packs cover rights and grievances, guardians and nominees, renewal and moving, sharing between fiduciaries, and uses that do not rest on consent. \[[EXT-001 to EXT-004](../../spec/03-cross-cm-interoperability-architecture.md)\]

**How do I test my implementation?**
Run the conformance vectors and the Simulator & Verifier. Reports show PASS, FAIL, NOT-TESTABLE-EXTERNALLY or NOT-COVERED-YET, for the Core and for each pack. There is no single overall score. A pass does not mean compliance.

**How do I join the network?**
A registry entry gives your node its role, keys and status. Today the registry is a stand-in, run for the demos. It will be replaced when the Board publishes a machine-readable one. \[[DIR-003](../../spec/03-cross-cm-interoperability-architecture.md), [DIR-006](../../spec/03-cross-cm-interoperability-architecture.md)\]

**What if a principal has no Consent Manager?**
The fiduciary can take consent directly. It signs the consent record itself, in the same format. The data leg and the erasure path work the same. This uses the lawful-basis pack. \[[LBS-001 to LBS-005](../../spec/11-extension-lawful-basis.md)\]

**How does a Consent Manager move its principals to another?**
It sets its registry status to retiring, then retired, and names a successor. For each live consent it signs a final `TRANSFERRED` event and sends the bundles in chunks. The successor checks the hash and verifies every bundle offline before it imports anything. It then signs an attestation. Earlier records are not re-signed. Peers follow a retired entry to its successor. They do not follow a suspended entry's successor. Version 0.1 does not follow a revoked entry's successor either, which is the cautious reading. \[[CON-005](../../spec/03-cross-cm-interoperability-architecture.md), [LCY-007 to LCY-010](../../spec/12-extension-lifecycle.md)\]

## DPOs and support teams

**What happens when a person withdraws?**
You stop processing. You tell each processor to erase. Each one sends a signed acknowledgement. You then sign a receipt. It lists what was erased and what was kept under a legal hold, with the reason.

**What if a processor does not confirm?**
The receipt says the erasure is incomplete, and an escalation is raised. A later receipt replaces it once the processor confirms. A receipt says "complete" only when everything is confirmed.

**What data may we keep after a withdrawal?**
What the law requires. The Rules require some data and logs to be kept for at least a year (Rules 6(1)(e) and 8(3)). Other laws, such as tax law, may require more. You report each item as a legal hold, with a basis code and a retention date. Each processor reports its own holds the same way. The codes in the specification are examples. An erasure that ends with a legal hold is a correct result.

**What if the person withdraws on our own portal?**
You stop processing without delay and within a reasonable time, as section 6(6) of the Act says. You do not wait for your Consent Manager. You then send it a signed request. It signs the withdrawal, and the usual steps follow. Your receipt records when you stopped, when the person asked, and when the directive arrived. The verifier checks that you did not wait. A withdrawal can only narrow a consent. A request to withdraw a purpose the person never granted is refused.

**What happens when consent expires?**
You stop at the expiry time, whether or not anyone has told you, because the time is in the record you hold. The Consent Manager signs an `EXPIRED` event at or after that time, allowing at most five minutes of clock skew. Erasure after expiry is the default under section 8(7) of the Act, unless a law requires you to keep the data or another lawful basis keeps the purpose alive. If you stop without erasing, the receipt must record a retention reason as a hold. You start any erasure yourself, so there is no directive. Your receipt carries the trigger `EXPIRY` and the hash of the Consent Manager's event.

**How do we renew a consent?**
A renewal is a new consent record that replaces the old one. It has the same purposes, retention, fiduciary, Consent Manager and person, with a later expiry. If any term changes, it is a new consent, not a renewal. The old chain ends in an `UPDATED` event that names the new record. You carry on under the new one and erase nothing. A request to renew another person's record is answered like an unknown handle, so nothing is revealed.

**Can we erase because a purpose is served, or the person is inactive?**
You can. You raise it yourself and sign a receipt with the trigger `PURPOSE_SERVED`. For inactivity, the Third Schedule sets three years from the person's last approach for each of its classes. The consent state at the Consent Manager does not change. The 48-hour warning to the person under Rule 8(2) is outside the protocol.

**What if the person asks us to erase, but does not withdraw consent?**
If the request ends a purpose, you treat it as a withdrawal of that purpose. If not, you erase what no purpose in force needs, and sign a receipt with the trigger `PRINCIPAL_ERASURE_REQUEST`. A consent event is not signed, and the consent is unchanged. You report anything you keep for the law or for a purpose still in force.

**How do access, correction and grievance requests work?**
You act on the request, because you hold the data. The Consent Manager records the request and its status, so the person sees one trail. The record holds codes and times only, with no free text. The protocol sets no deadlines. The signed times can show that you met the 90-day period.

**How do we prove what happened if we are audited?**
The audit bundle is your proof. It holds the consent, the events, the receipts and the signers' public keys. Anyone can verify it offline. It shows who consented to what, when, and what you did next.

**What if someone acts for the person?**
A parent, guardian or nominee may act. You verify them, by your own means. The record shows only an opaque reference to who acted. For a guardian it also holds a hash of your verification evidence. The evidence stays with you. Under section 14 of the Act a nominee acts on the person's death or incapacity. The protocol does not check that. You do.

**What if a Consent Manager is suspended, or leaves?**
Peers refuse a suspended Consent Manager at once. If one retires, the person's record moves to a successor. Old consents stay verifiable, and nothing is re-signed.
