## 4. Portable Consent Artefact (PCA) Specification

### 4.1 Consent State Machine
**[STA-001]** A PCA is immutable. The *state of a consent* is derived by replaying its Consent Events (Section 4.4). State transitions MUST follow:

```text
[REQUESTED] --> [GRANTED] --> [UPDATED]* --> [WITHDRAWN] --> [ERASURE_COMPLETE | ERASURE_PARTIAL_HELD]
      |             |              |
      +--> [DENIED] +--> [EXPIRED] +--> [EXPIRED]
```

* `REQUESTED`: Request dispatched to `CM-A`; no PCA exists yet.
* `DENIED`: Data Principal rejected the request. No PCA and no Consent Event exist; the decision is conveyed by a signed denial notice (Section 5.2).
* `GRANTED`: `CM-A` issued a PCA after affirmative, granular consent.
* `UPDATED`: The principal changed purpose-level grants. `CM-A` issues a **new** PCA whose `supersedes` names the prior `artefact_id`; the prior PCA is no longer current.
* `WITHDRAWN`: The principal withdrew via `CM-A`, or at the fiduciary's own portal (Section 6.6), triggering processing cessation and erasure workflows. `CM-A` signs the event in both cases.
* `EXPIRED`: `expires_at` passed without renewal.
* `ERASURE_COMPLETE` / `ERASURE_PARTIAL_HELD`: terminal states set by a signed Erasure Receipt (Section 6.4).

### 4.2 Normative PCA Payload Schema
**[PCA-001]** A Portable Consent Artefact MUST be serialized as a compact JSON Web Signature (`JWS`, RFC 7515) whose decoded JSON payload conforms to the following structure:

```json
{
  "pca_version": "1.0",
  "artefact_id": "pca_9f8b2c10-4e7a-4d21-b812-7c91e0a34112",
  "supersedes": null,
  "iss": "https://nidhicm.example.in",
  "jti": "9f8b2c10-4e7a-4d21-b812-7c91e0a34112",
  "iat": 1795165200,
  "nbf": 1795165200,
  "exp": 1810803600,
  "principal": {
    "handle": "rohan@nidhicm.example.in",
    "opaque_subject_token": "sub_7a91d4e2f801"
  },
  "consent_manager": {
    "cm_id": "IN-DPB-CM-0014",
    "domain": "nidhicm.example.in"
  },
  "data_fiduciary": {
    "fiduciary_id": "IN-DF-DECCAN-8821",
    "name": "Deccan Grand Hotels Pvt Ltd",
    "intermediary_cm_id": "IN-DPB-CM-0029"
  },
  "notice": {
    "notice_id": "ntc_checkin_v2_en",
    "language": "en",
    "notice_sha256": "f41fb1b4425cee844f0d170f9f4375b34900c148002559a2a362f134b24ab89b",
    "withdrawal_url": "https://deccanhotels.example.in/privacy/withdraw"
  },
  "purposes": [
    {
      "purpose_code": "HOSPITALITY_CHECKIN_KYC",
      "description": "Guest identity verification and room allocation",
      "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"],
      "lawful_basis": "CONSENT",
      "granted": true
    },
    {
      "purpose_code": "LOYALTY_MARKETING",
      "description": "Promotional offers and loyalty program updates",
      "data_categories": ["EMAIL", "CONTACT_NUMBER"],
      "lawful_basis": "CONSENT",
      "granted": false
    }
  ],
  "retention": {
    "max_retention_days_after_purpose_end": 30,
    "statutory_hold_categories": ["TAX_GST_INVOICE"]
  }
}
```

Notes: (a) The PCA carries no lifecycle `status`; it is immutable. (b) `iat`, `nbf`, `exp` are NumericDate seconds (RFC 7519), `exp` being the consent expiry. (c) `max_retention_days_after_purpose_end` is the period personal data may be kept once a purpose ends or consent is withdrawn; it is unrelated to `exp` and does not apply to data under a statutory hold. (d) `purposes[].granted` records the terms at issue; later changes use a superseding PCA. (e) Purposes with `granted: false` are recorded to evidence an informed refusal.

### 4.3 Signing & Audit Persistence Rules
1. **[SIG-001]** **Algorithms.** `CM-A` MUST sign every PCA and Consent Event as a compact JWS using `EdDSA` (Ed25519) or `ES256`. `RS256`, `none` and symmetric algorithms MUST be rejected (`ERR_INVALID_JWS_SIGNATURE`).
2. **[SIG-002]** **Key identification.** The JWS protected header MUST contain `alg`, `kid` and `typ` (`dpdp-pca+jwt` or `dpdp-event+jwt`). Verifiers MUST fetch the key from the `jwks_uri` of the directory entry for the `iss` domain, never from a URL in the token, and MUST check that `iss` equals the `consent_manager.domain` claim.
3. **[SIG-003]** **Canonicalisation.** The payload MUST be serialised with JSON Canonicalization Scheme (RFC 8785) before signing, so hashes over payloads are reproducible.
4. **Notice hash.** `notice_sha256` is the lowercase hex SHA-256 of the RFC 8785 serialisation of the notice document that was shown to the principal (NTC-001), and the PCA's `notice` carries the document's `language` and `withdrawal_url`, and its `languages` and `contact_url` when present (NTC-002).
5. **[SIG-004]** **Freshness.** Verifiers MUST enforce `nbf`, `exp` and `iat`, allowing clock skew of at most 300 seconds, and MUST reject a `jti` already seen for that `iss` (`ERR_REPLAY_DETECTED`). A **terminal** record, one whose last event is `WITHDRAWN` or `EXPIRED`, is an audit record and not a request to rely on the consent: its `exp` is evaluated at the `iat` of its last event that is not `EXPIRED`, not at the current time, so that the record of a consent that has ended stays verifiable. Any other record is evaluated at the current time.
6. **[SIG-005]** **Key lifecycle.** Keys MUST be published at `jwks_uri` and a retiring key MUST remain published for at least 24 hours after its replacement is in use, so in-flight tokens verify. A compromised key is handled under SEC-004 (it stays listed, marked compromised) and the CM MUST re-issue affected artefacts. Verifiers SHOULD NOT cache a JWKS for more than 1 hour and MUST refetch once on unknown `kid`.
7. **[SIG-006]** **Audit persistence.** `CM-A` and the Data Fiduciary MUST persist each signed PCA and Consent Event, and the referenced notice text, in a tamper-evident log for the period required by the Rules or the Board **[LEGAL-REVIEW]** (seven years assumed).

### 4.4 Consent Events
Every lifecycle change is a signed Consent Event, JWS-signed under the rules of Section 4.3, with this payload:

```json
{
  "event_id": "evt_3b1f6a52-0c7d-47a9-9a21-5d6e8f90ab12",
  "artefact_id": "pca_9f8b2c10-4e7a-4d21-b812-7c91e0a34112",
  "type": "WITHDRAWN",
  "seq": 2,
  "prev_event_sha256": "<SHA-256 of the previous event's JWS compact string, or null for seq 1>",
  "pca_sha256": "<SHA-256 of the PCA's JWS compact string>",
  "iss": "https://nidhicm.example.in",
  "iat": 1795251600,
  "details": { "withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"] }
}
```

**[EVT-001]** `type` is one of `GRANTED`, `UPDATED`, `WITHDRAWN`, `EXPIRED`, or a type an extension defines. `seq` starts at 1 per `artefact_id` chain and increases by 1. A verifier MUST reject an event whose `prev_event_sha256` does not match the stored previous event, or whose `seq` leaves a gap (`ERR_EVENT_CHAIN_BROKEN`). Terminal erasure states are evidenced by the Erasure Receipt, not by a Consent Event.

**[EVT-002]** **Chain head (optional).** A message that carries `chain_head` (`erasure-request.schema.json`; the grant branch of `artefact-delivery.schema.json`) states the `seq` and the SHA-256 of the compact JWS of the latest event `CM-A` has signed for the artefact when it sends. A `CM-A` that includes it MUST set it correctly. Receivers MUST accept the field and MAY ignore it. A verifier that holds the chain MUST reject a `chain_head` that does not match the event at that `seq` (`ERR_EVENT_CHAIN_BROKEN`). Version 0.1 does not compare heads across parties (see 7.3); the field is reserved so that later revisions can.

**[EXP-001]** **Expiry.** `CM-A` MUST sign an `EXPIRED` event for a current artefact (one that no `UPDATED` PCA supersedes) once its `exp` has passed, and MUST NOT sign it earlier than `exp` less the Section 4.3 clock skew. It delivers the event to the Data Fiduciary through `CM-B` with `POST /dpdp/v1/consent/event` and the body `{"event_jws": "<compact JWS>"}` (`event-delivery.schema.json`, with `chain_head` as in EVT-002). `CM-B` adds its `LIFECYCLE_EVENT` attestation as `relay_attestation_jws` when it forwards (RLY-004). What the fiduciary must do is in Section 6.7.

---

### 4.5 Consent Wallets (informative)

*This subsection is explanatory and creates no requirements.*

**Idea.** A PCA is a signed record that any party can verify offline (4.3). A Data Principal can therefore keep copies of their artefacts, and the events that go with them, in a *consent wallet*: a view of their consents across fiduciaries in one place. A wallet is a client role, not a protocol role. It can be part of a Consent Manager's own app or part of any other consumer app.

**What a wallet may do.**
* Hold copies of PCAs and Consent Events, and verify their signatures and hash chain against the issuing Consent Manager's published keys.
* Display the purposes, notice reference, retention terms and history in plain language.
* Export the data, and show whether a copy is still current.

**What stays with the Consent Manager.**
* The Consent Manager that issued the artefact (`CM-A`) remains the source of truth and the keeper of the consent record (compare First Schedule, Part B, items 3 and 4) **[LEGAL-REVIEW]**. If a wallet copy and the `CM-A` record differ, the `CM-A` record, with its signed event chain, prevails.
* Giving, modifying and withdrawing consent are performed through the principal's registered Consent Manager. A wallet that only holds, verifies and displays does not perform them.

**Cautions.**
* *Registration.* An app that itself lets a principal give, manage, review or withdraw consent may fall within the definition of a Consent Manager and need registration (section 2(g) of the Act) **[LEGAL-REVIEW]**. Whether an app that merely presents a registered Consent Manager's service, under that Consent Manager's accountability, is acceptable is also a legal question, and in particular how it relates to First Schedule, Part B, item 6 (no sub-contracting) **[LEGAL-REVIEW]**.
* *Privacy.* An app that holds artefacts can learn which fiduciaries a principal deals with. Wallets should store copies on the user's device in encrypted form and should not share them with the app provider.
* *Scope.* This draft defines no wallet API, QR hand-off or sync protocol. Those are left for discussion.

