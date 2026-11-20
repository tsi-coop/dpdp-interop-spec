## 5. End-to-End Consent Exchange Flows

### 5.1 Consent Initiation (`POST /dpdp/v1/consent/request`)
1. Data Fiduciary dispatches a consent request to `CM-B` containing the Data Principal's `handle`, itemized `purposes[]`, and `notice_id` + `notice_sha256`.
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
       "notice_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
     },
     "purposes": [
       {
         "purpose_code": "HOSPITALITY_CHECKIN_KYC",
         "required": true
       },
       {
         "purpose_code": "LOYALTY_MARKETING",
         "required": false
       }
     ],
     "callback_url": "https://api.kavericm.example.in/dpdp/v1/consent/artefact"
   }
   ```
3. `CM-A` validates `notice_sha256` and presents the itemized privacy notice to the Data Principal in English or an Eighth Schedule language of their choice.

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
3. **[FLO-001]** The Data Fiduciary MUST store `artefact_id` and `opaque_subject_token` bound to its internal customer record to enable deterministic updates and erasure.

---

