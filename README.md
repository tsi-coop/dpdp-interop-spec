# DPDP Consent Managers: A Proposed Interoperability Protocol (`dpdp-interop-spec`)

Repository: <https://github.com/tsi-coop/dpdp-interop-spec>

> An open protocol and reference implementation for how Consent Managers, Data Fiduciaries and Data Processors work together under India's DPDP Act and Rules. A draft, not yet legally reviewed.

---

## The problem

DPDP Consent Managers register with the Data Protection Board. The DPDP Rules 2025 require their systems to talk to each other.

There is currently no standard that defines how consent can be exchanged between two parties. Also, no standard exists for triggering erasure across systems that hold a person's data. With this unresolved, every organisation (data fiduciary) needs to integrate with every consent manager. And there is no easy way to prove end-to-end erasure.

We drew the idea first: [Visualising DPDP Consent Manager Interoperability](https://techadvisory.substack.com/p/visualizing-dpdp-consent-manager). This repository moves from diagrams to working code.

## Our proposal

Build a federated network where consent managers, data fiduciaries and data processors communicate directly, with no hub in the message path.

* Each participant runs a **node** with one fixed role: Consent Manager, Data Fiduciary or Data Processor. A node is software that sends, receives or forwards messages.
* A signed **registry** identifies each participant, so a new participant needs one registration. No pairwise setup is needed between participants.
* Consent Managers carry signed consent and evidence, **not personal data**.
* Data moves only between a fiduciary and its processors, each message tied to the consent that allows it.
* Every record is signed, and anyone can check it offline.

The specification defines the network, and any party may build a node to it. It is a **Core** that every participant implements, plus five optional **extension packs**. A reference implementation, TSI DX Node, shows that the specification works. It also gives other builders something to test against.

## How it works

Rohan checks in at a hotel.

1. **The desk asks for a consent handle along with the notice.** A consent handle is like an email address for his Consent Manager.
2. **The hotel asks.** The request goes to its Consent Manager, which finds Rohan via the registry.
3. **Rohan decides.** Yes to check-in verification and no to marketing.
4. **His choice becomes a signed record**, like a stamped receipt. Each Consent Manager it passes through adds a signed note: "I passed this on." They carry paperwork and not the underlying data.
5. **He withdraws.** The hotel stops, deletes, and tells its processors to do the same. Each signs "deleted". The hotel signs a receipt of what was erased and what the law makes it keep, and it goes back to Rohan's Consent Manager.

The icing on the cake: anyone with the records and the public keys can check them offline.

## Read more

* Videos: [The Big Picture](https://youtu.be/-TPHOimWYFY), the problem and the idea in about 100 seconds. [The Concept in Action](https://youtu.be/NoJVubLimtc), one consent followed from start to finish on the Simulator and four real nodes. Both are silent, with subtitles.
* Whitepaper ([read](docs/DPDP-CM-INTEROPERABILITY-WHITEPAPER.md), [PDF](docs/DPDP-CM-INTEROPERABILITY-WHITEPAPER.pdf)): the problem and the idea, for policy, legal and partner readers.
* System design ([read](docs/DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.md), [PDF](docs/DPDP-CM-INTEROPERABILITY-SYSTEM-DESIGN.pdf)): how it works, for technical leads.
* [Simulator & Verifier specification](docs/SIMULATOR-VERIFIER-SPEC.md): what the Simulator and the offline verifier do and do not cover.
* [Threat model](docs/THREAT-MODEL.md): what the design defends against, and the risks it leaves.
* [Specification](spec/00-front.md): the rules. Every MUST has a permanent ID, such as `SIG-003`, mapped to schemas and tests in [`TRACEABILITY.md`](spec/TRACEABILITY.md).
* [FAQ](docs/advanced/faq.md): short answers, including the edge cases, for policy, engineering, implementation and DPO teams.

## Install it

To try everything (the offline verifier, the Simulator and the four real nodes), do two things: install the requirements, then download the demo pack. The commands are for Ubuntu 24.04. Other systems need the same tools from their own installers.

**1. Install the requirements.**

```bash
sudo apt update
sudo apt install python3-jsonschema python3-cryptography openjdk-17-jdk maven
docker compose version >/dev/null 2>&1 || sudo apt install docker.io docker-compose-v2     # installs Docker only if you do not have it already
sudo usermod -aG docker $USER      # lets you run docker without sudo
```

**Then log out and log back in** (or run `newgrp docker` in the terminal you will use). Until you do, the demo fails with "permission denied" on docker.

You need Python 3.9 or later (Ubuntu 24.04 has it). The libraries run the verifier and the Simulator. Docker runs the four nodes, and the JDK and Maven build the node image once. Docker is installed on its own line because installing Ubuntu's `docker.io` on top of Docker's own packages (`containerd.io`) fails with a conflict. Elsewhere: `pip install jsonschema cryptography` (version 4 or later of `jsonschema`), and see the official install pages for [Docker](https://docs.docker.com/engine/install/), JDK 17 and Maven.

**On an older system (for example Ubuntu 22.04)** the packaged `jsonschema` is too old, and `python3 conformance/run.py` stops with `cannot import name 'Draft202012Validator'`. Use a virtual environment instead of the two `python3-` packages:

```bash
sudo apt install python3-venv python3-pip
python3 -m venv ~/dpdp-interop-spec-eval/.venv
source ~/dpdp-interop-spec-eval/.venv/bin/activate      # run this in every new terminal, before the commands below
pip install jsonschema cryptography
```

**2. Download the demo pack.** Make one folder for your evaluation and clone both repositories into it. This is the only place you need `git clone`. Every block below begins with a `cd` that starts from `~/dpdp-interop-spec-eval` and ends back in it, so you can paste them in any order.

```bash
mkdir -p ~/dpdp-interop-spec-eval && cd ~/dpdp-interop-spec-eval     # any folder name works; the blocks below assume this one
git clone https://github.com/tsi-coop/dpdp-interop-spec.git
git clone https://github.com/tsi-coop/tsi-dx-node.git
```

To update later, run `git pull` in each repository.

## Verify it

Check signed records offline, with no server.

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec
python3 conformance/run.py                                 # all test vectors; ends with RESULT, by Core and by pack
python3 conformance/verify.py conformance/vectors/valid/direct-consent-live.json     # verify one bundle; exit code 0 only if it passes. Use your own bundle the same way
python3 tools/validate.py                                  # check examples against the schemas
cd ~/dpdp-interop-spec-eval
```

A passing run ends with `RESULT core: PASS (...)`. Any line starting `FAIL` names the requirement ID that broke.

Pip refusing to install (`externally-managed-environment`), virtual environments, the bundle format, peer cases and adding vectors are covered in [`conformance/README.md`](conformance/README.md).

Example signatures use a public demo key and are for testing only.

## Run it

The demos run on localhost over plain HTTP, and the reference node does not yet enforce mutual TLS. No implementation is claimed to conform yet.

### Simulator (Python only)

It plays every party and draws each message. Start with scenario S01, standard consent and withdrawal.

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec
python3 simulator/serve.py        # starts the Simulator; leave it running
```

Open **http://127.0.0.1:8700** in a browser. Press Ctrl-C in the terminal to stop it, then go back:

```bash
cd ~/dpdp-interop-spec-eval
```

To run all 44 scenarios headless instead (about 2.5 minutes):

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec && python3 simulator/run.py --all; cd ~/dpdp-interop-spec-eval
```

### Four real nodes (needs Docker)

It provisions two Consent Managers, a fiduciary and a processor, runs one principal's consent and withdrawal, and ends with the offline verifier and a tamper test.

```bash
cd ~/dpdp-interop-spec-eval
(cd tsi-dx-node && echo "Building, please wait..." && mvn -q clean package -DskipTests && docker build -t tsi-dx-node:v0.4-sync .)   # once: build the node image
cd dpdp-interop-spec/reference
./run-demo.sh                                               # clears any earlier run, checks your machine, then runs the demo (about 2 minutes)
cd ~/dpdp-interop-spec-eval
```

It ends with `RESULT: PASS` for the real records and `RESULT: FAIL RLY-002,SIG-002` for an edited copy. Both are expected. The nodes keep running so you can look around:

| What | URL | Sign in |
|---|---|---|
| Nidhi Node (Rohan's Consent Manager) | http://localhost:8101 | `admin@nidhicm.example.in` |
| Kaveri Node (the hotel's Consent Manager) | http://localhost:8102 | `admin@kavericm.example.in` |
| Deccan Node (the fiduciary) | http://localhost:8103 | `admin@deccan.example.in` |
| CRM Node (the processor) | http://localhost:8104 | `admin@crm.deccan.example.in` |
| Party views: what each application holds | http://localhost:8201/state to http://localhost:8204/state | none |

The password for all four consoles is `Passw0rd!x`. These are test credentials for the local demo.

When you are done, remove everything:

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference && ./run-demo.sh clean; cd ~/dpdp-interop-spec-eval
```

If the preflight reports a port in use, an earlier run is still up: run the clean command above and try again. The steps, settings and troubleshooting are in [`reference/README.md`](reference/README.md), and the full walk-through is [`reference/EVALUATOR-GUIDE.md`](reference/EVALUATOR-GUIDE.md).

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

This is a draft, and we want your help. If you have a technical correction, a schema refinement, a citation from a qualified practitioner, or a new implementation you would like listed, we will be happy to review it. To keep the specification stable, direct commits to the `main` branch are restricted.

* **Email the repository owner:** send a brief summary of your change and a link to your branch to **admin@tsicoop.org**.

Every contribution is manually evaluated for alignment with the specification, clarity and long-term maintenance impact before integration. Send questions and ambiguities the same way, citing the section. See [`CONTRIBUTING.md`](CONTRIBUTING.md).
