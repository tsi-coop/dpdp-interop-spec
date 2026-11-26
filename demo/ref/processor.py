"""Illustrative Data Processor stub (CRM / SMS gateway). Holds copies of data keyed by opaque subject token."""
from datetime import datetime, timedelta, timezone
from common import *  # noqa
from common import App, Signer, ApiError, now, main_args, uid, validate_body, V

a = main_args([("--id", {"required": True}), ("--domain", {"required": True}), ("--keeps-logs", {"action": "store_true", "help": "keep access logs for one year (Rule 8(3)) and report it in the ack (RET-002)"})])
sg = Signer(a.id); app = App(a.id, a.port); app.extensions = a.extension; store = {}; state = {"down": False, "erased": []}

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

LAWFUL_BASIS_CODES = {"VOLUNTARY_PROVISION", "STATE_BENEFIT", "STATE_FUNCTION", "LEGAL_OBLIGATION", "JUDICIAL_ORDER", "MEDICAL_EMERGENCY", "DISASTER_RESPONSE", "EMPLOYMENT"}   # spec 08
CONTRACT = {"contract_id": f"ctr_{a.id}_v1", "author_id": a.id, "purpose_codes": ["HOSPITALITY_CHECKIN_KYC"],   # DL-002: authored by the receiver
            "fields": [{"name": "email", "pii": "PERSONAL"}, {"name": "phone", "pii": "PERSONAL"}]}

@app.route("POST", "/store")
def _(b, q):
    ref = (b or {}).get("dpdp_ref")   # DL-003: no basis reference, or a purpose outside the contract, is refused
    if not isinstance(ref, dict) or V.schema_errors("data-ref", ref) or ref["purpose_code"] not in CONTRACT["purpose_codes"]:
        raise ApiError(400, "ERR_BASIS_MISSING", "data message has no valid basis reference for a purpose in the contract")
    if ref["basis"]["type"] == "LAWFUL_BASIS":   # DL-008, extension pack lawful-basis/1: no artefact, no CM
        if "lawful-basis/1" not in app.extensions: raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", "lawful-basis/1 is not supported")
        if ref["basis"]["code"] not in LAWFUL_BASIS_CODES: raise ApiError(400, "ERR_BASIS_MISSING", "unknown lawful-basis code")
    store[ref["subject_ref"]["id"]] = b["data"]; return 200, {"stored": True}

@app.route("POST", "/erasure")
def _(b, q):
    validate_body("processor-erasure-request", b)
    if state["down"]: raise ApiError(503, "ERR_PROCESSOR_UNREACHABLE", "processor temporarily down")
    existed = store.pop(b["opaque_subject_token"], None) is not None
    state["erased"].append(b["opaque_subject_token"])
    payload = {"processor_id": a.id, "iss": f"https://{a.domain}", "erasure_request_id": b["erasure_request_id"],
               "artefact_id": b["artefact_id"], "deleted": True, "iat": now()}
    if a.keeps_logs:   # RET-002: a processor reports its own statutory hold in its signed ack
        payload["retained_under_legal_hold"] = [{"data_category": "ACCESS_LOGS", "legal_basis_code": "MIN_RETENTION_LOGS",
                                                  "retain_until": (datetime.now(timezone.utc) + timedelta(days=366)).strftime("%Y-%m-%d")}]
    ack = sg.sign(payload, "dpdp-ack+jwt")
    return 200, {"ack_jws": ack, "had_data": existed}

@app.route("POST", "/correction")   # extension pack rights-grievance/1 (RGT-004): on the data leg, never through a CM
def correction(b, q):
    ref = (b or {}).get("dpdp_ref") if isinstance(b, dict) else None
    if not isinstance(ref, dict) or V.schema_errors("data-ref", ref) or ref["purpose_code"] not in CONTRACT["purpose_codes"]:
        raise ApiError(400, "ERR_BASIS_MISSING", "correction has no valid basis reference for a purpose in the contract")
    errs = V.schema_errors("correction-request", b)
    if errs: raise ApiError(400, "ERR_INVALID_REQUEST", errs[0][:200])
    sub = ref["subject_ref"]["id"]
    if sub not in store: raise ApiError(404, "ERR_INVALID_REQUEST", "no data held for this subject")
    for f in b["fields"]: store[sub][f["field_code"].lower()] = f["value"]
    ack = sg.sign({"processor_id": a.id, "iss": f"https://{a.domain}", "correction_request_id": b["correction_request_id"], "artefact_id": ref["basis"]["artefact_id"], "applied": True, "iat": now()}, "dpdp-correction-ack+jwt")
    return 200, {"ack_jws": ack}

@app.route("POST", "/admin/down")
def _(b, q): state["down"] = bool(b["down"]); return 200, state

@app.route("GET", "/admin/state")
def _(b, q): return 200, {"subjects": list(store), "data": store, "erased": state["erased"], "down": state["down"]}

app.serve()
