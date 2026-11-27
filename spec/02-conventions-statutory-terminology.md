## 2. Conventions & Statutory Terminology

### 2.1 Requirements Language
The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in BCP 14 [RFC2119] [RFC8174] when, and only when, they appear in all capitals, as shown here.

### 2.2 Definitions
* **Data Principal:** The individual to whom the personal data relates; for a child this includes the parents or lawful guardian, and for a person with disability it includes her lawful guardian acting on her behalf (Section 2(j), DPDP Act, 2023).
* **Data Fiduciary:** Any person who alone or in conjunction with other persons determines the purpose and means of processing of personal data (Section 2(i), DPDP Act, 2023).
* **Data Processor:** Any person who processes personal data on behalf of a Data Fiduciary (Section 2(k), DPDP Act, 2023).
* **Consent Manager (CM):** A company registered with the Data Protection Board of India (DPBI) under Rule 4 **[LEGAL-REVIEW]** that acts as a single point of contact to enable a Data Principal to give, manage, review, and withdraw consent through an accessible, transparent, and interoperable platform.
* **Consent Management System (CMS):** Software that a Data Fiduciary runs, or contracts from a platform provider, to manage consent and erasure for its own Data Principals. This specification treats a CMS as separate from a Consent Manager; whether operating a CMS makes an organisation a Consent Manager is a legal question **[LEGAL-REVIEW]**.
* **Consent Handle:** A routable identifier formatted as `<alias>@<cm_domain>`, where `<cm_domain>` is a fully qualified DNS name controlled by the issuing Consent Manager (e.g., `rohan@nidhicm.example.in`) and `<alias>` is a principal-chosen or CM-assigned label of 1-64 characters from `[a-z0-9._-]`. The handle is an address, not a personal-data field; CMs SHOULD allow aliases that do not reveal the principal's legal name.
* **Portable Consent Artefact (PCA):** An immutable signed JSON Web Signature (JWS) payload recording the terms, scope and notice hash of a consent grant. A PCA never changes after issue. Its lifecycle (update, withdrawal, expiry) is recorded as separate signed Consent Events (Section 4.4) that reference its `artefact_id`.
* **Consent Event:** A signed, hash-chained record of a lifecycle change to a PCA (Section 4.4).
* **Erasure Receipt:** A cryptographically signed confirmation issued by a Data Fiduciary certifying local purge, downstream processor fan-out, and any statutory legal holds.

---

### 2.3 Core and extension packs
Requirements are **Core** unless their line carries a `{pack:<name>/<major>}` tag, in which case they belong to that **extension pack** (sections 10 to 14). Every conforming implementation supports Core. A pack is optional, is advertised in the directory entry (DIR-008), is versioned separately (EXT-004), and never changes the meaning of a Core message (EXT-003). Conformance is reported by tier: Core, and each pack the implementation supports.
