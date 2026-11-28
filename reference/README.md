# Rohan's consent across four DX Nodes

A working demo, not a mock-up. Four TSI DX Node containers (v0.4-dev image, test mode) are provisioned from nothing and take the four roles of the DPDP interoperability model:

| Node id | Console name | Role | Who it is in the story | Console | Administrator |
|---|---|---|---|---|---|
| `nidhi-cm` | Nidhi Node | CM | Rohan's own Consent Manager (CM-A) | http://localhost:8101 | `admin@nidhicm.example.in` |
| `kaveri-cm` | Kaveri Node | CM | The hotel's Consent Manager (CM-B) | http://localhost:8102 | `admin@kavericm.example.in` |
| `deccan-hotel` | Deccan Node | DF | The Data Fiduciary | http://localhost:8103 | `admin@deccan.example.in` |
| `hotel-crm` | CRM Node | DP | The hotel's Data Processor | http://localhost:8104 | `admin@crm.deccan.example.in` |

Console password for all four: `Passw0rd!x`. Each console shows its own name through `TSI_DX_NODE_BRAND_NAME` (white-label support added to DX Node on 28 Nov 2026); the software is still TSI DX Node. Test mode, plain HTTP between nodes, synthetic data. This shows interoperable behaviour. It does not certify compliance with the Act or Rules.

## What is real and what is ours

- **Real, from the node team:** the nodes, their registry client, role lock, profile loader, async lane, governance (the contract hashes the email and masks the phone on the wire), arrivals and audit.
- **Written for this demo (spec side):** the first DPDP profile (`lib/dpdp_profile.py`, 10 services, all async), the registry generator (`lib/registry.py`), the provisioning script (`provision.py`) and one small application per node (`apps/dpdp_app.py`). The applications make the decisions (consent, withdrawal, erasure, receipts) and sign every artefact with the key their node lists in the registry. The artefacts follow the specification's schemas.
- **Check:** `flow.py verify` takes the signed records produced across the four nodes and runs the specification's offline verifier (`conformance/verify.py`). The relay attestation for consent delivery lives at the hotel, the rest at Rohan's Consent Manager, so the bundle joins them.

## Run it

**Evaluators: start with [EVALUATOR-GUIDE.md](EVALUATOR-GUIDE.md).** It covers requirements, building the node image, setting the paths, a one-command run, how to look around, and how to verify the evidence yourself.

```bash
cp demo.env.example demo.env    # set DPDP_SPEC_REPO, DX_NODE_REPO and DX_IMAGE if they are not found automatically
python3 preflight.py            # checks the machine and prints the settings in use
./run-demo.sh                   # four nodes, Rohan's journey, offline verification, tamper test (about 2 minutes)
./run-demo.sh clean             # remove everything
```

Each stage also runs alone (`python3 provision.py registry`, `python3 flow.py withdraw`, and so on). The four applications' party views are at http://localhost:8201 to 8204 `/state`.

## The video

The recording (`dpdp-four-node-demo.webm`, about 5 minutes, 47 MB) is not stored in the repository. To make it, which shows the whole run live including provisioning:

```bash
cd video && npm i playwright            # once; needs Google Chrome (set CHROME_PATH if it is not at /usr/bin/google-chrome)
python3 server.py &                     # serves the stage page and runs the demo commands
node record.js                          # about 6 minutes; ends by copying the WebM to ../
```

The file is WebM (VP9), as in the node team's walkthrough. To make an MP4, install ffmpeg (`sudo apt install ffmpeg`) and run `ffmpeg -i dpdp-four-node-demo.webm -c:v libx264 -pix_fmt yuv420p dpdp-four-node-demo.mp4`.

## Findings from building this (for the node team and the spec author)

- **F1. A sync profile service cannot be answered.** A profile contract is read-only, and a sync contract needs `metadata.sync_responder_url`. There is no way to set it on a profile contract, so every service in this profile is async. The whitepaper's sync-lane table (consent request and withdrawal directive on the sync lane) cannot be run on this node yet.
- **F2. `request_schema` is applied to the whole envelope, not to `body`.** `docs/design/profile-format.md` implies the schema constrains the body; the node validates the full message and refused a schema that described the body only (`$.dpdp is not defined in the schema`). This profile therefore wraps each body schema in an envelope schema. If the node is changed to check `body` only, `envelope_schema()` in `lib/dpdp_profile.py` goes away.
- **F3. An arrival carries no payload.** `collect` returns metadata only; the application reads the message with `view_forensic_payload` (the arrival's `transfer_id`). It works, but the name suggests an investigation tool and not the normal receive path.
- **F4. The registry JWK needs `alg` and `use`.** The node accepts an artefact key without them, but the spec's `jwks.schema.json` requires them (CON-001 failed in the offline verifier until they were added). The registry fields note should say so.
- **F5. No `update_app`.** An application's contract list is fixed at creation, so a contract accepted later (here the data contract) needs the application deleted and recreated. `provision.py` orders the stages to avoid it.
- **F6. Nodes do not sign artefacts.** As the architecture notes say, the node has no signing API; the application holds the key that the registry lists. That is how this demo works, and it means the application key and the node's registry entry must be kept in step.

None of these blocked the demo. F1 and F2 change what the profile can say and are worth settling before the profile is published.
