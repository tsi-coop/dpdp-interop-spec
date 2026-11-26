# Consent Manager Interoperability for DPDP: A Federated Protocol Specification (v0.1, Early Draft)

*Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.*

* **Document ID:** DPDP-REF-001
* **Version:** 1.0 (Draft)
* **Date:** November 2026
* **Status:** Open Community Reference Blueprint & Implementation Guide (Informational / Non-Notified)
* **License:** CC-BY-4.0 (Specification) / Apache License 2.0 (Schemas & Reference Code)

> **Status & Scope Note (v0.1, 25 November 2026).** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' engineering interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific statutory questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India.

> **Implementation status.** A standalone simulation (the three-CM demo) and conformance verifier with test vectors exist in `conformance/`, but no implementation has been run against them and none is claimed to conform.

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
9. [References](09-references.md)

---

