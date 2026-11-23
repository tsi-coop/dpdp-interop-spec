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
2. `CM-B` routes the directive to the Data Fiduciary and returns a signed relay attestation to `CM-A` (Section 6.5).
3. **[ERQ-001]** The Data Fiduciary MUST immediately cease processing personal data tied to all withdrawn purposes.

### 6.2 Statutory Retention & Legal Hold Isolation
Where statutory law mandates retaining specific records (e.g., GST invoices, financial audit logs, statutory guest registers):
1. **[HLD-001]** The Data Fiduciary MUST purge all non-exempt personal data attributes (e.g., marketing preferences, secondary contact details, loyalty profiles) within the statutory SLA.
2. **[HLD-002]** Exempt records MUST be isolated under an explicit `LEGAL_HOLD` tag citing the statutory provision and retention expiry date, and MUST NOT be accessed for operational or secondary processing.

### 6.3 Downstream Data Processor Fan-Out
1. **[FAN-001]** The Data Fiduciary MUST propagate the erasure directive to all downstream Data Processors (`CRM`, `Messaging Gateways`, `Analytics`) that processed data under `artefact_id`, by push (FAN-004) or by pull (FAN-006). A fiduciary MAY use either mode for each processor.
2. **[FAN-002]** Data Processors MUST return signed deletion acknowledgements before the Data Fiduciary marks the erasure lifecycle complete. Each acknowledgement MUST be listed in the receipt's `processor_acks`.
3. **[FAN-003]** If a processor is unreachable, the Data Fiduciary MUST retry with backoff and, after exhausting retries, MUST NOT report `COMPLETED_FULL`; it MUST report the processor as `UNCONFIRMED` in the receipt and escalate (`ERR_PROCESSOR_UNREACHABLE`). Retry limits are implementation-defined.
4. **[FAN-004]** **Push mode.** For a processor served by push, the fiduciary MUST send it `POST <processor_base>/erasure` with a body conforming to `processor-erasure-request.schema.json`, carrying the Section 7 replay-protection headers. `<processor_base>` and the processor's identity are established by the contract between fiduciary and processor, outside this protocol. On success the processor MUST respond `200` with `{"ack_jws": "<compact JWS>"}`; a temporary failure is a `5xx` and is retried per item 3.
5. **[FAN-005]** The acknowledgement payload MUST conform to `processor-ack.schema.json` and be signed per Section 4.3 (`typ` `dpdp-ack+jwt`). The processor MUST publish its JWKS per RCP-002.
6. **[FAN-006]** **Pull mode.** As an alternative to push, a Data Fiduciary MAY offer a processor a pull queue: `GET <fiduciary_base>/processor/erasure/pending?limit=<n>[&cursor=<c>]`. The response is `{"items": [...], "next_cursor": "..."}` conforming to `processor-erasure-pending.schema.json`, each item conforming to `processor-erasure-request.schema.json`. An item MUST remain in the queue until its acknowledgement is accepted under FAN-007.
7. **[FAN-007]** A processor using pull mode MUST acknowledge each item it has deleted with `POST <fiduciary_base>/processor/erasure/ack` and body `{"ack_jws": "<compact JWS>"}`, the acknowledgement being the one defined in FAN-005. The fiduciary MUST verify it, MUST match it to a queued item for that processor, and MUST then list it in the receipt's `processor_acks`. FAN-002 and FAN-003 apply unchanged: while any item has no accepted acknowledgement the receipt MUST NOT report `COMPLETED_FULL`, and it reports `INCOMPLETE_PROCESSOR_UNCONFIRMED` once the fiduciary stops waiting. How long the fiduciary waits is implementation-defined.
8. **[FAN-008]** The queue MUST authenticate each processor and MUST return only items directed to that processor. Items MUST carry no personal data beyond `opaque_subject_token` (`ERR_PII_IN_PAYLOAD`). Both pull calls MUST carry the Section 7 replay-protection headers.

*Push and pull.* Both modes use the same request and acknowledgement payloads and lead to the same signed receipt. Push suits processors with a reachable endpoint. Pull suits processors that cannot expose one. The queue belongs to the Data Fiduciary's own side: it may be run by the fiduciary, or by a consent management platform the fiduciary operates or contracts, which is not a Consent Manager in the sense of 2.2. A Consent Manager does not serve it and processors do not talk to Consent Managers (compare First Schedule, Part B, items 6 and 9) **[LEGAL-REVIEW]**. This protocol sets no deadline for polling; that is a matter of contract and policy.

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

### 6.5 CM-B Relay Attestation
`CM-B` does not alter or re-sign any artefact issued by `CM-A`. To leave objective evidence of *when* it handled an erasure directive, it signs a separate, detached attestation.

1. **[RLY-001]** For every erasure directive (Section 6.1) that `CM-B` relays to a Data Fiduciary, `CM-B` MUST, once the fiduciary has accepted it with a 2xx response, answer `CM-A`'s `POST /dpdp/v1/erasure/request` with `202` and the body `{"status": "ACCEPTED", "relay_attestation_jws": "<compact JWS>"}`. If delivery to the fiduciary fails, `CM-B` MUST return an error and MUST NOT issue an attestation.
2. **[RLY-002]** The attestation payload MUST conform to `relay-attestation.schema.json` and be signed by `CM-B` under Section 4.3 (`typ` `dpdp-relay+jwt`; key from the JWKS of the `iss` domain, which MUST be `CM-B`'s domain). It MUST bind to the directive through `erasure_request_id`, `artefact_id` and `withdrawn_event_sha256` (the SHA-256 of the directive's `withdrawn_event_jws`), and `received_from_origin_at` MUST NOT be later than `dispatched_to_fiduciary_at`.
3. **[RLY-003]** `CM-A` MUST verify the attestation (RLY-002, and that `received_from_origin_at` is not earlier than the `WITHDRAWN` event's `iat` by more than the Section 4.3 clock skew) before treating the directive as delivered, and MUST retain it with the artefact's audit trail for the same period as its Consent Events. An attestation MUST NOT modify or supersede any PCA or event.

The attestation proves ordering and CM-B's own account of timing. It is not a statutory deadline or service level: those are policy matters outside this wire protocol, and the legal weight and retention of the attestation are **[LEGAL-REVIEW]**. Timestamps come from each party's own clock. This section covers the erasure-directive hop only; the receipt's return path and the consent-delivery path are not attested yet.

