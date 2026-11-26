"""Illustrative Data Processor stub (CRM / SMS gateway). Holds copies of data keyed by opaque subject token."""
from datetime import datetime, timedelta, timezone
from common import *  # noqa
from common import App, Signer, ApiError, now, main_args, uid, validate_body

a = main_args([("--id", {"required": True}), ("--domain", {"required": True}), ("--keeps-logs", {"action": "store_true", "help": "keep access logs for one year (Rule 8(3)) and report it in the ack (RET-002)"})])
sg = Signer(a.id); app = App(a.id, a.port); store = {}; state = {"down": False, "erased": []}

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/.well-known/jwks.json")
def _(b, q): return 200, sg.jwks

@app.route("POST", "/store")
def _(b, q):
    store[b["subject_token"]] = b["data"]; return 200, {"stored": True}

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

@app.route("POST", "/admin/down")
def _(b, q): state["down"] = bool(b["down"]); return 200, state

@app.route("GET", "/admin/state")
def _(b, q): return 200, {"subjects": list(store), "data": store, "erased": state["erased"], "down": state["down"]}

app.serve()
