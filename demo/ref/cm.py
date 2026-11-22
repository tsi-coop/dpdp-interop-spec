"""Illustrative Consent Manager. One binary plays CM-A (principal's CM) or CM-B (fiduciary's CM)
per request, depending on whether the handle's domain is its own."""
import json
from urllib.parse import urlparse
from common import *  # noqa
from common import (App, Signer, ApiError, call, resolve_cm, jwks_for_iss, validate_body, verify_chain,
                    peek, now, rfc3339, uid, sha, main_args, V, host_on)
import uuid

a = main_args([("--domain", {"required": True}), ("--cm-id", {"required": True}), ("--principal", {"action": "append", "default": [],
                "help": "alias (a principal registered with this CM)"})])
DOMAIN, API = a.domain, f"https://{a.domain}/dpdp/v1"
sg, app = Signer(a.cm_id), App(a.cm_id, a.port)
principals = {al: "sub_" + uuid.uuid4().hex[:16] for al in a.principal}
pending, artefacts = {}, {}      # CM-A state
relay_req, relay_art = {}, {}    # CM-B state: request_id -> fiduciary callback; artefact_id -> fiduciary base
erasure_relay = {}               # CM-B: erasure_request_id -> CM-A domain
erasures = {}                    # CM-A: erasure_request_id -> artefact_id

def entry_doc():
    return {"cm_id": a.cm_id, "legal_name": f"{a.cm_id} (demo)", "domain": DOMAIN, "status": "ACTIVE", "api_base_url": API,
            "jwks_uri": f"https://{DOMAIN}/.well-known/jwks.json", "supported_spec_versions": ["1.0"],
            "registered_at": "2026-11-18T10:00:00+05:30", "updated_at": "2026-11-18T10:00:00+05:30"}

def post(url, body):
    try: st, out = call("POST", url, body)
    except ConnectionError as e: raise ApiError(502, "ERR_CM_NOT_REGISTERED", "peer unreachable")
    if st >= 400: raise ApiError(st, (out or {}).get("error", "ERR_INVALID_REQUEST"), (out or {}).get("message", "peer error"))
    return out

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/.well-known/dpdp-cm")
def _(b, q): return 200, entry_doc()

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

# ---- 5.1 consent request ---------------------------------------------------------------
@app.route("POST", "/dpdp/v1/consent/request")
def consent_request(b, q):
    validate_body("consent-request", b)
    alias, _, dom = b["handle"].rpartition("@")
    if dom != DOMAIN:  # act as CM-B: resolve CM-A and forward
        entry, _ = resolve_cm(dom)
        relay_req[b["request_id"]] = {"callback": b["callback_url"], "cm_a": dom}
        fwd = dict(b); fwd["callback_url"] = f"{API}/consent/artefact"
        post(entry["api_base_url"] + "/consent/request", fwd)
        return 202, {"status": "ACCEPTED"}
    # act as CM-A. Anti-enumeration (SEC-003): identical response whether or not the alias exists.
    fid = b["data_fiduciary"]
    if "intermediary_cm_id" in fid:  # FLO-003: find CM-B ourselves; the callback must live on its domain
        entry_b, _ = resolve_cm(cm_id=fid["intermediary_cm_id"])
        if not host_on(b["callback_url"], entry_b["domain"]):
            raise ApiError(400, "ERR_INVALID_REQUEST", "callback_url is not on the intermediary CM's domain")
        cm_b_base = entry_b["api_base_url"]
    else:
        cm_b_base = "https://" + urlparse(b["callback_url"]).hostname + "/dpdp/v1"
    if alias in principals: pending[b["request_id"]] = {"req": b, "subject": principals[alias], "cm_b_base": cm_b_base}
    return 202, {"status": "ACCEPTED"}

# ---- 5.2 artefact delivery (CM-B side) --------------------------------------------------
@app.route("POST", "/dpdp/v1/consent/artefact")
def artefact_delivery(b, q):
    validate_body("artefact-delivery", b)
    rel = relay_req.get(b["request_id"])
    if not rel: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown request_id")
    if "denial_jws" in b:  # FLO-004
        dn = peek(b["denial_jws"]); dom = urlparse(dn.get("iss", "")).hostname
        if dom != rel["cm_a"] or dn.get("request_id") != b["request_id"]: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "denial not from the CM the request was sent to")
        _, jwks = resolve_cm(dom); r = V.Res(); V.check_jws(r, "denial", b["denial_jws"], jwks, "dpdp-denial+jwt")
        if r.failed_ids() or V.schema_errors("consent-denial", dn): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "denial failed verification")
        post(rel["callback"], b); return 204, None
    pca = peek(b["pca_jws"]); iss_dom = urlparse(pca.get("iss", "")).hostname
    if iss_dom != rel["cm_a"]: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "issuer is not the CM the request was sent to")
    entry, jwks = resolve_cm(iss_dom)
    verify_chain(b["pca_jws"], [b["event_jws"]], jwks)
    base = rel["callback"].rsplit("/consent/artefact", 1)[0]
    relay_art[pca["artefact_id"]] = {"fiduciary_base": base, "cm_a": iss_dom}
    post(rel["callback"], b)
    return 204, None

# ---- 6.1 erasure directive (CM-B side) --------------------------------------------------
@app.route("POST", "/dpdp/v1/erasure/request")
def erasure_request(b, q):
    validate_body("erasure-request", b)
    ev = peek(b["withdrawn_event_jws"]); dom = urlparse(ev.get("iss", "")).hostname
    rel = relay_art.get(b["artefact_id"])
    if not rel or ev.get("artefact_id") != b["artefact_id"] or dom != rel["cm_a"]:
        raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact for this erasure directive")
    _, jwks = resolve_cm(dom)
    r = V.Res(); V.check_jws(r, "event", b["withdrawn_event_jws"], jwks, "dpdp-event+jwt")
    if r.failed_ids(): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "withdrawal event failed verification")
    erasure_relay[b["erasure_request_id"]] = dom
    received = rfc3339()
    app.log.append({"t": received, "note": "withdrawal logged", "artefact_id": b["artefact_id"]})
    post(rel["fiduciary_base"] + "/erasure/request", b)  # a failure here propagates: no attestation (RLY-001)
    att = {"iss": f"https://{DOMAIN}", "relay_cm_id": a.cm_id, "erasure_request_id": b["erasure_request_id"], "artefact_id": b["artefact_id"],
           "withdrawn_event_sha256": sha(b["withdrawn_event_jws"]), "received_from_origin_at": received, "dispatched_to_fiduciary_at": rfc3339()}
    return 202, {"status": "ACCEPTED", "relay_attestation_jws": sg.sign(att, "dpdp-relay+jwt")}

# ---- 6.4 receipt: CM-B relays, CM-A verifies and records ------------------------------------
@app.route("POST", "/dpdp/v1/erasure/receipt")
def erasure_receipt(b, q):
    if not isinstance(b, dict) or not isinstance(b.get("receipt_jws"), str) or set(b) != {"receipt_jws"}:
        raise ApiError(400, "ERR_PII_IN_PAYLOAD" if isinstance(b, dict) and len(b) > 1 else "ERR_INVALID_REQUEST", "expected only receipt_jws")
    rc = peek(b["receipt_jws"]); rid = rc.get("erasure_request_id")
    if rid in erasure_relay:  # CM-B
        entry, _ = resolve_cm(erasure_relay[rid])
        post(entry["api_base_url"] + "/erasure/receipt", b); return 204, None
    art = artefacts.get(erasures.get(rid))  # CM-A
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown erasure request")
    jwks = jwks_for_iss(rc["iss"]); r = V.Res()
    V.check_jws(r, "receipt", b["receipt_jws"], jwks, "dpdp-receipt+jwt")
    errs = V.schema_errors("erasure-receipt", rc)
    if r.failed_ids() or errs or rc["artefact_id"] != art["artefact_id"]: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "receipt failed verification")
    for ak in rc["processor_acks"]:
        if ak["status"] == "CONFIRMED":
            ap = peek(ak["ack_jws"]); rr = V.Res()
            V.check_jws(rr, "ack", ak["ack_jws"], jwks_for_iss(ap["iss"]), "dpdp-ack+jwt")
            if rr.failed_ids(): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", f"ack {ak['processor_id']} failed verification")
    prior = art["receipts"]  # RCP-003
    if (prior and peek(prior[-1])["erasure_status"] != "INCOMPLETE_PROCESSOR_UNCONFIRMED") or rc["receipt_seq"] != len(prior) + 1 \
            or rc["prev_receipt_sha256"] != (sha(prior[-1]) if prior else None):
        raise ApiError(409, "ERR_EVENT_CHAIN_BROKEN", "receipt out of order, gapped, or after a final receipt")
    art["receipts"].append(b["receipt_jws"]); art["erasure_status"] = rc["erasure_status"]
    return 204, None

# ---- demo-only admin: stands in for the principal's app on CM-A --------------------------------
@app.route("GET", "/admin/pending")
def _(b, q): return 200, {k: v["req"]["purposes"] for k, v in pending.items()}

@app.route("POST", "/admin/respond")
def admin_respond(b, q):
    p = pending.pop(b["request_id"], None)
    if not p: raise ApiError(404, "ERR_INVALID_REQUEST", "no such pending request")
    req, t = p["req"], now(); grants = b.get("grants", {})
    if b.get("deny") or any(pu["required"] and grants.get(pu["purpose_code"]) is False for pu in req["purposes"]):
        dj = sg.sign({"request_id": req["request_id"], "decision": "DENIED", "iss": f"https://{DOMAIN}", "iat": t}, "dpdp-denial+jwt")
        post(req["callback_url"], {"request_id": req["request_id"], "denial_jws": dj}); return 200, {"denied": True}
    # FLO-002: terms copied verbatim from the fiduciary's request; only `granted` is ours to set
    purposes = [{"purpose_code": pu["purpose_code"], "description": pu["description"], "data_categories": pu["data_categories"],
                 "lawful_basis": "CONSENT", "granted": True if pu["required"] else bool(grants.get(pu["purpose_code"]))} for pu in req["purposes"]]
    aid = uid("pca")
    pca = {"pca_version": "1.0", "artefact_id": aid, "supersedes": None, "iss": f"https://{DOMAIN}", "jti": str(uuid.uuid4()),
           "iat": t, "nbf": t, "exp": t + 180 * 86400, "principal": {"handle": req["handle"], "opaque_subject_token": p["subject"]},
           "consent_manager": {"cm_id": a.cm_id, "domain": DOMAIN}, "data_fiduciary": req["data_fiduciary"],
           "notice": {"notice_id": req["notice"]["notice_id"], "language": "en", "notice_sha256": req["notice"]["notice_sha256"]},
           "purposes": purposes, "retention": req["retention"]}
    pj = sg.sign(pca, "dpdp-pca+jwt")
    ev = {"event_id": uid("evt"), "artefact_id": aid, "type": "GRANTED", "seq": 1, "prev_event_sha256": None, "pca_sha256": sha(pj),
          "iss": f"https://{DOMAIN}", "iat": t, "details": {}}
    ej = sg.sign(ev, "dpdp-event+jwt")
    artefacts[aid] = {"artefact_id": aid, "pca_jws": pj, "events": [ej], "callback": req["callback_url"], "request_id": req["request_id"],
                      "subject": p["subject"], "cm_b_base": p["cm_b_base"], "receipts": [], "relay_attestations": [], "erasure_request": None, "erasure_status": None}
    post(req["callback_url"], {"request_id": req["request_id"], "pca_jws": pj, "event_jws": ej})
    return 200, {"artefact_id": aid}

@app.route("POST", "/admin/withdraw")
def admin_withdraw(b, q):
    art = artefacts.get(b["artefact_id"])
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    pca = peek(art["pca_jws"]); purposes = b.get("purposes") or [p["purpose_code"] for p in pca["purposes"] if p["granted"]]
    prev = art["events"][-1]; t = now()
    ev = {"event_id": uid("evt"), "artefact_id": art["artefact_id"], "type": "WITHDRAWN", "seq": len(art["events"]) + 1,
          "prev_event_sha256": sha(prev), "pca_sha256": sha(art["pca_jws"]), "iss": f"https://{DOMAIN}", "iat": t,
          "details": {"withdrawn_purposes": purposes}}
    ej = sg.sign(ev, "dpdp-event+jwt"); art["events"].append(ej)
    er = {"erasure_request_id": uid("ers_req"), "artefact_id": art["artefact_id"], "opaque_subject_token": art["subject"],
          "trigger": "PRINCIPAL_WITHDRAWAL", "withdrawn_purposes": purposes, "withdrawn_event_jws": ej}
    art["erasure_request"] = er; erasures[er["erasure_request_id"]] = art["artefact_id"]
    out = post(art["cm_b_base"] + "/erasure/request", er)  # FLO-003: the resolved CM, never a request-supplied URL
    aj = (out or {}).get("relay_attestation_jws")
    if not aj: raise ApiError(502, "ERR_INVALID_REQUEST", "CM-B returned no relay attestation (RLY-001)")
    at = peek(aj); r = V.Res()
    V.check_jws(r, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
    ts = lambda x: V.ts(x)
    bad = r.failed_ids() or V.schema_errors("relay-attestation", at) or not host_on(art["cm_b_base"], urlparse(at["iss"]).hostname) \
        or at["erasure_request_id"] != er["erasure_request_id"] or at["withdrawn_event_sha256"] != sha(ej) \
        or not ts(at["received_from_origin_at"]) <= ts(at["dispatched_to_fiduciary_at"]) or ts(at["received_from_origin_at"]) < t - 300
    if bad: raise ApiError(502, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-003)")
    art["relay_attestations"].append(aj)
    return 202, {"erasure_request_id": er["erasure_request_id"]}

@app.route("GET", "/admin/bundle")
def _(b, q):
    art = artefacts.get(q.get("artefact_id", [""])[0])
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    return 200, {"pca_jws": art["pca_jws"], "events": art["events"], "erasure_request": art["erasure_request"],
                 "receipts": art["receipts"], "relay_attestations": art["relay_attestations"], "erasure_status": art["erasure_status"]}

@app.route("GET", "/admin/log")
def _(b, q): return 200, {"log": app.log, "state": json.dumps({"principals": principals, "pending": pending, "relay": relay_req})}

app.serve()
