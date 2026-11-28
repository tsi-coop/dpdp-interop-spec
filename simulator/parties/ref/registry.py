# SPDX-License-Identifier: Apache-2.0
"""Illustrative registry: serves a SIGNED snapshot of CM statuses (stands in for a DPBI registry feed)."""
import json, os
from common import *  # noqa
from common import App, Signer, ApiError, now, main_args, rfc3339

a = main_args([("--entry", {"action": "append", "default": [], "help": "cm_id:domain:STATUS"})])
sg = Signer("registry"); app = App("registry", a.port); app.state_fn = lambda: {"role": "Registry", "holds": {"signed_snapshot_entries": entries}, "never_holds": ["anything in the message path"]}
entries = [dict(zip(("cm_id", "domain", "status"), e.split(":"))) for e in a.entry]
json.dump(sg.jwks, open(os.path.join(os.environ["DPDP_RUN_DIR"], "registry-jwks.json"), "w"))

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

@app.route("GET", "/registry")
def _(b, q): return 200, {"snapshot_jws": sg.sign({"iss": "https://registry.dpdp.example", "iat": now(), "entries": entries}, "dpdp-registry+jwt")}

@app.route("POST", "/admin/status")
def _(b, q):
    e = next((e for e in entries if e["domain"] == b["domain"]), None)
    if not e: raise ApiError(404, "ERR_CM_NOT_REGISTERED", "unknown")
    e["status"] = b["status"]
    for k in ("successor_cm_id", "jwks_uri"):   # CON-005 / CON-002; an empty value clears the field
        if k in b: (e.__setitem__(k, b[k]) if b[k] else e.pop(k, None))
    return 200, e

app.serve()
