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

*This subsection is explanatory and creates no requirements.*

**The question.** The Rules require a Consent Manager to operate an interoperable platform (First Schedule, Part A, item 9) but, as far as this draft has been able to establish, do not describe how a Data Principal's CM and a Data Fiduciary's CM exchange consent when they are different entities. There is no agreed standard for this. Where several Consent Managers are registered, that case will arise.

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
**[DIR-004]**    A directory entry's `status` MUST be one of `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`; a registry entry's `status` adds `RETIRED` (CON-005). `cm_id` values shown are illustrative. Timestamps are RFC 3339. `supported_spec_versions` lists spec versions, and the `/v1` path segment is the wire-API major version.
4. **[DIR-005]** **Status Enforcement:** `CM-B` MUST reject routing requests targeting any Consent Manager whose `status` is `SUSPENDED`, `REVOKED`, or absent from the trusted registry source (`ERR_CM_NOT_REGISTERED`). A `RETIRED` entry is handled by CON-005.

6. **[DIR-006]** **Registry snapshot.** A registry snapshot is a compact JWS (`typ` `dpdp-registry+jwt`) whose payload conforms to `registry-snapshot.schema.json` (`iss`, `iat`, `entries[]` of `cm_id`, `domain`, `status`), served as `{"snapshot_jws": "..."}` by the registry's `GET /registry`. The signer is the registry operator (the DPBI, or a body it delegates to **[LEGAL-REVIEW]**). Verifiers MUST pin the operator's JWKS out of band, MUST verify the snapshot under Section 4.3, and MUST reject a snapshot whose `iat` is older than 24 hours.
7. **[DIR-007]** **Resolution by `cm_id`.** A CM that must reach another CM known only by `cm_id` (for example `CM-A` resolving `data_fiduciary.intermediary_cm_id`) MUST look the `cm_id` up in a verified registry snapshot, then perform steps 2-4 of DIR-001 for the `domain` found and confirm the entry's `cm_id` matches.

8. **[DIR-009]** **Node entries.** A registry snapshot for a role-locked network also carries `nodes[]` (`registry-snapshot.schema.json`): one entry for every participant, whatever its role. An entry has `node_id`, `role` (`CM`, `DF` or `DP`), `fqdn`, `status`, `transport_public_key` (an EC P-256 JWK), `artefact_jwks` and `profile_versions`. A CM entry also has `cm_id` and `domain`. A DF entry also has `intermediary_cm_id`, and MAY have `declared_processors`. No other role carries these fields. `node_id` MUST be unique in the snapshot, and so MUST `cm_id` and `domain`. An `intermediary_cm_id` MUST name a CM node, and each declared processor MUST name a DP node. Every CM node MUST have a matching `entries[]` item (the same `cm_id`, `domain`, `status` and `successor_cm_id`). A verifier MUST refuse a snapshot that breaks any of these as a whole, and keep using the last good one until it expires.
9. **[DIR-010]** **Validity.** A snapshot that has `nodes[]` also has `valid_until`, `seq` and `environment` (`test` or `production`). `valid_until` MUST be later than `iat` and at most 24 hours after it. `seq` MUST be an integer of at least 1, and a verifier MUST refuse a snapshot whose `seq` is not greater than the one it holds. A node MUST refuse a snapshot whose `environment` is not its own mode. After `valid_until`, with no newer good snapshot, a node MUST refuse every peer call (fail closed).
10. **[DIR-011]** **Test keys.** In a `test` snapshot every artefact key id MUST start with `test-`. In a `production` snapshot none may. A node in test mode accepts synthetic keys only.

### 3.3 Data-Blind Control Plane Rule
This section reflects the data-blind platform expectation for Consent Managers; the exact Rules provision is **[LEGAL-REVIEW]**:
* **[BLD-001]** **No Personal Data in Transit:** Cross-CM payloads MUST carry only opaque correlation tokens (`opaque_subject_token`), purpose codes, notice SHA-256 hashes, and artefact identifiers.
* **[BLD-002]** **Prohibition on Inspection:** Consent Managers MUST NOT inspect, parse, store, or log raw Personally Identifiable Information (PII) in transit.
* **[BLD-003]** **Personal Data Stays Off the Consent Manager Channel:** Where service delivery requires transferring actual personal data (for example KYC attributes or booking records), that transfer MUST occur outside the Consent Manager channel: between the Data Principal (or a verified data source) and the Data Fiduciary, and between the Data Fiduciary and its Data Processors under Section 3.6, over encrypted channels. It MUST NOT pass through, or be stored at, a Consent Manager (DL-001).

### 3.4 Extensions and Versioning
The specification has a **Core**, which every conforming implementation supports, and optional **extension packs**, each defined and versioned separately. A pack adds messages or fields for a defined purpose; it never changes the meaning of a Core message.
1. **[DIR-008]** A directory entry MAY list the packs the Consent Manager supports in `extensions` (`name/major`, for example `rights-grievance/1`; `common.schema.json#/$defs/extensionId`). Absent or empty means Core only. The list is read from the entry fetched under DIR-001; the registry snapshot does not carry it.
2. **[EXT-001]** A sender MUST NOT send a message that belongs to an extension pack to a peer whose directory entry does not list that pack.
3. **[EXT-002]** A message that belongs to a pack MUST carry the header `DPDP-Extension: <name>/<major>`. A receiver that does not support the named pack MUST answer `501` with `ERR_EXTENSION_UNSUPPORTED`, and MUST NOT process the message or drop it silently, so that a withdrawal cannot be lost. Core messages carry no such header. A Core receiver MUST treat a field it does not know in a Core message as `ERR_INVALID_REQUEST`.
4. **[EXT-003]** Core MUST NOT depend on a pack. No Core flow, state or requirement may need a pack, and an implementation MUST be able to complete every Core flow with all packs absent.
5. **[EXT-004]** **Versions.** Core is identified by `supported_spec_versions` (`major.minor`) and the `/v<major>` path segment, and a pack by `name/major`. A minor revision of Core, or of a pack, may add optional fields and nothing else; a breaking change raises the major. Because schemas are closed, a sender MUST NOT send a field that was introduced in a later minor than the peer's `supported_spec_versions` lists. The `v0.1` in this document's title is the maturity of the draft; the Core wire version is `1.0`.

### 3.5 Continuity: Consent Manager Exit and Retirement
A Consent Manager may retire, or be suspended or cancelled, while principals' consents are still live. The Core guarantees that a principal's record survives and that peers know where to route; it does not move a principal between Consent Managers. Live migration (a signed `TRANSFERRED` event, bulk hand-over and an import attestation) is an extension, not Core.
1. **[CON-001]** A Consent Manager MUST, on the principal's request, export the principal's record in machine-readable form as one or more audit bundles (`audit-bundle.schema.json`), one per artefact. A bundle MUST verify offline, with no call to any party: it embeds a snapshot, taken at export, of the key sets of every issuer whose artefact it contains, including retired and compromised keys with their state (SEC-004).
2. **[CON-002]** A Consent Manager MUST keep every key that signed an artefact published at its `jwks_uri` for at least the record retention period after the key is retired (SIG-005, SIG-006). When a Consent Manager's registry `status` is `RETIRED`, the registry MUST publish its key sets at the entry's `jwks_uri` for at least that period, and a verifier MUST take the keys of a `RETIRED` Consent Manager from that URI and not from the Consent Manager's own domain.
3. **[CON-005]** A registry entry's `status` is one of `ACTIVE`, `RETIRING`, `SUSPENDED`, `REVOKED`, `RETIRED`, and it MAY carry `successor_cm_id` (not on an `ACTIVE` entry) and, when `RETIRED`, MUST carry `jwks_uri` (CON-002). When routing to a Consent Manager, a peer MUST serve an `ACTIVE` or `RETIRING` entry, MUST follow `successor_cm_id` from a `RETIRED` entry to a Consent Manager that is `ACTIVE` or `RETIRING`, following at most three hops, and MUST otherwise answer `ERR_CM_NOT_REGISTERED`: a `RETIRED` entry with no successor, a hop that is `SUSPENDED`, `REVOKED` or `RETIRED`, or a loop. A `SUSPENDED` or `REVOKED` entry is never followed (DIR-005). The successor answers for the handles it holds; how a handle moves to a successor is outside Core.

A fiduciary re-points its `intermediary_cm_id` through the registry, and its copies of earlier artefacts stay valid because no artefact is re-signed. Where the Board names a successor for a cancelled Consent Manager, whether peers should follow it is open **[LEGAL-REVIEW]**.

### 3.6 The Data Leg
**What.** Personal data moving between a Data Fiduciary and its Data Processors (and their replies) while consent is in force. The protocol does not define the data formats; it fixes the basis reference that every such message carries, and what must never be on a Consent Manager.
1. **[DL-001]** Personal data MUST NOT be carried by, addressable on, or stored at a Consent Manager node. A Consent Manager relays consent metadata and nothing else (BLD-001, BLD-002).
2. **[DL-002]** A **data contract** (`data-contract.schema.json`) is authored by the **receiving** party. It names the `purpose_codes` the receiver serves and, for each field, whether it is personal data.
3. **[DL-003]** Every data message MUST carry a basis reference `dpdp_ref` (`data-ref.schema.json`): the consent artefact it rests on (`basis.artefact_id`), the opaque subject reference (`subject_ref`) and the `purpose_code`. A receiver MUST refuse a message that has no basis reference, or whose `purpose_code` is not in its data contract (`ERR_BASIS_MISSING`). `subject_ref` MUST be the opaque subject token and never the handle, which does not leave the Consent Manager channel (PRI-002).
4. **[DL-004]** The receiving application MUST stop processing and erase under an `artefact_id` on receipt of an erasure directive (the duties in 6.1 to 6.4). The receiver does not refuse data because of the consent's state; that duty lies with the application.
5. **[DL-005]** A reply from the receiver is governed like a request: it carries the same basis reference, and the contract author declares its personal data.
6. **[DL-006]** A batch of records carries one basis reference for the batch or one per record, and every record is bound to a `subject_ref`. Per-record and batch exchange use the same contract model.
7. **[DL-007]** The Data Fiduciary stays accountable for its processors. A signed acknowledgement and a receipt are evidence, not a transfer of liability **[LEGAL-REVIEW]**.

### 3.7 Roles and the Role Lock

**What.** Every node has one role, and the role decides who it may call. A node works this out from the verified registry alone. The rules below are the whole set.

1. **[ROL-001]** A node has exactly one role (`CM`, `DF` or `DP`). It is set when the node is first set up and MUST NOT change. The registry entry's `role` is authoritative: a node whose registry entry is missing, or lists a different role, MUST NOT route.
2. **[ROL-002]** A CM MAY call any other CM that is registered.
3. **[ROL-003]** A CM MAY call a fiduciary only when the fiduciary's `intermediary_cm_id` is that CM's `cm_id`.
4. **[ROL-004]** A fiduciary MAY call a CM only when it is the CM named by the fiduciary's own `intermediary_cm_id`. A fiduciary MUST NOT call any other CM.
5. **[ROL-005]** A fiduciary MAY call any registered processor.
6. **[ROL-006]** A processor MAY call a fiduciary only when that fiduciary lists the processor in `declared_processors`.
7. **[ROL-007]** A fiduciary MUST NOT call another fiduciary, except under a live share artefact. The sharing pack's own checks and error code apply to such a message (SHR-002).
8. **[ROL-008]** Every call that ROL-002 to ROL-007 do not allow MUST be refused. In particular a CM never calls a processor, and a processor never calls a CM.
9. **[ROL-009]** A node MUST enforce ROL-002 to ROL-008 when it sends and again when it receives, using the registry entries of both ends. The sender's own claim of its role is never used.
10. **[ROL-010]** A CM node MUST NOT create, host or accept a data contract, and the schema of every service it hosts MUST be closed (`additionalProperties: false` at every level), so that it cannot carry personal data (DL-001).
11. **[ROL-011]** A call refused under ROL-002 to ROL-008 MUST return `ERR_ROLE_NOT_PERMITTED` (HTTP 403).

---

