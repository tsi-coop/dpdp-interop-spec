# DPDP Interoperability Reference Blueprint & Open Protocol Specification (v1.0)

* **Document ID:** DPDP-REF-001
* **Version:** 1.0 (Draft)
* **Date:** November 2026
* **Status:** Open Community Reference Blueprint & Implementation Guide (Informational / Non-Notified)
* **License:** CC-BY-4.0 (Specification) / Apache License 2.0 (Schemas & Reference Code)
* **Reference Implementation:** `tsi-dpdp-cms` (`https://github.com/tsi-coop/tsi-dpdp-cms`)

---

## Abstract

Industry commentary widely recognises that India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025 require enterprises to move beyond static tick-boxes toward an operational, auditable consent architecture. However, with Consent Manager registrations live on `dpbi.gov.in` as of 13 November 2026 and full substantive enforcement arriving on 13 May 2027, engineering teams still lack an open wire-level specification showing how these systems interoperate under the hood.

This blueprint fills that gap. It defines a vendor-neutral technical architecture built on three concrete primitives: (1) a UPI-style handle routing protocol backed by public directory lookup, (2) a cryptographically signed Portable Consent Artefact (PCA) schema, and (3) a standardised asynchronous erasure and statutory legal hold protocol with downstream processor fan-out.

---

## Table of Contents

1. [Purpose & Architectural Positioning](#1-purpose--architectural-positioning)
2. [Conventions & Statutory Terminology](#2-conventions--statutory-terminology)
3. [Cross-CM Interoperability Architecture](#3-cross-cm-interoperability-architecture)
4. [Portable Consent Artefact (PCA) Specification](#4-portable-consent-artefact-pca-specification)
5. [End-to-End Consent Exchange Flows](#5-end-to-end-consent-exchange-flows)
6. [Standardised Erasure & Legal Hold Protocol](#6-standardised-erasure--legal-hold-protocol)
7. [Security, Privacy & Audit Controls](#7-security-privacy--audit-controls)
8. [Standardised Enumerations & Error Codes](#8-standardised-enumerations--error-codes)
9. [Reference Implementation Mapping (`tsi-dpdp-cms`)](#9-reference-implementation-mapping-tsi-dpdp-cms)
10. [References](#10-references)

---

## 1. Purpose & Architectural Positioning

### 1.1 Moving From High-Level Governance to Wire-Level Interoperability
Across the DPDP ecosystem, there is broad consensus on *what* enterprises must achieve: granular purpose registries, verifiable notices, continuous consent validation, and end-to-end withdrawal propagation across internal applications and external Data Processors.

Yet high-level governance frameworks leave critical engineering questions unanswered:
* When a Data Principal uses Consent Manager A (e.g., Nidhi CM) and a Data Fiduciary onboards with Consent Manager B (e.g., Kaveri CM), **what is the exact wire protocol** that connects them without N×N custom integrations?
* How does a Consent Manager route consent grants and withdrawals **without ever reading the underlying personal data**?
* What does a **Portable Consent Artefact** look like on the wire, and how is a withdrawal cryptographically verified when statutory tax or audit laws require retaining certain records?

This document answers those questions with normative schemas, state machines, and API contracts validated against an open-source reference engine (`tsi-dpdp-cms`).

### 1.2 Four Core Design Principles
1. **Single Control Plane for Data Principals:** Any individual MUST be able to view, update, and withdraw consent across all connected Data Fiduciaries using a single Consent Handle (`<alias>@<cm_domain>`).
2. **Zero-PII Control Plane:** Consent Managers MUST operate strictly as blind metadata routers. Personal data MUST NEVER transit through or be readable by a Consent Manager.
3. **Cryptographic Verifiability:** Every consent notice, grant, update, and erasure completion MUST produce a tamper-evident, signed record suitable for independent audit and seven-year retention.
4. **Statutory Hold Isolation:** Erasure workflows MUST cleanly separate deletable profile data from records retained under statutory mandates (e.g., tax or financial audit laws).

---

## 2. Conventions & Statutory Terminology

### 2.1 Requirements Language
The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in BCP 14 [RFC2119] [RFC8174] when, and only when, they appear in all capitals, as shown here.

### 2.2 Definitions
* **Data Principal:** The individual to whom the personal data relates (Section 2(j), DPDP Act, 2023).
* **Data Fiduciary:** Any person who alone or in conjunction with other persons determines the purpose and means of processing of personal data (Section 2(i), DPDP Act, 2023).
* **Data Processor:** Any person who processes personal data on behalf of a Data Fiduciary (Section 2(k), DPDP Act, 2023).
* **Consent Manager (CM):** A company registered with the Data Protection Board of India (DPBI) under Rule 4 that acts as a single point of contact to enable a Data Principal to give, manage, review, and withdraw consent through an accessible, transparent, and interoperable platform.
* **Consent Handle:** A routable identifier formatted as `<opaque_principal_alias>@<cm_domain>` (e.g., `rohan@nidhicm`).
* **Portable Consent Artefact (PCA):** A signed JSON Web Signature (JWS) payload representing the immutable terms, scope, notice hash, and lifecycle state of a consent grant.
* **Erasure Receipt:** A cryptographically signed confirmation issued by a Data Fiduciary certifying local purge, downstream processor fan-out, and any statutory legal holds.

---

## 3. Cross-CM Interoperability Architecture

### 3.1 Four-Corner Exchange Topology
Cross-platform consent exchange follows a four-corner routing topology:

```text
+----------------+       +-------------------+       +-------------------+       +-----------------+
| Data Principal | <---> | Principal's CM    | <===> | Fiduciary's CM    | <---> | Data Fiduciary  |
| (rohan@nidhicm)|       | (CM-A: Nidhi CM)  |       | (CM-B: Kaveri CM) |       | (Deccan Hotels) |
+----------------+       +-------------------+       +-------------------+       +-----------------+
                                                                                         |
                                                                                         v
                                                                                 +-----------------+
                                                                                 | Data Processors |
                                                                                 | (CRM, SMS, etc) |
                                                                                 +-----------------+