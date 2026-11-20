"""Illustrative Data Processor stub (CRM / SMS gateway). Holds copies of data keyed by opaque subject token."""
from common import *  # noqa
from common import App, Signer, ApiError, now, main_args, uid, validate_body

a = main_args([("--id", {"required": True}), ("--domain", {"required": True})])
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
    ack = sg.sign({"processor_id": a.id, "iss": f"https://{a.domain}", "erasure_request_id": b["erasure_request_id"],
                   "artefact_id": b["artefact_id"], "deleted": True, "iat": now()}, "dpdp-ack+jwt")
    return 200, {"ack_jws": ack, "had_data": existed}

@app.route("POST", "/admin/down")
def _(b, q): state["down"] = bool(b["down"]); return 200, state

@app.route("GET", "/admin/state")
def _(b, q): return 200, {"subjects": list(store), "data": store, "erased": state["erased"], "down": state["down"]}

app.serve()
