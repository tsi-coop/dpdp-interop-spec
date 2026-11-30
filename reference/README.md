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

**Evaluators: start with [EVALUATOR-GUIDE.md](EVALUATOR-GUIDE.md).** It covers requirements, building the node image, setting the paths, a one-command run, how to look around, and how to verify the evidence yourself.

```bash
cp demo.env.example demo.env    # set DPDP_SPEC_REPO, DX_NODE_REPO and DX_IMAGE if they are not found automatically
python3 preflight.py            # checks the machine and prints the settings in use
./run-demo.sh                   # four nodes, Rohan's journey, duplicate-delivery check, offline verification, tamper test (about 2 minutes)
./run-demo.sh clean             # remove everything
```

Each stage also runs alone (`python3 provision.py registry`, `python3 flow.py withdraw`, and so on). The four applications' party views are at http://localhost:8201 to 8204 `/state`.

## Findings from building this (for the node team and the spec author)

- **F1. A sync profile service cannot be answered.** A profile contract is read-only, and a sync contract needs `metadata.sync_responder_url`, which the profile cannot carry because the address is the operator's own. **Settled (30 Nov 2026):** the node has `set_profile_responder`. The hosting node sets the URL on its own sync service after the contract exists, and gets the responder secret once; nothing else on a profile contract can change. `provision.py` does this (stage `responders`). The consent request and the erasure directive now run on the sync lane, nested (hotel to Consent Manager B to Consent Manager A; Consent Manager A to B to the hotel), with the trace id and time budget passed on.
- **F9. A responder was not told who called.** The envelope carries no sender, and the forwarded call named only the contract. **Settled (30 Nov 2026):** the node adds `X-DX-Caller-Node-Id` (from the verified peer signature) to the forwarded call.
- **F2. `request_schema` is applied to the whole envelope, not to `body`.** `docs/design/profile-format.md` implies the schema constrains the body; the node validates the full message and refused a schema that described the body only (`$.dpdp is not defined in the schema`). **Settled (28 Nov 2026):** the specification now has the envelope schema (`schemas/message-envelope.schema.json`) and says a profile's request schema describes the envelope and closes its `body`. This profile wraps each body schema in it (`envelope_schema()` in `lib/dpdp_profile.py`). No node change is needed.
- **F3. An arrival carries no payload.** `collect` returns metadata only; the application reads the message with `view_forensic_payload` (the arrival's `transfer_id`). It works, but the name suggests an investigation tool and not the normal receive path.
- **F4. The registry JWK needs `alg` and `use`.** The node accepts an artefact key without them, but the spec's `jwks.schema.json` requires them (CON-001 failed in the offline verifier until they were added). **Settled (28 Nov 2026):** the system design (6.4) now says each key carries `alg` and `use`.
- **F5. No `update_app`.** An application's contract list is fixed at creation, so a contract accepted later (here the data contract) needs the application deleted and recreated. `provision.py` orders the stages to avoid it.
- **F7. The node does not guard personal data in Consent Manager payloads.** `node_checks.py` sends a consent request with an email address in a purpose description and the node accepts it. The guard (`ERR_PII_IN_PAYLOAD`, BLD-002) exists only in this demo's applications. The whitepaper says a CM contract carries a personal-data guard; with the draft profile the node does not enforce one.
- **F8. A changed registry file is not reloaded by the poll.** With `TSI_DX_NODE_REGISTRY_POLL_SECONDS=5` a new `registry.jws` was not picked up within 20 seconds. Calling `refresh_registry` on each node does it, and a suspended Consent Manager then fails with `ERR_CM_SUSPENDED` as DIR-005 requires. `node_checks.py` calls it.
- **F6. Nodes do not sign artefacts.** As the architecture notes say, the node has no signing API; the application holds the key that the registry lists. That is how this demo works, and it means the application key and the node's registry entry must be kept in step.

None of these blocked the demo. F2 and F4 are settled on the specification side. F1 and F9 are settled in the node. F3, F5, F6, F7 and F8 are node enhancements. The demo works around each of them, so they are on the node backlog and do not hold up the profile.
