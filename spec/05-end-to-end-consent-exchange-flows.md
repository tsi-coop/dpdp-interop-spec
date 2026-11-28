## 5. End-to-End Consent Exchange Flows

### 5.1 Consent Initiation (`POST /dpdp/v1/consent/request`)
1. Data Fiduciary dispatches a consent request to `CM-B` containing the Data Principal's `handle`, the purposes it declares (each with `purpose_code`, `description`, `data_categories` and whether `required`), its `retention` terms, and `notice_id` + `notice_sha256`. The fiduciary, not the CM, is the source of these terms.
2. `CM-B` resolves `<cm_domain>` via the public directory and forwards the request to `CM-A`:
   ```json
   {
     "request_id": "req_1129a8f0-7c3e-4b11-9012-4e8a1b2c3d4e",
     "handle": "rohan@nidhicm.example.in",
     "data_fiduciary": {
       "fiduciary_id": "IN-DF-DECCAN-8821",
       "name": "Deccan Grand Hotels Pvt Ltd",
       "intermediary_cm_id": "IN-DPB-CM-0029"
     },
     "notice": {
       "notice_id": "ntc_checkin_v2_en",
       "notice_sha256": "f41fb1b4425cee844f0d170f9f4375b34900c148002559a2a362f134b24ab89b",
       "document": {
         "notice_id": "ntc_checkin_v2_en",
         "language": "en",
         "withdrawal_url": "https://deccanhotels.example.in/privacy/withdraw",
         "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"
       }
     },
     "purposes": [
       {
         "purpose_code": "HOSPITALITY_CHECKIN_KYC",
         "description": "Guest identity verification and room allocation",
         "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"],
         "required": true
       },
       {
         "purpose_code": "LOYALTY_MARKETING",
         "description": "Promotional offers and loyalty program updates",
         "data_categories": ["EMAIL", "CONTACT_NUMBER"],
         "required": false
       }
     ],
     "retention": {
       "max_retention_days_after_purpose_end": 30,
       "statutory_hold_categories": ["TAX_GST_INVOICE"]
     },
     "callback_url": "https://api.kavericm.example.in/dpdp/v1/consent/artefact"
   }
   ```
3. `CM-A` verifies the notice (NTC-002) and presents the itemized privacy notice, with the link at which the principal can withdraw, to the Data Principal in English or an Eighth Schedule language of their choice.
4. **[FLO-002]** `CM-A` MUST copy each purpose's `purpose_code`, `description` and `data_categories`, and the `retention` terms, from the request verbatim into the PCA, and MUST NOT add, alter or drop any of them. The only per-purpose value `CM-A` sets is `granted`.
5. **[FLO-003]** `CM-A` MUST resolve `data_fiduciary.intermediary_cm_id` (DIR-007) and MUST reject the request (`ERR_INVALID_REQUEST`) if the host of `callback_url` is not that CM's `domain` or a subdomain of it. `CM-A` MUST send erasure directives (Section 6.1) to the `api_base_url` of the resolved CM, never to a URL taken from a request. If `intermediary_cm_id` is absent, the fiduciary is speaking directly to `CM-A`: `callback_url` is then on the fiduciary's own domain, and the fiduciary MUST serve the Section 6 endpoints under `https://<that host>/dpdp/v1`.

**The notice.** The notice is the document the principal sees (Rule 3). It travels with the request, so that `CM-A` can check what it commits to and show the principal where to withdraw.
* **[NTC-001]** The Data Fiduciary MUST send the notice in the request as `notice.document`, conforming to `notice.schema.json`. The document MUST carry `withdrawal_url`, an `https` link to the fiduciary's website or app at which the principal can withdraw consent with ease comparable to giving it (Rules, rule 3(c)(i)). The document MAY also carry `languages` (other languages, English or an Eighth Schedule language, in which the same notice is available; `language` is the one shown) and `contact_url` (an `https` link to the contact details of the Data Protection Officer or the person authorised to answer the principal's questions), as sections 5(3) and 6(3) of the Act and Rule 9 require **[LEGAL-REVIEW]**. `notice.notice_sha256` MUST be the lowercase hex SHA-256 of the RFC 8785 serialisation of `document`, and `document.notice_id` MUST equal `notice.notice_id`.
* **[NTC-002]** `CM-A` MUST verify the hash and the identifier (`ERR_NOTICE_HASH_MISMATCH`), MUST present `withdrawal_url` to the principal with the notice, and MUST copy `language` and `withdrawal_url`, and `languages` and `contact_url` where the document carries them, from the document verbatim into the PCA's `notice`. It MUST keep the document for the period in SIG-006.

The document may carry more than the Core requires: the itemised data, the purposes, the plain-language text and further links for exercising rights and for complaints to the Board (Rule 3(c)(ii) and (iii)). Those are the fiduciary's own content; later parts of this specification may fix their form.

### 5.2 Consent Grant or Granular Update (`POST /dpdp/v1/consent/artefact`)
1. Upon Data Principal approval, `CM-A` issues a signed PCA and a `GRANTED` Consent Event. On a purpose-level modification it issues a new PCA (with `supersedes`) and an `UPDATED` event. It pushes them to `CM-B`'s `callback_url`:
   ```json
   {
     "request_id": "req_1129a8f0-7c3e-4b11-9012-4e8a1b2c3d4e",
     "pca_jws": "eyJhbGciOiJFUzI1NiIsImtpZCI6Im5pZGhpLTIwMjYtMTEifQ.eyJwY2FfdmVyc2lvbiI6IjEuMCIs...",
     "event_jws": "eyJ..."
   }
   ```
2. `CM-B` verifies the JWS signature and delivers the PCA to the Data Fiduciary.
3. **[FLO-004]** If the Data Principal denies the request, or declines a purpose marked `required`, `CM-A` MUST NOT issue a PCA or a Consent Event. It MUST instead send `{"request_id": "...", "denial_jws": "..."}` where `denial_jws` is a compact JWS (`typ` `dpdp-denial+jwt`) signed per Section 4.3 with a payload conforming to `consent-denial.schema.json`. `CM-B` and the fiduciary MUST verify it like a PCA. The notice reveals no reason.
4. **[FLO-001]** The Data Fiduciary MUST store `artefact_id` and `opaque_subject_token` bound to its internal customer record to enable deterministic updates and erasure.

---

