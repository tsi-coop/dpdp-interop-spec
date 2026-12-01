#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate examples against schemas; also verify demo JWS signatures and hash chain.

Valid examples:   examples/<schema>[__variant].json   must PASS.
Invalid examples: examples/invalid/<schema>__<why>.json must FAIL.
"""
import base64, glob, hashlib, json, os, sys
try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    sys.exit("This needs jsonschema 4.0 or later, and this machine has an older one. Fix (once): sudo apt install python3-venv python3-pip && python3 -m venv ~/dpdp-interop-spec-eval/.venv && source ~/dpdp-interop-spec-eval/.venv/bin/activate && pip install jsonschema cryptography. In a new terminal, run only the source line first. See Install it in the main README.")
try:   # jsonschema 4.18+: the `referencing` library resolves cross-file $refs; older versions use RefResolver
    from referencing import Registry, Resource
except ImportError:
    from jsonschema import RefResolver; Registry = None
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda p: json.load(open(p))
schemas = {}
store = {}
for p in glob.glob(os.path.join(ROOT, "schemas", "*.schema.json")):
    s = load(p); Draft202012Validator.check_schema(s)
    schemas[os.path.basename(p).replace(".schema.json", "")] = s
    store[s["$id"]] = s
fmt = FormatChecker()

def validator(name):
    s = schemas[name]
    if Registry:
        reg = Registry().with_resources((i, Resource.from_contents(d)) for i, d in store.items())
        return Draft202012Validator(s, registry=reg, format_checker=fmt)
    return Draft202012Validator(s, resolver=RefResolver(s["$id"], s, store=store), format_checker=fmt)

fails = 0
def report(ok, msg):
    global fails
    if not ok: fails += 1
    print(("PASS " if ok else "FAIL ") + msg)

for p in sorted(glob.glob(os.path.join(ROOT, "examples", "*.json"))):
    base = os.path.basename(p)[:-5].split("__")[0]
    if base not in schemas: continue
    errs = list(validator(base).iter_errors(load(p)))
    report(not errs, f"valid   {os.path.relpath(p, ROOT)}" + ("" if not errs else f" :: {errs[0].message}"))
for p in sorted(glob.glob(os.path.join(ROOT, "examples", "invalid", "*.json"))):
    base = os.path.basename(p)[:-5].split("__")[0]
    errs = list(validator(base).iter_errors(load(p)))
    report(bool(errs), f"invalid {os.path.relpath(p, ROOT)} rejected" + ("" if errs else " :: UNEXPECTEDLY VALID"))

# --- signature + chain checks on the demo vectors ---
def b64d(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
jwks = {k["kid"]: k for k in load(os.path.join(ROOT, "examples", "demo-jwks.json"))["keys"]}
def verify(jws):
    h, p, s = jws.split(".")
    hdr = json.loads(b64d(h))
    assert hdr["alg"] == "EdDSA", "alg"
    pub = Ed25519PublicKey.from_public_bytes(b64d(jwks[hdr["kid"]]["x"]))
    pub.verify(b64d(s), f"{h}.{p}".encode())
    return json.loads(b64d(p))
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
try:
    d = load(os.path.join(ROOT, "examples", "artefact-delivery.json"))
    pca = verify(d["pca_jws"]); ev1 = verify(d["event_jws"])
    assert pca == load(os.path.join(ROOT, "examples", "pca-payload.json")), "pca payload mismatch"
    assert ev1["pca_sha256"] == sha(d["pca_jws"]), "event1 pca hash"
    er = load(os.path.join(ROOT, "examples", "erasure-request.json"))
    ev2 = verify(er["withdrawn_event_jws"])
    assert ev2["prev_event_sha256"] == sha(d["event_jws"]) and ev2["seq"] == ev1["seq"] + 1, "chain"
    assert ev2["artefact_id"] == er["artefact_id"] == pca["artefact_id"], "artefact id"
    r = load(os.path.join(ROOT, "examples", "erasure-receipt.json"))
    for a in r["processor_acks"]: verify(a["ack_jws"])
    report(True, "signatures + hash chain verify (demo vectors)")
except (AssertionError, InvalidSignature, KeyError) as e:
    report(False, f"signature/chain check :: {type(e).__name__} {e}")
sys.exit(1 if fails else 0)
