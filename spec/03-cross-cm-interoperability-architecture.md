## 3. Cross-CM Interoperability Architecture

### 3.1 Federated Exchange Model
Cross-platform consent exchange follows a **federated** model: independent Consent Managers interoperate directly, with no central hub in the message path, using a shared registry of registered Consent Managers as the trust anchor. The parties are:

```text
+----------------+       +-------------------+       +-------------------+       +-----------------+
| Data Principal | <---> | Principal's CM    | <===> | Fiduciary's CM    | <---> | Data Fiduciary  |
| (Rohan)        |       | (CM-A: Nidhi CM)  |       | (CM-B: Kaveri CM) |       | (Deccan Hotels) |
+----------------+       +-------------------+       +-------------------+       +-----------------+
                                                                                         |
                                                                                         v
                                                                                 +-----------------+
                                                                                 | Data Processors |
                                                                                 | (CRM, SMS, etc) |
                                                                                 +-----------------+
```

**Extension notice.** The Act and Rules describe a Data Principal using a Consent Manager to interact with Data Fiduciaries (principal -> CM -> fiduciary). The federated model, in which the principal's CM (`CM-A`) and the fiduciary's CM (`CM-B`) are distinct, is an extension defined by this specification and is not mandated by the Act or Rules. Accountability to the Data Principal for consent management rests with `CM-A`. `CM-B` limits its role to integration and faithful relay and does not take over `CM-A`'s consent-management role. "Fiduciary's CM" is a topological label (the CM the fiduciary connects to), not a statement that `CM-B` acts for the fiduciary. A Data Fiduciary that does not use a CM of its own MAY speak the protocol directly to `CM-A`.

#### 3.1.1 Rationale and positioning (informative)

*This subsection is explanatory and is a solution design approach, not legal advice. It has not been reviewed by a lawyer, creates no requirements, and does not claim that any implementation complies with the Act or Rules. Statutory points marked **[LEGAL-REVIEW]** are the author's reading and we welcome corrections.*

**The question.** The Rules require a Consent Manager to operate an interoperable platform (First Schedule, Part A, item 9) but, as far as this draft has been able to establish, do not describe how a Data Principal's CM and a Data Fiduciary's CM exchange consent when they are different entities. Where several Consent Managers are registered, that case will arise.

**The proposal.** This draft proposes one way to handle it, a federated model (independent Consent Managers that interoperate directly, relying on a shared registry of registered Consent Managers, so it is federated and not fully decentralised), so that a Data Fiduciary integrates with a single Consent Manager and a Data Principal may use any registered Consent Manager. It is offered for discussion, not as a standard. When official interoperability standards or frameworks are released (for example, those the Board may publish under First Schedule, Part A, item 9), this draft will be withdrawn in favour of them.

**Roles.**
* `CM-A` holds the Data Principal's consent record and is the point of accountability to the Data Principal (compare First Schedule, Part B, items 3, 4 and 8).
* `CM-B` is the Consent Manager to which the Data Fiduciary is connected. In this protocol it resolves the handle, forwards requests and directives, and issues a relay attestation. It issues no PCA, signs no consent event on behalf of `CM-A`, and holds no consent record for a Data Principal of another CM.
* Neither role changes any obligation that the Act or Rules place on a Consent Manager or a Data Fiduciary.

**Points on which this draft takes a position, subject to legal review [LEGAL-REVIEW].**
1. *Conflict of interest (Part B, items 8 to 10).* A Consent Manager in the `CM-B` role should owe its duties to its own users and should not act as an agent of a Data Fiduciary for consent decisions. Implementers should assess independently whether any commercial arrangement with a Data Fiduciary is consistent with these items.
2. *Sub-contracting (Part B, item 6).* The relay role is intended not to perform any of `CM-A`'s obligations. Whether a given arrangement amounts to sub-contracting or assignment is a legal question for the implementer.
3. *Content of personal data (Part B, item 2).* The protocol carries consent metadata and opaque references, not the contents of personal data (see 3.3).
4. *Records (Part B, items 3 and 4).* The record-keeping obligations apply to each Consent Manager as the Rules provide. This draft does not alter them.

**Not claimed.** The federated model is not described in, mandated by, or endorsed by the Act, the Rules or the Data Protection Board. Nothing here states that a Data Fiduciary must use a Consent Manager, or that any registered Consent Manager is required to implement this protocol.


### 3.2 Public Directory Lookup & Routing
1. **Registration Context (informative):** Consent Manager registration with the DPBI is a regulatory process outside this protocol **[LEGAL-REVIEW]**. This specification only requires that a CM's identity and status can be discovered deterministically.
2. **[DIR-001]** **Resolution Flow:** When a Data Fiduciary initiates a consent request using a Data Principal's Consent Handle, the Fiduciary's Consent Manager (`CM-B`) MUST:
   1. split the handle at the last `@` and validate `<alias>` and `<cm_domain>` against Section 2.2 (`ERR_INVALID_HANDLE_FORMAT`);
   2. fetch `https://<cm_domain>/.well-known/dpdp-cm` (a directory entry, below) over TLS;
   3. confirm the entry's `domain` equals `<cm_domain>` and that `api_base_url` and `jwks_uri` are `https` URLs on that domain or a subdomain of it;
   4. **[DIR-002]** confirm the CM's `status` in a registry source trusted by `CM-B`. Until the DPBI publishes a machine-readable registry, the trusted source is an out-of-band, signed registry snapshot (format and signer defined in DIR-006). Cached snapshots MUST NOT be older than 24 hours and MUST be re-checked at consent-request time for `status`.
3. **[DIR-003]** **Directory Entry Schema (Normative):** A conforming directory record MUST expose the following metadata:
   ```json
   {
     "cm_id": "IN-DPB-CM-0014",
     "legal_name": "Nidhi Consent Services Pvt Ltd",
     "domain": "nidhicm.example.in",
     "status": "ACTIVE",
     "api_base_url": "https://api.nidhicm.example.in/dpdp/v1",
     "jwks_uri": "https://api.nidhicm.example.in/.well-known/jwks.json",
     "supported_spec_versions": ["1.0"],
     "registered_at": "2026-11-18T10:00:00+05:30",
     "updated_at": "2026-11-18T10:00:00+05:30"
   }
   ```
**[DIR-004]**    `status` MUST be one of `ACTIVE`, `SUSPENDED`, `REVOKED`. `cm_id` values shown are illustrative. Timestamps are RFC 3339. `supported_spec_versions` lists spec versions, and the `/v1` path segment is the wire-API major version.
4. **[DIR-005]** **Status Enforcement:** `CM-B` MUST reject routing requests targeting any Consent Manager whose `status` is `SUSPENDED`, `REVOKED`, or absent from the trusted registry source (`ERR_CM_NOT_REGISTERED`).

6. **[DIR-006]** **Registry snapshot.** A registry snapshot is a compact JWS (`typ` `dpdp-registry+jwt`) whose payload conforms to `registry-snapshot.schema.json` (`iss`, `iat`, `entries[]` of `cm_id`, `domain`, `status`), served as `{"snapshot_jws": "..."}` by the registry's `GET /registry`. The signer is the registry operator (the DPBI, or a body it delegates to **[LEGAL-REVIEW]**). Verifiers MUST pin the operator's JWKS out of band, MUST verify the snapshot under Section 4.3, and MUST reject a snapshot whose `iat` is older than 24 hours.
7. **[DIR-007]** **Resolution by `cm_id`.** A CM that must reach another CM known only by `cm_id` (for example `CM-A` resolving `data_fiduciary.intermediary_cm_id`) MUST look the `cm_id` up in a verified registry snapshot, then perform steps 2-4 of DIR-001 for the `domain` found and confirm the entry's `cm_id` matches.

### 3.3 Data-Blind Control Plane Rule
This section reflects the data-blind platform expectation for Consent Managers; the exact Rules provision is **[LEGAL-REVIEW]**:
* **[BLD-001]** **No Personal Data in Transit:** Cross-CM payloads MUST carry only opaque correlation tokens (`opaque_subject_token`), purpose codes, notice SHA-256 hashes, and artefact identifiers.
* **[BLD-002]** **Prohibition on Inspection:** Consent Managers MUST NOT inspect, parse, store, or log raw Personally Identifiable Information (PII) in transit.
* **[BLD-003]** **Out-of-Band Data Exchange:** Where service delivery requires transferring actual personal data (e.g., KYC attributes or booking records), that transfer MUST occur out-of-band directly between the Data Principal (or verified data source) and the Data Fiduciary over end-to-end encrypted channels.

---

