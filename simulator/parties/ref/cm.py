# SPDX-License-Identifier: Apache-2.0
"""Illustrative Consent Manager. One binary plays CM-A (principal's CM) or CM-B (fiduciary's CM)
per request, depending on whether the handle's domain is its own."""
import base64, hashlib, json, threading
from urllib.parse import urlparse
from common import *  # noqa
from common import (App, Signer, ApiError, call, resolve_cm, jwks_for_iss, validate_body, verify_chain,
                    peek, now, rfc3339, uid, sha, main_args, V, host_on)
import uuid

a = main_args([("--domain", {"required": True}), ("--cm-id", {"required": True}), ("--principal", {"action": "append", "default": [],
                "help": "alias (a principal registered with this CM)"}), ("--fiduciary", {"action": "append", "default": [], "help": "fiduciary_id=https://host: a fiduciary connected to this CM (as CM-B)"})])
connected, share_relay = dict(x.split("=", 1) for x in a.fiduciary), {}   # fiduciary-sharing/1: source fiduciaries reached through this CM
DOMAIN, API = a.domain, f"https://{a.domain}/dpdp/v1"
sg, app = Signer(a.cm_id), App(a.cm_id, a.port)
app.extensions = a.extension   # DIR-008: the packs this CM supports
principals = {al: "sub_" + uuid.uuid4().hex[:16] for al in a.principal}
pending, artefacts = {}, {}      # CM-A state
relay_req, relay_art = {}, {}    # CM-B state: request_id -> fiduciary callback; artefact_id -> fiduciary base
erasure_relay = {}               # CM-B: erasure_request_id -> CM-A domain
erasures = {}                    # CM-A: erasure_request_id -> artefact_id
imported_domains, transfers, denials = set(), {}, {}   # lifecycle/1: handle domains this CM took over (LCY-010); chunks being received (LCY-009)

def entry_doc():
    return {"cm_id": a.cm_id, "legal_name": f"{a.cm_id} (demo)", "domain": DOMAIN, "status": "ACTIVE", "api_base_url": API,
            "jwks_uri": f"https://{DOMAIN}/.well-known/jwks.json", "supported_spec_versions": ["1.0"], "extensions": app.extensions,
            "registered_at": "2026-11-18T10:00:00+05:30", "updated_at": "2026-11-18T10:00:00+05:30"}

def post(url, body, ext=None):
    try: st, out = call("POST", url, body, ext=ext)
    except ConnectionError as e: raise ApiError(502, "ERR_CM_NOT_REGISTERED", "peer unreachable")
    if st >= 400: raise ApiError(st, (out or {}).get("error", "ERR_INVALID_REQUEST"), (out or {}).get("message", "peer error"))
    return out

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

def party_state():
    """Simulator: what this Consent Manager holds. Identity and consent records only, never the personal data content fiduciaries hold (PRI-002)."""
    def rec(x):
        pca = peek(x["pca_jws"])
        return {"artefact_id": x["artefact_id"], "handle": pca["principal"]["handle"], "fiduciary": pca["data_fiduciary"]["name"], "events": [peek(e)["type"] for e in x["events"]],
                "erasure_status": x["erasure_status"], "receipts": len(x["receipts"]), "rights_records": len(x.get("rights_records", [])), "share_notices": len(x.get("share_notices", []))}
    return {"role": "Consent Manager", "cm_id": a.cm_id, "domain": DOMAIN, "extensions": app.extensions,
            "holds": {"identity": {"principals (alias to opaque subject token)": dict(principals), "handle domains taken over": sorted(imported_domains)},
                      "consent_records": [rec(x) for x in artefacts.values()],
                      "denial_notices_kept": {k[-6:]: len(v) for k, v in denials.items()},
                      "pending_consent_requests": [{"request_id": rid, "handle": p["req"]["handle"], "fiduciary": p["req"]["data_fiduciary"]["name"],
                                                    "purposes": [pu["purpose_code"] for pu in p["req"]["purposes"]]} for rid, p in pending.items()],
                      "relay_record (as CM-B)": {"requests relayed": len(relay_req), "artefacts relayed": len(relay_art), "erasure directives relayed": len(erasure_relay), "share artefacts relayed": len(share_relay)}},
            "never_holds": ["personal data content held by fiduciaries: names, contact details, ID references, invoices"]}
app.state_fn = party_state

@app.route("GET", "/.well-known/dpdp-cm")
def _(b, q): return 200, entry_doc()

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

def cm_a_domains(rel):
    """The domains whose events/artefacts CM-B accepts for this artefact: the CM that was CM-A, and its successor after a move (CON-005, LCY-008)."""
    doms = {rel["cm_a"]}
    try: doms.add(resolve_cm(rel["cm_a"])[0]["domain"])
    except ApiError: pass
    return doms

# ---- 5.1 consent request ---------------------------------------------------------------
@app.route("POST", "/dpdp/v1/consent/request")
def consent_request(b, q):
    validate_body("consent-request", b)
    n = b["notice"]   # NTC-001 / NTC-002: the notice must be well formed, name itself, and match its hash. Checked before the handle, so it leaks nothing about handles.
    if V.schema_errors("notice", n["document"]) or n["document"]["notice_id"] != n["notice_id"] or hashlib.sha256(V.jcs(n["document"])).hexdigest() != n["notice_sha256"]:
        raise ApiError(400, "ERR_NOTICE_HASH_MISMATCH" if not V.schema_errors("notice", n["document"]) else "ERR_INVALID_REQUEST", "notice document does not match its hash, or is not a valid notice")
    alias, _, dom = b["handle"].rpartition("@")
    if dom != DOMAIN and dom not in imported_domains:  # act as CM-B: resolve CM-A and forward
        entry, _ = resolve_cm(dom)
        relay_req[b["request_id"]] = {"callback": b["callback_url"], "cm_a": dom}
        fwd = dict(b); fwd["callback_url"] = f"{API}/consent/artefact"
        ext = "lifecycle/1" if "renews" in b else ("fiduciary-sharing/1" if "share" in b else None)   # a pack message: only to a peer that advertises the pack (EXT-001)
        if ext and ext not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", f"CM-A does not advertise {ext}")
        post(entry["api_base_url"] + "/consent/request", fwd, ext=ext)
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
    if "renews" in b and alias in principals:   # LCY-002: anything but a current artefact of this principal and fiduciary with the same terms is treated like an unknown handle (SEC-003)
        old = artefacts.get(b["renews"]); opca = peek(old["pca_jws"]) if old else None
        terms = lambda ps: [(x["purpose_code"], x["description"], x["data_categories"]) for x in ps]
        if not (old and old["subject"] == principals[alias] and opca["data_fiduciary"]["fiduciary_id"] == fid["fiduciary_id"] and peek(old["events"][-1])["type"] not in ("WITHDRAWN", "EXPIRED", "UPDATED", "TRANSFERRED")
                and terms(opca["purposes"]) == terms(b["purposes"]) and opca["retention"] == b["retention"]):
            return 202, {"status": "ACCEPTED"}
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
    if "share_source_fiduciary_id" in b:   # fiduciary-sharing/1: delivery to a source fiduciary that made no request
        base = connected.get(b["share_source_fiduciary_id"]); received = rfc3339()
        if not base: raise ApiError(404, "ERR_INVALID_REQUEST", "no such connected fiduciary")
        pca = peek(b["pca_jws"]); iss_dom = urlparse(pca.get("iss", "")).hostname; _, jwks = resolve_cm(iss_dom); verify_chain(b["pca_jws"], [b["event_jws"]], jwks)
        src = (pca.get("share") or {}).get("source", {})
        if src.get("fiduciary_id") != b["share_source_fiduciary_id"] or src.get("intermediary_cm_id") != a.cm_id: raise ApiError(403, "ERR_INVALID_REQUEST", "the artefact does not name this fiduciary as source through this CM")
        share_relay[pca["artefact_id"]] = {"cm_a": iss_dom, "fiduciary_base": base + "/dpdp/v1"}
        post(base + "/dpdp/v1/consent/artefact", dict(b, relay_attestation_jws=relay_att("CONSENT_DELIVERY", artefact_id=pca["artefact_id"], relayed_sha256=sha(b["pca_jws"]),
                                                                                  received_from_origin_at=received, dispatched_at=rfc3339())), ext="fiduciary-sharing/1")
        return 204, None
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
    if iss_dom not in cm_a_domains(rel): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "issuer is not the CM the request was sent to")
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
    if not rel or ev.get("artefact_id") != b["artefact_id"] or dom not in cm_a_domains(rel):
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
    if dom not in cm_a_domains(rel): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "event not from the CM that issued the artefact")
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
    if rid not in erasure_relay and rc.get("trigger") in ("EXPIRY", "PURPOSE_SERVED") and rc.get("artefact_id") in relay_art and "relay_attestation_jws" not in b:
        erasure_relay[rid] = relay_art[rc["artefact_id"]]["cm_a"]   # a receipt the fiduciary raised itself after expiry (EXP-003)
    if rid in erasure_relay:  # CM-B
        if "relay_attestation_jws" in b: raise ApiError(400, "ERR_INVALID_REQUEST", "relay_attestation_jws is added by CM-B, not sent to it")
        received = rfc3339(); entry, _ = resolve_cm(erasure_relay[rid])
        kw = dict(erasure_request_id=rid, artefact_id=rc["artefact_id"], relayed_sha256=sha(b["receipt_jws"]), received_from_origin_at=received)
        ext = "lifecycle/1" if rc.get("trigger") == "PURPOSE_SERVED" else None
        if ext and ext not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", f"CM-A does not advertise {ext}")
        try: post(entry["api_base_url"] + "/erasure/receipt", dict(b, relay_attestation_jws=relay_att("RECEIPT_RETURN", dispatched_at=rfc3339(), **kw)), ext=ext)  # RLY-004
        except ApiError as e:  # RLY-005
            return 502, {"status": "DISPATCH_FAILED", "relay_attestation_jws": relay_att("RECEIPT_RETURN", "DISPATCH_FAILED", attempts=1, last_attempt_at=rfc3339(),
                         reason_code="RECIPIENT_UNREACHABLE" if e.status == 502 else "RECIPIENT_REJECTED", **kw)}
        return 204, None
    art = artefacts.get(erasures.get(rid))  # CM-A
    if not art and rc.get("trigger") == "EXPIRY":   # EXP-004: accepted only against the EXPIRED event this CM signed
        cand = artefacts.get(rc.get("artefact_id")); last = cand["events"][-1] if cand else None
        if last and peek(last)["type"] == "EXPIRED" and rc.get("expired_event_sha256") == sha(last): art = cand; erasures[rid] = cand["artefact_id"]
    if not art and rc.get("trigger") == "PURPOSE_SERVED":   # LCY-006: accepted for an artefact this CM issued; it changes no consent state
        cand = artefacts.get(rc.get("artefact_id"))
        if cand and set(rc.get("served_purposes", [])) <= {x["purpose_code"] for x in peek(cand["pca_jws"])["purposes"]}: art = cand; erasures[rid] = cand["artefact_id"]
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
        denials.setdefault(p["subject"], []).append(dj)   # REC-001: CM-A keeps every denial notice it issues
        post(req["callback_url"], {"request_id": req["request_id"], "denial_jws": dj}); return 200, {"denied": True}
    # FLO-002: terms copied verbatim from the fiduciary's request; only `granted` is ours to set
    old = artefacts.get(req["renews"]) if req.get("renews") else None   # lifecycle/1: LCY-001, same terms and same decisions
    oldp = {x["purpose_code"]: x["granted"] for x in peek(old["pca_jws"])["purposes"]} if old else {}
    purposes = [{"purpose_code": pu["purpose_code"], "description": pu["description"], "data_categories": pu["data_categories"],
                 "lawful_basis": "CONSENT", "granted": oldp[pu["purpose_code"]] if old else (True if pu["required"] else bool(grants.get(pu["purpose_code"])))} for pu in req["purposes"]]
    aid = uid("pca")
    pca = {"pca_version": "1.0", "artefact_id": aid, "supersedes": req.get("renews") if old else None, "iss": f"https://{DOMAIN}", "jti": str(uuid.uuid4()),
           "iat": t, "nbf": t, "exp": (peek(old["pca_jws"])["exp"] if old else t) + (b.get("ttl") or 180 * 86400),   # a renewal extends from the current expiry (LCY-001)
            "principal": {"handle": req["handle"], "opaque_subject_token": p["subject"]},
           "consent_manager": {"cm_id": a.cm_id, "domain": DOMAIN}, "data_fiduciary": req["data_fiduciary"],
           "notice": {"notice_id": req["notice"]["notice_id"], "language": req["notice"]["document"]["language"], "notice_sha256": req["notice"]["notice_sha256"],
                      "withdrawal_url": req["notice"]["document"]["withdrawal_url"],   # NTC-002: copied verbatim
                      **{k_: req["notice"]["document"][k_] for k_ in ("languages", "contact_url", "rights_url", "complaint_url") if k_ in req["notice"]["document"]}},   # RGT-008
           "purposes": purposes, "retention": req["retention"]}
    sh = req.get("share")   # fiduciary-sharing/1 (SHR-001): one artefact names the source and the transferee
    if sh: pca["share"] = {"source": {"fiduciary_id": sh["source_fiduciary_id"], "name": sh["source_name"], **({"intermediary_cm_id": sh["source_intermediary_cm_id"]} if sh.get("source_intermediary_cm_id") else {})}}
    pj = sg.sign(pca, "dpdp-pca+jwt")
    ev = {"event_id": uid("evt"), "artefact_id": aid, "type": "GRANTED", "seq": 1, "prev_event_sha256": None, "pca_sha256": sha(pj),
          "iss": f"https://{DOMAIN}", "iat": t, "details": {}}
    ej = sg.sign(ev, "dpdp-event+jwt")
    artefacts[aid] = {"artefact_id": aid, "pca_jws": pj, "events": [ej], "callback": req["callback_url"], "request_id": req["request_id"],
                      "subject": p["subject"], "cm_b_base": p["cm_b_base"], "receipts": [], "relay_attestations": [], "erasure_request": None, "erasure_status": None}
    if old:   # LCY-003: the old chain ends in UPDATED, naming the renewal
        uev = {"event_id": uid("evt"), "artefact_id": old["artefact_id"], "type": "UPDATED", "seq": len(old["events"]) + 1, "prev_event_sha256": sha(old["events"][-1]),
               "pca_sha256": sha(old["pca_jws"]), "iss": f"https://{DOMAIN}", "iat": t, "details": {"superseded_by": aid}}
        old["events"].append(sg.sign(uev, "dpdp-event+jwt"))
    post(req["callback_url"], {"request_id": req["request_id"], "pca_jws": pj, "event_jws": ej, "chain_head": {"seq": 1, "hash": sha(ej)}})  # EVT-002
    if sh:   # SHR-001: the source gets the PCA through its own CM, in the form that has no request_id
        entry_s, _ = resolve_cm(cm_id=sh["source_intermediary_cm_id"])
        if "fiduciary-sharing/1" not in entry_s.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", "the source's CM does not advertise fiduciary-sharing/1")
        post(entry_s["api_base_url"] + "/consent/artefact", {"share_source_fiduciary_id": sh["source_fiduciary_id"], "pca_jws": pj, "event_jws": ej, "chain_head": {"seq": 1, "hash": sha(ej)}}, ext="fiduciary-sharing/1")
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
    last_ev = peek(art["events"][-1])
    if last_ev["type"] == "TRANSFERRED" and last_ev["iss"] == f"https://{DOMAIN}": raise ApiError(409, "ERR_INVALID_REQUEST", "this artefact has moved to a successor Consent Manager (LCY-008)")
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
        ext = "representation/1" if "acted_by" in wr else None   # a pack message: only to a peer that advertises the pack (EXT-001)
        if ext and ext not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", f"CM-A does not advertise {ext}")
        try: post(entry["api_base_url"] + "/withdrawal/request", b, ext=ext)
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
    extra = {"initiated_via": "FIDUCIARY_PORTAL", "requested_at": wr["requested_at"]}
    if "acted_by" in wr: extra["acted_by"] = wr["acted_by"]   # REP-003: copied verbatim
    ej, er, t = record_withdrawal(art, wr["withdrawn_purposes"], extra)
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

@app.route("POST", "/admin/migrate")   # test hook for a planned move (LCY-007, LCY-009): this CM hands its live artefacts to a successor
def admin_migrate(b, q):
    entry, _ = resolve_cm(cm_id=b["successor_cm_id"])
    if "lifecycle/1" not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", "the successor does not advertise lifecycle/1")
    moved, t = [], now()
    for aid, art in artefacts.items():
        last = peek(art["events"][-1])
        if last["type"] in ("WITHDRAWN", "EXPIRED", "TRANSFERRED") or (last["type"] == "UPDATED" and last["details"].get("superseded_by")): continue   # ended records stay with the principal's export (CON-001)
        ev = {"event_id": uid("evt"), "artefact_id": aid, "type": "TRANSFERRED", "seq": len(art["events"]) + 1, "prev_event_sha256": sha(art["events"][-1]), "pca_sha256": sha(art["pca_jws"]),
              "iss": f"https://{DOMAIN}", "iat": t, "details": {"successor_cm_id": entry["cm_id"], "successor_iss": f"https://{entry['domain']}"}}
        art["events"].append(sg.sign(ev, "dpdp-event+jwt")); moved.append(aid)
    bundles = [{"jwks": sg.jwks, "pca_jws": artefacts[x]["pca_jws"], "events": artefacts[x]["events"], "exported_at": rfc3339()} for x in moved]
    raw = json.dumps(bundles, sort_keys=True, separators=(",", ":")).encode(); bsha = hashlib.sha256(raw).hexdigest(); mid = uid("mig")
    size = 3000; parts = [raw[i:i + size] for i in range(0, len(raw), size)] or [b""]; att = None
    for i, part in enumerate(parts):
        st, out = call("POST", entry["api_base_url"] + "/migration/transfer", {"migration_id": mid, "successor_cm_id": entry["cm_id"], "bundle_sha256": bsha,
                       "chunk": {"index": i, "total": len(parts), "data": base64.b64encode(part).decode()}}, ext="lifecycle/1")
        if st >= 400: raise ApiError(st, (out or {}).get("error", "ERR_INVALID_REQUEST"), (out or {}).get("message", "successor refused the transfer"))
        att = (out or {}).get("import_attestation_jws") or att
    at = peek(att) if att else {}; r = V.Res(); V.check_jws(r, "import", att or "", jwks_for_iss(at.get("iss", "")), "dpdp-import+jwt")
    if not att or r.failed_ids() or V.schema_errors("import-attestation", at) or at["bundle_sha256"] != bsha or set(at["artefacts"]) != set(moved):   # LCY-009
        raise ApiError(502, "ERR_INVALID_REQUEST", "the successor did not return a valid import attestation")
    for x in moved: artefacts[x]["import_attestation_jws"] = att
    return 200, {"migration_id": mid, "artefacts": moved, "chunks": len(parts), "import_attestation_jws": att}

@app.route("POST", "/dpdp/v1/migration/transfer")
def migration_transfer(b, q):
    errs = V.schema_errors("migration-transfer", b)   # schema only: the chunk is opaque bytes
    if errs: raise ApiError(400, "ERR_INVALID_REQUEST", errs[0][:200])
    if b["successor_cm_id"] != a.cm_id: raise ApiError(400, "ERR_INVALID_REQUEST", "this transfer names a different successor")
    m = transfers.setdefault(b["migration_id"], {"chunks": {}, "total": b["chunk"]["total"], "sha": b["bundle_sha256"]})
    if m["total"] != b["chunk"]["total"] or m["sha"] != b["bundle_sha256"] or b["chunk"]["index"] >= m["total"]: raise ApiError(400, "ERR_INVALID_REQUEST", "inconsistent chunk")
    m["chunks"][b["chunk"]["index"]] = b["chunk"]["data"]
    if len(m["chunks"]) < m["total"]: return 202, {"status": "RECEIVING"}
    raw = b"".join(base64.b64decode(m["chunks"][i]) for i in range(m["total"]))
    if hashlib.sha256(raw).hexdigest() != m["sha"]: raise ApiError(400, "ERR_INVALID_REQUEST", "the reassembled bytes do not match bundle_sha256")
    bundles = json.loads(raw); staged = []
    for bun in bundles:   # LCY-009: verify every bundle offline before importing anything
        if V.verify_bundle(bun).failed_ids(): raise ApiError(400, "ERR_INVALID_REQUEST", "a bundle failed offline verification")
        last = peek(bun["events"][-1]); pca = peek(bun["pca_jws"])
        if last["type"] != "TRANSFERRED" or last["details"]["successor_cm_id"] != a.cm_id or last["details"]["successor_iss"] != f"https://{DOMAIN}": raise ApiError(400, "ERR_INVALID_REQUEST", "a bundle does not end in a TRANSFERRED event naming this CM")
        staged.append((bun, pca))
    ids = [pca["artefact_id"] for _, pca in staged]
    att = sg.sign({"iss": f"https://{DOMAIN}", "migration_id": b["migration_id"], "successor_cm_id": a.cm_id, "bundle_sha256": m["sha"], "artefacts": ids, "imported_at": rfc3339(), "iat": now()}, "dpdp-import+jwt")
    for bun, pca in staged:
        alias, _, hdom = pca["principal"]["handle"].rpartition("@")
        entry_b, _ = resolve_cm(cm_id=pca["data_fiduciary"]["intermediary_cm_id"])
        artefacts[pca["artefact_id"]] = {"artefact_id": pca["artefact_id"], "pca_jws": bun["pca_jws"], "events": list(bun["events"]), "callback": None, "request_id": None,
                                         "subject": pca["principal"]["opaque_subject_token"], "cm_b_base": entry_b["api_base_url"], "receipts": [], "relay_attestations": [],
                                         "erasure_request": None, "erasure_status": None, "import_attestation_jws": att}
        principals[alias] = pca["principal"]["opaque_subject_token"]; imported_domains.add(hdom)   # LCY-010: this CM now answers for the handle
    return 200, {"status": "IMPORTED", "import_attestation_jws": att}

@app.route("POST", "/dpdp/v1/rights/record")
def rights_record(b, q):
    """extension pack rights-grievance/1 (RGT-003): CM-B relays a fiduciary's rights record to CM-A and attests; CM-A checks and keeps it."""
    if not isinstance(b, dict) or set(b) != {"rights_record_jws"} or not isinstance(b["rights_record_jws"], str):
        raise ApiError(400, "ERR_PII_IN_PAYLOAD" if isinstance(b, dict) and len(b) > 1 else "ERR_INVALID_REQUEST", "expected only rights_record_jws")
    rj = b["rights_record_jws"]; rec = peek(rj); received = rfc3339()
    rel = relay_art.get(rec.get("artefact_id"))
    if rel:   # CM-B
        if not host_on(rel["fiduciary_base"], urlparse(rec.get("iss", "")).hostname or ""): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "record not from the fiduciary of this artefact")
        entry, _ = resolve_cm(rel["cm_a"])
        if "rights-grievance/1" not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", "CM-A does not advertise rights-grievance/1")
        kw = dict(record_id=rec["record_id"], artefact_id=rec["artefact_id"], relayed_sha256=sha(rj), received_from_origin_at=received)
        try: post(entry["api_base_url"] + "/rights/record", b, ext="rights-grievance/1")
        except ApiError as e:   # RLY-005
            return 502, {"status": "DISPATCH_FAILED", "relay_attestation_jws": relay_att("RIGHTS_RECORD", "DISPATCH_FAILED", attempts=1, last_attempt_at=rfc3339(),
                         reason_code="RECIPIENT_UNREACHABLE" if e.status == 502 else "RECIPIENT_REJECTED", **kw)}
        return 202, {"status": "RECORDED", "relay_attestation_jws": relay_att("RIGHTS_RECORD", dispatched_at=rfc3339(), **kw)}
    art = artefacts.get(rec.get("artefact_id"))   # CM-A
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    import packs
    jwks = jwks_for_iss(rec.get("iss", "")); res = V.Res()
    same = [j for j in art.get("rights_records", []) if peek(j)["record_id"] == rec.get("record_id")] + [rj]
    packs.rights_chain(same, jwks, lambda r_, lab, j, jw, typ: V.check_jws(r_, lab, j, jw, typ), V.schema_errors, sha, res, artefact_id=art["artefact_id"])
    if res.failed_ids() or rec["subject_ref"]["id"] != art["subject"]: raise ApiError(400, "ERR_INVALID_REQUEST", "rights record failed verification (RGT-001, RGT-002)")
    art.setdefault("rights_records", []).append(rj)
    return 202, {"status": "RECORDED"}

@app.route("POST", "/dpdp/v1/share/notice")
def share_notice(b, q):
    """fiduciary-sharing/1 (SHR-005, REC-003): CM-B relays the source's sharing notice to CM-A and attests; CM-A checks and keeps it."""
    if not isinstance(b, dict) or set(b) != {"share_notice_jws"} or not isinstance(b["share_notice_jws"], str):
        raise ApiError(400, "ERR_PII_IN_PAYLOAD" if isinstance(b, dict) and len(b) > 1 else "ERR_INVALID_REQUEST", "expected only share_notice_jws")
    sj = b["share_notice_jws"]; sn = peek(sj); received = rfc3339(); rel = share_relay.get(sn.get("artefact_id"))
    if rel:   # CM-B of the source
        if not host_on(rel["fiduciary_base"], urlparse(sn.get("iss", "")).hostname or ""): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "notice not from the source of this artefact")
        entry, _ = resolve_cm(rel["cm_a"])
        if "fiduciary-sharing/1" not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", "CM-A does not advertise fiduciary-sharing/1")
        kw = dict(notice_id=sn["notice_id"], artefact_id=sn["artefact_id"], relayed_sha256=sha(sj), received_from_origin_at=received)
        try: post(entry["api_base_url"] + "/share/notice", b, ext="fiduciary-sharing/1")
        except ApiError as e:   # RLY-005
            return 502, {"status": "DISPATCH_FAILED", "relay_attestation_jws": relay_att("SHARE_NOTICE", "DISPATCH_FAILED", attempts=1, last_attempt_at=rfc3339(),
                         reason_code="RECIPIENT_UNREACHABLE" if e.status == 502 else "RECIPIENT_REJECTED", **kw)}
        return 202, {"status": "RECORDED", "relay_attestation_jws": relay_att("SHARE_NOTICE", dispatched_at=rfc3339(), **kw)}
    art = artefacts.get(sn.get("artefact_id"))   # CM-A
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    import packs
    res = V.Res(); pca = peek(art["pca_jws"])
    cx = {"cj": lambda r_, lab, j, jw, typ: V.check_jws(r_, lab, j, jw, typ), "schema_errors": V.schema_errors, "pca": pca, "evs": [peek(e) for e in art["events"]], "receipts": [], "ts": V.ts, "SKEW": 300}
    packs.sharing({"jwks": jwks_for_iss(sn.get("iss", "")), "share_notices": [sj]}, cx, res)
    if res.failed_ids() or not (pca.get("share")): raise ApiError(400, "ERR_INVALID_REQUEST", "sharing notice failed verification (SHR-001, SHR-004, SHR-005)")
    art.setdefault("share_notices", []).append(sj)
    return 202, {"status": "RECORDED"}

@app.route("GET", "/admin/export")   # REC-002: the whole record of one principal, machine readable
def admin_export(b, q):
    alias = q.get("alias", [""])[0]; subject = principals.get(alias)
    if not subject: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown principal")
    mine = [x for x in artefacts.values() if x["subject"] == subject]
    issuers = {f"https://{DOMAIN}"}
    def decode_all(art):
        for j in [art["pca_jws"]] + art["events"] + art["receipts"] + art.get("rights_records", []):
            yield peek(j)
        for j in art["receipts"]:
            for ak in peek(j).get("processor_acks", []):
                if ak.get("ack_jws"): yield peek(ak["ack_jws"])
    for art in mine:
        for pl in decode_all(art):
            if pl.get("iss", "").startswith("https://"): issuers.add(pl["iss"])
    keys = []
    for iss in sorted(issuers):
        keys += (sg.jwks if iss == f"https://{DOMAIN}" else jwks_for_iss(iss))["keys"]
    stamp = rfc3339(); bundles = [{"jwks": {"keys": keys}, "pca_jws": x["pca_jws"], "events": x["events"], "erasure_request": x["erasure_request"], "receipts": x["receipts"],
                                   "rights_records": x.get("rights_records", []), "exported_at": stamp} for x in mine]
    return 200, {"exported_at": stamp, "jwks": {"keys": keys}, "bundles": bundles, "denials": denials.get(subject, []), "rights_records": [j for x in mine for j in x.get("rights_records", [])]}

@app.route("GET", "/admin/artefacts")   # simulator: every artefact this CM holds, so a verifier can check the whole session
def _(b, q): return 200, {"artefacts": [{"artefact_id": k, "events": len(v["events"]), "last": peek(v["events"][-1])["type"]} for k, v in artefacts.items()]}

@app.route("GET", "/admin/rights")   # simulator: the principal's app, every rights record (grievance, correction, ...) this CM holds for the principal, latest status first
def _(b, q):
    subject = principals.get(q.get("alias", [""])[0]); out = []
    for x in artefacts.values():
        if x["subject"] != subject: continue
        chains = {}
        for j in x.get("rights_records", []): r = peek(j); chains.setdefault(r["record_id"], []).append(r)
        for rid, rs in chains.items():
            rs.sort(key=lambda r: r["seq"]); out.append({"record_id": rid, "artefact_id": x["artefact_id"], "type": rs[-1]["type"], "category_code": rs[-1]["category_code"], "status": rs[-1]["status"], "history": [r["status"] for r in rs]})
    return 200, {"records": out}

@app.route("GET", "/admin/bundle")
def _(b, q):
    art = artefacts.get(q.get("artefact_id", [""])[0])
    if not art: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    return 200, {"pca_jws": art["pca_jws"], "events": art["events"], "erasure_request": art["erasure_request"], "withdrawal_request_jws": art.get("withdrawal_request_jws"), "import_attestation_jws": art.get("import_attestation_jws"), "rights_records": art.get("rights_records", []), "share_notices": art.get("share_notices", []),
                 "receipts": art["receipts"], "relay_attestations": art["relay_attestations"], "erasure_status": art["erasure_status"]}

@app.route("GET", "/admin/resolve")   # test hook: how this CM would route to a cm_id (CON-005)
def _(b, q):
    entry, _ = resolve_cm(cm_id=q.get("cm_id", [""])[0]); return 200, {"resolved_to": entry["cm_id"]}

@app.route("GET", "/admin/inbox")   # simulator: the principal's app, consent requests waiting for a decision, with the notice behind each
def admin_inbox(b, q):
    alias = q.get("alias", [""])[0]; out = []
    for rid, p in pending.items():
        r = p["req"]
        if r["handle"].rpartition("@")[0] != alias: continue
        out.append({"request_id": rid, "handle": r["handle"], "fiduciary": r["data_fiduciary"], "notice": r["notice"], "purposes": r["purposes"], "retention": r["retention"],
                    "renews": r.get("renews"), "share": r.get("share")})
    return 200, {"alias": alias, "requests": out}

@app.route("GET", "/admin/consents")   # simulator: the principal's app, every consent this CM holds for the principal, with its state
def admin_consents(b, q):
    alias = q.get("alias", [""])[0]; subject = principals.get(alias); out = []
    for x in artefacts.values():
        if x["subject"] != subject: continue
        pca = peek(x["pca_jws"]); evs = [peek(e) for e in x["events"]]; last = evs[-1]["type"]
        superseded = last == "UPDATED" and bool(evs[-1]["details"].get("superseded_by"))
        status = {"GRANTED": "ACTIVE", "WITHDRAWN": "WITHDRAWN", "EXPIRED": "EXPIRED", "TRANSFERRED": "MOVED", "UPDATED": "SUPERSEDED" if superseded else "ACTIVE"}[last]
        rc = peek(x["receipts"][-1]) if x["receipts"] else None
        out.append({"artefact_id": x["artefact_id"], "fiduciary": pca["data_fiduciary"]["name"], "status": status, "exp": pca["exp"], "iat": pca["iat"],
                    "purposes": [{"purpose_code": p["purpose_code"], "description": p["description"], "granted": p["granted"]} for p in pca["purposes"]],
                    "notice": pca["notice"], "events": [e["type"] for e in evs], "history": [{"type": e["type"], "at": e["iat"]} for e in evs], "erasure_status": x["erasure_status"],
                    "receipt": ({"status": rc["erasure_status"], "trigger": rc["trigger"], "purged": rc.get("purged_categories", []), "held": rc.get("retained_under_legal_hold", [])} if rc else None),
                    "rights_records": len(x.get("rights_records", [])), "share": pca.get("share")})
    out.sort(key=lambda c: c["iat"], reverse=True)   # newest consent first
    return 200, {"alias": alias, "consents": out, "denials": len(denials.get(subject, []))}

@app.route("GET", "/admin/log")
def _(b, q): return 200, {"log": app.log, "state": json.dumps({"principals": principals, "pending": pending, "relay": relay_req})}

app.serve()
