# Contributing and feedback

See the Status & Scope Note in the [README](README.md). We would much rather be corrected in the open than be quietly wrong. All feedback is welcome, and the most useful kind is about **legal interpretation** of the DPDP Act 2023 and the DPDP Rules 2025.

## How to give feedback

* **Open an issue** for a question, a disagreement or a suspected error. Pull requests are welcome too.
* Prefix legal points with `[legal]`, technical points with `[protocol]`, and wording points with `[wording]`.
* **Cite the provision.** Name the section or rule and quote the words you rely on (for example, "First Schedule, Part B, item 6"). Link a source if you can. We will not act on "I heard that" or on unsourced claims, however confident, but we will gladly look into them.
* You do not have to be a lawyer. If you are one, or work in privacy, compliance or Consent Manager registration, please say so (optional, and you need not name an employer). We weigh the reasoning and the cited text, not the credentials.
* **Do not post anything confidential**: nothing from a client engagement, a non-public regulator communication, or your employer's internal advice.

## What we do with it

1. **Acknowledge** within about two weeks, even if only to say we have seen it.
2. **Triage** into: accepted, needs more input, or declined with reasons.
3. **Change in the open.** Accepted corrections go in via pull request, with the issue linked. Each change that touches a statutory point updates its `[LEGAL-REVIEW]` tag and cites the provision.
4. **Say what changed.** Substantive corrections are listed in `CHANGELOG.md`, and we credit contributors unless they ask us not to.
5. **Retract fast.** If a statement turns out to be wrong or risky, we would rather soften or remove it quickly and note why than defend it.

## How disagreements are decided

* **Primary text wins.** The Act and Rules (and any Board notices) outrank commentary, blogs and this draft. Secondary sources are listed in `spec/09-references.md` §9.3 and are not authority.
* **Where the text is ambiguous**, we record the ambiguity as an open question in the spec (a `[LEGAL-REVIEW]` tag with the competing readings) instead of picking a side. A later authoritative source, such as a Board notice or a qualified legal review, settles it.
* **Where the disagreement is technical**, we prefer what can be shown: a conformance vector, a demo step or a schema example.
* The maintainers make the final call on this repository's content. If we decline a change, we explain why, and anyone can fork under the licences.

## Rules of thumb for changes

* **Informative text** (rationale, notes) must not use RFC 2119 keywords. **Normative requirements** carry an ID such as `SIG-003`.
* **Core or pack.** A requirement is Core unless its line carries `{pack:<name>/<major>}`, which puts it in that extension pack (`spec/10` to `spec/14`). Core must never name or depend on a pack (EXT-003); `tools/extract_requirements.py` fails if a Core requirement names one. A new optional capability is a pack, not a Core change.
* **A change to a message is a change to four things.** The schema, the spec text, a valid and an invalid vector (or a peer vector for a rule about a peer), and, where a flow is involved, a demo step. A requirement is not closed until all exist; `tools/traceability.json` records which test exercises each requirement.
* Do not assert that the Act or Rules require, forbid or endorse something unless you can quote the provision. If you cannot, phrase it as the author's reading or as an open question.
* Do not claim any implementation complies with the Act or Rules, and do not claim conformance for any implementation unless it has been run against `conformance/`.
* After changing `spec/`, regenerate and check:
  ```bash
  python3 tools/extract_requirements.py
  python3 tools/validate.py
  python3 tools/gen_traceability.py
  python3 -W ignore conformance/run.py
  python3 -W ignore simulator/run.py --all
  ```
  CI runs the same checks (`.github/workflows/ci.yml`).

## Reporting something sensitive

If you find a security flaw in the protocol design, or something you believe is a legal problem that should not be discussed in public first, email **admin@tsicoop.org**, or open an issue that says only that you have a sensitive report and how to reach you, with no details in it. We will move to a private channel. Please do not put details, or any real personal data, in a public issue.

## Licences

Sign off every commit (`git commit -s`), which adds a `Signed-off-by` line. That certifies the [Developer Certificate of Origin](https://developercertificate.org/): you wrote the change or have the right to submit it under the licence below. By contributing you agree that specification text is licensed under CC-BY-4.0 and code, schemas and examples under Apache-2.0, as stated in `spec/00-front.md`. The full texts are in `LICENSE` (Apache-2.0) and `LICENSE-SPEC` (CC-BY-4.0).

## Conduct

Be courteous and assume good faith. Disagree with the idea, not the person. The full text is in [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
