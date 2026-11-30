# SPDX-License-Identifier: Apache-2.0
"""Illustrative registry: serves a SIGNED snapshot of CM statuses (stands in for a DPBI registry feed)."""
import json, os
from common import *  # noqa
from common import App, Signer, ApiError, now, main_args, rfc3339, b64u
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

a = main_args([("--entry", {"action": "append", "default": [], "help": "cm_id:domain:STATUS"}),
               ("--node", {"action": "append", "default": [], "help": "node_id:ROLE[:key=value,...] (keys: cm_id, domain, intermediary_cm_id, declared_processors as a+b)"})])
sg = Signer("registry"); app = App("registry", a.port); app.state_fn = lambda: {"role": "Registry", "holds": {"signed_snapshot_entries": entries}, "never_holds": ["anything in the message path"]}
entries = [dict(zip(("cm_id", "domain", "status"), e.split(":"))) for e in a.entry]
json.dump(sg.jwks, open(os.path.join(os.environ["DPDP_RUN_DIR"], "registry-jwks.json"), "w"))

@app.route("GET", "/healthz")
def _(b, q): return 200, {"ok": True}

def _jwk(node_id):
    """Synthetic keys for the illustrative registry: a test- artefact key (DIR-011) and an EC P-256 transport key. Nothing signs with them."""
    from cryptography.hazmat.primitives.asymmetric import ec
    raw = Ed25519PrivateKey.generate().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    n = ec.generate_private_key(ec.SECP256R1()).public_key().public_numbers()
    f = lambda i: b64u(i.to_bytes(32, "big"))
    return {"keys": [{"kty": "OKP", "crv": "Ed25519", "kid": f"test-{node_id}", "alg": "EdDSA", "use": "sig", "x": b64u(raw)}]}, {"kty": "EC", "crv": "P-256", "x": f(n.x), "y": f(n.y)}
def _nodes():
    """nodes[] (DIR-009): every party, with its role. A CM node follows its entries[] item, so the two never disagree."""
    out = []
    for spec in a.node:
        parts = spec.split(":"); node_id, role = parts[0], parts[1]; kv = dict(x.split("=", 1) for x in parts[2].split(",")) if len(parts) > 2 and parts[2] else {}
        jwks, tk = KEYS.setdefault(node_id, _jwk(node_id))
        n = {"node_id": node_id, "role": role, "fqdn": f"{node_id}.nodes.example:443", "status": "ACTIVE", "transport_public_key": tk, "artefact_jwks": jwks, "profile_versions": ["1"]}
        if role == "CM":
            e = next(e for e in entries if e["cm_id"] == kv["cm_id"]); n.update(cm_id=e["cm_id"], domain=e["domain"], status=e["status"])
            for k in ("successor_cm_id", "jwks_uri"):
                if e.get(k): n[k] = e[k]
        if role == "DF":
            n["intermediary_cm_id"] = kv["intermediary_cm_id"]
            if kv.get("declared_processors"): n["declared_processors"] = kv["declared_processors"].split("+")
        out.append(n)
    return out
KEYS, SEQ = {}, [0]

@app.route("GET", "/registry")
def _(b, q):
    SEQ[0] += 1; t = now()
    pl = {"iss": "https://registry.dpdp.example", "iat": t, "entries": entries}
    if a.node: pl.update(valid_until=t + 86400, seq=SEQ[0], environment="test", nodes=_nodes())
    return 200, {"snapshot_jws": sg.sign(pl, "dpdp-registry+jwt")}

@app.route("POST", "/admin/status")
def _(b, q):
    e = next((e for e in entries if e["domain"] == b["domain"]), None)
    if not e: raise ApiError(404, "ERR_CM_NOT_REGISTERED", "unknown")
    e["status"] = b["status"]
    for k in ("successor_cm_id", "jwks_uri"):   # CON-005 / CON-002; an empty value clears the field
        if k in b: (e.__setitem__(k, b[k]) if b[k] else e.pop(k, None))
    return 200, e

app.serve()
