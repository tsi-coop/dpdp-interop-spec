# DPDP Consent Managers: A Proposed Interoperability Protocol (`dpdp-interop-spec`)

Repository: <https://github.com/tsi-coop/dpdp-interop-spec>

> An open protocol and reference implementation for Consent Managers, Data Fiduciaries and Data Processors under India's DPDP Act and Rules. A draft, not yet legally reviewed.

---

## The problem

The DPDP Rules require Consent Managers to interoperate. They leave the technical protocol open. There is no agreed standard for how two Consent Managers exchange consent. Also, there is none for how a withdrawal reaches every system that holds a person's data, with proof that it did. Left unsolved, every business must integrate with every Consent Manager, one by one. And there is no reliable way to prove deletion from end to end.

See it drawn: [Visualising DPDP Consent Manager Interoperability](https://techadvisory.substack.com/p/visualizing-dpdp-consent-manager).

## Our proposal

A network where independent parties talk directly to each other, without a central hub in the middle.

* Each participant runs a **node** with one fixed role: Consent Manager, fiduciary or processor.
* A signed **registry** says who is who, so a new participant needs one registration and no pairwise set-up.
* Consent Managers carry signed consent and evidence, **not personal data**.
* Data moves only between a fiduciary and its processors, each message tied to the consent that allows it.
* Every record is signed, and anyone can check it offline.

The specification is a **Core** that every participant implements, plus five optional **extension packs**.

**Read:**

* Whitepaper ([read](docs/DPDP-CM-INTEROPERABILITY-WHITEPAPER.md), [PDF](docs/DPDP-CM-INTEROPERABILITY-WHITEPAPER.pdf)): the problem and the idea, for policy, legal and partner readers.
* System design ([read](docs/DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.md), [PDF](docs/DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.pdf)): how it works, for technical leads.
* [Specification](spec/00-front.md): the rules. Every MUST has a permanent ID, such as `SIG-003`, mapped to schemas and tests in [`TRACEABILITY.md`](spec/TRACEABILITY.md).
* [FAQ](docs/advanced/faq.md): short answers, including the edge cases, for policy, engineering, implementation and DPO teams.

## Verify it

Check signed records offline, with no server. You need Python 3.9 or later and two libraries.

```bash
sudo apt install python3-jsonschema python3-cryptography   # Debian or Ubuntu; elsewhere: pip install jsonschema cryptography
python3 conformance/run.py                                 # all test vectors; ends with RESULT, by Core and by pack
python3 conformance/verify.py <bundle.json>                # verify your own artefacts; exit code 0 only if all pass
python3 tools/validate.py                                  # check examples against the schemas
```

A passing run ends with `RESULT core: PASS (...)`. Any line starting `FAIL` names the requirement ID that broke.

Pip refusing to install (`externally-managed-environment`), virtual environments, the bundle format, peer cases and adding vectors are covered in [`conformance/README.md`](conformance/README.md).

Example signatures use a public demo key and are for testing only.

## Run it

The demos run on localhost over plain HTTP, and no implementation is claimed to conform yet.

**Simulator** (Python only). It plays every party and draws each message. Start with scenario S01, standard consent and withdrawal.

```bash
python3 simulator/serve.py        # then open http://127.0.0.1:8700
python3 simulator/run.py --all    # headless, all 44 scenarios (about 2.5 minutes)
```

**Four real nodes** (needs the DX Node image). It provisions two Consent Managers, a fiduciary and a processor, runs one principal's consent and withdrawal, and ends with the offline verifier and a tamper test. Start with [`reference/EVALUATOR-GUIDE.md`](reference/EVALUATOR-GUIDE.md).

```bash
cd reference && python3 preflight.py && ./run-demo.sh      # about 2 minutes
```

## What is here

```text
dpdp-interop-spec/
├── docs/          # whitepaper, system design, Simulator & Verifier spec, figures
├── spec/          # the specification: Core (00 to 09), extension packs (10 to 14), requirements register
├── schemas/       # JSON Schemas for signed records and message bodies
├── examples/      # valid signed examples, and invalid ones that must be rejected
├── openapi/       # OpenAPI 3.1: Core operations and pack operations
├── conformance/   # offline verifier and test vectors
├── simulator/     # Simulator & Verifier, with the reference parties
├── tools/         # generators and validators
└── reference/     # four-node reference demo on DX Node, with an evaluator guide
```

Items tagged **[LEGAL-REVIEW]** or **[UNVERIFIED]** in the documents are not yet verified.

Building something to this specification? Tell us (see Contributing, below) and we will list it. New entries start as "Not yet assessed" until they are run against `conformance/`.

## License & Contributions

This project is fully open-source, under two licences split by what a file is for. You are free to fork, modify and build on it.

* **Text and figures** (`spec/`, `docs/`, this README) are [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). Full text: [`LICENSE-SPEC`](LICENSE-SPEC).
* **Anything a machine reads or runs** (`schemas/`, `openapi/`, `examples/`, `conformance/`, `simulator/`, `tools/`, `reference/`) is [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0). Full text: [`LICENSE`](LICENSE).
* `docs/sources/` lists where the official texts of the Act and the Rules are. They are Government of India publications and are covered by neither licence.
* TSI DX Node, which `reference/` runs, is licensed separately in its own repository. Neither licence grants any right to the names "TSI", "TSI Coop" or "TSI DX Node".

### Contributing Back to the Main Project

If you have a correction, a schema or taxonomy change, a statutory citation from a qualified practitioner, or a new implementation you would like listed, we would love to review it. To keep the specification stable, direct commits to the `main` branch are restricted.

* **Email the repository owner:** send a brief summary of your change and a link to your branch to **admin@tsicoop.org**.

Every contribution is manually evaluated for alignment with the specification, clarity and long-term maintenance impact before integration. Send questions and ambiguities the same way, citing the section. See [`CONTRIBUTING.md`](CONTRIBUTING.md).
