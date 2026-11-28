## 6. Standardised Erasure & Legal Hold Protocol

### 6.1 Withdrawal & Erasure Directive (`POST /dpdp/v1/erasure/request`)
When a Data Principal withdraws consent or exercises their right to erasure via `CM-A`:
1. `CM-A` appends a signed `WITHDRAWN` Consent Event (Section 4.4) and dispatches an erasure directive to `CM-B`:
   ```json
   {
     "erasure_request_id": "ers_req_88201a4b-331c-4d90-a112-9f0e1c2b3a4d",
     "artefact_id": "pca_9f8b2c10-4e7a-4d21-b812-7c91e0a34112",
     "opaque_subject_token": "sub_7a91d4e2f801",
     "trigger": "WITHDRAWAL",
     "withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"],
     "withdrawn_event_jws": "eyJhbGciOiJFUzI1NiIsImtpZCI6Im5pZGhpLTIwMjYtMTEifQ..."
   }
   ```
2. `CM-B` routes the directive to the Data Fiduciary and returns a signed relay attestation to `CM-A` (Section 6.5).
3. **[ERQ-001]** The Data Fiduciary MUST cease processing personal data tied to all withdrawn purposes without delay, within a reasonable time of the withdrawal (Act s.6(6)).
4. **[TRG-001]** Every erasure directive MUST carry a `trigger`, and a directive without one MUST be refused (`ERR_INVALID_REQUEST`). Core defines the directive trigger `WITHDRAWAL`, which only `CM-A` issues. Core also defines the receipt trigger `EXPIRY`, which no directive carries: after expiry the fiduciary raises erasure itself (EXP-003). The receipt MUST carry the same `trigger` as the directive it answers.

### 6.2 Statutory Retention & Legal Hold Isolation
Where statutory law mandates retaining specific records (e.g., GST invoices, financial audit logs, statutory guest registers):
1. **[HLD-001]** The Data Fiduciary MUST purge all non-exempt personal data attributes (e.g., marketing preferences, secondary contact details, loyalty profiles) within the statutory SLA.
2. **[HLD-002]** Exempt records MUST be isolated under an explicit `LEGAL_HOLD` tag citing the statutory provision and retention expiry date, and MUST NOT be accessed for operational or secondary processing.

**Mandatory minimum retention.** Rules 6(1)(e) and 8(3) require certain personal data, traffic data and logs to be kept for at least one year, by the Data Fiduciary and its processors **[LEGAL-REVIEW]**. Erasure therefore normally ends in `PARTIAL_WITH_LEGAL_HOLD` for the logs concerned, and that is a correct outcome, not a failure.
1. **[RET-001]** Data kept under this duty MUST be reported in the receipt's `retained_under_legal_hold` with the basis code `MIN_RETENTION_LOGS`, the `data_category` and a `retain_until` date that is not earlier than the receipt's `completed_at`. It remains subject to HLD-002.
2. **[RET-002]** A Data Processor that keeps data under a statutory duty MUST report it in `retained_under_legal_hold` in its signed acknowledgement (`processor-ack.schema.json`), with the same fields. The Data Fiduciary's receipt MUST include every hold a processor reports; a verifier MUST report a processor hold that the receipt omits.
3. **[RET-003]** The Consent Manager's own record of consents (SIG-006, seven years assumed) is separate from, and neither extends nor shortens, any retention of a fiduciary or processor. A receipt reports only what the fiduciary and its processors keep.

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
  "trigger": "WITHDRAWAL",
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
`CM-B` does not alter or re-sign any artefact issued by `CM-A` or by the Data Fiduciary. To leave objective evidence of *when* it handled an item, and whether it could deliver it, it signs a separate, detached attestation. An attestation covers one **hop**: `CONSENT_DELIVERY` (the decision delivered to the fiduciary), `ERASURE_DIRECTIVE` (the directive relayed to the fiduciary), `RECEIPT_RETURN` (the receipt forwarded to `CM-A`), `WITHDRAWAL_REQUEST` (a fiduciary's withdrawal request forwarded to `CM-A`, 6.6) or `LIFECYCLE_EVENT` (an `EXPIRED` event delivered to the fiduciary, 6.7).

1. **[RLY-001]** For every erasure directive (Section 6.1) that `CM-B` relays to a Data Fiduciary, `CM-B` MUST, once the fiduciary has accepted it with a 2xx response, answer `CM-A`'s `POST /dpdp/v1/erasure/request` with `202` and the body `{"status": "ACCEPTED", "relay_attestation_jws": "<compact JWS>"}`. If delivery fails after `CM-B`'s retries, `CM-B` MUST answer with the failure statement of RLY-005 and MUST NOT issue a `DISPATCHED` attestation.
2. **[RLY-002]** The attestation payload MUST conform to `relay-attestation.schema.json` and be signed by `CM-B` under Section 4.3 (`typ` `dpdp-relay+jwt`; key from the JWKS of the `iss` domain, which MUST be `CM-B`'s domain). It MUST name its `hop` and bind to what was relayed through `relayed_sha256` (the SHA-256 of the compact JWS relayed: the PCA or denial notice for `CONSENT_DELIVERY`, the directive's `withdrawn_event_jws` for `ERASURE_DIRECTIVE`, the receipt for `RECEIPT_RETURN`, the withdrawal request for `WITHDRAWAL_REQUEST`, the event for `LIFECYCLE_EVENT`) and the identifiers the schema requires for that hop (`request_id`, with `artefact_id` for a withdrawal request; `artefact_id` alone for a lifecycle event; otherwise `erasure_request_id` and `artefact_id`). For `outcome` `DISPATCHED`, `received_from_origin_at` MUST NOT be later than `dispatched_at`. For `ERASURE_DIRECTIVE` and `WITHDRAWAL_REQUEST`, `dispatched_at` is the time the next party's 2xx acceptance was received, because those attestations are returned after delivery; for the other hops the attestation travels with the item, so it is the time `CM-B` sent it and does not evidence the recipient's acceptance.
3. **[RLY-003]** The party that receives an attestation MUST verify it (RLY-002, and that `received_from_origin_at` is not earlier than the relayed item's own time by more than the Section 4.3 clock skew: the PCA's `iat`, the `WITHDRAWN` event's `iat`, or the receipt's `completed_at`) before treating the item as delivered. `CM-A` MUST retain every attestation with the artefact's audit trail for the same period as its Consent Events. An attestation MUST NOT modify or supersede any PCA, event or receipt.
4. **[RLY-004]** `CM-B` MUST attest every hop it relays, not only the erasure directive. It returns the `WITHDRAWAL_REQUEST` attestation to the fiduciary with its `202` answer to the request (6.6). It delivers the `CONSENT_DELIVERY` attestation to the fiduciary with the decision (`relay_attestation_jws` in `artefact-delivery.schema.json`), and the `RECEIPT_RETURN` attestation to `CM-A` with the receipt (`relay_attestation_jws` beside `receipt_jws` in `POST /dpdp/v1/erasure/receipt`). A verifier that is given a set of attestations MUST report a relayed hop for which there is neither a `DISPATCHED` attestation nor a `DISPATCH_FAILED` statement.
5. **[RLY-005]** **Failed dispatch.** If `CM-B` cannot deliver an item after its retries, it MUST sign a failure statement of the same type with `outcome` `DISPATCH_FAILED`, a `reason_code` (spec 08), the number of `attempts` and `last_attempt_at`, and MUST return it to the party that sent the item. The statement MUST NOT carry `dispatched_at`. The sender treats the item as escalated, not delivered, and keeps the statement with its own record, so the failure is evidenced at both ends. A statement proves what `CM-B` says it tried; it does not prove that the recipient was unreachable. A statement with `reason_code` `RECIPIENT_REJECTED` records that the recipient refused the item. The recipient stores nothing it refuses, so such a statement need not bind to an item in the bundle (RLY-002 is then satisfied by the signature and schema alone): it is evidence of the attempt and the refusal. Every other reason code still requires the item to be present.

The attestation proves ordering and CM-B's own account of timing. It is not a statutory deadline or service level: those are policy matters outside this wire protocol, and the legal weight and retention of the attestation are **[LEGAL-REVIEW]**. Timestamps come from each party's own clock.

### 6.6 Withdrawal at the Data Fiduciary's Portal
A principal who gave consent through `CM-A` may withdraw at the Data Fiduciary's own portal. `CM-A` stays the system of record and the **only signer** of Consent Events (WFD-003). The fiduciary therefore **does not wait for `CM-A`**: it ceases processing without delay (the Act allows a reasonable time, s.6(6)), sends its CM a signed request, and `CM-A` records the withdrawal and issues the normal erasure directive. The reference implementation stops first and asks second. The fiduciary authenticates the principal by its own means; that is outside this protocol.

```text
Principal --withdraws--> Fiduciary --(1) stops processing, signs request--> CM-B --(2) forwards--> CM-A
                                                                                          (3) signs WITHDRAWN event
Fiduciary <--(5) directive, as 6.1-- CM-B <--(4) directive-------------------------------- CM-A
```

1. **[WFD-001]** On accepting a principal's withdrawal at its portal, the Data Fiduciary MUST cease processing the withdrawn purposes without delay, within a reasonable time of accepting the withdrawal (Act s.6(6)), and MUST NOT wait for `CM-A` to record it **[LEGAL-REVIEW]** (the ease-of-withdrawal duty, Act s.6(4)). It MUST record the time as `processing_stopped_at`, which MUST NOT be later than the time the erasure directive reaches it (`directive_received_at`). The protocol does not say how long is reasonable: `processing_stopped_at` and the request's `requested_at` are the evidence an auditor or the Board judges.
2. **[WFD-002]** The Data Fiduciary MUST send its CM a signed withdrawal request, `POST /dpdp/v1/withdrawal/request` with the body `{"withdrawal_request_jws": "<compact JWS>"}` (`typ` `dpdp-withdrawal+jwt`, payload per `withdrawal-request.schema.json`, key from the JWKS of the `iss` per RCP-002). It MUST NOT sign a Consent Event. `CM-B` forwards the same body to `CM-A` and, once `CM-A` has accepted it, answers the fiduciary `202` with `{"status": "PENDING", "relay_attestation_jws": "<compact JWS>"}` (hop `WITHDRAWAL_REQUEST`, RLY-004). If `CM-B` cannot deliver it answers `502` with a `DISPATCH_FAILED` statement (RLY-005).
3. **[WFD-003]** `CM-A` MUST accept a withdrawal request only if it verifies, its `fiduciary_id` and `opaque_subject_token` equal those in the PCA, and every purpose in `withdrawn_purposes` was granted in the PCA: a request can only narrow consent, never widen it (`ERR_INVALID_REQUEST`). `CM-A` then signs the `WITHDRAWN` Consent Event itself, recording `details.initiated_via` `FIDUCIARY_PORTAL`, the request's `withdrawn_purposes` and its `requested_at`.
4. **[WFD-004]** The erasure directive that follows is the one in 6.1, with `trigger` `WITHDRAWAL`, and is idempotent on `artefact_id` and the withdrawn purposes. The fiduciary has already stopped and treats it as confirmation. The receipt MUST report `processing_stopped_at` and `directive_received_at` and, for a withdrawal that began at the portal, `withdrawal_requested_at`.
5. **[WFD-005]** If `CM-A` cannot be reached, `CM-B` retries and then returns the failure statement (RLY-005), and the fiduciary escalates. The fiduciary stays stopped. No receipt can exist until `CM-A` has recorded the withdrawal and issued a directive, because a receipt is keyed by the directive's `erasure_request_id`. Until then the fiduciary's evidence is its signed request, its own record of `processing_stopped_at`, and `CM-B`'s failure statement.
6. **[WFD-006]** A withdrawal made at both ends at once produces one event. A `CM-A` that has already recorded a `WITHDRAWN` event for the artefact MUST answer a later request with `200` and the existing event, and MUST NOT sign another.

The request proves that a fiduciary holding the artefact's subject token asked, not that the principal did. That limits the harm to narrowing a consent the fiduciary is already party to, and `CM-A` may notify the principal; verifying the principal is the fiduciary's duty under the Rules and outside this protocol **[LEGAL-REVIEW]**.

### 6.7 Expiry and Erasure After Expiry
A consent ends at its `exp` unless it is superseded. The protocol fixes who records the expiry and what the fiduciary must stop doing. Whether the fiduciary then erases is its decision under its retention policy and legal holds **[LEGAL-REVIEW]**, and the protocol sets no grace period.

1. **[EXP-002]** A Data Fiduciary MUST NOT process personal data under an artefact after its `exp`, whether or not it has received the `EXPIRED` event, because `exp` is in the PCA it holds. It MUST record the time it stopped (`processing_stopped_at`), which MUST NOT be later than `exp` plus the Section 4.3 clock skew. On receiving the event (EXP-001) it verifies it and treats it as confirmation.
2. **[EXP-003]** Unless a law requires it to keep the data (6.3), the fiduciary erases once the artefact has expired and no other lawful basis keeps the purpose alive (Act s.8(7): erase when it is reasonable to assume the purpose is no longer served) **[LEGAL-REVIEW]**. Stopping without erasing needs a retention reason, which the receipt records as a hold. The erasure follows 6.2 to 6.4: it mints an `erasure_request_id`, fans out to its processors and signs a receipt. The receipt MUST carry `trigger` `EXPIRY` and `expired_event_sha256`, the SHA-256 of the compact JWS of `CM-A`'s `EXPIRED` event, and no `withdrawal_requested_at` or `directive_received_at`. It returns through `CM-B` to `CM-A` like any receipt (RLY-004).
3. **[EXP-004]** `CM-A` MUST accept a receipt with `trigger` `EXPIRY` for an `erasure_request_id` it did not mint only if the artefact's last event is an `EXPIRED` event it signed and `expired_event_sha256` equals the SHA-256 of that event.

Legal holds, mandatory minimum retention and processor acknowledgements apply to an erasure after expiry exactly as to one after withdrawal (6.2, RET-001 to RET-003).
