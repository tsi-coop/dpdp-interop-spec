## 8. Standardised Enumerations & Error Codes

Conforming implementations SHOULD use the following standard enumerations:
* **Consent States:** `REQUESTED`, `GRANTED`, `UPDATED`, `DENIED`, `WITHDRAWN`, `EXPIRED`, `ERASURE_COMPLETE`, `ERASURE_PARTIAL_HELD`
* **Consent Event Types:** `GRANTED`, `UPDATED`, `WITHDRAWN`, `EXPIRED` (a denial is a signed denial notice, not an event)
* **Erasure Statuses:** `COMPLETED_FULL` (maps to `ERASURE_COMPLETE`), `PARTIAL_WITH_LEGAL_HOLD` (maps to `ERASURE_PARTIAL_HELD`), `INCOMPLETE_PROCESSOR_UNCONFIRMED`, `REJECTED_INVALID_ARTEFACT`
* **Directory Statuses:** `ACTIVE`, `SUSPENDED`, `REVOKED`
* **[ENU-001]** **Common Statutory Legal Hold Codes (Informative, illustrative, all [LEGAL-REVIEW]; `IN_SARFAIS_HOSPITALITY_REG` has no known basis and MUST be verified or removed):**
  * `IN_CGST_ACT_2017_SEC_36` (GST tax invoices and accounting records)
  * `IN_IT_ACT_1961_SEC_44AA` (Income tax books of account)
  * `IN_PMLA_2002_SEC_12` (Anti-money laundering / KYC retention)
  * `IN_SARFAIS_HOSPITALITY_REG` (Statutory hotel guest registration rules)
* **Standard Error Codes:** `ERR_CM_NOT_REGISTERED`, `ERR_INVALID_JWS_SIGNATURE`, `ERR_NOTICE_HASH_MISMATCH`, `ERR_ARTEFACT_EXPIRED`, `ERR_REPLAY_DETECTED`, `ERR_INVALID_HANDLE_FORMAT`, `ERR_EVENT_CHAIN_BROKEN`, `ERR_PROCESSOR_UNREACHABLE`, `ERR_PII_IN_PAYLOAD`, `ERR_INVALID_REQUEST` (any other malformed or schema-invalid request)

---

