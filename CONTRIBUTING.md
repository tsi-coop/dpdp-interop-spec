# Contributing

This specification is open: text and figures under CC-BY-4.0, code, schemas and examples under Apache-2.0. Forking, modifying and building on it is unrestricted.

Direct commits to `main` are restricted so the specification stays stable. To give back a change:

1. Make your change in a branch or fork.
2. Email a brief summary of the change and a link to your branch to the repository owner at **admin@tsicoop.org**.
3. Every submission is manually evaluated for alignment with the specification, clarity and long-term maintenance impact before integration.

We do not accept pull requests. Email is the process.

## Feedback and questions

All feedback is welcome, and the most useful kind is about the **legal interpretation** of the DPDP Act 2023 and the DPDP Rules 2025. Send it by email.

* Prefix legal points with `[legal]`, technical points with `[protocol]`, and wording points with `[wording]`.
* **Cite the provision.** Name the section or rule and quote the words you rely on (for example, "First Schedule, Part B, item 6"). Link a source if you can.
* **Do not share anything confidential**: nothing from a client engagement, a non-public regulator communication, or your employer's internal advice.
* You need not be a lawyer, and you need not name an employer. We weigh the reasoning and the cited text, not the credentials.

## How disagreements are decided

* **Primary text wins.** The Act and Rules (and any Board notices) outrank commentary, blogs and this draft.
* **Where the text is ambiguous**, we record an open question (a `[LEGAL-REVIEW]` tag with the competing readings) instead of picking a side.
* **Where the disagreement is technical**, we prefer what can be shown: a conformance vector, a demo step or a schema example.
* The maintainers make the final call on this repository's content. If we decline a change, we explain why, and anyone can fork under the licences.

## Rules of thumb for changes

* **Informative text** must not use RFC 2119 keywords. **Normative requirements** carry an ID such as `SIG-003`.
* **Core or pack.** A requirement is Core unless its line carries `{pack:<name>/<major>}`. Core must never name or depend on a pack. A new optional capability is a pack, not a Core change.
* **A change to a message is a change to four things:** the schema, the spec text, a valid and an invalid vector, and, where a flow is involved, a demo step.
* Do not assert that the Act or Rules require, forbid or endorse something unless you can quote the provision. Otherwise phrase it as the author's reading or an open question.
* Do not claim any implementation complies with the Act or Rules, or conforms to this specification, unless it has been run against `conformance/`.
* After changing `spec/`, regenerate and check:
  ```bash
  python3 tools/extract_requirements.py
  python3 tools/validate.py
  python3 tools/gen_traceability.py
  python3 -W ignore conformance/run.py
  python3 -W ignore simulator/run.py --all
  ```

## Code of conduct

All interactions with the project, including contribution emails, are covered by our [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting something sensitive

If you find a security flaw in the protocol design, or something you believe is a legal problem that should not be discussed in public first, email **admin@tsicoop.org**. Do not post details, or any real personal data, in public.
