# Consent Manager Interoperability for DPDP: A Federated Protocol Specification (`dpdp-interop-spec`)

> **Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.**

> **Status & Scope Note (v0.1 — 25 November 2026).** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' engineering interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific statutory questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour—it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India. Corrections and different views are welcome: see [`CONTRIBUTING.md`](CONTRIBUTING.md).

> **Implementation status.** A conformance verifier with test vectors exists (`conformance/`), but no implementation is claimed to conform: the three-CM demo (Nidhi, Kaveri, Tapti) runs over plaintext HTTP on localhost, without TLS or mTLS.
>
> The protocol provides cryptographic ordering and timestamp evidence. Statutory deadlines and commercial SLAs are out of scope. See [`AA-lessons.md`](AA-lessons.md) for what we took from the Account Aggregator rollout and what the demo proves.

---

## Why This Exists

The DPDP Rules, 2025 provide for registered Consent Managers and expect them to be interoperable and data-blind **[legal review pending]**. To our knowledge there is no published wire-level API specification for how Consent Managers and Data Fiduciaries interoperate. Enterprises and prospective Consent Managers are working toward an enforcement date reported as **13 May 2027** **[legal review pending]**.

Without a shared wire protocol, every hospital, bank, and hotel integrating with multiple Consent Managers faces bespoke N×N integrations and vendor lock-in.

`dpdp-interop-spec` proposes an open, federated blueprint (independent Consent Managers, no central hub in the message path, a shared registry as trust anchor) for how two Consent Managers discover each other, exchange signed Portable Consent Artefacts without access to personal data content, and propagate verifiable erasure receipts across downstream Data Processors.

* **Status:** Community draft (v0.1 Early Draft, informational, non-notified; the wire protocol version string remains `1.0` (`/dpdp/v1`))

---

## Core Design Principles

1. **Single control plane for Data Principals:** manage consent across connected Data Fiduciaries with one routable Consent Handle (`<alias>@<cm_domain>`, e.g. `rohan@nidhicm.example.in`, where the domain is a DNS name discovered via `/.well-known/dpdp-cm`).
2. **Content-blind control plane ("data-blind"):** a Consent Manager never sees the personal data content held by fiduciaries. It does hold principal identity, handle mappings and consent records, and is itself a fiduciary for those records **[LEGAL-REVIEW]**. Protocol messages carry only opaque IDs, purpose codes and hashes.
3. **Cryptographic verifiability:** each PCA is an immutable signed JWS. Grants, updates, withdrawals and erasure completions are separate signed, hash-chained events, retained for the period the Rules require (seven years assumed, pending legal review).
4. **Statutory legal hold isolation:** erasure separates deletable data from records retained under statutory mandates (e.g. GST invoices), and receipts state which was which.

---

## Repository Layout

Run `python3 conformance/run.py` for the verifier test vectors, `python3 conformance/verify.py <bundle.json>` to verify your own artefacts offline, and `python3 tools/validate.py` to check examples against schemas (needs `jsonschema` and `cryptography`). Example signatures use a public demo key and are for testing only.

```text
dpdp-interop-spec/
├── docs/                       # Whitepaper, system design, Simulator & Verifier spec, figures; build_pdfs.py
├── prep/GAPS.md                # What remains to make v0.1 complete
├── spec/                       # Spec per section (00-front … 09-references), requirements.json, TRACEABILITY.md
├── schemas/                    # JSON Schemas (draft 2020-12): directory entry, PCA, consent event, requests, receipt, error
├── examples/                   # Signed demo vectors (valid) + examples/invalid (must be rejected)
├── openapi/                    # OpenAPI 3.1 draft contract; bodies $ref the schemas
├── tools/                      # gen_examples.py (regenerate vectors), validate.py (schemas + signatures + hash chain)
├── conformance/                # verify.py (offline verifier), vectors/{valid,invalid}, run.py
├── demo/                       # Illustrative reference implementation + scenario runner (docker compose or local)
└── (impl/ not planned: the demo is the reference)
```

---

## Known Implementations

The spec is open to any Consent Manager, Data Fiduciary CMS, or open-source project.

| Implementation | Role | License | Link | Conformance |
| :--- | :--- | :--- | :--- | :--- |
| Illustrative reference (`demo/`) | All parties (principal's CM, fiduciary's CM, fiduciary, processors), in-memory | Apache 2.0 | [demo/](demo/) | Passes `conformance/`; no TLS/mTLS; not production code |

*Building something aligned with `DPDP-REF-001`? Open a Pull Request to add it. New entries start as "Not yet assessed" until they are run against `conformance/`.*

---

## What Runs Today, and What Is Specified

* **Executable in v0.1:** the CM-to-CM wire specification (`spec/`), the schemas, the offline verifier (`conformance/`), 24 test vectors and the three-CM demo (`demo/`).
* **Two ways to implement:** build natively to the transport-agnostic wire spec and prove it against `conformance/`, or use TSI DX Node, the reference enforcement runtime, which supplies signing, replay protection, role enforcement and audit chaining out of the box. Both are equally conforming.
* **Specified, not yet built:** the DX Node DPDP profile and the Simulator, described in [`docs/SYSTEM-DESIGN.md`](docs/SYSTEM-DESIGN.md). They are design, not omissions.

---

## Reading the Draft

Start with [`spec/00-front.md`](spec/00-front.md) (table of contents). Every MUST has a permanent ID such as `SIG-003`; see [`spec/TRACEABILITY.md`](spec/TRACEABILITY.md) for how each maps to schemas and tests. Topics: topology, handle resolution, PCA and event model, signing rules, erasure and legal hold. Items tagged **[LEGAL-REVIEW]** or **[UNVERIFIED]** are not yet verified.

---

## Contributing

* **Questions and ambiguities:** open an Issue citing the relevant section of `DPDP-REF-001`.
* **Schema and taxonomy changes:** open a Pull Request. Proposed statutory legal hold codes MUST cite the statutory provision.
* **Legal review:** corrections to statutory citations from qualified practitioners are especially welcome.

---

## Licensing

* **Specification and documentation:** [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)
* **OpenAPI contracts, JSON Schemas, examples and code:** [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)

Full texts: [`LICENSE`](LICENSE) (Apache-2.0) and [`LICENSE-SPEC`](LICENSE-SPEC) (CC-BY-4.0).
