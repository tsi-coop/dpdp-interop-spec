#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Provision the four nodes, one stage at a time, so each stage can be shown on its own.
   stage  up        start the four nodes and their databases
          setup     give each node its role and administrator (fixed at set-up)
          identity  generate each node's transport identity and activate it
          registry  write the signed registry, trust root and profile; wait until the nodes trust each other
          data      the processor authors the data contract, the fiduciary accepts it
          apps      register one application per node and issue its API key (after data, so it is bound to every contract)
          all       every stage in order
"""
import json, os, pathlib, subprocess, sys, time, datetime
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE / "lib"))
import config; config.require()
import dx, dpdp_profile, registry
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

STATE = HERE / "state"; STATE.mkdir(exist_ok=True); REG = STATE / "registry"
os.environ["DX_NODE_DB_DIR"] = str(config.DX_NODE_REPO / "db"); os.environ["DX_IMAGE"] = config.DX_IMAGE
COMPOSE = ["docker", "compose", "-f", str(HERE / "stack/docker-compose.yml"), "-p", "dpdp-demo"]
# name, console port, node id, role, setup token, host on the docker network
SPEC = {
    "cma": dict(port=8101, node_id="nidhi-cm",      role="CM", token="dev-cma-setup-token", cm_id="IN-DPB-CM-0014", domain="nidhicm.example.in", email="admin@nidhicm.example.in"),
    "cmb": dict(port=8102, node_id="kaveri-cm",     role="CM", token="dev-cmb-setup-token", cm_id="IN-DPB-CM-0029", domain="kavericm.example.in", email="admin@kavericm.example.in"),
    "df":  dict(port=8103, node_id="deccan-hotel",  role="DF", token="dev-df-setup-token", email="admin@deccan.example.in"),
    "dp":  dict(port=8104, node_id="hotel-crm",     role="DP", token="dev-dp-setup-token", email="admin@crm.deccan.example.in"),
}
APP_PORT = {"cma": 8201, "cmb": 8202, "df": 8203, "dp": 8204}   # each application's party view; its sync responder is on port + 100
NODES = {k: dx.Node(k, f"http://localhost:{v['port']}", v["node_id"], v["role"], v["token"], email=v["email"]) for k, v in SPEC.items()}
def say(m): print(f"\n==> {m}", flush=True)
def ok(m): print(f"    ok  {m}", flush=True)

def reset():
    say("Reset: stop the four nodes, delete their databases and the local state")
    subprocess.run(COMPOSE + ["down", "-v"], check=False)
    subprocess.run(f"rm -rf {STATE}/* 2>/dev/null; rmdir {STATE}/registry 2>/dev/null; true", shell=True)
    ok("clean")

def up():
    say("Starting four nodes and their databases")
    REG.mkdir(parents=True, exist_ok=True)   # created by us so the read-only mount is not root-owned
    subprocess.run(COMPOSE + ["up", "-d"], check=True)
    for n in NODES.values():
        for _ in range(90):
            try:
                code, _ = dx.post(n.url + "/api/admin/login", {"_func": "admin_login", "email": "x", "password": "x"}, timeout=3)
                if code in (200, 400, 401, 403, 404, 409, 503): break
            except Exception: pass
            time.sleep(2)
        else: raise SystemExit(f"{n.name} did not come up")
        ok(f"{n.name} ({n.role}) answers on {n.url}")

def setup():
    say("Set up each node: its role is fixed here and cannot be changed later")
    for k, n in NODES.items():
        code = n.setup(f"{k}", 8080); n.login()
        cfg = n.must("node", "get_node_config")
        ok(f"{n.name}: node_id={n.node_id} role={n.role} ({'initialised' if code == 201 else 'already initialised'})")

def identity():
    say("Generate each node's transport identity (EC P-256) and activate it")
    for k, n in NODES.items():
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, k), x509.NameAttribute(NameOID.ORGANIZATION_NAME, "DPDP demo (test)")])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()) \
            .not_valid_before(now - datetime.timedelta(minutes=1)).not_valid_after(now + datetime.timedelta(days=365)).sign(key, hashes.SHA256())
        (STATE / f"{k}.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        (STATE / f"{k}.key").write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        r = n.must("node", "import_node_certificate", certificate_pem=(STATE / f"{k}.pem").read_text(), private_key_pem=(STATE / f"{k}.key").read_text())
        ok(f"{k}: {r.get('message')}")

def artefact_keys():
    """Each application signs its artefacts with its own Ed25519 key. Its public half is listed in the registry (the node's artefact keys)."""
    f = STATE / "artefact_keys.json"
    if f.exists(): return json.loads(f.read_text())
    out = {}
    for k, v in SPEC.items():
        priv = Ed25519PrivateKey.generate(); kid = f"test-{v['node_id']}-1"
        out[k] = {"kid": kid, "seed": priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()).hex()}
    f.write_text(json.dumps(out)); return out

def registry_stage():
    say("Write the signed registry, its trust root and the DPDP profile")
    ak = artefact_keys()
    sf = STATE / "registry_signer.seed"
    if not sf.exists(): sf.write_text(Ed25519PrivateKey.generate().private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()).hex())
    signer = {"priv": Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sf.read_text())), "kid": "registry-test-1"}
    nodes = []
    for k, v in SPEC.items():
        pub = registry.ed25519_jwk(Ed25519PrivateKey.from_private_bytes(bytes.fromhex(ak[k]["seed"])), ak[k]["kid"])
        e = {"node_id": v["node_id"], "role": v["role"], "fqdn": f"{k}:8080", "cert_pem": STATE / f"{k}.pem", "artefact_pub_jwk": pub}
        if v["role"] == "CM": e.update(cm_id=v["cm_id"], domain=v["domain"])
        if v["role"] == "DF": e.update(intermediary_cm_id=SPEC["cmb"]["cm_id"], declared_processors=[SPEC["dp"]["node_id"]])
        nodes.append(e)
    registry.build(nodes, signer, REG)
    dpdp_profile.write(REG / "profile")
    os.system(f"chmod -R a+rX {REG}")
    ok(f"registry.jws, trust-root.json and profile/1/(CM|DF|DP).json written to {REG}")
    say("Wait until each node trusts the others, from the registry alone (each node polls the file)")
    for k, n in NODES.items():
        others = [v["node_id"] for kk, v in SPEC.items() if kk != k]
        for _ in range(60):
            code, r = n.admin("partners", "list_partners")
            act = {p["node_id"] for p in (r if code == 200 else []) if p.get("status") == "Active"}
            if set(others) <= act: break
            time.sleep(2)
        else: raise SystemExit(f"{k} never saw {others} as Active: {n.admin('partners', 'registry_status')}")
        ok(f"{k}: partners Active from the registry: {', '.join(sorted(act))}")

def responders():
    say("Each node tells its own applications where to send the sync services it hosts (the responder is local, never in the profile)")
    out = {}
    for k, n in NODES.items():
        code, r = n.admin("contracts", "list_contracts"); mine = {}
        for c in (r if code == 200 else []):
            m = c.get("metadata") or {}
            if c.get("is_receiver") and m.get("system") and m.get("lane") == "sync" and m.get("service") != "DPDP-ARTEFACTS": mine[m["service"]] = c["contract_id"]
        for service, cid in sorted(mine.items()):
            r = n.must("contracts", "set_profile_responder", contract_id=cid, sync_responder_url=f"http://host.docker.internal:{APP_PORT[k] + 100}/sync/{service}")
            out.setdefault(k, {})[service] = {"contract_id": cid, "secret": r["sync_responder_secret"]}
            ok(f"{k}: {service} answers at port {APP_PORT[k] + 100}")
    (STATE / "responders.json").write_text(json.dumps(out, indent=1))

def apps():
    say("Register one application per node and issue its API key")
    out = {}
    for k, n in NODES.items():
        code, r = n.admin("contracts", "list_contracts")
        cids = [c["contract_id"] for c in (r if code == 200 else [])]   # every profile contract and the data contract
        code, old = n.admin("apps", "list_apps")
        for o in (old if code == 200 and isinstance(old, list) else []):
            if o.get("name") == f"{k}-dpdp-app": n.admin("apps", "delete_app", app_id=o.get("id") or o.get("app_id"))
        app = n.must("apps", "create_app", name=f"{k}-dpdp-app", description="DPDP application for the demo", authorized_contract_ids=cids)
        key = n.must("apps", "generate_api_key", app_id=app["id"])
        out[k] = {"url": n.url, "app_id": app["id"], "api_key": key["api_key"], "api_secret": key["api_secret"]}
        ok(f"{k}: application {app['id'][:8]} bound to {len(cids)} contracts (profile services and the data contract)")
    (STATE / "apps.json").write_text(json.dumps(out, indent=1))

def data():
    say("The processor authors the data contract; the fiduciary accepts it")
    dp, df = NODES["dp"], NODES["df"]
    schema = {"type": "object", "additionalProperties": False, "required": ["dpdp_ref", "payload"], "properties": {
        "dpdp_ref": {"type": "object", "properties": {"purpose_code": {"type": "string", "enum": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"]}}}, "payload": {"type": "object", "additionalProperties": False, "required": ["guest_name", "email", "phone"],
                     "properties": {"guest_name": {"type": "string"}, "email": {"type": "string"}, "phone": {"type": "string"}}}}}
    r = dp.must("contracts", "create_contract", name="hotel-guest-data", description="Guest contact data the CRM may hold, for hotel check-in",
                interaction_type="async", schema_definition=schema, pii_fields=["email", "phone"], retention_policy_days=30,
                metadata={"format": "json", "governance_rules": {"pii_anonymization": {"email": "HASH", "phone": "MASK"}}})
    cid = r["contract_id"]; ok(f"contract {cid[:8]} authored by {dp.node_id} (receiver)")
    dp.must("contracts", "invite_node", contract_id=cid, node_id=df.node_id); ok(f"invited {df.node_id}")
    for _ in range(30):
        code, r2 = df.admin("contracts", "list_contracts")
        if any(c["contract_id"] == cid for c in (r2 if code == 200 else [])): break
        time.sleep(1)
    df.must("contracts", "accept_contract", contract_id=cid); ok(f"{df.node_id} accepted")
    (STATE / "data_contract.json").write_text(json.dumps({"contract_id": cid}))

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    fn = {"reset": reset, "up": up, "setup": setup, "identity": identity, "registry": registry_stage, "responders": responders, "data": data, "apps": apps}
    for s in ([x for x in fn if x != "reset"] if stage == "all" else [stage]): fn[s]()
