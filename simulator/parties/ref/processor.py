# SPDX-License-Identifier: Apache-2.0
"""Illustrative Data Processor stub (CRM / SMS gateway). Holds copies of data keyed by opaque subject token."""
import time
from datetime import datetime, timedelta, timezone
from common import *  # noqa
from common import App, Signer, ApiError, now, main_args, uid, validate_body, V, call

a = main_args([("--id", {"required": True}), ("--domain", {"required": True}), ("--pull-from", {"help": "base URL of the fiduciary's pull queue (FAN-006); this processor polls instead of being called"}),
               ("--purpose", {"action": "append", "default": [], "help": "extra purpose code in this processor's data contract (simulator industry profiles)"}),
               ("--keeps-logs", {"action": "store_true", "help": "keep access logs for one year (Rule 8(3)) and report it in the ack (RET-002)"})])
sg = Signer(a.id); app = App(a.id, a.port); app.extensions = a.extension; store = {}; state = {"down": False, "erased": []}

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

LAWFUL_BASIS_CODES = {"VOLUNTARY_PROVISION", "STATE_BENEFIT", "STATE_FUNCTION", "LEGAL_OBLIGATION", "JUDICIAL_ORDER", "MEDICAL_EMERGENCY", "PUBLIC_HEALTH", "DISASTER_RESPONSE", "EMPLOYMENT",
                      "EXEMPT_LEGAL_CLAIM", "EXEMPT_COURT_OR_REGULATOR", "EXEMPT_OFFENCE_PREVENTION", "EXEMPT_OFFSHORE_CONTRACT", "EXEMPT_COURT_APPROVED_SCHEME", "EXEMPT_DEFAULTER_ASSETS"}   # spec 08
CONTRACT = {"contract_id": f"ctr_{a.id}_v1", "author_id": a.id, "purpose_codes": ["HOSPITALITY_CHECKIN_KYC"] + a.purpose,   # DL-002: authored by the receiver
            "fields": [{"name": "email", "pii": "PERSONAL"}, {"name": "phone", "pii": "PERSONAL"}]}

@app.route("POST", "/store")
def _(b, q):
    ref = (b or {}).get("dpdp_ref")   # DL-003: no basis reference, or a purpose outside the contract, is refused
    if not isinstance(ref, dict) or V.schema_errors("data-ref", ref) or ref["purpose_code"] not in CONTRACT["purpose_codes"]:
        raise ApiError(400, "ERR_BASIS_MISSING", "data message has no valid basis reference for a purpose in the contract")
    if ref["basis"]["type"] == "LAWFUL_BASIS":   # DL-008, extension pack lawful-basis/1: no artefact, no CM
        if "lawful-basis/1" not in app.extensions: raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", "lawful-basis/1 is not supported")
        if ref["basis"]["code"] not in LAWFUL_BASIS_CODES: raise ApiError(400, "ERR_BASIS_MISSING", "unknown lawful-basis code")
    store.setdefault(ref["subject_ref"]["id"], {}).update(b["data"]); return 200, {"stored": True}

behaviour = {"mode": "normal", "n": 0, "ms": 0}   # simulator: normal | flaky (fail the first n erasure calls) | slow (answer after ms) | bad_ack (corrupt the signature)

@app.route("POST", "/admin/behaviour")
def _(b, q):
    behaviour.update({"mode": b.get("mode", "normal"), "n": int(b.get("n", 0)), "ms": int(b.get("ms", 0))}); return 200, behaviour

@app.route("GET", "/admin/behaviour")
def _(b, q): return 200, behaviour

@app.route("POST", "/erasure")
def _(b, q): return 200, erase(b)

@app.route("POST", "/admin/poll")   # simulator: one poll of the fiduciary's queue (FAN-006); a real processor polls on a timer
def _(b, q):
    if not a.pull_from: raise ApiError(409, "ERR_INVALID_REQUEST", "this processor is push-mode")
    st, out = call("GET", f"{a.pull_from}/processor/erasure/pending?processor_id={a.id}&limit=50"); done = []
    if st != 200: raise ApiError(st, "ERR_INVALID_REQUEST", "the queue refused the poll")
    for item in out["items"]:
        ack = erase(item)["ack_jws"]; st2, o2 = call("POST", f"{a.pull_from}/processor/erasure/ack", {"ack_jws": ack}); done.append({"erasure_request_id": item["erasure_request_id"], "ack_status": st2})
    return 200, {"items": len(out["items"]), "acknowledged": done}

def erase(b):
    validate_body("processor-erasure-request", b)
    if state["down"]: raise ApiError(503, "ERR_PROCESSOR_UNREACHABLE", "processor temporarily down")
    if behaviour["mode"] == "flaky" and behaviour["n"] > 0: behaviour["n"] -= 1; raise ApiError(503, "ERR_PROCESSOR_UNREACHABLE", "processor flaky (simulated)")
    if behaviour["mode"] == "slow": time.sleep(behaviour["ms"] / 1000)
    existed = store.pop(b["opaque_subject_token"], None) is not None
    state["erased"].append(b["opaque_subject_token"])
    payload = {"processor_id": a.id, "iss": f"https://{a.domain}", "erasure_request_id": b["erasure_request_id"],
               "artefact_id": b["artefact_id"], "deleted": True, "iat": now()}
    if a.keeps_logs:   # RET-002: a processor reports its own statutory hold in its signed ack
        payload["retained_under_legal_hold"] = [{"data_category": "ACCESS_LOGS", "legal_basis_code": "MIN_RETENTION_LOGS",
                                                  "retain_until": (datetime.now(timezone.utc) + timedelta(days=366)).strftime("%Y-%m-%d")}]
    ack = sg.sign(payload, "dpdp-ack+jwt")
    if behaviour["mode"] == "bad_ack": ack = ack[:-6] + "AAAAAA"   # simulator: an acknowledgement whose signature does not verify
    return {"ack_jws": ack, "had_data": existed}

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
def _(b, q): return 200, {"role": "Data Processor", "processor_id": a.id, "extensions": app.extensions, "subjects": list(store), "data": store, "erased": state["erased"], "down": state["down"], "behaviour": behaviour}

app.serve()
