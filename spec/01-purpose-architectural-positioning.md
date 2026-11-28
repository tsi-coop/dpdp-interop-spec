## 1. Purpose & Architectural Positioning

### 1.1 Moving From High-Level Governance to Wire-Level Interoperability
Across the DPDP ecosystem, there is broad consensus on *what* enterprises must achieve: granular purpose registries, verifiable notices, continuous consent validation, and end-to-end withdrawal propagation across internal applications and external Data Processors.

Yet high-level governance frameworks leave critical engineering questions unanswered:
* When a Data Principal uses Consent Manager A (e.g., Nidhi CM) and a Data Fiduciary onboards with Consent Manager B (e.g., Kaveri CM), **what is the exact wire protocol** that connects them without N×N custom integrations?
* How does a Consent Manager route consent grants and withdrawals **without ever reading the underlying personal data**?
* What does a **Portable Consent Artefact** look like on the wire, and how is a withdrawal cryptographically verified when statutory tax or audit laws require retaining certain records?

Section 6(10) of the Act adds a reason to the engineering: where consent is the basis of processing, the Data Fiduciary must prove that a notice was given and that consent was given. That is why every record here is signed, bound to the notice by a hash, and checkable offline. The evidence travels with the consent, and no party has to be trusted to produce it later **[LEGAL-REVIEW]**.

This document answers those questions with normative schemas, state machines, and API contracts. A standalone simulation and verification kit (`simulator/parties/`, `conformance/`) accompanies it; no conformance claim is made for any implementation.

### 1.2 Four Core Design Principles
1. **[PRI-001]** **Single Control Plane for Data Principals:** Any individual MUST be able to view, update, and withdraw consent across all connected Data Fiduciaries using a single Consent Handle (`<alias>@<cm_domain>`).
2. **[PRI-002]** **Data-Blind (Content-Blind) Control Plane:** A Consent Manager necessarily holds principal identity, the mapping from a handle to its opaque subject tokens, and consent records, and is a fiduciary for those records **[LEGAL-REVIEW]**. It MUST have no access to the personal data content held by Data Fiduciaries, and protocol messages MUST carry only opaque identifiers, purpose codes and hashes.
3. **[PRI-003]** **Cryptographic Verifiability:** Every consent notice, grant, update, and erasure completion MUST produce a tamper-evident, signed record suitable for independent audit and retention for the period required by the Rules (seven years is assumed in this draft **[LEGAL-REVIEW]**).
4. **[PRI-004]** **Statutory Hold Isolation:** Erasure workflows MUST cleanly separate deletable profile data from records retained under statutory mandates (e.g., tax or financial audit laws).

---

