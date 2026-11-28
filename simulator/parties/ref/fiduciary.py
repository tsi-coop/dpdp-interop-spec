# SPDX-License-Identifier: Apache-2.0
"""Illustrative Data Fiduciary (Deccan Grand Hotels). Holds the actual personal data; talks protocol via its CM (CM-B)."""
import hashlib, threading, time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from common import *  # noqa
from common import (App, Signer, ApiError, call, pack_call, resolve_cm, jwks_for_iss, validate_body, verify_chain, peek, now, rfc3339,
                    uid, sha, main_args, V)

a = main_args([("--domain", {"required": True}), ("--fid", {"required": True}), ("--name", {"required": True}),
               ("--cm-domain", {"required": True}), ("--cm-id", {"required": True}),
               ("--processor", {"action": "append", "default": [], "help": "id=https://host"}),
               ("--pull-processor", {"action": "append", "default": [], "help": "processor id served by a pull queue (FAN-006) instead of push"})])
sg, app = Signer("fiduciary"), App("fiduciary", a.port)
app.extensions = a.extension
PROCS = dict(p.split("=", 1) for p in a.processor)
NOTICE_DOC = {"notice_id": "ntc_checkin_v2_en", "language": "en", "withdrawal_url": f"https://{a.domain}/privacy/withdraw",   # NTC-001: the link is the fiduciary's own
              "rights_url": f"https://{a.domain}/privacy/rights", "complaint_url": f"https://{a.domain}/privacy/complaint",   # RGT-008
              "languages": ["en", "hi"], "contact_url": f"https://{a.domain}/privacy/contact",   # NTC-001: other languages, and where to reach the officer (Act s.5(3), s.6(3))
              "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"}
NOTICE = {"notice_id": NOTICE_DOC["notice_id"], "notice_sha256": hashlib.sha256(V.jcs(NOTICE_DOC)).hexdigest(), "document": NOTICE_DOC}
HOLD_TABLE = {"TAX_GST_INVOICE": ("IN_CGST_ACT_2017_SEC_36", "2033-03-31"), "KYC_RECORDS": ("IN_PMLA_2002_SEC_12", "2033-03-31"), "LOAN_ACCOUNT_BOOKS": ("IN_IT_ACT_1961_SEC_44AA", "2033-03-31"),   # spec 08 ENU-001, illustrative
              "CLINICAL_RECORD": ("ILLUSTRATIVE_CLINICAL_RECORD_RETENTION", "2036-03-31"), "ACADEMIC_RECORD": ("ILLUSTRATIVE_ACADEMIC_RECORD_RETENTION", "2036-03-31")}   # placeholders: no statute is asserted for these two
DEFAULT_PURPOSES = [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "required": True},
                    {"purpose_code": "LOYALTY_MARKETING", "description": "Promotional offers and loyalty program updates", "data_categories": ["EMAIL", "CONTACT_NUMBER"], "required": False}]
def notice_for(profile):
    """The hotel's notice by default; a simulator industry profile may name another text. The link is always the fiduciary's own (NTC-001)."""
    doc = dict(NOTICE_DOC)
    if profile and profile.get("notice_text"): doc.update(text=profile["notice_text"], notice_id=profile.get("notice_id", doc["notice_id"]))
    return {"notice_id": doc["notice_id"], "notice_sha256": hashlib.sha256(V.jcs(doc)).hexdigest(), "document": doc}
DEFAULT_ACTIVITIES = [{"code": "CHECKIN_VERIFICATION", "label": "Verify ID and allocate a room", "purpose_code": "HOSPITALITY_CHECKIN_KYC", "processor": "crm"},
                      {"code": "PROMOTIONAL_SMS", "label": "Send a promotional SMS", "purpose_code": "LOYALTY_MARKETING", "processor": "sms"}]
customers, by_req, by_art, erasures, escalations = {}, {}, {}, {}, []
shares = {}   # fiduciary-sharing/1, as source: artefact_id -> {"pca": payload, "attestations": [...]}
RETRIES, BACKOFF = 3, 0.2
PULL_WAIT = 6.0; queue, pull_acks = {}, {}   # pull mode (FAN-006/007): pending items per processor, accepted acknowledgements

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

# ---- front desk: starts a consent request via our CM (CM-B). PII stays here. ---------------------
@app.route("POST", "/ops/checkin")
def checkin(b, q):
    rid = uid("req")
    if b.get("renews"):   # lifecycle/1: the same customer, a renewal request
        cid = by_art.get(b["renews"])
        if not cid: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact to renew")
    else:
        cid = uid("cust")
        customers[cid] = {"name": b["name"], "email": b["email"], "phone": b["phone"], "id_ref": b["id_ref"], "loyalty": True,
                          "invoices": [{"no": "INV-1001", "amount": 8400}], "ceased": False, "subject": None, "artefact": None}
        customers[cid]["activities"] = (b.get("profile") or {}).get("activities", DEFAULT_ACTIVITIES)   # what this fiduciary does with the data, each under one purpose
        if (b.get("profile") or {}).get("records") is not None:
            customers[cid]["records"] = b["profile"]["records"]
            if "TAX_GST_INVOICE" not in b["profile"]["records"]: customers[cid]["invoices"] = []   # a hospital or school holds no hotel invoice   # which statutory-hold categories this customer's records fall under
    by_req[rid] = cid; prof = b.get("profile") or {}
    req = {"request_id": rid, "handle": b["handle"],
           "data_fiduciary": {"fiduciary_id": a.fid, "name": a.name, "intermediary_cm_id": a.cm_id},
           "notice": notice_for(prof), "retention": prof.get("retention", {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]}),
           "purposes": prof.get("purposes", DEFAULT_PURPOSES),
           "callback_url": f"https://{a.domain}/dpdp/v1/consent/artefact"}
    entry, _ = resolve_cm(a.cm_domain)
    if b.get("share"): req["share"] = b["share"]; st, out = pack_call(entry, "fiduciary-sharing/1", "/consent/request", req)   # SHR-001: a pack message
    elif b.get("renews"): req["renews"] = b["renews"]; st, out = pack_call(entry, "lifecycle/1", "/consent/request", req)   # EXT-001, EXT-002
    else: st, out = call("POST", entry["api_base_url"] + "/consent/request", req)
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
    aid_ = q.get("artefact_id", [""])[0]
    if aid_ in shares: return 200, {"relay_attestations": shares[aid_]["attestations"], "withdrawal_request_jws": None}
    c = customers.get(by_art.get(aid_))
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    return 200, {"relay_attestations": c.get("relay_attestations", []), "withdrawal_request_jws": c.get("withdrawal_request_jws")}

# ---- 5.2 artefact arrives ---------------------------------------------------------------------
def note_sent(holder, recipient, purpose, cats):
    """RGT-005: remember who got data under which purpose, so the access listing (Act s.11(1)(b)) comes from what was actually sent."""
    e = holder.setdefault("sent", {}).setdefault(recipient, {"purposes": [], "cats": []})
    if purpose not in e["purposes"]: e["purposes"].append(purpose)
    e["cats"] = sorted(set(e["cats"]) | set(cats))

def purpose_categories(pca, purpose): return next((x["data_categories"] for x in (pca or {}).get("purposes", []) if x["purpose_code"] == purpose), [])

@app.route("POST", "/dpdp/v1/consent/artefact")
def artefact(b, q):
    validate_body("artefact-delivery", b)
    if "share_source_fiduciary_id" in b:   # fiduciary-sharing/1 (SHR-001): this fiduciary is the SOURCE named in a shared consent
        pca = peek(b["pca_jws"]); _, jwks = resolve_cm(urlparse(pca.get("iss", "")).hostname or ""); verify_chain(b["pca_jws"], [b["event_jws"]], jwks)
        if (pca.get("share") or {}).get("source", {}).get("fiduciary_id") != a.fid: raise ApiError(403, "ERR_INVALID_REQUEST", "this fiduciary is not the source named in the artefact")
        aj = b.get("relay_attestation_jws")
        if not aj: raise ApiError(400, "ERR_INVALID_REQUEST", "decision delivered without CM-B's relay attestation (RLY-004)")
        at = peek(aj); r = V.Res(); V.check_jws(r, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
        if r.failed_ids() or V.schema_errors("relay-attestation", at) or urlparse(at["iss"]).hostname != a.cm_domain or at["hop"] != "CONSENT_DELIVERY" or at["relayed_sha256"] != sha(b["pca_jws"]) or at.get("artefact_id") != pca["artefact_id"]:
            raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-002)")
        shares[pca["artefact_id"]] = {"pca": pca, "attestations": [aj]}; return 204, None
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
    c["exp"] = pca["exp"]; c["pca_payload"] = pca
    if pca["exp"] - now() <= 3600:   # EXP-002: stop at exp whether or not an EXPIRED event arrives. A real fiduciary checks exp on every use; the demo schedules it.
        threading.Timer(max(pca["exp"] - now(), 0), lambda: (c.setdefault("stopped_at", rfc3339()), c.__setitem__("ceased", True))).start()
    for pid, base in PROCS.items():  # out-of-band data transfer fiduciary -> processor (not via any CM)
        call("POST", base + "/store", {"dpdp_ref": {"basis": {"type": "CONSENT", "artefact_id": pca["artefact_id"]}, "subject_ref": {"scheme": "CM_TOKEN", "id": c["subject"]},   # DL-003
                                                      "purpose_code": c["granted"][0]}, "data": {"email": c["email"], "phone": c["phone"]}})
        note_sent(c, pid, c["granted"][0], purpose_categories(pca, c["granted"][0]))
    return 204, None

# ---- 6.1 - 6.4 ----------------------------------------------------------------------------------
def fan_out(er, pending_ids):
    acks = {}
    for pid in pending_ids:
        if pid in a.pull_processor:   # FAN-006: queue the directive and wait for the processor's acknowledgement (FAN-007); how long to wait is ours to choose
            rid = er["erasure_request_id"]; queue.setdefault(pid, {}).setdefault(rid, {"erasure_request_id": rid, "artefact_id": er["artefact_id"], "opaque_subject_token": er["opaque_subject_token"]})
            for _ in range(int(PULL_WAIT / 0.2)):
                if (rid, pid) in pull_acks: break
                time.sleep(0.2)
            if (rid, pid) in pull_acks: acks[pid] = {"processor_id": pid, "status": "CONFIRMED", "ack_jws": pull_acks[(rid, pid)]}
            else:
                acks[pid] = {"processor_id": pid, "status": "UNCONFIRMED"}
                escalations.append({"t": rfc3339(), "code": "ERR_PROCESSOR_UNREACHABLE", "processor": pid, "erasure_request_id": rid})
            continue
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
    records = c.get("records", ["TAX_GST_INVOICE"] if c["invoices"] else [])   # categories this customer's records fall under
    holds = [{"data_category": k, "legal_basis_code": HOLD_TABLE[k][0], "retain_until": HOLD_TABLE[k][1]} for k in c.get("holds", []) if k in records and k in HOLD_TABLE]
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
    if er.get("direct"):   # LBS-003: no directive and no CM; the receipt binds to the fiduciary's own event
        rc.pop("directive_received_at"); rc["withdrawn_event_sha256"] = sha(c["direct"]["events"][-1])
    if er["trigger"] == "PURPOSE_SERVED":   # LCY-005: raised by the fiduciary, no directive
        rc.pop("directive_received_at"); rc["served_purposes"] = er["served_purposes"]
        if er.get("inactivity_code"): rc["inactivity_code"] = er["inactivity_code"]
    if er["trigger"] == "EXPIRY":   # EXP-003: no directive exists; the receipt binds to CM-A's EXPIRED event
        rc.pop("directive_received_at"); rc["expired_event_sha256"] = sha(c["expired_event_jws"])
    rj = sg.sign(rc, "dpdp-receipt+jwt"); e["chain"].append(rj)
    if er.get("direct"): return status   # LBS-003: a direct consent has no Consent Manager to send the receipt to
    entry, _ = resolve_cm(a.cm_domain)
    if er["trigger"] == "PURPOSE_SERVED": pack_call(entry, "lifecycle/1", "/erasure/receipt", {"receipt_jws": rj})   # EXT-001, EXT-002
    else: call("POST", entry["api_base_url"] + "/erasure/receipt", {"receipt_jws": rj})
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

@app.route("POST", "/ops/direct-consent")   # extension pack lawful-basis/1 (LBS-001): consent obtained without any Consent Manager
def direct_consent(b, q):
    t = now(); aid = "pca_" + str(uuid.uuid4()); sub = "sub_" + uuid.uuid4().hex[:16]; cid = uid("cust"); prof = b.get("profile") or {}
    dpurposes = [dict({k: v for k, v in x.items() if k != "required"}, lawful_basis="CONSENT", granted=True) for x in prof["purposes"][:1]] if prof.get("purposes") else \
        [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "lawful_basis": "CONSENT", "granted": True}]
    art = {"pca_version": "1.0", "artefact_id": aid, "supersedes": None, "iss": f"https://{a.domain}", "jti": str(uuid.uuid4()), "iat": t, "nbf": t, "exp": t + 180 * 86400, "issuer_role": "DF",
           "principal": {"opaque_subject_token": sub}, "data_fiduciary": {"fiduciary_id": a.fid, "name": a.name},
           "notice": {"notice_id": notice_for(prof)["notice_id"], "language": NOTICE_DOC["language"], "notice_sha256": notice_for(prof)["notice_sha256"], "withdrawal_url": NOTICE_DOC["withdrawal_url"],
                      **{k_: NOTICE_DOC[k_] for k_ in ("languages", "contact_url")}},
           "purposes": dpurposes,
           "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": []}}
    if V.schema_errors("direct-consent-payload", art): raise ApiError(500, "ERR_INVALID_REQUEST", "internal: direct consent artefact invalid")
    dj = sg.sign(art, "dpdp-direct+jwt")
    ev = {"event_id": uid("evt"), "artefact_id": aid, "type": "GRANTED", "seq": 1, "prev_event_sha256": None, "pca_sha256": sha(dj), "iss": art["iss"], "iat": t, "details": {}}
    customers[cid] = {"name": b["name"], "email": b["email"], "phone": b["phone"], "invoices": [], "ceased": False, "subject": sub, "artefact": aid, "granted": [dpurposes[0]["purpose_code"]],
                      "holds": [], "exp": art["exp"], "direct": {"jws": dj, "events": [sg.sign(ev, "dpdp-event+jwt")]}}
    by_art[aid] = cid
    for pid, base in PROCS.items():   # LBS-004: the basis is the direct artefact, the subject scheme is FID_ID
        call("POST", base + "/store", {"dpdp_ref": {"basis": {"type": "CONSENT", "artefact_id": aid}, "subject_ref": {"scheme": "FID_ID", "id": sub}, "purpose_code": dpurposes[0]["purpose_code"]},
                                       "data": {"email": b["email"], "phone": b["phone"]}})
    return 200, {"artefact_id": aid}

@app.route("POST", "/ops/direct-withdraw")
def direct_withdraw(b, q):
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c or "direct" not in c or c.get("ceased"): raise ApiError(404, "ERR_INVALID_REQUEST", "no live direct consent for this artefact")
    t = now(); c["ceased"] = True; c["stopped_at"] = rfc3339()   # WFD-001, LBS-003
    last = c["direct"]["events"][-1]
    ev = {"event_id": uid("evt"), "artefact_id": b["artefact_id"], "type": "WITHDRAWN", "seq": len(c["direct"]["events"]) + 1, "prev_event_sha256": sha(last),
          "pca_sha256": sha(c["direct"]["jws"]), "iss": f"https://{a.domain}", "iat": t, "details": {"withdrawn_purposes": c["granted"]}}
    c["direct"]["events"].append(sg.sign(ev, "dpdp-event+jwt"))   # LBS-002: the fiduciary signs its own events
    begin_erasure(cid, {"erasure_request_id": uid("ers_req"), "artefact_id": b["artefact_id"], "opaque_subject_token": c["subject"], "trigger": "WITHDRAWAL", "direct": True})
    return 202, {"status": "ACCEPTED"}

@app.route("GET", "/ops/direct-bundle")
def direct_bundle(b, q):
    cid = by_art.get(q.get("artefact_id", [""])[0]); c = customers.get(cid)
    if not c or "direct" not in c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown direct consent")
    chain = next((v["chain"] for v in erasures.values() if v["cid"] == cid), [])
    return 200, {"direct_consent_jws": c["direct"]["jws"], "events": c["direct"]["events"], "receipts": chain}

@app.route("GET", "/ops/access-listing")   # RGT-005 (Act s.11(1)(b)): a signed list of everyone this fiduciary gave data to under the artefact
def access_listing(b, q):
    aid = q.get("artefact_id", [""])[0]; c = customers.get(by_art.get(aid)); sh = shares.get(aid)
    if not c and not sh: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    entry = lambda k, v: {k: v[0], "purposes": sorted(v[1]["purposes"]), "data_categories": sorted(v[1]["cats"])}
    listing = {"iss": f"https://{a.domain}", "artefact_id": aid, "as_of": rfc3339(), "iat": now(),
               "processors": [entry("processor_id", x) for x in sorted((c or {}).get("sent", {}).items())],
               "fiduciaries": [entry("fiduciary_id", x) for x in sorted((sh or {}).get("sent", {}).items())]}
    return 200, {"listing_jws": sg.sign(listing, "dpdp-access+jwt")}

@app.route("POST", "/ops/purpose-served")   # lifecycle/1 (LCY-005): the fiduciary erases because a purpose is served or the principal is inactive
def purpose_served(b, q):
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c or c.get("ceased"): raise ApiError(404, "ERR_INVALID_REQUEST", "no live consent for this artefact")
    er = {"erasure_request_id": uid("ers_req"), "artefact_id": b["artefact_id"], "opaque_subject_token": c["subject"], "trigger": "PURPOSE_SERVED",
          "served_purposes": b.get("purposes") or c["granted"]}
    if b.get("inactivity_code"): er["inactivity_code"] = b["inactivity_code"]
    begin_erasure(cid, er)
    return 202, {"status": "ACCEPTED"}

rights = {}   # record_id -> {"cid": ..., "chain": [jws]}

def send_rights(c, rec):
    """Sign a rights record status and send it through CM-B (RGT-001, RGT-003), keeping CM-B's attestation or failure statement (RLY-004, RLY-005)."""
    rj = sg.sign(rec, "dpdp-rights+jwt"); entry, _ = resolve_cm(a.cm_domain)
    try: st, out = pack_call(entry, "rights-grievance/1", "/rights/record", {"rights_record_jws": rj})
    except ConnectionError: st, out = 502, {}
    aj = (out or {}).get("relay_attestation_jws")
    if aj:
        at = peek(aj); r = V.Res(); V.check_jws(r, "relay", aj, jwks_for_iss(at.get("iss", "")), "dpdp-relay+jwt")
        if r.failed_ids() or V.schema_errors("relay-attestation", at) or at["hop"] != "RIGHTS_RECORD" or at["relayed_sha256"] != sha(rj) or at["record_id"] != rec["record_id"]:
            raise ApiError(502, "ERR_INVALID_JWS_SIGNATURE", "relay attestation failed verification (RLY-003)")
        c.setdefault("relay_attestations", []).append(aj)
    if st >= 300: escalations.append({"code": "RGT-003", "record_id": rec["record_id"], "note": "CM-A did not record the status"}); return rj, "ESCALATED"
    return rj, "RECORDED"

def next_status(cid, c, b):
    rid = b.get("record_id") or "rgt_" + str(uuid.uuid4()); first = rid not in rights
    chain = rights.setdefault(rid, {"cid": cid, "chain": []})["chain"]; prev = peek(chain[-1]) if chain else None
    rec = {"record_id": rid, "iss": f"https://{a.domain}", "type": b["type"] if first else prev["type"], "artefact_id": b["artefact_id"],
           "subject_ref": {"scheme": "CM_TOKEN", "id": c["subject"]}, "category_code": b["category_code"] if first else prev["category_code"],
           "received_at": rfc3339() if first else prev["received_at"], "status": "RECEIVED" if first else b["status"],
           "seq": len(chain) + 1, "prev_record_sha256": sha(chain[-1]) if chain else None, "iat": now()}
    if rec["status"] == "REJECTED": rec["reason_code"] = b.get("reason_code", "OUT_OF_SCOPE")
    return rid, rec

@app.route("POST", "/ops/rights-record")   # extension pack rights-grievance/1: a principal's request or complaint at the fiduciary
def ops_rights(b, q):
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    rid, rec = next_status(cid, c, b)
    rj, outcome = send_rights(c, rec)
    if outcome == "RECORDED": rights[rid]["chain"].append(rj)
    return 200, {"record_id": rid, "status": rec["status"], "outcome": outcome}

@app.route("POST", "/ops/correct")   # RGT-004: correction on the data leg; the CM sees only a CORRECTION rights record
def ops_correct(b, q):
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    rid, rec = next_status(cid, c, {"artefact_id": b["artefact_id"], "type": "CORRECTION", "category_code": "DATA_ACCURACY"})
    rj, outcome = send_rights(c, rec)
    if outcome == "RECORDED": rights[rid]["chain"].append(rj)
    creq = {"correction_request_id": "cor_" + str(uuid.uuid4()), "fields": b["fields"],
            "dpdp_ref": {"basis": {"type": "CONSENT", "artefact_id": b["artefact_id"]}, "subject_ref": {"scheme": "CM_TOKEN", "id": c["subject"]}, "purpose_code": c["granted"][0]}}
    acks = {}
    for pid, base in PROCS.items():
        st, out = call("POST", base + "/correction", creq, ext="rights-grievance/1")
        if st == 200:
            ap = peek(out["ack_jws"]); r = V.Res(); V.check_jws(r, "ack", out["ack_jws"], jwks_for_iss(ap["iss"]), "dpdp-correction-ack+jwt")
            ok = not r.failed_ids() and not V.schema_errors("correction-ack", ap) and ap["correction_request_id"] == creq["correction_request_id"] and ap["artefact_id"] == b["artefact_id"]
            acks[pid] = "CONFIRMED" if ok else "INVALID"
        else: acks[pid] = out.get("error", "ERROR") if isinstance(out, dict) else "ERROR"
    if all(v_ == "CONFIRMED" for v_ in acks.values()) or any(v_ == "CONFIRMED" for v_ in acks.values()):
        rec2 = dict(rec, seq=2, status="COMPLETED", prev_record_sha256=sha(rights[rid]["chain"][-1]), iat=now())
        rj2, out2 = send_rights(c, rec2)
        if out2 == "RECORDED": rights[rid]["chain"].append(rj2)
    return 200, {"record_id": rid, "acks": acks}

@app.route("POST", "/dpdp/v1/data")   # fiduciary-sharing/1 (SHR-002): the transferee's end of a fiduciary-to-fiduciary data message
def share_data(b, q):
    import peer
    ref = (b or {}).get("dpdp_ref"); c = customers.get(by_art.get(((ref or {}).get("basis") or {}).get("artefact_id")))
    if not c or "pca_payload" not in c: raise ApiError(400, "ERR_BASIS_MISSING", "no basis reference for an artefact this fiduciary holds")
    case = {"pca": c["pca_payload"], "sender": b.get("sender_fiduciary_id"), "receiver": a.fid, "state": "WITHDRAWN" if c.get("ceased") else "LIVE", "message": {"dpdp_ref": ref}}
    if peer.reference_share_message(case) != "ACCEPTED": raise ApiError(400, "ERR_INVALID_REQUEST", "not sent by the source, or not under a live share artefact for a granted purpose (SHR-002)")
    c.setdefault("shared_data", []).append(b["data"]); return 200, {"stored": True}

@app.route("POST", "/ops/share-send")   # SHR-002, SHR-005: as source, send data to the transferee and tell CM-A
def share_send(b, q):
    sh = shares.get(b["artefact_id"])
    if not sh: raise ApiError(404, "ERR_INVALID_REQUEST", "no shared consent names this fiduciary as source")
    pca = sh["pca"]; granted = [x for x in pca["purposes"] if x["granted"]]
    ref = {"basis": {"type": "CONSENT", "artefact_id": pca["artefact_id"]}, "subject_ref": {"scheme": "CM_TOKEN", "id": pca["principal"]["opaque_subject_token"]}, "purpose_code": granted[0]["purpose_code"]}
    st, out = call("POST", b["transferee_base"] + "/data", {"sender_fiduciary_id": a.fid, "dpdp_ref": ref, "data": b["data"]})
    if st >= 300: return st, out
    note_sent(sh, pca["data_fiduciary"]["fiduciary_id"], granted[0]["purpose_code"], sorted({c_ for x in granted for c_ in x["data_categories"]}))   # RGT-005: the transferee is a recipient
    t = now(); sn = {"notice_id": "shn_" + str(uuid.uuid4()), "iss": f"https://{a.domain}", "artefact_id": pca["artefact_id"], "source_fiduciary_id": a.fid,
                     "transferee_fiduciary_id": pca["data_fiduciary"]["fiduciary_id"], "data_categories": sorted({c_ for x in granted for c_ in x["data_categories"]}), "shared_at": rfc3339(), "iat": t}
    sj = sg.sign(sn, "dpdp-share-notice+jwt"); entry, _ = resolve_cm(a.cm_domain)
    st2, out2 = pack_call(entry, "fiduciary-sharing/1", "/share/notice", {"share_notice_jws": sj}); aj = (out2 or {}).get("relay_attestation_jws")
    if aj: sh["attestations"].append(aj)
    return 200, {"sent": True, "notice": "RECORDED" if st2 < 300 else "ESCALATED"}

@app.route("POST", "/ops/withdraw")   # the fiduciary's own portal: the principal withdraws here (Rule 14), not at her CM
def portal_withdraw(b, q):
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c or c.get("ceased"): raise ApiError(404, "ERR_INVALID_REQUEST", "no live consent for this artefact")
    purposes = b.get("purposes") or c["granted"]
    t = rfc3339(); c["ceased"] = True; c["stopped_at"] = t; c["wd_requested_at"] = t   # WFD-001: stop without delay and without waiting for CM-A (the reference stops first, then asks)
    req = {"request_id": uid("wdr"), "iss": f"https://{a.domain}", "fiduciary_id": a.fid, "artefact_id": b["artefact_id"], "opaque_subject_token": c["subject"],
           "withdrawn_purposes": purposes, "requested_at": t, "initiated_via": "FIDUCIARY_PORTAL", "iat": now()}
    if b.get("acted_by"): req["acted_by"] = b["acted_by"]   # REP-001: a nominee or guardian acted
    wj = sg.sign(req, "dpdp-withdrawal+jwt"); c["withdrawal_request_jws"] = wj   # WFD-002: a request, never a consent event
    entry, _ = resolve_cm(a.cm_domain)
    try:
        if "acted_by" in req: st, out = pack_call(entry, "representation/1", "/withdrawal/request", {"withdrawal_request_jws": wj})   # EXT-001, EXT-002
        else: st, out = call("POST", entry["api_base_url"] + "/withdrawal/request", {"withdrawal_request_jws": wj})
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

@app.route("GET", "/processor/erasure/pending")   # FAN-006, FAN-008. The demo names the processor in the query; a real queue authenticates it (mutual TLS)
def pending(b, q):
    pid = q.get("processor_id", [""])[0]
    if pid not in a.pull_processor: raise ApiError(403, "ERR_CM_NOT_REGISTERED", "not a pull-mode processor of this fiduciary")
    items = list(queue.get(pid, {}).values())[:int(q.get("limit", ["100"])[0])]
    return 200, {"items": items}

@app.route("POST", "/processor/erasure/ack")   # FAN-007: verify, match to a queued item for that processor, then list it in the receipt
def pull_ack(b, q):
    ap = peek(b["ack_jws"]); r = V.Res(); V.check_jws(r, "ack", b["ack_jws"], jwks_for_iss(ap.get("iss", "")), "dpdp-ack+jwt")
    if r.failed_ids() or V.schema_errors("processor-ack", ap): raise ApiError(400, "ERR_INVALID_JWS_SIGNATURE", "the acknowledgement does not verify")
    pid, rid = ap["processor_id"], ap["erasure_request_id"]
    if rid not in queue.get(pid, {}): raise ApiError(404, "ERR_INVALID_REQUEST", "no queued item for this processor and request")
    pull_acks[(rid, pid)] = b["ack_jws"]; queue[pid].pop(rid); return 200, {"accepted": True}

def activity_state(c, act):
    """Whether the fiduciary may run this activity right now, judged only from the consent artefact it holds (not from anything the principal said to anyone else)."""
    if c.get("artefact") is None and c.get("subject") is None: return False, "no consent artefact has arrived"
    if c.get("ceased"): return False, "processing has stopped: the consent was withdrawn or has expired"
    if act["purpose_code"] not in c.get("granted", []): return False, f"the principal did not grant {act['purpose_code']}"
    if c.get("exp") and now() >= c["exp"]: return False, "the consent has expired"
    return True, "the purpose is granted and the consent is live"

@app.route("GET", "/ops/activities")   # simulator: what the fiduciary can do under this consent, and what it did
def activities(b, q):
    c = customers.get(by_art.get(q.get("artefact_id", [""])[0]))
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    return 200, {"activities": [dict(x, **dict(zip(("permitted", "reason"), activity_state(c, x)))) for x in c.get("activities", [])], "log": c.get("activity_log", [])}

@app.route("POST", "/ops/activity")   # simulator: the fiduciary tries one activity. It checks the consent it holds, then (if allowed) sends data on the data leg under that purpose
def run_activity(b, q):
    c = customers.get(by_art.get(b["artefact_id"]))
    if not c: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    act = next((x for x in c.get("activities", []) if x["code"] == b["activity"]), None)
    if not act: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown activity")
    ok, why = activity_state(c, act); entry = {"t": rfc3339(), "activity": act["code"], "purpose": act["purpose_code"], "outcome": "ALLOWED" if ok else "BLOCKED", "reason": why}
    if ok:
        pid = f"proc_{act['processor']}_01"
        st, out = call("POST", PROCS[pid] + "/store", {"dpdp_ref": {"basis": {"type": "CONSENT", "artefact_id": b["artefact_id"]}, "subject_ref": {"scheme": "CM_TOKEN", "id": c["subject"]},
                                                                  "purpose_code": act["purpose_code"]}, "data": {"activity": act["code"]}})
        if st >= 300: entry.update(outcome="REFUSED_BY_PROCESSOR", reason=(out or {}).get("message", "the processor refused"))
        else:
            entry["reason"] += f"; data sent to {pid} under {act['purpose_code']}"; note_sent(c, pid, act["purpose_code"], purpose_categories(c.get("pca_payload"), act["purpose_code"]))
    c.setdefault("activity_log", []).append(entry); return 200, entry

@app.route("POST", "/ops/retry-erasure")
def retry(b, q):
    if b["erasure_request_id"] not in erasures: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown")
    return 200, {"erasure_status": issue_receipt(b["erasure_request_id"])}

def party_state():
    """Simulator: what this fiduciary holds. It holds the personal data (it is the one party that may) and copies of the consent artefacts."""
    return {"role": "Data Fiduciary", "fiduciary_id": a.fid, "name": a.name, "extensions": app.extensions,
            "holds": {"personal_data (customers)": [{k: v for k, v in c.items() if k in ("name", "email", "phone", "id_ref", "loyalty", "invoices", "shared_data", "denied")} for c in customers.values()],
                      "consent_artefacts (copies)": [{"artefact_id": c.get("artefact"), "subject_token": c.get("subject"), "granted purposes": c.get("granted"), "processing_ceased": c.get("ceased"),
                                                      "stopped_at": c.get("stopped_at")} for c in customers.values() if c.get("artefact")],
                      "erasure_receipts": {k[-6:]: len(v["chain"]) for k, v in erasures.items()},
                      "relay_attestations_held": sum(len(c.get("relay_attestations", [])) for c in customers.values()) + sum(len(x["attestations"]) for x in shares.values()),
                      "rights_records": {k[-6:]: len(v["chain"]) for k, v in rights.items()}, "shared_consents_as_source": list(shares), "escalations": escalations},
            "never_holds": ["the consent handle beyond what the CM channel delivered"]}
app.state_fn = party_state

@app.route("GET", "/ops/config")
def _(b, q): return 200, {"cm_domains": [a.cm_domain], "processors": sorted(PROCS)}

@app.route("GET", "/ops/state")
def _(b, q): return 200, {"customers": customers, "escalations": escalations,
                          "receipts": {k: v["chain"] for k, v in erasures.items()}}

app.serve()
