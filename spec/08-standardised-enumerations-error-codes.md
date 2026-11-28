## 8. Standardised Enumerations & Error Codes

Conforming implementations SHOULD use the following standard enumerations:
* **Consent States:** `REQUESTED`, `GRANTED`, `UPDATED`, `DENIED`, `WITHDRAWN`, `EXPIRED`, `ERASURE_COMPLETE`, `ERASURE_PARTIAL_HELD`
* **Withdrawal Origin (event `details.initiated_via`):** `CM` (default when absent), `FIDUCIARY_PORTAL`.
* **Consent Event Types:** `GRANTED`, `UPDATED`, `WITHDRAWN`, `EXPIRED`; `TRANSFERRED` (lifecycle/1, LCY-007) (a denial is a signed denial notice, not an event)
* **Erasure Triggers:** `WITHDRAWAL` (directive and receipt), `EXPIRY` (receipt only, raised by the fiduciary after expiry, EXP-003). Defined by extension packs: `PURPOSE_SERVED` (receipt only, lifecycle/1, LCY-005), `PRINCIPAL_ERASURE_REQUEST` (an erasure request made at the fiduciary; the rights extension)
* **Erasure Statuses:** `COMPLETED_FULL` (maps to `ERASURE_COMPLETE`), `PARTIAL_WITH_LEGAL_HOLD` (maps to `ERASURE_PARTIAL_HELD`), `PARTIAL_PURPOSE_RETAINED` (extension pack rights-grievance/1, only on a `PRINCIPAL_ERASURE_REQUEST` receipt; the consent stays live, so it maps to no consent state), `INCOMPLETE_PROCESSOR_UNCONFIRMED`, `REJECTED_INVALID_ARTEFACT`
* **Relay Hops:** `CONSENT_DELIVERY`, `ERASURE_DIRECTIVE`, `RECEIPT_RETURN`, `WITHDRAWAL_REQUEST`, `LIFECYCLE_EVENT`. **Relay Outcomes:** `DISPATCHED`, `DISPATCH_FAILED`. **Relay Failure Reason Codes:** `RECIPIENT_UNREACHABLE`, `RECIPIENT_TIMEOUT`, `RECIPIENT_REJECTED`
* **Key States (JWKS `dpdp_status`):** `active` (default when absent), `retiring`, `compromised` (SEC-004)
* **Lawful-Basis Codes (extension pack lawful-basis/1; **[LEGAL-REVIEW]**).** One code for each of the legitimate uses in section 7(a) to (i) of the Act, in order: `VOLUNTARY_PROVISION`, `STATE_BENEFIT`, `STATE_FUNCTION`, `LEGAL_OBLIGATION`, `JUDICIAL_ORDER`, `MEDICAL_EMERGENCY`, `PUBLIC_HEALTH`, `DISASTER_RESPONSE`, `EMPLOYMENT`. One code, prefixed `EXEMPT_`, for each ground in section 17(1)(a) to (f), in order: `EXEMPT_LEGAL_CLAIM`, `EXEMPT_COURT_OR_REGULATOR`, `EXEMPT_OFFENCE_PREVENTION`, `EXEMPT_OFFSHORE_CONTRACT`, `EXEMPT_COURT_APPROVED_SCHEME`, `EXEMPT_DEFAULTER_ASSETS`. **Subject reference schemes:** `CM_TOKEN` (Core), `FID_ID` (lawful-basis/1)
* **Inactivity Codes (lifecycle/1; illustrative, from the Third Schedule of the Rules, three years from the principal's last approach):** `THIRD_SCHEDULE_ECOMMERCE`, `THIRD_SCHEDULE_GAMING`, `THIRD_SCHEDULE_SOCIAL_MEDIA`
* **Directory Statuses:** `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`; **Registry Statuses** add `RETIRED` (CON-005)
* **[ENU-001]** **Common Statutory Legal Hold Codes (Informative, illustrative, all [LEGAL-REVIEW]; `IN_SARFAIS_HOSPITALITY_REG` has no known basis and MUST be verified or removed):**
  * `IN_CGST_ACT_2017_SEC_36` (GST tax invoices and accounting records)
  * `IN_IT_ACT_1961_SEC_44AA` (Income tax books of account)
  * `IN_PMLA_2002_SEC_12` (Anti-money laundering / KYC retention)
  * `IN_SARFAIS_HOSPITALITY_REG` (Statutory hotel guest registration rules)
  * `MIN_RETENTION_LOGS` (Mandatory minimum retention of personal data, traffic data and logs, Rules 6(1)(e) and 8(3); see RET-001)
* **Standard Error Codes:** `ERR_CM_NOT_REGISTERED`, `ERR_INVALID_JWS_SIGNATURE`, `ERR_NOTICE_HASH_MISMATCH`, `ERR_ARTEFACT_EXPIRED`, `ERR_REPLAY_DETECTED`, `ERR_INVALID_HANDLE_FORMAT`, `ERR_EVENT_CHAIN_BROKEN`, `ERR_PROCESSOR_UNREACHABLE`, `ERR_PII_IN_PAYLOAD`, `ERR_BASIS_MISSING` (a data-leg message has no basis reference, or a purpose outside the receiver's data contract, DL-003), `ERR_EXTENSION_UNSUPPORTED` (a message names an extension pack the receiver does not support; HTTP 501, EXT-002), `ERR_INVALID_REQUEST` (any other malformed or schema-invalid request)

---

