# DPDP Interoperability Reference Blueprint & Open Protocol Specification (v0.1, Early Draft)

* **Document ID:** DPDP-REF-001
* **Version:** 1.0 (Draft)
* **Date:** November 2026
* **Status:** Open Community Reference Blueprint & Implementation Guide (Informational / Non-Notified)
* **License:** CC-BY-4.0 (Specification) / Apache License 2.0 (Schemas & Reference Code)
* **First Known Implementation:** `tsi-dpdp-cms` (`https://github.com/tsi-coop/tsi-dpdp-cms`)

> **Solution design approach. Not legal advice.** This specification is a technical proposal prepared by a non-lawyer, and it has **not been reviewed by any legal professional**. When official interoperability standards or frameworks are released, this draft will be withdrawn in favour of them. References to the DPDP Act and Rules reflect the author's own reading of the published texts (the Rules were read from the Gazette notification G.S.R. 846(E), 13 Nov 2025) and may be incomplete or wrong. It is not issued, endorsed or reviewed by the Data Protection Board of India, MeitY or any government body, and implementing it does not make anyone compliant with the Act or Rules. Anyone relying on it for compliance, registration or product decisions should take their own legal advice. **Feedback and corrections are welcome, especially on legal interpretation**: please open an issue or pull request, and we will review and revise the draft in the open.

> **Drafting status.** Statutory points marked **[LEGAL-REVIEW]** are the author's reading and have had no legal review; treat them as open questions and invite correction. Claims about `tsi-dpdp-cms` marked **[UNVERIFIED]** have not been checked against its source. A conformance verifier and vectors exist in `conformance/`, but no implementation has been run against them and none is claimed to conform.

---

## Abstract

Industry commentary widely recognises that India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025 require enterprises to move beyond static tick-boxes toward an operational, auditable consent architecture. However, with Consent Manager registrations reported live on `dpbi.gov.in` as of 13 November 2026 and full substantive enforcement expected on 13 May 2027 **[LEGAL-REVIEW]**, engineering teams still lack an open wire-level specification showing how these systems interoperate under the hood.

This blueprint fills that gap. It defines a vendor-neutral technical architecture built on three concrete primitives: (1) a UPI-style handle routing protocol backed by public directory lookup, (2) a cryptographically signed Portable Consent Artefact (PCA) schema, and (3) a standardised asynchronous erasure and statutory legal hold protocol with downstream processor fan-out.

---

## Table of Contents

1. [Purpose & Architectural Positioning](01-purpose-architectural-positioning.md)
2. [Conventions & Statutory Terminology](02-conventions-statutory-terminology.md)
3. [Cross-CM Interoperability Architecture](03-cross-cm-interoperability-architecture.md)
4. [Portable Consent Artefact (PCA) Specification](04-portable-consent-artefact-pca-specificat.md)
5. [End-to-End Consent Exchange Flows](05-end-to-end-consent-exchange-flows.md)
6. [Standardised Erasure & Legal Hold Protocol](06-standardised-erasure-legal-hold-protocol.md)
7. [Security, Privacy & Audit Controls](07-security-privacy-audit-controls.md)
8. [Standardised Enumerations & Error Codes](08-standardised-enumerations-error-codes.md)
9. [Implementation Mapping (`tsi-dpdp-cms`)](09-implementation-mapping-tsi-dpdp-cms.md)
10. [References](10-references.md)

---

