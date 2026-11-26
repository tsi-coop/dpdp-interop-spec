"""Illustrative Consent Manager. One binary plays CM-A (principal's CM) or CM-B (fiduciary's CM)
per request, depending on whether the handle's domain is its own."""
import hashlib, json, threading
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
            "jwks_uri": f"https://{DOMAIN}/.well-known/jwks.json", "supported_spec_versions": ["1.0"], "extensions": app.extensions,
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
    n = b["notice"]   # NTC-001 / NTC-002: the notice must be well formed, name itself, and match its hash. Checked before the handle, so it leaks nothing about handles.
    if V.schema_errors("notice", n["document"]) or n["document"]["notice_id"] != n["notice_id"] or hashlib.sha256(V.jcs(n["document"])).hexdigest() != n["notice_sha256"]:
        raise ApiError(400, "ERR_NOTICE_HASH_MISMATCH" if not V.schema_errors("notice", n["document"]) else "ERR_INVALID_REQUEST", "notice document does not match its hash, or is not a valid notice")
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
def relay_att(hop, outcome="DISPATCHED", **kw):
    """CM-B's signed relay attestation or failure statement (6.5). Fields per relay-attestation.schema.json."""
    p = {"iss": f"https://{DOMAIN}", "relay_cm_id": a.cm_id, "hop": hop, "outcome": outcome}; p.update(kw)
    return sg.sign(p, "dpdp-relay+jwt")

@app.route("POST", "/dpdp/v1/consent/artefact")
def artefact_delivery(b, q):
    validate_body("artefact-delivery", b)
    if "relay_attestation_jws" in b: raise ApiError(400, "ERR_INVALID_REQUEST", "relay_attestation_jws is added by CM-B, not sent to it")
    rel = relay_req.get(b["request_id"])
    if not rel: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown request_id")
    received = rfc3339()
    if "denial_jws" in b:  # FLO-004
        dn = peek(b["denial_jws"]); dom = urlparse(dn.get("iss", "")).hostname
        if dom != rel["cm_a"] or dn.get("request_id") != b["request_id"]: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "denial not from the CM the request was sent to")
        _, jwks = resolve_cm(dom); r = V.Res(); V.check_jws(r, "denial", b["denial_jws"], jwks, "dpdp-denial+jwt")
        if r.failed_ids() or V.schema_errors("consent-denial", dn): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "denial failed verification")
        post(rel["callback"], dict(b, relay_attestation_jws=relay_att("CONSENT_DELIVERY", request_id=b["request_id"], relayed_sha256=sha(b["denial_jws"]),
                                                                      received_from_origin_at=received, dispatched_at=rfc3339()))); return 204, None
    pca = peek(b["pca_jws"]); iss_dom = urlparse(pca.get("iss", "")).hostname
    if iss_dom != rel["cm_a"]: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "issuer is not the CM the request was sent to")
    entry, jwks = resolve_cm(iss_dom)
    verify_chain(b["pca_jws"], [b["event_jws"]], jwks)
    base = rel["callback"].rsplit("/consent/artefact", 1)[0]
    relay_art[pca["artefact_id"]] = {"fiduciary_base": base, "cm_a": iss_dom}
    post(rel["callback"], dict(b, relay_attestation_jws=relay_att("CONSENT_DELIVERY", request_id=b["request_id"], artefact_id=pca["artefact_id"], relayed_sha256=sha(b["pca_jws"]),
                                                                   received_from_origin_at=received, dispatched_at=rfc3339())))  # RLY-004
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
    try: post(rel["fiduciary_base"] + "/erasure/request", b)
    except ApiError as e:  # RLY-005: no retry loop in the demo, so one attempt is reported honestly
        fs = relay_att("ERASURE_DIRECTIVE", "DISPATCH_FAILED", erasure_request_id=b["erasure_request_id"], artefact_id=b["artefact_id"], relayed_sha256=sha(b["withdrawn_event_jws"]),
                       received_from_origin_at=received, attempts=1, reason_code="RECIPIENT_UNREACHABLE" if e.status == 502 else "RECIPIENT_REJECTED", last_attempt_at=rfc3339())
        return 502, {"status": "DISPATCH_FAILED", "relay_attestation_jws": fs}
    att = relay_att("ERASURE_DIRECTIVE", erasure_request_id=b["erasure_request_id"], artefact_id=b["artefact_id"], relayed_sha256=sha(b["withdrawn_event_jws"]),
                    received_from_origin_at=received, dispatched_at=rfc3339())
    return 202, {"status": "ACCEPTED", "relay_attestation_jws": att}

# ---- 6.4 receipt: CM-B relays, CM-A verifies and records ------------------------------------
@app.route("POST", "/dpdp/v1/consent/event")
def lifecycle_event(b, q):
    """CM-B: relay an EXPIRED event from CM-A to the fiduciary with a LIFECYCLE_EVENT attestation (EXP-001, RLY-004)."""
    validate_body("event-delivery", b)
    if "relay_attestation_jws" in b: raise ApiError(400, "ERR_INVALID_REQUEST", "relay_attestation_jws is added by CM-B, not sent to it")
    ev = peek(b["event_jws"]); rel = relay_art.get(ev.get("artefact_id")); received = rfc3339()
    if not rel: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    dom = urlparse(ev.get("iss", "")).hostname
    if dom != rel["cm_a"]: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "event not from the CM that issued the artefact")
    _, jwks = resolve_cm(dom); r = V.Res(); V.check_jws(r, "event", b["event_jws"], jwks, "dpdp-event+jwt")
    if r.failed_ids() or ev.get("type") != "EXPIRED": raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "event failed verification")
    post(rel["fiduciary_base"] + "/consent/event", dict(b, relay_attestation_jws=relay_att("LIFECYCLE_EVENT", artefact_id=ev["artefact_id"], relayed_sha256=sha(b["event_jws"]),
                                                                                       received_from_origin_at=received, dispatched_at=rfc3339())))
    return 204, None

@app.route("POST", "/dpdp/v1/erasure/receipt")
def erasure_receipt(b, q):
    if not isinstance(b, dict) or not isinstance(b.get("receipt_jws"), str) or not set(b) <= {"receipt_jws", "relay_attestation_jws"}:
        raise ApiError(400, "ERR_PII_IN_PAYLOAD" if isinstance(b, dict) and len(b) > 2 else "ERR_INVALID_REQUEST", "expected receipt_jws (and, from CM-B to CM-A, relay_attestation_jws)")
    rc = peek(b["receipt_jws"]); rid = rc.get("erasure_request_id")
    if rid not in erasure_relay and rc.get("trigger") == "EXPIRY" and rc.get("artefact_id") in relay_art and "relay_attestation_jws" not in b:
        erasure_relay[rid] = relay_art[rc["artefact_id"]]["cm_a"]   # a receipt the fiduciary raised itself after expiry (EXP-003)
    if rid in erasure_relay:  # CM-B
        if "relay_attestation_jws" in b: raise ApiError(400, "ERR_INVALID_REQUEST", "relay_attestation_jws is added by CM-B, not sent to it")
        received = rfc3339(); entry, _ = resolve_cm(erasure_relay[rid])
        kw = dict(erasure_request_id=rid, artefact_id=rc["artefact_id"], relayed_sha256=sha(b["receipt_jws"]), received_from_origin_at=received)
        try: post(entry["api_base_url"] + "/erasure/receipt", dict(b, relay_attestation_jws=relay_att("RECEIPT_RETURN", dispatched_at=rfc3339(), **kw)))  # RLY-004
        except ApiError as e:  # RLY-005
            return 502, {"status": "DISPATCH_FAILED", "relay_attestation_jws": relay_att("RECEIPT_RETURN", "DISPATCH_FAILED", attempts=1, last_attempt_at=rfc3339(),
                         reason_code="RECIPIENT_UNREACHABLE" if e.status == 502 else "RECIPIENT_REJECTED", **kw)}
        return 204, None
    art = artefacts.get(erasures.get(rid))  # CM-A
    if not art and rc.get("trigger") == "EXPIRY":   # EXP-004: accepted only against the EXPIRED event this CM signed
        cand = artefacts.get(rc.get("artefact_id")); last = cand["events"][-1] if cand else None
        if last and peek(last)["type"] == "EXPIRED" and rc.get("expired_event_sha256") == sha(last): art = cand; erasures[rid] = cand["artefact_id"]
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown erasure request")
    aj = b.get("relay_attestation_jws")  # RLY-004: CM-A requires CM-B's attestation of the return path
    if not aj: raise ApiError(400, "ERR_INVALID_REQUEST", "CM-B returned the receipt without its relay attestation (RLY-004)")
    at = peek(aj); ra = V.Res(); V.check_jws(ra, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
    if ra.failed_ids() or V.schema_errors("relay-attestation", at) or not host_on(art["cm_b_base"], urlparse(at["iss"]).hostname) or at["hop"] != "RECEIPT_RETURN" \
            or at["outcome"] != "DISPATCHED" or at["relayed_sha256"] != sha(b["receipt_jws"]) or at["erasure_request_id"] != rid:
        raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "receipt relay attestation failed verification (RLY-002)")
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
    art["receipts"].append(b["receipt_jws"]); art["erasure_status"] = rc["erasure_status"]; art["relay_attestations"].append(aj)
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
           "iat": t, "nbf": t, "exp": t + (b.get("ttl") or 180 * 86400), "principal": {"handle": req["handle"], "opaque_subject_token": p["subject"]},
           "consent_manager": {"cm_id": a.cm_id, "domain": DOMAIN}, "data_fiduciary": req["data_fiduciary"],
           "notice": {"notice_id": req["notice"]["notice_id"], "language": req["notice"]["document"]["language"], "notice_sha256": req["notice"]["notice_sha256"],
                      "withdrawal_url": req["notice"]["document"]["withdrawal_url"]},   # NTC-002: copied verbatim
           "purposes": purposes, "retention": req["retention"]}
    pj = sg.sign(pca, "dpdp-pca+jwt")
    ev = {"event_id": uid("evt"), "artefact_id": aid, "type": "GRANTED", "seq": 1, "prev_event_sha256": None, "pca_sha256": sha(pj),
          "iss": f"https://{DOMAIN}", "iat": t, "details": {}}
    ej = sg.sign(ev, "dpdp-event+jwt")
    artefacts[aid] = {"artefact_id": aid, "pca_jws": pj, "events": [ej], "callback": req["callback_url"], "request_id": req["request_id"],
                      "subject": p["subject"], "cm_b_base": p["cm_b_base"], "receipts": [], "relay_attestations": [], "erasure_request": None, "erasure_status": None}
    post(req["callback_url"], {"request_id": req["request_id"], "pca_jws": pj, "event_jws": ej, "chain_head": {"seq": 1, "hash": sha(ej)}})  # EVT-002
    return 200, {"artefact_id": aid}

def record_withdrawal(art, purposes, extra=None):
    """Sign the WITHDRAWN event (CM-A is the only signer, WFD-003) and build the erasure directive."""
    prev = art["events"][-1]; t = now()
    ev = {"event_id": uid("evt"), "artefact_id": art["artefact_id"], "type": "WITHDRAWN", "seq": len(art["events"]) + 1,
          "prev_event_sha256": sha(prev), "pca_sha256": sha(art["pca_jws"]), "iss": f"https://{DOMAIN}", "iat": t,
          "details": dict({"withdrawn_purposes": purposes}, **(extra or {}))}
    ej = sg.sign(ev, "dpdp-event+jwt"); art["events"].append(ej)
    er = {"erasure_request_id": uid("ers_req"), "artefact_id": art["artefact_id"], "opaque_subject_token": art["subject"],
          "trigger": "WITHDRAWAL", "withdrawn_purposes": purposes, "withdrawn_event_jws": ej,
          "chain_head": {"seq": len(art["events"]), "hash": sha(ej)}}  # EVT-002
    art["erasure_request"] = er; erasures[er["erasure_request_id"]] = art["artefact_id"]
    return ej, er, t

def dispatch_directive(art, ej, er, t):
    """Send the directive to CM-B and verify its attestation or failure statement (RLY-001, RLY-003, RLY-005)."""
    try: st, out = call("POST", art["cm_b_base"] + "/erasure/request", er)  # FLO-003: the resolved CM, never a request-supplied URL
    except ConnectionError: raise ApiError(502, "ERR_CM_NOT_REGISTERED", "peer unreachable")
    aj = (out or {}).get("relay_attestation_jws")
    if st >= 400 and not (st == 502 and (out or {}).get("status") == "DISPATCH_FAILED"): raise ApiError(st, (out or {}).get("error", "ERR_INVALID_REQUEST"), (out or {}).get("message", "peer error"))
    if not aj: raise ApiError(502, "ERR_INVALID_REQUEST", "CM-B returned no relay attestation (RLY-001)")
    at = peek(aj); r = V.Res()
    V.check_jws(r, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
    ts = lambda x: V.ts(x)
    failed = at.get("outcome") == "DISPATCH_FAILED"
    bad = r.failed_ids() or V.schema_errors("relay-attestation", at) or not host_on(art["cm_b_base"], urlparse(at["iss"]).hostname) or at["hop"] != "ERASURE_DIRECTIVE" \
        or at["erasure_request_id"] != er["erasure_request_id"] or at["relayed_sha256"] != sha(ej) or ts(at["received_from_origin_at"]) < t - 300 \
        or failed != (st == 502) or not ts(at["received_from_origin_at"]) <= ts(at["last_attempt_at" if failed else "dispatched_at"])
    if bad: raise ApiError(502, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-003)")
    art["relay_attestations"].append(aj)
    if failed:  # RLY-005: the failure is on record at both ends; the withdrawal stays recorded and the directive is escalated
        art["erasure_status"] = "ESCALATED"; return 202, {"erasure_request_id": er["erasure_request_id"], "status": "ESCALATED"}
    return 202, {"erasure_request_id": er["erasure_request_id"]}

@app.route("POST", "/admin/withdraw")
def admin_withdraw(b, q):
    art = artefacts.get(b["artefact_id"])
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    pca = peek(art["pca_jws"]); purposes = b.get("purposes") or [p["purpose_code"] for p in pca["purposes"] if p["granted"]]
    ej, er, t = record_withdrawal(art, purposes)
    return dispatch_directive(art, ej, er, t)

# ---- 6.6 withdrawal at the fiduciary's portal (WFD-*) ---------------------------------------
@app.route("POST", "/dpdp/v1/withdrawal/request")
def withdrawal_request(b, q):
    if not isinstance(b, dict) or set(b) != {"withdrawal_request_jws"} or not isinstance(b["withdrawal_request_jws"], str):
        raise ApiError(400, "ERR_PII_IN_PAYLOAD" if isinstance(b, dict) and len(b) > 1 else "ERR_INVALID_REQUEST", "expected only withdrawal_request_jws")
    wj = b["withdrawal_request_jws"]; wr = peek(wj); received = rfc3339()
    rel = relay_art.get(wr.get("artefact_id"))
    if rel:  # CM-B: authenticate the fiduciary's host, forward to CM-A, then attest (RLY-004)
        if not host_on(rel["fiduciary_base"], urlparse(wr.get("iss", "")).hostname or ""): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "request not from the fiduciary of this artefact")
        entry, _ = resolve_cm(rel["cm_a"])
        kw = dict(request_id=wr["request_id"], artefact_id=wr["artefact_id"], relayed_sha256=sha(wj), received_from_origin_at=received)
        try: post(entry["api_base_url"] + "/withdrawal/request", b)
        except ApiError as e:  # RLY-005
            return 502, {"status": "DISPATCH_FAILED", "relay_attestation_jws": relay_att("WITHDRAWAL_REQUEST", "DISPATCH_FAILED", attempts=1, last_attempt_at=rfc3339(),
                         reason_code="RECIPIENT_UNREACHABLE" if e.status == 502 else "RECIPIENT_REJECTED", **kw)}
        return 202, {"status": "PENDING", "relay_attestation_jws": relay_att("WITHDRAWAL_REQUEST", dispatched_at=rfc3339(), **kw)}
    art = artefacts.get(wr.get("artefact_id"))   # CM-A
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    r = V.Res(); V.check_jws(r, "request", wj, jwks_for_iss(wr.get("iss", "")), "dpdp-withdrawal+jwt")
    pca = peek(art["pca_jws"])
    if r.failed_ids() or V.schema_errors("withdrawal-request", wr): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "withdrawal request failed verification")
    # WFD-003: only the fiduciary named in the artefact, holding its subject token, and only to narrow consent
    if wr["fiduciary_id"] != pca["data_fiduciary"]["fiduciary_id"] or wr["opaque_subject_token"] != art["subject"]:
        raise ApiError(403, "ERR_INVALID_REQUEST", "request is not from the fiduciary named in the artefact")
    granted = {p["purpose_code"] for p in pca["purposes"] if p["granted"]}
    if not set(wr["withdrawn_purposes"]) <= granted: raise ApiError(400, "ERR_INVALID_REQUEST", "a withdrawal can only narrow consent")
    last = peek(art["events"][-1])
    if last["type"] == "WITHDRAWN":  # WFD-006: already recorded; return the existing event, change nothing
        return 200, {"status": "ACCEPTED", "event_jws": art["events"][-1]}
    art["withdrawal_request_jws"] = wj
    ej, er, t = record_withdrawal(art, wr["withdrawn_purposes"], {"initiated_via": "FIDUCIARY_PORTAL", "requested_at": wr["requested_at"]})
    def later():
        try: dispatch_directive(art, ej, er, t)
        except ApiError as e: app.log.append({"t": rfc3339(), "note": "directive escalated", "error": e.code})
    threading.Thread(target=later, daemon=True).start()   # the directive follows the accepted request (SD 4.8 step 5)
    return 202, {"status": "ACCEPTED", "event_jws": ej}

@app.route("POST", "/admin/expire")   # test hook for the time-driven step: signs EXPIRED once exp has passed (EXP-001)
def admin_expire(b, q):
    art = artefacts.get(b["artefact_id"])
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    pca = peek(art["pca_jws"]); t = now(); last = peek(art["events"][-1])
    if t < pca["exp"]: raise ApiError(409, "ERR_INVALID_REQUEST", "the consent has not expired (EXP-001)")   # stricter than the spec minimum (exp less skew)
    if last["type"] in ("WITHDRAWN", "EXPIRED"): raise ApiError(409, "ERR_INVALID_REQUEST", "the consent has already ended")
    ev = {"event_id": uid("evt"), "artefact_id": art["artefact_id"], "type": "EXPIRED", "seq": len(art["events"]) + 1, "prev_event_sha256": sha(art["events"][-1]),
          "pca_sha256": sha(art["pca_jws"]), "iss": f"https://{DOMAIN}", "iat": t, "details": {}}
    ej = sg.sign(ev, "dpdp-event+jwt"); art["events"].append(ej)
    post(art["cm_b_base"] + "/consent/event", {"event_jws": ej, "chain_head": {"seq": ev["seq"], "hash": sha(ej)}})
    return 200, {"status": "EXPIRED", "event_id": ev["event_id"]}

@app.route("GET", "/admin/bundle")
def _(b, q):
    art = artefacts.get(q.get("artefact_id", [""])[0])
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    return 200, {"pca_jws": art["pca_jws"], "events": art["events"], "erasure_request": art["erasure_request"], "withdrawal_request_jws": art.get("withdrawal_request_jws"),
                 "receipts": art["receipts"], "relay_attestations": art["relay_attestations"], "erasure_status": art["erasure_status"]}

@app.route("GET", "/admin/resolve")   # test hook: how this CM would route to a cm_id (CON-005)
def _(b, q):
    entry, _ = resolve_cm(cm_id=q.get("cm_id", [""])[0]); return 200, {"resolved_to": entry["cm_id"]}

@app.route("GET", "/admin/log")
def _(b, q): return 200, {"log": app.log, "state": json.dumps({"principals": principals, "pending": pending, "relay": relay_req})}

app.serve()
