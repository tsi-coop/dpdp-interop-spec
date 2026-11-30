#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""One application per node: python3 dpdp_app.py --role cma|cmb|df|dp

Each app talks only to its own DX Node (Client API): it sends profile messages (envelopes) and collects what arrives. It signs
its own artefacts with the key its node lists in the registry, and verifies everything it receives against the registry's keys.
The node moves and governs the messages; the decisions (consent, withdrawal, erasure, receipts) are made here.
Artefact shapes follow the specification's schemas, so the records verify with the spec's offline verifier (conformance/verify.py).
"""
import argparse, base64, hashlib, json, pathlib, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
HERE = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(HERE / "lib"))
import config; config.require(); sys.path.insert(0, str(config.CONFORMANCE))
import verify as V, dx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

STATE = HERE / "state"
ROLES = {"cma": ("nidhi-cm", 8201), "cmb": ("kaveri-cm", 8202), "df": ("deccan-hotel", 8203), "dp": ("hotel-crm", 8204)}
SYNC_SERVICES = {"cm.consent.request", "relay.consent.request", "relay.erasure.directive", "fid.erasure.directive"}   # the profile's sync lane (dpdp_profile.py)
NODE = {"cma": "nidhi-cm", "cmb": "kaveri-cm", "df": "deccan-hotel", "dp": "hotel-crm"}
DOMAIN = {"cma": "nidhicm.example.in", "cmb": "kavericm.example.in", "df": "deccan.example.in", "dp": "crm.deccan.example.in"}
CM_ID = {"cma": "IN-DPB-CM-0014", "cmb": "IN-DPB-CM-0029"}
HOLD = {"TAX_GST_INVOICE": ("IN_CGST_ACT_2017_SEC_36", "2033-03-31")}

p = argparse.ArgumentParser(); p.add_argument("--role", required=True, choices=list(ROLES)); a = p.parse_args()
role, MY_NODE, PORT = a.role, ROLES[a.role][0], ROLES[a.role][1]
b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
sha, jcs = V.sha, V.jcs
now = lambda: int(time.time())
rfc = lambda t=None: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t if t is not None else time.time()))
uid = lambda pre: f"{pre}_{uuid.uuid4()}"
ISS = f"https://{DOMAIN[role]}"

keys = json.loads((STATE / "artefact_keys.json").read_text())[role]
KEY = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(keys["seed"])); KID = keys["kid"]
def sign(payload, typ):
    h = b64u(jcs({"alg": "EdDSA", "kid": KID, "typ": typ})); pl = b64u(jcs(payload))
    return f"{h}.{pl}.{b64u(KEY.sign(f'{h}.{pl}'.encode()))}"
def peek(jws): return json.loads(V.b64d(jws.split(".")[1]))

def registry_nodes():
    jws = (STATE / "registry/registry.jws").read_text(); return json.loads(V.b64d(jws.split(".")[1]))["nodes"]
def jwks_for_iss(iss):
    host = urlparse(iss).hostname; node = next((k for k, d in DOMAIN.items() if d == host), None)
    if not node: raise ValueError(f"unknown issuer {iss}")
    return next(n["artefact_jwks"] for n in registry_nodes() if n["node_id"] == NODE[node])
def node_for_domain(dom): return next(n["node_id"] for n in registry_nodes() if n.get("domain") == dom)
def verified(jws, typ, schema=None):
    pl = peek(jws); r = V.Res(); V.check_jws(r, typ, jws, jwks_for_iss(pl["iss"]), typ)
    if r.failed_ids(): raise ValueError(f"{typ}: signature or header failed ({r.failed_ids()})")
    if schema and V.schema_errors(schema, pl): raise ValueError(f"{typ}: does not match {schema}: {V.schema_errors(schema, pl)[0][:120]}")
    return pl

apps = json.loads((STATE / "apps.json").read_text())[role]
C = dx.Client(apps["url"], apps["api_key"], apps["api_secret"])
DATA_CONTRACT = json.loads((STATE / "data_contract.json").read_text())["contract_id"]
LOG, ST = [], {}
lock = threading.RLock()
def log(msg, **kw):
    with lock: LOG.append({"t": rfc(), "msg": msg, **kw}); print(f"[{role}] {msg}", flush=True)
def send(service, to_node, body, artefacts=None, corr=None):
    r = C.send(service, to_node, dx.envelope(service, body, artefacts, corr)); log(f"-> {service} to {to_node}", transfer=r["transfer_id"][:8]); return r
CTX = threading.local()   # the sync call being answered on this thread: who called, the trace id, the time budget
def ssend(service, to_node, body, artefacts=None, corr=None):
    """A sync call. Inside a responder it passes on the trace id and what is left of the time budget, so a nested call shares both."""
    trace = getattr(CTX, "trace", None); left = None
    if trace: left = max(200, int(CTX.deadline_ms - (time.time() - CTX.t0) * 1000))
    reply = C.sync(service, to_node, dx.envelope(service, body, artefacts, corr), trace_id=trace, deadline_ms=left)
    log(f"=> {service} to {to_node}: answered {reply['body'].get('status')}", trace=trace); return reply
def reply_env(env, body, artefacts=None):
    """A reply is an envelope too, tied to its request by the correlation id."""
    return dx.envelope(env["service"], body, artefacts, env["correlation_id"])
def node_for_cm(cm_id): return next(n["node_id"] for n in registry_nodes() if n.get("cm_id") == cm_id)

# ---------------------------------------------------------------- Consent Manager A: the principal's CM
if role == "cma":
    ST.update(principals={"rohan": "sub_" + uuid.uuid4().hex[:16]}, pending={}, artefacts={}, erasures={}, denials=[])
    NOTICE_OK = lambda n: not V.schema_errors("notice", n["document"]) and n["document"]["notice_id"] == n["notice_id"] and hashlib.sha256(jcs(n["document"])).hexdigest() == n["notice_sha256"]
    def on_consent_request(sender, env, arts):
        b = env["body"]; sender = CTX.caller
        if not NOTICE_OK(b["notice"]):
            log("consent request refused: notice does not match its hash", request=b["request_id"]); return reply_env(env, {"request_id": b["request_id"], "status": "REFUSED"})
        alias, _, dom = b["handle"].rpartition("@")
        if dom != DOMAIN["cma"] or alias not in ST["principals"]:
            log("consent request for an unknown handle: answered RECEIVED like any other, nothing kept (anti-enumeration)"); return reply_env(env, {"request_id": b["request_id"], "status": "RECEIVED"})
        ST["pending"][b["request_id"]] = {"req": b, "subject": ST["principals"][alias], "from_node": sender}
        log("consent request waiting for Rohan", request=b["request_id"], fiduciary=b["data_fiduciary"]["name"])
        return reply_env(env, {"request_id": b["request_id"], "status": "RECEIVED"})
    def respond(b):
        pend = ST["pending"].pop(b["request_id"]); req, t = pend["req"], now(); grants = b.get("grants", {})
        if b.get("deny"):
            dj = sign({"request_id": req["request_id"], "decision": "DENIED", "iss": ISS, "iat": t}, "dpdp-denial+jwt"); ST["denials"].append(dj)
            send("relay.consent.decision", pend["from_node"], {"request_id": req["request_id"], "denied": True, "chain_head": None}, [dj]); return {"denied": True}
        purposes = [{"purpose_code": pu["purpose_code"], "description": pu["description"], "data_categories": pu["data_categories"], "lawful_basis": "CONSENT",
                     "granted": True if pu["required"] else bool(grants.get(pu["purpose_code"]))} for pu in req["purposes"]]
        aid = uid("pca"); doc = req["notice"]["document"]
        pca = {"pca_version": "1.0", "artefact_id": aid, "supersedes": None, "iss": ISS, "jti": str(uuid.uuid4()), "iat": t, "nbf": t, "exp": t + 180 * 86400,
               "principal": {"handle": req["handle"], "opaque_subject_token": pend["subject"]}, "consent_manager": {"cm_id": CM_ID["cma"], "domain": DOMAIN["cma"]},
               "data_fiduciary": req["data_fiduciary"],
               "notice": {"notice_id": req["notice"]["notice_id"], "language": doc["language"], "notice_sha256": req["notice"]["notice_sha256"], "withdrawal_url": doc["withdrawal_url"],
                          "rights_url": doc["rights_url"], "complaint_url": doc["complaint_url"]},
               "purposes": purposes, "retention": req["retention"]}
        pj = sign(pca, "dpdp-pca+jwt")
        ev = {"event_id": uid("evt"), "artefact_id": aid, "type": "GRANTED", "seq": 1, "prev_event_sha256": None, "pca_sha256": sha(pj), "iss": ISS, "iat": t, "details": {}}
        ej = sign(ev, "dpdp-event+jwt")
        ST["artefacts"][aid] = {"artefact_id": aid, "pca_jws": pj, "events": [ej], "subject": pend["subject"], "cm_b_node": pend["from_node"], "receipts": [], "relay_attestations": [], "erasure_request": None, "erasure_status": None}
        send("relay.consent.decision", pend["from_node"], {"request_id": req["request_id"], "denied": False, "chain_head": {"seq": 1, "hash": sha(ej)}}, [pj, ej])
        log("Rohan decided; signed the consent record and its GRANTED event", artefact=aid, granted=[x["purpose_code"] for x in purposes if x["granted"]])
        return {"artefact_id": aid}
    def withdraw(b):
        art = ST["artefacts"][b["artefact_id"]]; prev, t = art["events"][-1], now(); pca = peek(art["pca_jws"])
        purposes = [x["purpose_code"] for x in pca["purposes"] if x["granted"]]
        ev = {"event_id": uid("evt"), "artefact_id": art["artefact_id"], "type": "WITHDRAWN", "seq": len(art["events"]) + 1, "prev_event_sha256": sha(prev), "pca_sha256": sha(art["pca_jws"]),
              "iss": ISS, "iat": t, "details": {"withdrawn_purposes": purposes}}
        ej = sign(ev, "dpdp-event+jwt"); art["events"].append(ej)
        er = {"erasure_request_id": uid("ers_req"), "artefact_id": art["artefact_id"], "opaque_subject_token": art["subject"], "trigger": "WITHDRAWAL", "withdrawn_purposes": purposes,
              "withdrawn_event_jws": ej, "chain_head": {"seq": len(art["events"]), "hash": sha(ej)}}
        art["erasure_request"] = er; ST["erasures"][er["erasure_request_id"]] = art["artefact_id"]; art["erasure_status"] = "DIRECTIVE_SENT"
        body = {k: v for k, v in er.items() if k != "withdrawn_event_jws"}
        log("Rohan withdrew; signed WITHDRAWN and sent the erasure directive", artefact=art["artefact_id"])
        rep = ssend("relay.erasure.directive", art["cm_b_node"], body, [ej])      # sync: CM-B's attestation that the fiduciary accepted comes back in this call
        rid = er["erasure_request_id"]; aj = rep["artefacts"][0]; at = verified(aj, "dpdp-relay+jwt", "relay-attestation")
        if rep["body"]["status"] != "ACCEPTED" or at["hop"] != "ERASURE_DIRECTIVE" or at["erasure_request_id"] != rid or at["relayed_sha256"] != sha(ej): raise ValueError("attestation does not bind to the directive")
        art["relay_attestations"].append(aj); log("CM-B's relay attestation for the directive verified", erasure=rid[-8:])
        return {"erasure_request_id": rid}
    def on_receipt(sender, env, arts):
        rid = env["body"]["erasure_request_id"]; art = ST["artefacts"][ST["erasures"][rid]]; rj, aj = arts[0], arts[1]
        at = verified(aj, "dpdp-relay+jwt", "relay-attestation")
        if at["hop"] != "RECEIPT_RETURN" or at["relayed_sha256"] != sha(rj): raise ValueError("receipt attestation does not bind")
        rc = verified(rj, "dpdp-receipt+jwt", "erasure-receipt")
        for ak in rc["processor_acks"]:
            if ak["status"] == "CONFIRMED": verified(ak["ack_jws"], "dpdp-ack+jwt", "processor-ack")
        art["receipts"].append(rj); art["relay_attestations"].append(aj); art["erasure_status"] = rc["erasure_status"]
        log("signed erasure receipt verified (receipt, processor acknowledgements, relay attestation)", status=rc["erasure_status"])
    def bundle(artefact_id):
        art = ST["artefacts"][artefact_id]; iss = {urlparse(peek(j)["iss"]).hostname for j in [art["pca_jws"], *art["events"], *art["receipts"]]}
        for r_ in art["receipts"]:
            for ak in peek(r_)["processor_acks"]:
                if ak.get("ack_jws"): iss.add(urlparse(peek(ak["ack_jws"])["iss"]).hostname)
        for j in art["relay_attestations"]: iss.add(urlparse(peek(j)["iss"]).hostname)
        ks = [k for h in sorted(iss) for k in jwks_for_iss("https://" + h)["keys"]]
        return {"jwks": {"keys": ks}, "pca_jws": art["pca_jws"], "events": art["events"], "erasure_request": art["erasure_request"], "withdrawal_request_jws": None,
                "receipts": art["receipts"], "relay_attestations": art["relay_attestations"], "exported_at": rfc()}
    HANDLERS = {"relay.consent.request": on_consent_request, "relay.erasure.receipt": on_receipt}
    def state():
        return {"role": "Consent Manager A (the principal's own)", "node": MY_NODE, "holds": {"identity: alias to opaque subject token": ST["principals"],
                "consent records": [{"artefact_id": k, "events": [peek(e)["type"] for e in v["events"]], "receipts": len(v["receipts"]), "erasure_status": v["erasure_status"]} for k, v in ST["artefacts"].items()],
                "requests waiting for the principal": [{"request_id": k, "from": v["req"]["data_fiduciary"]["name"], "purposes": [x["purpose_code"] for x in v["req"]["purposes"]]} for k, v in ST["pending"].items()]},
                "never_holds": ["personal data held by fiduciaries: name, email, phone, ID reference"]}
    OPS = {"/ops/respond": respond, "/ops/withdraw": withdraw, "/ops/bundle": lambda b: bundle(b["artefact_id"]),
           "/ops/pending": lambda b: {k: v["req"]["purposes"] for k, v in ST["pending"].items()}}

# ---------------------------------------------------------------- Consent Manager B: the fiduciary's CM, relays only
if role == "cmb":
    ST.update(requests={}, artefacts={}, erasures={})
    def att(hop, **kw): return sign({"iss": ISS, "relay_cm_id": CM_ID["cmb"], "hop": hop, "outcome": "DISPATCHED", **kw}, "dpdp-relay+jwt")
    def on_consent_request(sender, env, arts):
        b = env["body"]; alias, _, dom = b["handle"].rpartition("@"); n = b["notice"]; sender = CTX.caller
        if V.schema_errors("notice", n["document"]) or hashlib.sha256(jcs(n["document"])).hexdigest() != n["notice_sha256"]:
            log("refused: notice does not match its hash"); return reply_env(env, {"request_id": b["request_id"], "status": "REFUSED"})
        cm_a = node_for_domain(dom); ST["requests"][b["request_id"]] = {"fiduciary": sender, "cm_a": cm_a}
        rep = ssend("relay.consent.request", cm_a, b, corr=env["correlation_id"]); log("relayed the request to the principal's CM, found through the registry", handle_domain=dom)
        return reply_env(env, {"request_id": b["request_id"], "status": rep["body"]["status"]})
    def on_decision(sender, env, arts):
        b = env["body"]; rel = ST["requests"][b["request_id"]]; received = rfc()
        if b["denied"]:
            verified(arts[0], "dpdp-denial+jwt", "consent-denial"); a_ = att("CONSENT_DELIVERY", request_id=b["request_id"], relayed_sha256=sha(arts[0]), received_from_origin_at=received, dispatched_at=rfc())
            send("fid.consent.delivery", rel["fiduciary"], b, [arts[0], a_]); return
        pca = verified(arts[0], "dpdp-pca+jwt", "pca-payload"); ev = verified(arts[1], "dpdp-event+jwt", "consent-event")
        if ev["pca_sha256"] != sha(arts[0]) or b["chain_head"]["hash"] != sha(arts[1]): raise ValueError("event does not bind to the PCA")
        ST["artefacts"][pca["artefact_id"]] = {"fiduciary": rel["fiduciary"], "cm_a": sender}
        a_ = att("CONSENT_DELIVERY", request_id=b["request_id"], artefact_id=pca["artefact_id"], relayed_sha256=sha(arts[0]), received_from_origin_at=received, dispatched_at=rfc())
        send("fid.consent.delivery", rel["fiduciary"], b, [arts[0], arts[1], a_], corr=env["correlation_id"]); log("verified the PCA and relayed it, with its own signed relay attestation", artefact=pca["artefact_id"])
    def on_directive(sender, env, arts):
        b = env["body"]; rel = ST["artefacts"][b["artefact_id"]]; received = rfc(); ev = verified(arts[0], "dpdp-event+jwt", "consent-event")
        if ev["artefact_id"] != b["artefact_id"] or ev["type"] != "WITHDRAWN": raise ValueError("directive does not carry the WITHDRAWN event")
        ST["erasures"][b["erasure_request_id"]] = {"artefact_id": b["artefact_id"], "cm_a": rel["cm_a"]}
        rep = ssend("fid.erasure.directive", rel["fiduciary"], b, [arts[0]], corr=env["correlation_id"])      # sync: the fiduciary's "accepted" is what the attestation attests
        if rep["body"]["status"] != "ACCEPTED": raise ValueError("the fiduciary did not accept the directive")
        a_ = att("ERASURE_DIRECTIVE", erasure_request_id=b["erasure_request_id"], artefact_id=b["artefact_id"], relayed_sha256=sha(arts[0]), received_from_origin_at=received, dispatched_at=rfc())
        log("relayed the erasure directive to the fiduciary, which accepted it; returned the signed attestation in the same call")
        return reply_env(env, {"erasure_request_id": b["erasure_request_id"], "status": "ACCEPTED"}, [a_])
    def on_receipt(sender, env, arts):
        rid = env["body"]["erasure_request_id"]; rel = ST["erasures"][rid]; received = rfc(); rj = arts[0]; verified(rj, "dpdp-receipt+jwt", "erasure-receipt")
        a_ = att("RECEIPT_RETURN", erasure_request_id=rid, artefact_id=rel["artefact_id"], relayed_sha256=sha(rj), received_from_origin_at=received, dispatched_at=rfc())
        send("relay.erasure.receipt", rel["cm_a"], {"erasure_request_id": rid}, [rj, a_]); log("relayed the signed receipt back, with its attestation")
    HANDLERS = {"cm.consent.request": on_consent_request, "relay.consent.decision": on_decision, "relay.erasure.directive": on_directive, "cm.erasure.receipt": on_receipt}
    def state():
        return {"role": "Consent Manager B (the fiduciary's own)", "node": MY_NODE, "holds": {"relay record": {"requests relayed": len(ST["requests"]), "consents relayed": len(ST["artefacts"]), "erasure directives relayed": len(ST["erasures"])}},
                "never_holds": ["personal data", "the principal's decisions beyond what it relays", "any record it could alter: every artefact is signed by someone else"]}
    OPS = {}

# ---------------------------------------------------------------- Data Fiduciary: the hotel
if role == "df":
    ST.update(customers={}, by_req={}, by_art={}, erasures={})
    NOTICE_DOC = {"notice_id": "ntc_checkin_v2_en", "language": "en", "withdrawal_url": f"https://{DOMAIN['df']}/privacy/withdraw", "rights_url": f"https://{DOMAIN['df']}/privacy/rights",
                  "complaint_url": f"https://{DOMAIN['df']}/privacy/complaint", "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"}
    NOTICE = {"notice_id": NOTICE_DOC["notice_id"], "notice_sha256": hashlib.sha256(jcs(NOTICE_DOC)).hexdigest(), "document": NOTICE_DOC}
    PURPOSES = [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "required": True},
                {"purpose_code": "LOYALTY_MARKETING", "description": "Promotional offers and loyalty program updates", "data_categories": ["EMAIL", "CONTACT_NUMBER"], "required": False}]
    def checkin(b):
        rid = uid("req"); cid = uid("cust")
        ST["customers"][cid] = {"name": b["name"], "email": b["email"], "phone": b["phone"], "id_ref": b["id_ref"], "invoices": [{"no": "INV-1001", "amount": 8400}], "ceased": False, "subject": None, "artefact": None}
        ST["by_req"][rid] = cid
        body = {"request_id": rid, "handle": b["handle"], "data_fiduciary": {"fiduciary_id": "IN-FID-DECCAN-0001", "name": "Deccan Grand Hotels", "intermediary_cm_id": CM_ID["cmb"]},
                "notice": NOTICE, "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]}, "purposes": PURPOSES}
        rep = ssend("cm.consent.request", "kaveri-cm", body); log("front desk asked its Consent Manager for consent; personal data stays here", customer=cid[-8:])
        if rep["body"]["status"] != "RECEIVED": raise ValueError("the Consent Manager refused the request")
        return {"request_id": rid, "customer_id": cid}
    def on_delivery(sender, env, arts):
        b = env["body"]; cid = ST["by_req"][b["request_id"]]; c = ST["customers"][cid]
        if b["denied"]: c["denied"] = True; return log("consent denied: nothing is processed")
        pj, ej, aj = arts; pca = verified(pj, "dpdp-pca+jwt", "pca-payload"); ev = verified(ej, "dpdp-event+jwt", "consent-event"); at = verified(aj, "dpdp-relay+jwt", "relay-attestation")
        if ev["pca_sha256"] != sha(pj) or b["chain_head"]["hash"] != sha(ej) or at["relayed_sha256"] != sha(pj) or at["hop"] != "CONSENT_DELIVERY": raise ValueError("delivery does not bind")
        c.update(subject=pca["principal"]["opaque_subject_token"], artefact=pca["artefact_id"], granted=[x["purpose_code"] for x in pca["purposes"] if x["granted"]], pca=pj, events=[ej],
                 relay=[aj], exp=pca["exp"], holds=pca["retention"]["statutory_hold_categories"]); ST["by_art"][pca["artefact_id"]] = cid
        log("verified the PCA, event and relay attestation; kept the artefact id and opaque token, not the handle", artefact=pca["artefact_id"], granted=c["granted"])
        ref = {"dpdp_ref": {"basis": {"type": "CONSENT", "artefact_id": pca["artefact_id"]}, "subject_ref": {"scheme": "CM_TOKEN", "id": c["subject"]}, "purpose_code": c["granted"][0]},
               "payload": {"guest_name": c["name"], "email": c["email"], "phone": c["phone"]}}
        r = C.call("initiate_transfer", contract_id=DATA_CONTRACT, file_name=f"guest-{pca['artefact_id'][-8:]}.json", file_data=base64.b64encode(json.dumps(ref).encode()).decode())
        log("sent the guest's contact data to the processor under the consent", transfer=(r[1] or {}).get("transfer_id", "")[:8], ok=r[0] < 300)
    def on_directive(sender, env, arts):
        b = env["body"]; cid = ST["by_art"][b["artefact_id"]]; c = ST["customers"][cid]; ev = verified(arts[0], "dpdp-event+jwt", "consent-event")
        if c["subject"] != b["opaque_subject_token"] or ev["type"] != "WITHDRAWN" or b["chain_head"]["hash"] != sha(arts[0]): raise ValueError("directive does not bind")
        received = rfc(); c["stopped_at"] = received; c["ceased"] = True
        cats = {"email": "EMAIL", "phone": "CONTACT_NUMBER", "id_ref": "GOVERNMENT_ID_REF"}; purged = [k for k in ("email", "phone", "id_ref", "name") if c.pop(k, None) is not None]
        ST["erasures"][b["erasure_request_id"]] = {"er": b, "cid": cid, "directive_at": received, "purged": sorted({cats[k] for k in purged if k in cats}), "acks": {}, "chain": []}
        log("stopped processing and purged the guest's personal data; kept the invoice under legal hold", erasure=b["erasure_request_id"][-8:])
        send("proc.erasure.directive", "hotel-crm", {"erasure_request_id": b["erasure_request_id"], "artefact_id": b["artefact_id"], "opaque_subject_token": b["opaque_subject_token"]})
        return reply_env(env, {"erasure_request_id": b["erasure_request_id"], "status": "ACCEPTED"})
    def on_ack(sender, env, arts):
        rid = env["body"]["erasure_request_id"]; e = ST["erasures"][rid]; ap = verified(arts[0], "dpdp-ack+jwt", "processor-ack")
        if ap["erasure_request_id"] != rid: raise ValueError("ack for another request")
        e["acks"][ap["processor_id"]] = {"processor_id": ap["processor_id"], "status": "CONFIRMED", "ack_jws": arts[0]}; log("processor acknowledged deletion (signed)", processor=ap["processor_id"])
        c, er = ST["customers"][e["cid"]], e["er"]
        holds = [{"data_category": k, "legal_basis_code": HOLD[k][0], "retain_until": HOLD[k][1]} for k in c["holds"] if k in HOLD and c["invoices"]]
        holds.append({"data_category": "TRAFFIC_LOGS", "legal_basis_code": "MIN_RETENTION_LOGS", "retain_until": rfc(time.time() + 366 * 86400)[:10]})
        rc = {"receipt_id": uid("ers"), "iss": ISS, "receipt_seq": 1, "prev_receipt_sha256": None, "erasure_request_id": rid, "artefact_id": er["artefact_id"], "trigger": er["trigger"],
              "erasure_status": "PARTIAL_WITH_LEGAL_HOLD", "completed_at": rfc(), "purged_categories": e["purged"], "processor_acks": [e["acks"]["hotel-crm"]], "retained_under_legal_hold": holds,
              "processing_stopped_at": c["stopped_at"], "directive_received_at": e["directive_at"]}
        rj = sign(rc, "dpdp-receipt+jwt"); e["chain"].append(rj)
        send("cm.erasure.receipt", "kaveri-cm", {"erasure_request_id": rid}, [rj]); log("issued the signed erasure receipt: what was purged, what is held by law, and who confirmed")
    HANDLERS = {"fid.consent.delivery": on_delivery, "fid.erasure.directive": on_directive, "fid.processor.ack": on_ack}
    def state():
        cs = []
        for cid, c in ST["customers"].items():
            cs.append({"customer": cid[-8:], "personal_data": {k: c.get(k) for k in ("name", "email", "phone", "id_ref")}, "invoices_kept": c["invoices"], "artefact": c.get("artefact"), "granted": c.get("granted"),
                       "processing_stopped": c["ceased"], "stopped_at": c.get("stopped_at")})
        return {"role": "Data Fiduciary (the hotel)", "node": MY_NODE, "holds": {"customers": cs, "relay attestations kept": sum(len(c.get("relay", [])) for c in ST["customers"].values()),
                "erasure receipts issued": sum(len(e["chain"]) for e in ST["erasures"].values())}}
    OPS = {"/ops/checkin": checkin, "/ops/relay": lambda b: {"relay_attestations": [j for c in ST["customers"].values() for j in c.get("relay", [])]}}

# ---------------------------------------------------------------- Data Processor: the hotel's CRM
if role == "dp":
    ST.update(store={}, erased=[], seen=[])
    def on_data(sender, env, arts):
        ref = env["dpdp_ref"]
        if ref["basis"]["type"] != "CONSENT" or not ref.get("purpose_code"): return log("refused: no consent basis")
        ST["store"].setdefault(ref["subject_ref"]["id"], {}).update(env["payload"]); log("stored the guest's data under the consent reference (email hashed, phone masked by the contract)", subject=ref["subject_ref"]["id"][-6:])
    def on_directive(sender, env, arts):
        b = env["body"]; existed = ST["store"].pop(b["opaque_subject_token"], None) is not None; ST["erased"].append(b["opaque_subject_token"])
        ack = sign({"processor_id": MY_NODE, "iss": ISS, "erasure_request_id": b["erasure_request_id"], "artefact_id": b["artefact_id"], "deleted": True, "iat": now()}, "dpdp-ack+jwt")
        log("deleted the guest's data and signed an acknowledgement", had_data=existed); send("fid.processor.ack", sender, {"erasure_request_id": b["erasure_request_id"]}, [ack])
    HANDLERS = {"proc.erasure.directive": on_directive}
    def state(): return {"role": "Data Processor (the hotel's CRM)", "node": MY_NODE, "holds": {"records by opaque subject token": ST["store"], "tokens erased": ST["erased"]}}
    OPS = {}

# ---------------------------------------------------------------- plumbing: poll the node, dispatch, serve the party view
SEEN, LAST, DUPS, REPLIES = set(), {}, [], {}
def business_key(env, arts):
    """The business identifier a message acts on (UT-REL-12). Receipts, acknowledgements and attestations are keyed by the signed record itself, so a later, chained receipt is not mistaken for a duplicate."""
    b = env.get("body") or {}
    if env["service"] in ("cm.erasure.receipt", "relay.erasure.receipt", "fid.processor.ack") and arts: return (env["service"], hashlib.sha256("".join(arts).encode()).hexdigest())
    return (env["service"], b.get("erasure_request_id") or b.get("request_id") or env["message_id"])
def dispatch(sender, env, replay=False):
    h = HANDLERS.get(env["service"])
    if not h: log(f"no handler for {env['service']}"); return False, None
    key = business_key(env, env.get("artefacts", []))
    with lock:
        if key in SEEN:
            DUPS.append({"service": key[0], "key": key[1][-12:], "replay": replay}); log(f"duplicate {key[0]} ignored: its business id {key[1][-12:]} was already acted on (message {env['message_id'][:8]} is a second delivery)")
            return True, REPLIES.get(key)      # a sync caller that retries gets the answer it was given the first time
        SEEN.add(key)
    LAST[env["service"]] = (sender, env)
    log(f"<- {env['service']} from {sender}")
    try: result = h(sender, env, env.get("artefacts", []))
    except Exception: SEEN.discard(key); raise
    if result is not None: REPLIES[key] = result
    return False, result
def handle(arr):
    code, r = C.call("view_forensic_payload", transfer_id=arr["transfer_id"])
    if code != 200: raise RuntimeError(f"cannot read arrival {arr['arrival_seq']}: {r}")
    env = json.loads(r["payload"])
    if "dpdp_ref" in env and "service" not in env: return on_data(arr["sender_node_id"], env, [])
    CTX.caller = arr["sender_node_id"]; dispatch(arr["sender_node_id"], env)
def replay(b):
    """Deliver a message this party already handled once more, under a new message id, as a sender that retried would."""
    sender, env = LAST[b["service"]]; env2 = {**env, "message_id": str(uuid.uuid4())}; CTX.caller = sender
    return {"service": b["service"], "ignored": dispatch(sender, env2, replay=True)[0]}
OPS["/ops/replay"] = replay
def poll():
    while True:
        try:
            for arr in C.collect().get("arrivals", []):
                try: handle(arr)
                except Exception as e: log(f"ERROR handling arrival {arr.get('arrival_seq')}: {e}")
                C.ack([arr["arrival_seq"]])
        except Exception as e: log(f"poll error: {e}")
        time.sleep(0.4)

# The sync lane: the node forwards each call for a service this node hosts to /sync/<service> on this port. Every call is signed
# with the service's responder secret (X-DX-Signature); anything unsigned or altered is refused.
RESP = json.loads((STATE / "responders.json").read_text()).get(role, {})
class Responder(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        raw = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_POST(self):
        service = self.path.rpartition("/sync/")[2]; raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)); r = RESP.get(service)
        if not r or not dx.responder_verified(r["secret"], r["contract_id"], self.headers, raw): return self._send(401, {"error": "bad signature"})
        try:
            env = json.loads(raw); CTX.caller = self.headers.get("X-DX-Caller-Node-Id", ""); CTX.trace = self.headers.get("X-DX-Trace-Id"); CTX.t0 = time.time()
            CTX.deadline_ms = int(self.headers.get("X-DX-Deadline-Ms") or 10000)
            _, reply = dispatch(CTX.caller, env)
            self._send(200, reply) if reply else self._send(500, {"error": "no reply"})
        except Exception as e: log(f"ERROR answering {service}: {e}"); self._send(500, {"error": str(e)})
        finally: CTX.trace = None

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        raw = json.dumps(obj, default=str).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/state":
            with lock: return self._send(200, {**state(), "log": LOG[-30:]})
        if u.path == "/log":
            with lock: return self._send(200, LOG)
        if u.path == "/dups":
            with lock: return self._send(200, DUPS)
        self._send(404, {"error": "not found"})
    def do_POST(self):
        u = urlparse(self.path); n = int(self.headers.get("Content-Length") or 0); b = json.loads(self.rfile.read(n) or b"{}")
        try:
            with lock: out = OPS[u.path](b)
            self._send(200, out)
        except KeyError as e: self._send(404, {"error": f"unknown: {e}"})
        except Exception as e: self._send(400, {"error": str(e)})

threading.Thread(target=poll, daemon=True).start()
if RESP: threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", PORT + 100), Responder).serve_forever, daemon=True).start()
log(f"application up for node {MY_NODE}; party view on http://localhost:{PORT}/state")
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
