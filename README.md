# Consent Manager Interoperability for DPDP: A Proposed Federated Protocol Specification (`dpdp-interop-spec`)

Repository: <https://github.com/tsi-coop/dpdp-interop-spec>

> **Open, vendor-neutral wire protocol and reference architecture for Consent Manager and Data Fiduciary interoperability under India's Digital Personal Data Protection (DPDP) Act, 2023 and DPDP Rules, 2025.**

> **Status & Scope Note (v0.1, 25 November 2026).** This document presents a technical solution design and open wire specification for federated DPDP interoperability. It reflects the authors' engineering interpretation of the Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025, and has not yet undergone formal legal review; specific statutory questions are marked **[LEGAL-REVIEW]** for feedback from legal and policy reviewers. This specification tests and defines interoperable system behaviour; it does not certify statutory compliance, and will be withdrawn or aligned in favour of official interoperability standards once published by the Data Protection Board of India. Corrections and different views are welcome: see [`CONTRIBUTING.md`](CONTRIBUTING.md).

> **Implementation status.** A conformance verifier with test vectors exists (`conformance/`), but no implementation is claimed to conform: the multi-party demo (three Consent Managers, two fiduciaries and two processors) runs over plaintext HTTP on localhost, without TLS or mTLS. The specification is a **Core** that every participant implements, plus five **optional extension packs** to add later; the verifier reports each separately.
>
> The protocol provides cryptographic ordering and timestamp evidence. Statutory deadlines and commercial SLAs are out of scope.

**New here?** Read the one-page [The Core in brief](docs/WHITEPAPER.md#the-core-in-brief) in the whitepaper: what a Consent Manager and a fiduciary each do in the Core.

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
├── docs/                       # Whitepaper, system design, threat model, Core and extension split, Simulator & Verifier spec, figures; build_pdfs.py
├── spec/                       # Core (00-front … 09-references) and extension packs (10 … 14), requirements.json (with each requirement's tier), TRACEABILITY.md
├── schemas/                    # JSON Schemas (draft 2020-12): the signed records, message bodies, data-ref, rights record, notice, audit bundle, principal export, key set
├── examples/                   # Signed demo vectors (valid) + examples/invalid (must be rejected)
├── openapi/                    # OpenAPI 3.1: Core operations, and the extension pack operations; bodies $ref the schemas
├── tools/                      # gen_examples.py (regenerate examples), extract_requirements.py, gen_traceability.py, validate.py (schemas + signatures + hash chain)
├── conformance/                # verify.py and packs.py (offline verifier), peer.py (peer-level rules), vectors/{valid,invalid,peer}, run.py (reports by tier)
└── reference/                  # Reference implementation on four real DX Node containers, with an evaluator guide
```

---

## Known Implementations

The spec is open to any Consent Manager, Data Fiduciary CMS, or open-source project.

| Implementation | Role | License | Link | Conformance |
| :--- | :--- | :--- | :--- | :--- |
| Reference implementation on four DX Node containers (`reference/`) | Principal's CM, fiduciary's CM, fiduciary, processor, each a separate node with its own application | Apache 2.0 | [reference/](reference/) | Offline verifier passes on its records; draft profile, test mode, not production code |

*Building something aligned with `DPDP-REF-001`? Open a Pull Request to add it. New entries start as "Not yet assessed" until they are run against `conformance/`.*

---

## What Runs Today, and What Is Specified

* **Executable in v0.1:** the wire specification (`spec/`: 122 requirements, 85 in Core and 37 in the five extension packs), 33 JSON Schemas, the offline verifier and 197 test vectors (`conformance/`), the reference parties (`simulator/parties/`), the Simulator & Verifier (`simulator/`: 43 scenarios on those parties, with a guided walk and a verification screen; see `simulator/README.md`).
* **Core and extension packs:** every conforming implementation supports the Core. The packs are optional, advertised in the directory entry and versioned separately: `representation/1` (nominee, guardian), `lawful-basis/1` (processing without consent, direct consent), `lifecycle/1` (renewal, inactivity, moving to another Consent Manager), `rights-grievance/1` (rights records, correction, the principal export) and `fiduciary-sharing/1` (one consent between two fiduciaries).
* **Two ways to implement:** build natively to the transport-agnostic wire spec and prove it against `conformance/`, or use TSI DX Node, the reference enforcement runtime, which supplies signing, replay protection, role enforcement and audit chaining out of the box. Both are equally conforming.
* **Specified, not yet built:** the DX Node DPDP profile, and running the Simulator & Verifier against real nodes, described in [`docs/SYSTEM-DESIGN.md`](docs/SYSTEM-DESIGN.md). They are design, not omissions.

---

## Reading the Draft

Start with [`spec/00-front.md`](spec/00-front.md) (table of contents). Questions people ask, and the corner cases, are in [`docs/advanced/`](docs/advanced/). Every MUST has a permanent ID such as `SIG-003`; see [`spec/TRACEABILITY.md`](spec/TRACEABILITY.md) for how each maps to schemas and tests. Topics: topology, handle resolution, extensions and versioning, continuity, the data leg, PCA and event model, signing rules, withdrawal (at the Consent Manager and at the fiduciary), expiry, erasure and legal hold, relay evidence, security and the extension packs. Items tagged **[LEGAL-REVIEW]** or **[UNVERIFIED]** are not yet verified.

---

## Contributing

* **Questions and ambiguities:** open an Issue citing the relevant section of `DPDP-REF-001`.
* **Schema and taxonomy changes:** open a Pull Request. Proposed statutory legal hold codes MUST cite the statutory provision.
* **Legal review:** corrections to statutory citations from qualified practitioners are especially welcome.

---

## Licensing

Two licences, split by what a file is for.

| Licence | Covers |
|---|---|
| [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) | Text and figures that people read: `spec/`, `docs/` (including `docs/diagrams/*.svg`, but not `docs/sources/`, see below), `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md`. |
| [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Anything a machine reads or runs: `schemas/`, `openapi/`, `examples/`, `conformance/` (verifier and vectors), `simulator/`, `tools/`, `reference/`, `.github/`, and the diagram build scripts in `docs/diagrams/`. Code files carry an `SPDX-License-Identifier: Apache-2.0` line. |

`docs/sources/` holds copies of the Act and the Rules. They are Government of India publications, not covered by either licence (see `docs/sources/README.md`). TSI DX Node, which `reference/` runs, is licensed separately in its own repository. Neither licence grants any right to the names "TSI" or "TSI DX Node".

Full texts: [`LICENSE`](LICENSE) (Apache-2.0) and [`LICENSE-SPEC`](LICENSE-SPEC) (CC-BY-4.0).
