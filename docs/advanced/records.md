# Records and evidence

What a principal and a fiduciary can hold, export and check, and what the protocol leaves out.

## The audit bundle
A principal's record for one consent is an **audit bundle**. It holds the consent artefact (or a fiduciary-issued direct consent), the events, any erasure request, the receipts, the relay attestations, the withdrawal request, any rights records and sharing notices, any import attestation, and a snapshot of the key sets of every issuer whose artefact appears. The key sets include retired and compromised keys with their state. So verification does not depend on the issuer still running. The offline verifier checks a bundle with no server (CON-001, SIG-005, SIG-006).

## Denial notices
When a principal refuses, or declines a required purpose, no consent artefact is issued. Her Consent Manager signs a **denial notice** instead. The fiduciary checks and keeps it. The principal can show it to anyone, and it verifies offline (FLO-004, REC-001).

## The principal's export
With `rights-grievance/1`, the principal can ask her Consent Manager for every bundle she has, together with her signed denial notices and rights records. It is the machine-readable copy of what the Consent Manager holds, as First Schedule Part B item 4(b) requires **[LEGAL-REVIEW]**. It verifies offline, and every rights record carries only codes, ids and times (REC-002, RGT-001).

## Sharing records
When a consent routes data from one fiduciary to another, the source sends the data directly and tells her Consent Manager with a signed, metadata-only **sharing notice**. The notice names the artefact and the transferee, never the data. The Consent Managers carry the consent and the notice. The principal's export includes the notices (SHR-001 to SHR-003).

## The fiduciary's access listing
A fiduciary can serve a signed listing of the processors, and the other fiduciaries, that received data under an artefact, with the purposes and data categories (RGT-005). It answers a principal's question about who holds her data.

## What the protocol does not cover
* **The fiduciary's own copy.** A fiduciary that relies on a Consent Manager should secure, by contract, access to its own copies of consent, refusal and withdrawal records. The protocol delivers signed records to the fiduciary, and keeping them is its duty (SIG-006). How long and where is its own decision.
* **Change of control of a Consent Manager.** First Schedule Part B item 13 needs the Board's prior approval. The protocol does not carry that approval. The registry reflects the Board's decisions as statuses: `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED` and `RETIRED`. Peers honour a status at request time. How the registry operator learns of a decision is a governance matter.
* **Disclosures and audit reporting.** Part B items 11 and 12 (disclosing owners, reporting audits to the Board) are the Consent Manager's own processes, not messages between parties.
* **Breach intimation and transfer outside India.** Rule 7 and Rule 15 run over the fiduciary's own channels. The protocol carries no breach message and no region field. A name is reserved for a later `breach/1` pack.
* **Consent held before the network.** Under section 5(2) of the Act, pre-commencement consent continues until withdrawn, and only a notice is owed. A fiduciary can record it as a direct consent artefact if it wants the same signed format. Nothing requires it.
* **Deadlines.** The protocol sets none. The signed times let anyone work out whether a deadline was met.
