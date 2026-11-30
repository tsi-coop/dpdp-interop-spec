#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Black-box conformance checks against the four running DX Nodes (run after ./run-demo.sh, or after provision + apps).

Each check sends something the specification says must be refused (or accepted) straight at a real node, then reads what the node did.
Results are PASS, FAIL, or KNOWN-GAP (a difference already recorded as a finding; it does not fail the run). One line per requirement.

   python3 node_checks.py
"""
import base64, json, pathlib, sys, time, uuid
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "lib"))
import provision as P, dx, registry, dpdp_profile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

N = P.NODES; STATE = P.STATE
apps = json.loads((STATE / "apps.json").read_text())
C = {k: dx.Client(v["url"], v["api_key"], v["api_secret"]) for k, v in apps.items()}
DC = json.loads((STATE / "data_contract.json").read_text())["contract_id"]
PAY = {"guest_name": "Test Guest", "email": "guest@example.com", "phone": "9000000000"}
ART = "pca_00000000-0000-4000-8000-000000000000"; TOK = "sub_0123456789abcdef"
SYNC = {s["id"] for pack in dpdp_profile.PACKS.values() for s in pack if s["lane"] == "sync"}   # these go through execute_sync_request; the rest through initiate_transfer
rows = []
def record(rid, status, msg): rows.append((rid, status, msg)); print(f"{status:9} [{rid}] {msg}", flush=True)

def data_outcome(msg, name):
    """Send a data-leg message from the fiduciary and return how the node treated it: ('Delivered', None) or ('Failed', reason)."""
    d = base64.b64encode(json.dumps(msg).encode()).decode()
    code, r = C["df"].call("initiate_transfer", contract_id=DC, file_name=name, file_data=d)
    if code >= 300: return ("Refused", str(r.get("message") or r)[:160])
    for _ in range(12):
        time.sleep(1)
        code, t = N["df"].admin("transfers", "list_transfers")
        row = next((x for x in (t or {}).get("data", []) if x["file_name"] == name), None)
        if row and row["status"] in ("Delivered", "Failed"): return (row["status"], row["error_message"])
    return ("Pending", None)
def ref(basis, subject, purpose="HOSPITALITY_CHECKIN_KYC"): return {"dpdp_ref": {"basis": basis, "subject_ref": subject, "purpose_code": purpose}, "payload": PAY}
CONSENT = {"type": "CONSENT", "artefact_id": ART}; SUBJ = {"scheme": "CM_TOKEN", "id": TOK}
def consent_request(extra=None):
    b = {"request_id": "req_" + str(uuid.uuid4()), "handle": "rohan@nidhicm.example.in",
         "data_fiduciary": {"fiduciary_id": "IN-FID-DECCAN-0001", "name": "Deccan Grand Hotels", "intermediary_cm_id": "IN-DPB-CM-0029"},
         "notice": {"notice_id": "n", "notice_sha256": "0" * 64, "document": {"notice_id": "n", "language": "en", "withdrawal_url": "https://deccan.example.in/w", "rights_url": "https://deccan.example.in/r", "complaint_url": "https://deccan.example.in/c", "text": "t"}},
         "retention": {"max_retention_days_after_purpose_end": 1, "statutory_hold_categories": []}, "purposes": []}
    b.update(extra or {}); return b
def service_outcome(role, service, owner, body):
    """Send a profile message and say how the node treated it: Refused at once, or the final state of the transfer (Delivered, Failed: reason)."""
    env = dx.envelope(service, body); name = f"{service}-{env['message_id'][:8]}.json"
    if service in SYNC:
        try: C[role].sync(service, owner, env); return "Delivered", None      # answered: the reply came back in the same call
        except Exception as e: return "Refused", str(e)[:120]
    try: C[role].send(service, owner, env, name=name[:-5])
    except Exception as e: return "Refused", str(e)[:120]
    for _ in range(15):
        time.sleep(1)
        code, tr = N[role].admin("transfers", "list_transfers")
        row = next((x for x in (tr or {}).get("data", []) if x["file_name"] == name), None)
        if row and row["status"] in ("Delivered", "Failed"): return row["status"], row["error_message"]
    return "Pending", None
def send(role, service, owner, body):
    try:
        (C[role].sync if service in SYNC else C[role].send)(service, owner, dx.envelope(service, body)); return True, ""
    except Exception as e: return False, str(e)[:160]

# ---- roles and channels
code, r = N["cma"].admin("contracts", "create_contract", name="x", description="x", interaction_type="async", schema_definition={"type": "object"}, pii_fields=[], retention_policy_days=1, metadata={"format": "json"})
record("ROL-role-lock", "PASS" if code == 403 and "ERR_ROLE_NOT_PERMITTED" in str(r) else "FAIL", f"a Consent Manager node cannot create a data contract ({code}: {str(r.get('message') if isinstance(r, dict) else r)[:70]})")
ok, why = send("df", "cm.consent.request", "nidhi-cm", consent_request())
record("DIR-channels", "PASS" if not ok else "FAIL", "a fiduciary cannot call a Consent Manager that is not its own" + (f" ({why[:60]})" if not ok else ""))
ok, why = send("dp", "cm.consent.request", "kaveri-cm", consent_request())
record("DIR-channels", "PASS" if not ok else "FAIL", "a processor cannot call a Consent Manager at all" + (f" ({why[:60]})" if not ok else ""))

# ---- the sync lane: a responder answers its node only
import urllib.request, urllib.error
resp = json.loads((STATE / "responders.json").read_text())["cmb"]["cm.consent.request"]
def call_responder(headers, body):
    req = urllib.request.Request(f"http://127.0.0.1:{P.APP_PORT['cmb'] + 100}/sync/cm.consent.request", data=body, headers={"Content-Type": "application/json", **headers})
    try: return urllib.request.urlopen(req, timeout=10).status
    except urllib.error.HTTPError as e: return e.code
body = json.dumps(dx.envelope("cm.consent.request", consent_request())).encode(); ts = str(int(time.time() * 1000))
import hashlib, hmac
good = {"X-DX-Contract-Id": resp["contract_id"], "X-DX-Timestamp": ts, "X-DX-Signature": "v1=" + hmac.new(resp["secret"].encode(), f"v1\n{resp['contract_id']}\n{ts}\n{hashlib.sha256(body).hexdigest()}".encode(), hashlib.sha256).hexdigest()}
unsigned, forged, altered = call_responder({}, body), call_responder({**good, "X-DX-Signature": "v1=" + "0" * 64}, body), call_responder(good, body + b" ")
record("SYN-responder", "PASS" if (unsigned, forged, altered) == (401, 401, 401) else "FAIL", f"a sync responder refuses a call that is unsigned, forged or altered ({unsigned}, {forged}, {altered})")
ok_, _ = send("df", "cm.consent.request", "kaveri-cm", consent_request())
record("SYN-lane", "PASS" if ok_ else "FAIL", "a sync profile service is answered in the same call, through the node's responder hop")

# ---- the data leg
s, why = data_outcome({"payload": PAY}, "nc-no-ref.json")
record("DL-003", "PASS" if s == "Failed" and "ERR_BASIS_MISSING" in str(why) else "FAIL", f"a data message with no basis reference is refused: {why}")
s, why = data_outcome(ref(CONSENT, {"scheme": "CM_TOKEN", "id": "rohan@nidhicm.example.in"}), "nc-handle.json")
record("DL-003", "PASS" if s == "Failed" and "ERR_INVALID_REQUEST" in str(why) else "FAIL", f"the consent handle as the subject is refused: {why}")
s, why = data_outcome(ref({"type": "LAWFUL_BASIS", "code": "LEGAL_OBLIGATION"}, {"scheme": "FID_ID", "id": TOK}), "nc-lawful.json")
record("DL-008", "PASS" if s == "Failed" and "ERR_EXTENSION_UNSUPPORTED" in str(why) else "KNOWN-GAP" if s == "Failed" else "FAIL",
       f"a lawful-basis message to a node without the pack: the node says '{str(why)[:70]}' (the specification says ERR_EXTENSION_UNSUPPORTED; the node does not implement the pack)")
s, why = data_outcome(ref(CONSENT, SUBJ, "NOT_A_PURPOSE_OF_THIS_CONTRACT"), "nc-purpose.json")
record("DL-003", "PASS" if s == "Failed" else "FAIL", f"a purpose outside the data contract is refused ({s}{': ' + str(why)[:70] if why else ''})")
s, why = data_outcome(ref(CONSENT, SUBJ), "nc-ok.json")
record("DL-001", "PASS" if s == "Delivered" else "FAIL", f"a well-formed message under a consent reference is delivered ({s})")

# ---- content-blind consent plane
ok, why = send("df", "cm.consent.request", "kaveri-cm",
               consent_request({"purposes": [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "contact rohan.mehta@example.com about the stay", "data_categories": ["EMAIL"], "required": True}]}))
record("BLD-002", "PASS" if not ok else "KNOWN-GAP", "personal data (an email address) in a Consent Manager payload" + (" is refused by the node" if not ok else " is accepted by the node: the guard exists only in the applications (finding F7)"))

# ---- the registry: status is checked at request time (DIR-005)
def write_registry(status_cmb):
    ak = json.loads((STATE / "artefact_keys.json").read_text()); sf = STATE / "registry_signer.seed"
    signer = {"priv": Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sf.read_text())), "kid": "registry-test-1"}
    nodes = []
    for k, v in P.SPEC.items():
        pub = registry.ed25519_jwk(Ed25519PrivateKey.from_private_bytes(bytes.fromhex(ak[k]["seed"])), ak[k]["kid"])
        e = {"node_id": v["node_id"], "role": v["role"], "fqdn": f"{k}:8080", "cert_pem": STATE / f"{k}.pem", "artefact_pub_jwk": pub}
        if v["role"] == "CM": e.update(cm_id=v["cm_id"], domain=v["domain"])
        if v["role"] == "DF": e.update(intermediary_cm_id=P.SPEC["cmb"]["cm_id"], declared_processors=[P.SPEC["dp"]["node_id"]])
        if k == "cmb": e["status"] = status_cmb
        nodes.append(e)
    registry.build(nodes, signer, P.REG)
def partner_status():
    code, r = N["df"].admin("partners", "list_partners"); rows_ = r if isinstance(r, list) else (r or {}).get("data") or []
    return {p.get("node_id"): p.get("status") for p in rows_}
def refresh_all():
    """A changed registry file is not picked up by the node's poll within 20 s on this stack (finding F8), so ask each node to reload it."""
    for n in N.values(): n.admin("partners", "refresh_registry")
try:
    write_registry("SUSPENDED"); st = None; refresh_all()
    for _ in range(20):
        time.sleep(1); st = partner_status().get("kaveri-cm")
        if st and st != "Active": break
    s, why = service_outcome("df", "cm.consent.request", "kaveri-cm", consent_request())
    record("DIR-005", "PASS" if (st != "Active") and s in ("Refused", "Failed") else "FAIL", f"a suspended Consent Manager is no longer a partner (status '{st}') and the next request to it does not get through ({s}: {str(why)[:70]})")
finally:
    write_registry("ACTIVE"); refresh_all()
    for _ in range(25):
        time.sleep(1)
        if partner_status().get("kaveri-cm") == "Active": break
s, why = service_outcome("df", "cm.consent.request", "kaveri-cm", consent_request())
record("DIR-005", "PASS" if s == "Delivered" else "FAIL", f"restoring ACTIVE in the registry restores the channel ({s}{': ' + str(why)[:80] if why else ''})")

# ---- report
print()
c = {s: sum(1 for r in rows if r[1] == s) for s in ("PASS", "FAIL", "KNOWN-GAP")}
print(f"{c['PASS']} PASS, {c['FAIL']} FAIL, {c['KNOWN-GAP']} KNOWN-GAP, over {len({r[0] for r in rows})} requirements")
sys.exit(1 if c["FAIL"] else 0)
