## 6. Standardised Erasure & Legal Hold Protocol

### 6.1 Withdrawal & Erasure Directive (`POST /dpdp/v1/erasure/request`)
When a Data Principal withdraws consent or exercises their right to erasure via `CM-A`:
1. `CM-A` appends a signed `WITHDRAWN` Consent Event (Section 4.4) and dispatches an erasure directive to `CM-B`:
   ```json
   {
     "erasure_request_id": "ers_req_88201a4b-331c-4d90-a112-9f0e1c2b3a4d",
     "artefact_id": "pca_9f8b2c10-4e7a-4d21-b812-7c91e0a34112",
     "opaque_subject_token": "sub_7a91d4e2f801",
     "trigger": "PRINCIPAL_WITHDRAWAL",
     "withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"],
     "withdrawn_event_jws": "eyJhbGciOiJFUzI1NiIsImtpZCI6Im5pZGhpLTIwMjYtMTEifQ..."
   }
   ```
2. `CM-B` logs the withdrawal timestamp and routes the directive to the Data Fiduciary.
3. **[ERQ-001]** The Data Fiduciary MUST immediately cease processing personal data tied to all withdrawn purposes.

### 6.2 Statutory Retention & Legal Hold Isolation
Where statutory law mandates retaining specific records (e.g., GST invoices, financial audit logs, statutory guest registers):
1. **[HLD-001]** The Data Fiduciary MUST purge all non-exempt personal data attributes (e.g., marketing preferences, secondary contact details, loyalty profiles) within the statutory SLA.
2. **[HLD-002]** Exempt records MUST be isolated under an explicit `LEGAL_HOLD` tag citing the statutory provision and retention expiry date, and MUST NOT be accessed for operational or secondary processing.

### 6.3 Downstream Data Processor Fan-Out
1. **[FAN-001]** The Data Fiduciary MUST propagate the erasure directive to all downstream Data Processors (`CRM`, `Messaging Gateways`, `Analytics`) that processed data under `artefact_id`.
2. **[FAN-002]** Data Processors MUST return signed deletion acknowledgements before the Data Fiduciary marks the erasure lifecycle complete. Each acknowledgement MUST be listed in the receipt's `processor_acks`.
3. **[FAN-003]** If a processor is unreachable, the Data Fiduciary MUST retry with backoff and, after exhausting retries, MUST NOT report `COMPLETED_FULL`; it MUST report the processor as `UNCONFIRMED` in the receipt and escalate (`ERR_PROCESSOR_UNREACHABLE`). Retry limits are implementation-defined.
4. **[FAN-004]** The fiduciary MUST send each processor `POST <processor_base>/erasure` with a body conforming to `processor-erasure-request.schema.json`, carrying the Section 7 replay-protection headers. `<processor_base>` and the processor's identity are established by the contract between fiduciary and processor, outside this protocol. On success the processor MUST respond `200` with `{"ack_jws": "<compact JWS>"}`; a temporary failure is a `5xx` and is retried per item 3.
5. **[FAN-005]** The acknowledgement payload MUST conform to `processor-ack.schema.json` and be signed per Section 4.3 (`typ` `dpdp-ack+jwt`). The processor MUST publish its JWKS per RCP-002.

### 6.4 Signed Erasure Receipt (`POST /dpdp/v1/erasure/receipt`)
Upon completing local deletion and processor fan-out, the Data Fiduciary signs and returns an **Erasure Receipt** via `CM-B` to `CM-A`:

```json
{
  "receipt_id": "ers_4410b9e2-119c-4a88-9012-3f8d71c00291",
  "iss": "https://deccanhotels.example.in",
  "receipt_seq": 1,
  "prev_receipt_sha256": null,
  "erasure_request_id": "ers_req_88201a4b-331c-4d90-a112-9f0e1c2b3a4d",
  "artefact_id": "pca_9f8b2c10-4e7a-4d21-b812-7c91e0a34112",
  "erasure_status": "PARTIAL_WITH_LEGAL_HOLD",
  "completed_at": "2026-11-21T09:15:00+05:30",
  "purged_categories": ["CONTACT_NUMBER", "EMAIL", "LOYALTY_PROFILE"],
  "processor_acks": [
    { "processor_id": "proc_crm_01", "status": "CONFIRMED", "ack_jws": "eyJ..." },
    { "processor_id": "proc_sms_01", "status": "CONFIRMED", "ack_jws": "eyJ..." }
  ],
  "retained_under_legal_hold": [
    {
      "data_category": "TAX_GST_INVOICE",
      "legal_basis_code": "IN_CGST_ACT_2017_SEC_36",
      "retain_until": "2033-03-31"
    }
  ]
}
```

**[RCP-001]** The receipt MUST itself be a JWS signed by the Data Fiduciary under Section 4.3 rules. Legal-hold codes and retention dates are illustrative and **[LEGAL-REVIEW]**.

---

**[RCP-002]** The receipt and every processor acknowledgement MUST carry an `iss` (an `https` URL) naming the signer. Verifiers MUST obtain the signing key from `<iss>/.well-known/jwks.json`, never from the token, and MUST check that `kid` resolves there. A Data Fiduciary and each Data Processor therefore MUST publish a JWKS at that path.

**[RCP-003]** **Receipt sequence.** Receipts for one `erasure_request_id` form a hash-chained sequence: `receipt_seq` starts at 1 and increases by 1, and `prev_receipt_sha256` is the SHA-256 of the previous receipt's compact JWS (`null` for 1). A receipt with `erasure_status` `INCOMPLETE_PROCESSOR_UNCONFIRMED` is non-final, and the fiduciary MAY issue a later receipt once processors are confirmed. Any other status is final, and a receipt MUST NOT follow a final one. The latest receipt in a verified chain states the current erasure status. Receivers MUST reject receipts that are out of order, leave a gap, or follow a final receipt (`ERR_EVENT_CHAIN_BROKEN`).
