"""Illustrative Data Fiduciary (Deccan Grand Hotels). Holds the actual personal data; talks protocol via its CM (CM-B)."""
import hashlib, threading, time
from urllib.parse import urlparse
from common import *  # noqa
from common import (App, Signer, ApiError, call, resolve_cm, jwks_for_iss, validate_body, verify_chain, peek, now, rfc3339,
                    uid, sha, main_args, V)

a = main_args([("--domain", {"required": True}), ("--fid", {"required": True}), ("--name", {"required": True}),
               ("--cm-domain", {"required": True}), ("--cm-id", {"required": True}),
               ("--processor", {"action": "append", "default": [], "help": "id=https://host"})])
sg, app = Signer("fiduciary"), App("fiduciary", a.port)
PROCS = dict(p.split("=", 1) for p in a.processor)
NOTICE_TEXT = "Deccan Grand Hotels check-in privacy notice v2 (en)"
NOTICE = {"notice_id": "ntc_checkin_v2_en", "notice_sha256": hashlib.sha256(NOTICE_TEXT.encode()).hexdigest()}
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
        customers[cid]["denied"] = True; return 204, None
    pca = peek(b["pca_jws"]); _, jwks = resolve_cm(urlparse(pca.get("iss", "")).hostname or "")
    verify_chain(b["pca_jws"], [b["event_jws"]], jwks)
    c = customers[cid]; c["subject"], c["artefact"] = pca["principal"]["opaque_subject_token"], pca["artefact_id"]  # FLO-001
    c["granted"] = [p["purpose_code"] for p in pca["purposes"] if p["granted"]]
    c["holds"] = pca["retention"]["statutory_hold_categories"]; by_art[pca["artefact_id"]] = cid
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
    status = "INCOMPLETE_PROCESSOR_UNCONFIRMED" if unconf else ("PARTIAL_WITH_LEGAL_HOLD" if holds else "COMPLETED_FULL")
    rc = {"receipt_id": uid("ers"), "iss": f"https://{a.domain}", "receipt_seq": len(e["chain"]) + 1,
          "prev_receipt_sha256": sha(e["chain"][-1]) if e["chain"] else None, "erasure_request_id": rid, "artefact_id": er["artefact_id"],
          "erasure_status": status, "completed_at": rfc3339(), "purged_categories": e["purged"], "processor_acks": acks,
          "retained_under_legal_hold": holds}
    rj = sg.sign(rc, "dpdp-receipt+jwt"); e["chain"].append(rj)
    entry, _ = resolve_cm(a.cm_domain)
    call("POST", entry["api_base_url"] + "/erasure/receipt", {"receipt_jws": rj})
    return status

@app.route("POST", "/dpdp/v1/erasure/request")
def erasure(b, q):
    validate_body("erasure-request", b)
    cid = by_art.get(b["artefact_id"]); c = customers.get(cid)
    if not c or c["subject"] != b["opaque_subject_token"]: raise ApiError(404, "ERR_INVALID_REQUEST", "unknown artefact")
    ev = peek(b["withdrawn_event_jws"]); _, jwks = resolve_cm(urlparse(ev.get("iss", "")).hostname or "")
    r = V.Res(); V.check_jws(r, "event", b["withdrawn_event_jws"], jwks, "dpdp-event+jwt")
    if r.failed_ids(): raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "withdrawal event failed verification")
    c["ceased"] = True  # ERQ-001: stop processing immediately
    purged = [k for k in ("email", "phone", "loyalty", "id_ref", "name") if c.pop(k, None) is not None]
    cats = {"email": "EMAIL", "phone": "CONTACT_NUMBER", "loyalty": "LOYALTY_PROFILE", "id_ref": "GOVERNMENT_ID_REF"}
    erasures[b["erasure_request_id"]] = {"er": b, "cid": cid, "purged": sorted({cats[k] for k in purged if k in cats}), "acks": {}, "chain": []}
    threading.Thread(target=issue_receipt, args=(b["erasure_request_id"],), daemon=True).start()
    return 202, {"status": "ACCEPTED"}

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
