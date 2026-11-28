## 10. Extension Pack: `representation/1`

*Status: optional extension pack. A Consent Manager that supports it lists `representation/1` in its directory entry (DIR-008). Core does not depend on it (EXT-003).*

A principal may be **represented**: a parent or lawful guardian consents for a child or for a person with a lawful guardian (Rules 10 and 11), and a nominee may act under Rule 14(4) **[LEGAL-REVIEW]**. The record must show who acted without carrying anyone's identity in a Consent Manager payload.

1. **[REP-001]** {pack:representation/1} A Consent Event, a withdrawal request or a rights record made on behalf of another person MUST carry `acted_by` (`common.schema.json#/$defs/actedBy`): a `role` (`PRINCIPAL`, `NOMINEE` or `GUARDIAN`) and an opaque `ref` (`act_` and hexadecimal). No name, contact detail or identifier of the person acting appears in a Consent Manager payload (`ERR_PII_IN_PAYLOAD`). *Informative:* under section 14 of the Act a nominee exercises the principal's rights only in the event of her death or incapacity. The protocol does not check that condition. It is the fiduciary's check, and the Consent Manager records the role it is told **[LEGAL-REVIEW]**.
2. **[REP-002]** {pack:representation/1} An `acted_by` with `role` `GUARDIAN` MUST carry `verification`: a `method_code`, the time `verified_at` (not later than the event it appears in, allowing the Section 4.3 clock skew) and `evidence_sha256`, the SHA-256 of the evidence the Data Fiduciary holds. The evidence itself never enters a Consent Manager payload. For any other role, `verification` MUST be absent. How the guardian is verified is the fiduciary's duty under the Rules and outside this protocol.
3. **[REP-003]** {pack:representation/1} A withdrawal request (6.6) made by a nominee or guardian carries `acted_by`, and `CM-A` MUST copy it verbatim into `details.acted_by` of the `WITHDRAWN` event it signs.
4. **[REP-004]** {pack:representation/1} A `GRANTED` event for a consent given on behalf of another person carries `acted_by` with `role` `GUARDIAN` and its `verification`. The PCA is unchanged: its `principal` is the person whose data it is.

The protocol records who acted and how the guardian was verified; whether a nominee is entitled to act is `CM-A`'s own check under its terms and the fiduciary's under Rule 14(4).
