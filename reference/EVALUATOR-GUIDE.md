# Evaluator guide: run and verify Rohan's consent across four DX Nodes

This guide is for someone who wants to run the demo on their own machine and check the evidence themselves. You do not need to trust a recording or our summary. You will start four real nodes, watch one consent travel through them, and then verify the signed records with the specification's own offline verifier, which contacts no node.

Time: about 10 minutes to set up (longer if you build the node image), about 2 minutes to run.

## 1. What you will see

Four DX Node containers play the four roles in the DPDP interoperability model:

| Console | Node id | Role | In the story |
|---|---|---|---|
| Nidhi Node | `nidhi-cm` | Consent Manager (CM) | Rohan's own Consent Manager (CM-A) |
| Kaveri Node | `kaveri-cm` | Consent Manager (CM) | The hotel's Consent Manager (CM-B) |
| Deccan Node | `deccan-hotel` | Data Fiduciary (DF) | The hotel |
| CRM Node | `hotel-crm` | Data Processor (DP) | The hotel's CRM |

The run does this, in order:

1. Starts the four nodes from nothing. Each gets one role, fixed at set-up.
2. Writes one signed registry. The nodes trust each other from it alone, with no handshakes.
3. The processor writes a data contract (email hashed, phone masked) and the hotel accepts it.
4. Rohan checks in. The hotel asks Kaveri, Kaveri finds Nidhi through the registry, and Rohan says yes to check-in verification and no to marketing.
5. Nidhi signs a consent record. It returns through Kaveri, which adds its own signed relay statement. The hotel verifies it and sends the guest's data to the CRM under that consent.
6. Rohan withdraws. The hotel stops, purges the guest's personal data, keeps the invoice under a named legal hold and tells the CRM. The CRM deletes and signs an acknowledgement. The hotel signs a receipt that returns to Nidhi through Kaveri.
7. Five messages that were already handled are delivered a second time, and each is ignored.
8. The signed records are verified offline, then a tamper test shows the verifier rejecting an edited consent.
9. The nodes are sent things the specification says must be refused, and each is checked (`node_checks.py`). A line marked `KNOWN-GAP` is a difference already recorded in the README findings; it does not fail the run.

## 2. What this does and does not show

It shows that four independent nodes, started from nothing, can carry a consent, a withdrawal and a signed erasure receipt, and that the records they produce verify against the specification without asking any node.

It does not show that data was physically erased, that any party met a legal duty, or that the design is certified. It is a test setup: test mode, plain HTTP between nodes, synthetic data, throwaway keys. Passing is not a certification under the DPDP Rules.

## 3. What you need

This matches the Install it section of the [main README](../README.md). The commands are for Ubuntu 24.04. Every block begins with a `cd` that starts from `~/dpdp-interop-spec-eval` and ends back in it, so you can paste them in any order. Any folder name works if you adjust the blocks.

| Need | Notes |
|---|---|
| Linux or macOS | Written and tested on Linux (Ubuntu 24.04). Other Linux distributions should work with their own installers. macOS with Docker Desktop should work but has not been tested. If you try it on a Mac, please report what you find in an issue. |
| Docker with Compose v2 | `docker compose version` must work, and your user must be able to run `docker`. |
| Python 3.9 or newer | With `jsonschema` (version 4 or later) and `cryptography`. |
| JDK 17 and Maven | Used once, to build the node image. |
| About 1 GB of free memory | Measured: roughly 200 MB per node and 40 MB per database. |
| Ports 8101 to 8104, 8201 to 8204 and 8301 to 8304 free | Consoles, application views, and each application's sync responder (on the host; the node containers reach it as `host.docker.internal`). An earlier run of this demo is cleared for you; the preflight only fails if another program holds a port. |
| The `dpdp-interop-spec` repository | The demo uses its `conformance/verify.py` and JSON Schemas. |
| The `tsi-dx-node` repository, a build with `set_profile_responder` (0.4 branch, 30 Nov 2026 or later) | Its `db/` folder creates each node's database, and you build the node image from it. |

Internet access is needed the first time, to pull `postgres:15-alpine` and any Maven dependencies.

### Install the requirements

```bash
sudo apt update
sudo apt install python3-jsonschema python3-cryptography openjdk-17-jdk maven
docker compose version >/dev/null 2>&1 || sudo apt install docker.io docker-compose-v2     # installs Docker only if you do not have it already
sudo usermod -aG docker $USER      # lets you run docker without sudo
```

**Then log out and log back in** (or run `newgrp docker` in the terminal you will use). Until you do, the demo fails with "permission denied" on docker.

Docker is on its own line because installing Ubuntu's `docker.io` on top of Docker's own packages (`containerd.io`) fails with a conflict. Elsewhere: `pip install jsonschema cryptography`, and see the official install pages for [Docker](https://docs.docker.com/engine/install/), JDK 17 and Maven. If pip says `externally-managed-environment`, see [`../conformance/README.md`](../conformance/README.md) for the virtual-environment steps.

### Download the demo pack

Put both repositories side by side, so the demo finds them without any settings.

```bash
mkdir -p ~/dpdp-interop-spec-eval && cd ~/dpdp-interop-spec-eval
git clone https://github.com/tsi-coop/dpdp-interop-spec.git
git clone https://github.com/tsi-coop/tsi-dx-node.git
```

To update later, run `git pull` in each repository.

### Build the DX Node image

The demo uses white-label console names (Nidhi Node and so on) and runs the consent request and erasure directive on the sync lane. That needs a build with `set_profile_responder` (30 Nov 2026 or later). Build it once; it is reused on every run.

```bash
cd ~/dpdp-interop-spec-eval/tsi-dx-node
grep -c set_profile_responder src/org/tsicoop/dxnode/api/admin/DataContract.java     # must print 1 or more
echo "Building, please wait (about 30 seconds)..."
mvn -q clean package -DskipTests
docker build -t tsi-dx-node:v0.4-sync .
cd ~/dpdp-interop-spec-eval
```

If you build under another tag, set `DX_IMAGE` (next section).

### Tell the demo where things are

With the two repositories side by side, as above, the demo finds both automatically. It also looks in `~/opensource` and in `~`. If yours are elsewhere, set the paths in a settings file:

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference
cp demo.env.example demo.env
# edit demo.env
cd ~/dpdp-interop-spec-eval
```

```
DPDP_SPEC_REPO=~/src/dpdp-interop-spec     # example paths; use your own
DX_NODE_REPO=~/src/tsi-dx-node
DX_IMAGE=tsi-dx-node:v0.4-sync
```

Environment variables of the same names override the file. `python3 preflight.py` prints the settings it ended up using, so you can check them before anything starts.

## 4. Quick start

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference
./run-demo.sh               # clears any earlier run, checks the machine, provisions four nodes, runs the journey, checks duplicates are ignored, verifies, runs the tamper test and the node checks
cd ~/dpdp-interop-spec-eval
```

`./run-demo.sh` clears any earlier run of this demo, then runs the preflight itself and stops if something is missing. You can run `python3 preflight.py` alone first to check the machine and see the settings. It takes about 2 minutes. It ends with:

```
RESULT: PASS                         <- the real records verify
...
FAIL [SIG-002] PCA: signature invalid
FAIL [RLY-002] relay[3] (CONSENT_DELIVERY) binds to the delivered PCA
RESULT: FAIL RLY-002,SIG-002         <- the edited copy is rejected, as it should be
```

The first `RESULT: PASS` shows 59 passing checks in our run. Both results are expected. A pass on the real records and a fail on the edited copy together are the point.

To remove everything afterwards: `cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference && ./run-demo.sh clean; cd ~/dpdp-interop-spec-eval`.

## 5. Run it stage by stage

If you would rather watch each step, run the stages yourself. Each can run alone and prints what it did.

Run them from `~/dpdp-interop-spec-eval/dpdp-interop-spec/reference`, and `cd ~/dpdp-interop-spec-eval` when you are done.

```bash
python3 provision.py up         # four nodes, each with its own database
python3 provision.py setup      # one role per node, fixed
python3 provision.py identity   # each node's transport key and certificate
python3 provision.py registry   # signed registry + trust root + DPDP profile; waits until nodes trust each other
python3 provision.py data       # the processor's data contract, accepted by the hotel
python3 provision.py apps       # one application and API key per node
apps/start.sh                   # starts the four applications

python3 flow.py checkin         # Rohan gives his handle at the hotel desk
python3 flow.py decide          # Rohan accepts check-in verification, declines marketing
python3 flow.py withdraw        # Rohan withdraws; erasure and receipt follow
python3 flow.py idempotent      # deliver already-handled messages again; each must be ignored
python3 flow.py verify          # offline verification of the signed records
python3 flow.py tamper          # edit one flag in the consent and verify again
python3 node_checks.py          # send the nodes things that must be refused; one line per requirement
```

Stop between `decide` and `withdraw` to look at the party views and consoles while the hotel still holds the data.

## 6. Look around

Console password for all four: `Passw0rd!x`.

| Console | URL | Administrator |
|---|---|---|
| Nidhi Node | http://localhost:8101 | `admin@nidhicm.example.in` |
| Kaveri Node | http://localhost:8102 | `admin@kavericm.example.in` |
| Deccan Node | http://localhost:8103 | `admin@deccan.example.in` |
| CRM Node | http://localhost:8104 | `admin@crm.deccan.example.in` |

Worth opening:

- **Partner Nodes** (any console): the partners come only from the signed registry, read-only. Try the other consoles to see the same four nodes.
- **Data Contracts** (Deccan or Kaveri): the profile channels the node made by itself, with no invitations. On CRM Node, `hotel-guest-data` is the contract the processor wrote.
- **Transfer Logs** (Deccan): each message is an audited transfer. After the journey you will see the consent delivery and the data transfer.
- **Audit Trail**: every call with a trace id.
- **Dashboard**: the node's role and the red test-mode banner.

Each application also serves a party view of what that party holds:

```bash
curl -s localhost:8201/state | python3 -m json.tool   # Nidhi: identity token and consent records. No personal data.
curl -s localhost:8202/state | python3 -m json.tool   # Kaveri: relay counts only.
curl -s localhost:8203/state | python3 -m json.tool   # Deccan: the guest's data, then "erased" after withdrawal; invoice kept.
curl -s localhost:8204/state | python3 -m json.tool   # CRM: hashed email, masked phone, then empty after deletion.
```

## 7. Verify it yourself

Paths such as `state/` and `apps/` in this section and the next are relative to `~/dpdp-interop-spec-eval/dpdp-interop-spec/reference`.

### 7.1 Run the verifier on the evidence

`flow.py verify` writes the evidence to `state/bundle.json`. You can run the specification's verifier on it directly:

```bash
cd ~/dpdp-interop-spec-eval/dpdp-interop-spec/reference
python3 ../conformance/verify.py state/bundle.json
cd ~/dpdp-interop-spec-eval
```

It prints one line per check (signature, canonical form, event chain, relay statements, receipt, processor acknowledgement) and ends with `RESULT: PASS`. It uses the keys bundled in the file. No node is contacted. You can switch the demo off first and it still passes.

The bundle joins records from different parties: Nidhi holds the consent, events, directive and receipt, and the hotel holds the relay statement for consent delivery.

### 7.2 Read the records

A signed record is a compact JWS. The middle part is its payload:

```bash
python3 -c "import json,base64;b=json.load(open('state/bundle.json'));p=b['pca_jws'].split('.')[1];print(json.dumps(json.loads(base64.urlsafe_b64decode(p+'='*(-len(p)%4))),indent=1))"
```

Check for yourself that the consent record has Rohan's opaque token and the hotel's id, and does not have his name, phone or email. Swap `pca_jws` for any entry in `events`, `receipts` or `relay_attestations` to read those.

### 7.3 Break it

`flow.py tamper` flips marketing from refused to granted in a copy (`state/bundle-tampered.json`), leaving the signature alone. The verifier rejects it (`SIG-002`, and `RLY-002` for the relay statement that points at the consent by its hash). Edit the copy any other way you like and run the verifier again.

### 7.4 Check the claims in section 1

| Claim | How to check |
|---|---|
| Neither Consent Manager holds personal data | `curl localhost:8201/state` and `8202/state`: only tokens, ids and counts. Search `state/logs/cma.log` and `cmb.log` for `Rohan Mehta` or `9876543210`: no match. |
| The hotel purged on withdrawal | `curl localhost:8203/state`: `name`, `email`, `phone`, `id_ref` show `erased`, the invoice remains. |
| The processor deleted its copy | `curl localhost:8204/state`: no records, and the subject token is under `tokens erased`. |
| The processor never had the raw email or phone | Before `flow.py withdraw`, `curl localhost:8204/state`: the email is a hash and the phone is masked. The contract the processor wrote did it. |
| Roles are fixed | Console Dashboard shows the role. The node refuses a role change; the database has a trigger (see the DX Node handback note). |
| Trust comes from the registry only | Partner Nodes shows no way to add or remove a partner. |
| The records need no node to verify | Stop everything (`apps/stop.sh` and `docker stop $(docker ps -q --filter name=dpdp-demo)`), then run 7.1 again. |

## 8. What a pass means

- `RESULT: PASS` means the signatures are valid, the records are canonical, the event chain is intact and in a legal order, each relay statement binds to the record it relays, and the receipt and acknowledgement are consistent with the directive.
- It does not mean the parties acted correctly in the real world, that the legal hold codes are right (they are illustrative), or that any duty under the Act is met.
- The hold codes, retention periods and notice text in the demo are examples. Statutory points are marked for legal review in the specification.

## 9. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| Preflight: `port 81xx is free` fails | Another program (not this demo) is using the port. `./run-demo.sh` clears an earlier run of this demo by itself, so a failure here means something else holds it: `ss -ltnp \| grep :8101`. Stop that program and run again. |
| `permission denied` on docker, or preflight: docker daemon not reachable | Your user is not in the `docker` group yet, or you have not logged out and back in since adding it. Log out and in, or run `newgrp docker`. |
| Preflight: image not found | Build it (section 3), or set `DX_IMAGE` to an image you have. |
| `Cannot find: DPDP_SPEC_REPO` or `DX_NODE_REPO` | Set them in `demo.env` or the environment. |
| Console still says "TSI DX Node", or provisioning stops at `set_profile_responder` | The image is older than the build this demo needs. Rebuild from a newer commit. |
| A stage hangs at "Wait until each node trusts the others" | The registry file was not readable by the containers, or a node did not start. `docker logs dpdp-demo-df-1`. Then `./run-demo.sh clean` and try again. |
| `flow.py decide` times out | An application is not running. `apps/start.sh`, then look at `state/logs/*.log`. |
| A `flow.py` step fails or times out after you skipped one | The steps depend on each other. Run them in the order in section 5. |
| Everything is stuck after an interrupted run | `./run-demo.sh clean` removes the containers, volumes and `state/`. |

Paths in the table are relative to `~/dpdp-interop-spec-eval/dpdp-interop-spec/reference`. Application logs are in `state/logs/`. Each line shows which party did what, so you can follow one message across the four.

## 10. What is simplified or open

These do not change the result above, but you should know them.

- **Four services are sync.** The consent request and the erasure directive (the two the design makes sync) run on the sync lane, nested across nodes. Each application answers on its own responder port (8301 to 8304), and the node signs every call to it. The rest of the profile, and Rohan's decision, are async.
- **Applications make the decisions.** The nodes carry and govern messages. Consent, withdrawal, erasure and receipts are decided and signed by the small applications in `apps/dpdp_app.py`, using keys the registry lists. A DX Node does not sign artefacts itself.
- **A draft profile.** `lib/dpdp_profile.py` is a first, unpublished profile written for this demo.
- **Test setup.** Test mode, plain HTTP between nodes, a test registry signer, throwaway keys, synthetic data.
- **One happy path.** The demo runs one consent, one withdrawal and one receipt. It does not exercise failures, extension packs or a second Consent Manager per principal. The specification's simulator and conformance vectors cover those.
- **Known gaps** in the node are listed in the README (F3 and F5 to F11, including that mutual TLS is not enforced yet).

## 11. Files

| Path | What it is |
|---|---|
| `run-demo.sh`, `preflight.py` | One-command run and the machine check |
| `provision.py` | The provisioning stages (reset, up, setup, identity, registry, data, apps) |
| `flow.py` | Rohan's journey, offline verification and the tamper test |
| `apps/dpdp_app.py` | One application per node (consent, relay, hotel, CRM logic) |
| `lib/dpdp_profile.py` | The DPDP profile: services each role offers, with closed schemas |
| `lib/registry.py` | Builds and signs the test registry |
| `lib/config.py`, `demo.env.example` | Where the repositories and image are |
| `stack/docker-compose.yml` | The four nodes and their databases |
| `state/` | Everything a run creates: keys, registry, logs, `bundle.json` (deleted by `clean`) |
