# Changelog

Substantive changes to the specification, schemas, verifier and tools. Wording and formatting fixes are not listed. Versions follow the specification version in each document's front notice. Contributors are credited unless they ask not to be.

## 0.1.0 (draft, not yet released)

The first version. It is a **draft for review**. No implementation is claimed to conform.

### Specification (`spec/`)
- A **Core** that every participant implements and five **optional extension packs**: `representation/1`, `lawful-basis/1`, `lifecycle/1`, `rights-grievance/1` and `fiduciary-sharing/1`. Each requirement has a permanent id and a tier.
- Core covers: consent request, signed consent artefact (PCA) and hash-chained events; relay attestations signed by the fiduciary's Consent Manager (CM-B); erasure directives, legal holds and chained receipts with processor acknowledgements; the data leg between fiduciary and processor; the registry snapshot; error codes.
- Failed dispatch: a relay statement with the reason code `RECIPIENT_REJECTED` need not bind to an item in the bundle (RLY-005).
- Notice: optional `languages` and `contact_url` in the notice document, copied into the PCA (NTC-001, NTC-002).
- Expiry: erasure after expiry is the default, unless a law requires retention (EXP-003).
- `lawful-basis/1`: codes for the legitimate uses in section 7 of the Act, and `EXEMPT_` codes for the section 17(1) grounds (DL-008).
- Informative notes on the nominee's right (REP-001) and on the fiduciary's burden of proof (spec 01).

### Schemas, vectors and examples
- Schema identifiers (`$id`) now sit under `https://raw.githubusercontent.com/tsi-coop/dpdp-interop-spec/main/schemas/`, replacing the placeholder host. Nothing signed depends on them. If the schemas later move to a project domain, only the `$id` lines change.
- JSON Schemas (draft 2020-12) for every signed record and message body, including the message envelope.
- Valid and invalid examples, and conformance vectors for the Core and each pack.

### Tools
- `conformance/verify.py`: offline verifier for an audit bundle, with extension pack checks in `packs.py`.
- `conformance/run.py`: runs every vector and reports by tier.
- `simulator/`: the Simulator & Verifier, 43 scenarios on reference parties (`simulator/parties/`).
- `reference/`: a reference implementation on four TSI DX Node containers (two Consent Managers, a fiduciary, a processor), with an evaluator guide.
- `tools/`: example and vector generation, requirement extraction, traceability, schema validation, OpenAPI validation.

### Documents (`docs/`)
- Whitepaper and system design, with the threat model and the core and extension split.

### Known limits
- Plaintext HTTP in the demos; no TLS or mTLS scenario.
- The sync lane is not available on DX Node profile services yet; the reference runs them async.
- Statutory points are the authors' reading and are marked **[LEGAL-REVIEW]**.
- The reference implementation is tested on Ubuntu 24.04 only; other systems are untested.
- On the real nodes, the Consent Manager payload guard against personal data is not enforced by the node (only by the demo applications), and a lawful-basis message is refused as `ERR_BASIS_MISSING`, because the node does not implement `lawful-basis/1`.
