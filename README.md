# DPDP Open Interoperability Specification (`dpdp-interop-spec`)

> **Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.**

> **Solution design approach, open for feedback.** This is a technical proposal, not legal advice, prepared by a non-lawyer, and it has not had legal review. When official interoperability standards or frameworks are released, this draft will be withdrawn in favour of them. Our reading of the DPDP Act and Rules may be wrong or incomplete. If you spot an error or have a different view, please open an issue or pull request (see [`CONTRIBUTING.md`](CONTRIBUTING.md)). We will review it and course-correct in the open. Do not rely on this for compliance decisions without your own legal advice.

> **Status: early draft.** Not legal advice, not issued or endorsed by the Data Protection Board of India or any government body. Statutory citations are the author's reading and are pending legal review. A conformance verifier with test vectors exists (`conformance/`), but no implementation is claimed to conform: `tsi-dpdp-cms` implements none of the cross-CM requirements yet, and the three-CM demo (Nidhi, Kaveri, Tapti) runs over plaintext HTTP on localhost, without TLS or mTLS.
>
> The protocol provides cryptographic ordering and timestamp evidence. Statutory deadlines and commercial SLAs are out of scope. See [`AA-lessons.md`](AA-lessons.md) for what we took from the Account Aggregator rollout and what the demo proves.

---

## Why This Exists

The DPDP Rules, 2025 provide for registered Consent Managers and expect them to be interoperable and data-blind **[legal review pending]**. To our knowledge there is no published wire-level API specification for how Consent Managers and Data Fiduciaries interoperate. Enterprises and prospective Consent Managers are working toward an enforcement date reported as **13 May 2027** **[legal review pending]**.

Without a shared wire protocol, every hospital, bank, and hotel integrating with multiple Consent Managers faces bespoke N×N integrations and vendor lock-in.

`dpdp-interop-spec` proposes an open, federated blueprint (independent Consent Managers, no central hub in the message path, a shared registry as trust anchor) for how two Consent Managers discover each other, exchange signed Portable Consent Artefacts without access to personal data content, and propagate verifiable erasure receipts across downstream Data Processors.

* **Status:** Community draft (v0.1 Early Draft, informational, non-notified; the wire protocol version string remains `1.0` (`/dpdp/v1`))
* **First implementation being aligned:** [`tsi-dpdp-cms`](https://github.com/tsi-coop/tsi-dpdp-cms) (Apache 2.0). The alignment has not yet been verified.

---

## Core Design Principles

1. **Single control plane for Data Principals:** manage consent across connected Data Fiduciaries with one routable Consent Handle (`<alias>@<cm_domain>`, e.g. `rohan@nidhicm.example.in`, where the domain is a DNS name discovered via `/.well-known/dpdp-cm`).
2. **Data-blind control plane:** a Consent Manager holds principal identity and handle mappings but has no access to personal data content held by fiduciaries. Protocol messages carry only opaque IDs, purpose codes and hashes.
3. **Cryptographic verifiability:** each PCA is an immutable signed JWS. Grants, updates, withdrawals and erasure completions are separate signed, hash-chained events, retained for the period the Rules require (seven years assumed, pending legal review).
4. **Statutory legal hold isolation:** erasure separates deletable data from records retained under statutory mandates (e.g. GST invoices), and receipts state which was which.

---

## Repository Layout

Run `python3 conformance/run.py` for the verifier test vectors, `python3 conformance/verify.py <bundle.json>` to verify your own artefacts offline, and `python3 tools/validate.py` to check examples against schemas (needs `jsonschema` and `cryptography`). Example signatures use a public demo key and are for testing only.

```text
dpdp-interop-spec/
├── prep/NOTES.md               # Working notes; delete once migrated
├── spec/                       # Spec per section (00-front … 10-references), requirements.json, TRACEABILITY.md
├── schemas/                    # JSON Schemas (draft 2020-12): directory entry, PCA, consent event, requests, receipt, error
├── examples/                   # Signed demo vectors (valid) + examples/invalid (must be rejected)
├── openapi/                    # OpenAPI 3.1 draft contract; bodies $ref the schemas
├── tools/                      # gen_examples.py (regenerate vectors), validate.py (schemas + signatures + hash chain)
├── conformance/                # verify.py (offline verifier), vectors/{valid,invalid}, run.py
├── demo/                       # Illustrative reference implementation + scenario runner (docker compose or local)
└── (impl/ not planned: the demo is the reference; tsi-dpdp-cms adapter is a separate effort)
```

---

## Known Implementations

The spec is open to any Consent Manager, Data Fiduciary CMS, or open-source project.

| Implementation | Role | License | Link | Conformance |
| :--- | :--- | :--- | :--- | :--- |
| `tsi-dpdp-cms` | Data Fiduciary CMS and multi-tenant Consent Manager | Apache 2.0 | [github.com/tsi-coop/tsi-dpdp-cms](https://github.com/tsi-coop/tsi-dpdp-cms) | Partial; see [TRACEABILITY](spec/TRACEABILITY.md) |
| Illustrative reference (`demo/`) | All parties (principal's CM, fiduciary's CM, fiduciary, processors), in-memory | Apache 2.0 | [demo/](demo/) | Passes `conformance/`; no TLS/mTLS; not production code |

*Building something aligned with `DPDP-REF-001`? Open a Pull Request to add it. New entries start as "Not yet assessed" until they are run against `conformance/`.*

---

## Reading the Draft

Start with [`spec/00-front.md`](spec/00-front.md) (table of contents). Every MUST has a permanent ID such as `SIG-003`; see [`spec/TRACEABILITY.md`](spec/TRACEABILITY.md) for how each maps to schemas, tests and `tsi-dpdp-cms`. Topics: topology, handle resolution, PCA and event model, signing rules, erasure and legal hold. Items tagged **[LEGAL-REVIEW]** or **[UNVERIFIED]** are not yet verified.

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
