# Rohan's consent across four DX Nodes

A working demo, not a mock-up. Four TSI DX Node containers (v0.4 image with sync responder support, test mode) are provisioned from nothing and take the four roles of the DPDP interoperability model:

| Node id | Console name | Role | Who it is in the story | Console | Administrator |
|---|---|---|---|---|---|
| `nidhi-cm` | Nidhi Node | CM | Rohan's own Consent Manager (CM-A) | http://localhost:8101 | `admin@nidhicm.example.in` |
| `kaveri-cm` | Kaveri Node | CM | The hotel's Consent Manager (CM-B) | http://localhost:8102 | `admin@kavericm.example.in` |
| `deccan-hotel` | Deccan Node | DF | The Data Fiduciary | http://localhost:8103 | `admin@deccan.example.in` |
| `hotel-crm` | CRM Node | DP | The hotel's Data Processor | http://localhost:8104 | `admin@crm.deccan.example.in` |

Console password for all four: `Passw0rd!x`. Each console shows its own name through `TSI_DX_NODE_BRAND_NAME` (white-label support added to DX Node on 28 Nov 2026); the software is still TSI DX Node. Test mode, plain HTTP between nodes, synthetic data. This shows interoperable behaviour. It does not certify compliance with the Act or Rules.

## What is real and what is ours

- **Real, from the node team:** the nodes, their registry client, role lock, profile loader, sync and async lanes, governance (the contract hashes the email and masks the phone on the wire), arrivals and audit.
- **Written for this demo (spec side):** the first DPDP profile (`lib/dpdp_profile.py`, 9 services: four on the sync lane, five on the async lane), the registry generator (`lib/registry.py`), the provisioning script (`provision.py`) and one small application per node (`apps/dpdp_app.py`). The applications make the decisions (consent, withdrawal, erasure, receipts) and sign every artefact with the key their node lists in the registry. The artefacts follow the specification's schemas.
- **Idempotency:** each application acts once per business identifier (`request_id`, `erasure_request_id`, or the signed record for receipts and acknowledgements). `flow.py idempotent` delivers five already-handled messages again, under new message ids, and checks each is ignored and no party's state changes (UT-REL-12).
- **Node checks:** `node_checks.py` sends the nodes things the specification says must be refused (a Consent Manager creating a data contract, a fiduciary calling the wrong Consent Manager, a data message with no basis or with the handle as subject, a purpose outside the contract, a suspended Consent Manager, a sync responder called without a valid signature) and reports PASS, FAIL or KNOWN-GAP per requirement. KNOWN-GAP is a difference already recorded as a finding (F7, and the lawful-basis pack, which the node does not implement).
- **Check:** `flow.py verify` takes the signed records produced across the four nodes and runs the specification's offline verifier (`conformance/verify.py`). The relay attestation for consent delivery lives at the hotel, the rest at Rohan's Consent Manager, so the bundle joins them.

## Run it

**Evaluators: the full walk-through is [EVALUATOR-GUIDE.md](EVALUATOR-GUIDE.md).** This is the short version, and it matches the Install it section of the [main README](../README.md). The commands are for Ubuntu 24.04. You also need about 1 GB of free memory and ports 8101 to 8104, 8201 to 8204 and 8301 to 8304 free. An earlier run of this demo is cleared for you.

Every block begins with a `cd` that starts from `~/dpdp-interop-spec-eval` and ends back in it. Any folder name works if you adjust the blocks.

### 1. Install the requirements

```bash
sudo apt update
sudo apt install python3-jsonschema python3-cryptography openjdk-17-jdk maven
docker compose version >/dev/null 2>&1 || sudo apt install docker.io docker-compose-v2     # installs Docker only if you do not have it already
sudo usermod -aG docker $USER      # lets you run docker without sudo
```

**Then log out and log back in** (or run `newgrp docker` in the terminal you will use). Until you do, the demo fails with "permission denied" on docker.

You need Python 3.9 or later. The libraries run the offline verifier, Docker runs the four nodes, and the JDK and Maven build the node image once. Docker is on its own line because installing Ubuntu's `docker.io` on top of Docker's own packages (`containerd.io`) fails with a conflict. Elsewhere: `pip install jsonschema cryptography` (version 4 or later of `jsonschema`), and see the official install pages for [Docker](https://docs.docker.com/engine/install/), JDK 17 and Maven. If pip says `externally-managed-environment`, see [`../conformance/README.md`](../conformance/README.md) for the virtual-environment steps.

### 2. Download the demo pack

Put both repositories side by side, so the demo finds them without any settings.

```bash
mkdir -p ~/dpdp-interop-spec-eval && cd ~/dpdp-interop-spec-eval
git clone https://github.com/tsi-coop/dpdp-interop-spec.git
git clone https://github.com/tsi-coop/tsi-dx-node.git
```

To update later, run `git pull` in each repository.

### 3. Build the DX Node image

The demo needs a DX Node build with `set_profile_responder` (0.4 branch, 30 Nov 2026 or later). Build it once; it is reused on every run.

```bash
cd ~/dpdp-interop-spec-eval/tsi-dx-node
grep -c set_profile_responder src/org/tsicoop/dxnode/api/admin/DataContract.java     # must print 1 or more
echo "Building, please wait (about 30 seconds)..."
mvn -q clean package -DskipTests
docker build -t tsi-dx-node:v0.4-sync .
cd ~/dpdp-interop-spec-eval
```

The first build downloads Maven dependencies and the Jetty and Postgres images, so it needs internet access.

### 4. Run

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference
./run-demo.sh               # clears any earlier run, checks the machine (the same checks as preflight.py), then runs the demo: four nodes, Rohan's journey, duplicate-delivery check, offline verification, tamper test (about 2 minutes)
cd ~/dpdp-interop-spec-eval
```

If the repositories are not side by side, or you built the image under another tag, set the paths first:

```bash
cp demo.env.example demo.env    # then set DPDP_SPEC_REPO, DX_NODE_REPO and DX_IMAGE
```

A good run ends with `RESULT: PASS` for the real records and `RESULT: FAIL RLY-002,SIG-002` for the edited copy. Both are expected. The nodes keep running so you can open the consoles (below).

### 5. Clean up

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference && ./run-demo.sh clean; cd ~/dpdp-interop-spec-eval     # stops the applications and nodes, deletes their volumes and state/
```

**If the preflight says a port is in use** (`port 8101 is free ... FAIL`), another program (not this demo) holds it, because `./run-demo.sh` clears an earlier run by itself. Find it with `ss -ltnp | grep :8101`, stop it, and run again.

Each stage also runs alone (`python3 provision.py registry`, `python3 flow.py withdraw`, and so on). The four applications' party views are at http://localhost:8201 to 8204 `/state`.

## Known gaps

- **F3. An arrival carries no payload.** `collect` returns metadata only; the application reads the message with `view_forensic_payload` (the arrival's `transfer_id`). It works, but the name suggests an investigation tool and not the normal receive path.
- **F5. No `update_app`.** An application's contract list is fixed at creation, so a contract accepted later (here the data contract) needs the application deleted and recreated. `provision.py` orders the stages to avoid it.
- **F7. The node does not guard personal data in Consent Manager payloads.** `node_checks.py` sends a consent request with an email address in a purpose description and the node accepts it. The guard (`ERR_PII_IN_PAYLOAD`, BLD-002) exists only in this demo's applications. The whitepaper says a CM contract carries a personal-data guard; with the draft profile the node does not enforce one.
- **F8. A changed registry file is not reloaded by the poll.** With `TSI_DX_NODE_REGISTRY_POLL_SECONDS=5` a new `registry.jws` was not picked up within 20 seconds. Calling `refresh_registry` on each node does it, and a suspended Consent Manager then fails with `ERR_CM_SUSPENDED` as DIR-005 requires. `node_checks.py` calls it.
- **F6. Nodes do not sign artefacts.** As the architecture notes say, the node has no signing API; the application holds the key that the registry lists. That is how this demo works, and it means the application key and the node's registry entry must be kept in step.

- **F9. Mutual TLS is not enforced.** SEC-001 requires it. The node's HTTPS connector does not require client certificates in this release (planned, C13), and this demo runs over plain HTTP. Peers are authenticated by the per-message signature and the registry key, so the demo shows signed behaviour and not transport security. Until C13, put a node behind a TLS terminator and restrict its peer port to partners.
- **F10. The outbound TLS client fails open.** If its TLS setup fails, the node's client trusts any certificate. Pinning to the registry's certificates is planned (C13).
- **F11. Keys are not encrypted at rest.** The node's identity keys and the demo applications' artefact keys are stored as plain PEM. Encryption at rest is planned (C13). The demo uses throwaway test keys.

None of these blocks the demo. F3 to F8 are node enhancements that the demo works around. F9 to F11 are security items planned for the node, which is why the demo is test mode only and not for real data.
