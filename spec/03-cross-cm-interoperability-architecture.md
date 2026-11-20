## 3. Cross-CM Interoperability Architecture

### 3.1 Four-Corner Exchange Topology
Cross-platform consent exchange follows a four-corner routing topology:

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

**Extension notice.** The Act and Rules describe a Data Principal using a Consent Manager to interact with Data Fiduciaries (principal -> CM -> fiduciary). The four-corner topology, in which the principal's CM (`CM-A`) and the fiduciary's CM (`CM-B`) are distinct, is an extension defined by this specification and is not mandated by the Act or Rules. Accountability to the Data Principal for consent management rests with `CM-A`. `CM-B` is accountable to the Data Fiduciary and for faithful relay. A Data Fiduciary that does not use a CM of its own MAY speak the protocol directly to `CM-A`.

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

