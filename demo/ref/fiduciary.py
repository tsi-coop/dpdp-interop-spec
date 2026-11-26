"""Illustrative Data Fiduciary (Deccan Grand Hotels). Holds the actual personal data; talks protocol via its CM (CM-B)."""
import hashlib, threading, time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from common import *  # noqa
from common import (App, Signer, ApiError, call, resolve_cm, jwks_for_iss, validate_body, verify_chain, peek, now, rfc3339,
                    uid, sha, main_args, V)

a = main_args([("--domain", {"required": True}), ("--fid", {"required": True}), ("--name", {"required": True}),
               ("--cm-domain", {"required": True}), ("--cm-id", {"required": True}),
               ("--processor", {"action": "append", "default": [], "help": "id=https://host"})])
sg, app = Signer("fiduciary"), App("fiduciary", a.port)
PROCS = dict(p.split("=", 1) for p in a.processor)
NOTICE_DOC = {"notice_id": "ntc_checkin_v2_en", "language": "en", "withdrawal_url": f"https://{a.domain}/privacy/withdraw",   # NTC-001: the link is the fiduciary's own
              "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"}
NOTICE = {"notice_id": NOTICE_DOC["notice_id"], "notice_sha256": hashlib.sha256(V.jcs(NOTICE_DOC)).hexdigest(), "document": NOTICE_DOC}
customers, by_req, by_art, erasures, escalations = {}, {}, {}, {}, []
RETRIES, BACKOFF = 3, 0.2

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

# ---- front desk: starts a consent request via our CM (CM-B). PII stays here. ---------------------
@app.route("POST", "/ops/checkin")
def checkin(b, q):
    rid = uid("req"); cid = uid("cust")
    customers[cid] = {"name": b["name"], "email": b["email"], "phone": b["phone"], "id_ref": b["id_ref"], "loyalty": True,
                      "invoices": [{"no": "INV-1001", "amount": 8400}], "ceased": False, "subject": None, "artefact": None}
    by_req[rid] = cid
    req = {"request_id": rid, "handle": b["handle"],
           "data_fiduciary": {"fiduciary_id": a.fid, "name": a.name, "intermediary_cm_id": a.cm_id},
           "notice": NOTICE, "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]},
           "purposes": [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation",
                         "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "required": True},
                        {"purpose_code": "LOYALTY_MARKETING", "description": "Promotional offers and loyalty program updates",
                         "data_categories": ["EMAIL", "CONTACT_NUMBER"], "required": False}],
           "callback_url": f"https://{a.domain}/dpdp/v1/consent/artefact"}
    entry, _ = resolve_cm(a.cm_domain)
    st, out = call("POST", entry["api_base_url"] + "/consent/request", req)
    return (202, {"request_id": rid, "customer_id": cid}) if st < 300 else (st, out)

@app.route("POST", "/ops/checkin-raw")  # test hook: forward an arbitrary body (used for negative cases)
def checkin_raw(b, q):
    entry, _ = resolve_cm(b.get("cm_domain", a.cm_domain))
    st, out = call("POST", entry["api_base_url"] + "/consent/request", b["body"]); return st, out

def check_head(b, event_jws):
    """EVT-002: chain_head is optional and may be ignored; this fiduciary checks it when present."""
    ch = b.get("chain_head")
    if ch is not None and ch["hash"] != sha(event_jws): raise ApiError(401, "ERR_EVENT_CHAIN_BROKEN", "chain_head does not match the event it accompanies")

def check_relay(b, relayed_jws, c, artefact_id=None):
    """RLY-004: the fiduciary requires CM-B's CONSENT_DELIVERY attestation with the decision, verifies it and keeps it."""
    aj = b.get("relay_attestation_jws")
    if not aj: raise ApiError(400, "ERR_INVALID_REQUEST", "decision delivered without CM-B's relay attestation (RLY-004)")
    at = peek(aj); r = V.Res(); V.check_jws(r, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
    if r.failed_ids() or V.schema_errors("relay-attestation", at) or urlparse(at["iss"]).hostname != a.cm_domain or at["hop"] != "CONSENT_DELIVERY" \
            or at["outcome"] != "DISPATCHED" or at["relayed_sha256"] != sha(relayed_jws) or at["request_id"] != b["request_id"] or at.get("artefact_id") != artefact_id:
        raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-002)")
    c.setdefault("relay_attestations", []).append(aj)

@app.route("GET", "/ops/relay")
def ops_relay(b, q):
    c = customers.get(by_art.get(q.get("artefact_id", [""])[0]))
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    return 200, {"relay_attestations": c.get("relay_attestations", []), "withdrawal_request_jws": c.get("withdrawal_request_jws")}

# ---- 5.2 artefact arrives ---------------------------------------------------------------------
@app.route("POST", "/dpdp/v1/consent/artefact")
def artefact(b, q):
    validate_body("artefact-delivery", b)
    cid = by_req.get(b["request_id"])
    if not cid: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown request_id")
    if "denial_jws" in b:  # FLO-004
        dn = peek(b["denial_jws"]); _, jwks = resolve_cm(urlparse(dn.get("iss", "")).hostname or "")
        r = V.Res(); V.check_jws(r, "denial", b["denial_jws"], jwks, "dpdp-denial+jwt")
        if r.failed_ids() or V.schema_errors("consent-denial", dn) or dn["request_id"] != b["request_id"]:
            raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "denial failed verification")
        check_relay(b, b["denial_jws"], customers[cid]); customers[cid]["denied"] = True; return 204, None
    pca = peek(b["pca_jws"]); _, jwks = resolve_cm(urlparse(pca.get("iss", "")).hostname or "")
    verify_chain(b["pca_jws"], [b["event_jws"]], jwks)
    check_head(b, b["event_jws"]); check_relay(b, b["pca_jws"], customers[cid], artefact_id=pca["artefact_id"])
    c = customers[cid]; c["subject"], c["artefact"] = pca["principal"]["opaque_subject_token"], pca["artefact_id"]  # FLO-001
    c["granted"] = [p["purpose_code"] for p in pca["purposes"] if p["granted"]]
    c["holds"] = pca["retention"]["statutory_hold_categories"]; by_art[pca["artefact_id"]] = cid
    c["exp"] = pca["exp"]
    if pca["exp"] - now() <= 3600:   # EXP-002: stop at exp whether or not an EXPIRED event arrives. A real fiduciary checks exp on every use; the demo schedules it.
        threading.Timer(max(pca["exp"] - now(), 0), lambda: (c.setdefault("stopped_at", rfc3339()), c.__setitem__("ceased", True))).start()
    for pid, base in PROCS.items():  # out-of-band data transfer fiduciary -> processor (not via any CM)
        call("POST", base + "/store", {"subject_token": c["subject"], "data": {"email": c["email"], "phone": c["phone"]}})
    return 204, None

# ---- 6.1 - 6.4 ----------------------------------------------------------------------------------
def fan_out(er, pending_ids):
    acks = {}
    for pid in pending_ids:
        for attempt in range(RETRIES):
            try:
                st, out = call("POST", PROCS[pid] + "/erasure", {"erasure_request_id": er["erasure_request_id"], "artefact_id": er["artefact_id"],
                                                               "opaque_subject_token": er["opaque_subject_token"]})
                if st == 200:
                    ap = peek(out["ack_jws"]); r = V.Res()
                    V.check_jws(r, "ack", out["ack_jws"], jwks_for_iss(ap["iss"]), "dpdp-ack+jwt")
                    if not r.failed_ids() and not V.schema_errors("processor-ack", ap): acks[pid] = {"processor_id": pid, "status": "CONFIRMED", "ack_jws": out["ack_jws"]}; break
            except ConnectionError: pass
            time.sleep(BACKOFF * (2 ** attempt))
        else:
            acks[pid] = {"processor_id": pid, "status": "UNCONFIRMED"}
            escalations.append({"t": rfc3339(), "code": "ERR_PROCESSOR_UNREACHABLE", "processor": pid, "erasure_request_id": er["erasure_request_id"]})
    return acks

def issue_receipt(rid):
    e = erasures[rid]; er, c = e["er"], customers[e["cid"]]
    if e["chain"] and peek(e["chain"][-1])["erasure_status"] != "INCOMPLETE_PROCESSOR_UNCONFIRMED":
        raise ApiError(409, "ERR_EVENT_CHAIN_BROKEN", "erasure already finalised")  # RCP-003
    e["acks"].update(fan_out(er, [p for p in PROCS if e["acks"].get(p, {}).get("status") != "CONFIRMED"]))
    acks = [e["acks"][p] for p in PROCS]; unconf = any(x["status"] != "CONFIRMED" for x in acks)
    holds = [{"data_category": "TAX_GST_INVOICE", "legal_basis_code": "IN_CGST_ACT_2017_SEC_36", "retain_until": "2033-03-31"}] \
        if c["invoices"] and "TAX_GST_INVOICE" in c.get("holds", []) else []
    holds.append({"data_category": "TRAFFIC_LOGS", "legal_basis_code": "MIN_RETENTION_LOGS",   # RET-001: Rules 6(1)(e), 8(3): logs kept at least a year
                  "retain_until": (datetime.now(timezone.utc) + timedelta(days=366)).strftime("%Y-%m-%d")})
    for x in acks:   # RET-002: the receipt includes every hold a processor reported in its signed ack
        for h in (peek(x["ack_jws"]).get("retained_under_legal_hold") or []) if x["status"] == "CONFIRMED" else []:
            if h not in holds: holds.append(h)
    status = "INCOMPLETE_PROCESSOR_UNCONFIRMED" if unconf else ("PARTIAL_WITH_LEGAL_HOLD" if holds else "COMPLETED_FULL")
    rc = {"receipt_id": uid("ers"), "iss": f"https://{a.domain}", "receipt_seq": len(e["chain"]) + 1,
          "prev_receipt_sha256": sha(e["chain"][-1]) if e["chain"] else None, "erasure_request_id": rid, "artefact_id": er["artefact_id"], "trigger": er["trigger"],
          "erasure_status": status, "completed_at": rfc3339(), "purged_categories": e["purged"], "processor_acks": acks,
          "retained_under_legal_hold": holds, "processing_stopped_at": c["stopped_at"], "directive_received_at": e["directive_at"]}
    if c.get("wd_requested_at"): rc["withdrawal_requested_at"] = c["wd_requested_at"]   # WFD-004: both times
    if er["trigger"] == "EXPIRY":   # EXP-003: no directive exists; the receipt binds to CM-A's EXPIRED event
        rc.pop("directive_received_at"); rc["expired_event_sha256"] = sha(c["expired_event_jws"])
    rj = sg.sign(rc, "dpdp-receipt+jwt"); e["chain"].append(rj)
    entry, _ = resolve_cm(a.cm_domain)
    call("POST", entry["api_base_url"] + "/erasure/receipt", {"receipt_jws": rj})
    return status

def begin_erasure(cid, er):
    """Stop, purge and start the receipt (ERQ-001, EXP-003). `er` is CM-A's directive, or the fiduciary's own record of an erasure after expiry."""
    c = customers[cid]; received = rfc3339(); c.setdefault("stopped_at", received)   # WFD-001 / EXP-002: an earlier stop already set this
    c["ceased"] = True  # ERQ-001: stop processing immediately
    purged = [k for k in ("email", "phone", "loyalty", "id_ref", "name") if c.pop(k, None) is not None]
    cats = {"email": "EMAIL", "phone": "CONTACT_NUMBER", "loyalty": "LOYALTY_PROFILE", "id_ref": "GOVERNMENT_ID_REF"}
    erasures[er["erasure_request_id"]] = {"er": er, "cid": cid, "directive_at": received, "purged": sorted({cats[k] for k in purged if k in cats}), "acks": {}, "chain": []}
    threading.Thread(target=issue_receipt, args=(er["erasure_request_id"],), daemon=True).start()

down = [False]
@app.route("POST", "/admin/down")  # test hook: make the fiduciary refuse erasure directives, to exercise CM-B's failure statement (RLY-005)
def admin_down(b, q): down[0] = bool(b.get("down")); return 200, {"down": down[0]}

@app.route("POST", "/dpdp/v1/erasure/request")
def erasure(b, q):
    if down[0]: raise ApiError(502, "ERR_CM_NOT_REGISTERED", "fiduciary unavailable (demo test hook)")
    validate_body("erasure-request", b)
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c or c["subject"] != b["opaque_subject_token"]: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    check_head(b, b["withdrawn_event_jws"])
    ev = peek(b["withdrawn_event_jws"]); _, jwks = resolve_cm(urlparse(ev.get("iss", "")).hostname or "")
    r = V.Res(); V.check_jws(r, "event", b["withdrawn_event_jws"], jwks, "dpdp-event+jwt")
    if r.failed_ids(): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "withdrawal event failed verification")
    begin_erasure(cid, b)
    return 202, {"status": "ACCEPTED"}

@app.route("POST", "/dpdp/v1/consent/event")
def lifecycle_event(b, q):
    """EXP-001: an EXPIRED event from CM-A via CM-B. The fiduciary has already stopped at exp (EXP-002); policy here is to erase (EXP-003)."""
    validate_body("event-delivery", b)
    ev = peek(b["event_jws"]); cid = by_art.get(ev.get("artefact_id")); c = customers.get(cid)
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    _, jwks = resolve_cm(urlparse(ev.get("iss", "")).hostname or "")
    r = V.Res(); V.check_jws(r, "event", b["event_jws"], jwks, "dpdp-event+jwt")
    if r.failed_ids() or V.schema_errors("consent-event", ev) or ev["type"] != "EXPIRED" or ev["iat"] < c["exp"] - 300:
        raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "EXPIRED event failed verification")
    check_head(b, b["event_jws"])
    aj = b.get("relay_attestation_jws")
    if not aj: raise ApiError(400, "ERR_INVALID_REQUEST", "event delivered without CM-B's relay attestation (RLY-004)")
    at = peek(aj); ra = V.Res(); V.check_jws(ra, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
    if ra.failed_ids() or V.schema_errors("relay-attestation", at) or urlparse(at["iss"]).hostname != a.cm_domain or at["hop"] != "LIFECYCLE_EVENT" \
            or at["outcome"] != "DISPATCHED" or at["relayed_sha256"] != sha(b["event_jws"]) or at["artefact_id"] != ev["artefact_id"]:
        raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-002)")
    c.setdefault("relay_attestations", []).append(aj); c["expired_event_jws"] = b["event_jws"]
    c.setdefault("stopped_at", rfc3339()); c["ceased"] = True
    begin_erasure(cid, {"erasure_request_id": uid("ers_req"), "artefact_id": ev["artefact_id"], "opaque_subject_token": c["subject"], "trigger": "EXPIRY"})
    return 204, None

@app.route("POST", "/ops/withdraw")   # the fiduciary's own portal: the principal withdraws here (Rule 14), not at her CM
def portal_withdraw(b, q):
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c or c.get("ceased"): raise ApiError(404, "ERR_INVALID_REQUEST", "no live consent for this artefact")
    purposes = b.get("purposes") or c["granted"]
    t = rfc3339(); c["ceased"] = True; c["stopped_at"] = t; c["wd_requested_at"] = t   # WFD-001: stop first, at once, without waiting for CM-A
    req = {"request_id": uid("wdr"), "iss": f"https://{a.domain}", "fiduciary_id": a.fid, "artefact_id": b["artefact_id"], "opaque_subject_token": c["subject"],
           "withdrawn_purposes": purposes, "requested_at": t, "initiated_via": "FIDUCIARY_PORTAL", "iat": now()}
    wj = sg.sign(req, "dpdp-withdrawal+jwt"); c["withdrawal_request_jws"] = wj   # WFD-002: a request, never a consent event
    entry, _ = resolve_cm(a.cm_domain)
    try: st, out = call("POST", entry["api_base_url"] + "/withdrawal/request", {"withdrawal_request_jws": wj})
    except ConnectionError: st, out = 502, {}
    aj = (out or {}).get("relay_attestation_jws"); failed = st == 502
    if aj:
        at = peek(aj); r = V.Res(); V.check_jws(r, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
        if r.failed_ids() or V.schema_errors("relay-attestation", at) or at["hop"] != "WITHDRAWAL_REQUEST" or at["relayed_sha256"] != sha(wj) or at["request_id"] != req["request_id"]:
            raise ApiError(502, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-003)")
        c.setdefault("relay_attestations", []).append(aj)
    if failed:   # WFD-005: stays stopped; the failure is on record and escalated
        escalations.append({"code": "WFD-005", "artefact_id": b["artefact_id"], "note": "withdrawal request could not reach CM-A"})
    return 202, {"request_id": req["request_id"], "status": "ESCALATED" if failed else "PENDING"}

@app.route("POST", "/ops/retry-erasure")
def retry(b, q):
    if b["erasure_request_id"] not in erasures: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown")
    return 200, {"erasure_status": issue_receipt(b["erasure_request_id"])}

@app.route("GET", "/ops/config")
def _(b, q): return 200, {"cm_domains": [a.cm_domain], "processors": sorted(PROCS)}

@app.route("GET", "/ops/state")
def _(b, q): return 200, {"customers": customers, "escalations": escalations,
                          "receipts": {k: v["chain"] for k, v in erasures.items()}}

app.serve()
