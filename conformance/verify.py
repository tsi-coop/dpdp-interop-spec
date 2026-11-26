#!/usr/bin/env python3
"""Standalone offline verifier for "Consent Manager Interoperability for DPDP: A Federated Protocol Specification" (DPDP-REF-001).

Checks a bundle OFFLINE, trusting no server: only the JWKS you supply (obtained out of
band from the CM directory) is a trust anchor.

  python3 conformance/verify.py bundle.json [--now 2026-11-21T00:00:00Z]

Bundle JSON:
  { "jwks": {"keys": [...]}, "pca_jws": "...", "events": ["<jws>", ...],
    "erasure_request": {...} | null, "receipt_jws": "..." | null, "verify_at": "<RFC3339>" (optional) }

Each result line names the spec requirement ID it exercises. Exit code 0 only if all pass.
Not covered (needs state or network): jti replay store, directory/registry status (DIR-*),
transport (SEC-*), key rotation overlap (SIG-005). Fiduciary/processor keys must be in the JWKS.
"""
import argparse, base64, glob, hashlib, json, os, sys
from datetime import datetime, timezone
from urllib.parse import urlparse
from jsonschema import Draft202012Validator, FormatChecker, RefResolver
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALGS = {"EdDSA", "ES256"}
SKEW = 300
_store, _schemas = {}, {}
for _p in glob.glob(os.path.join(ROOT, "schemas", "*.schema.json")):
    _s = json.load(open(_p)); _store[_s["$id"]] = _s
    _schemas[os.path.basename(_p).replace(".schema.json", "")] = _s

def schema_errors(name, obj):
    s = _schemas[name]
    v = Draft202012Validator(s, resolver=RefResolver(s["$id"], s, store=_store), format_checker=FormatChecker())
    return [e.message for e in v.iter_errors(obj)]

def b64d(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def jcs(o):
    def chk(x):
        if isinstance(x, float): raise ValueError("floats unsupported in this verifier's JCS subset")
        if isinstance(x, dict): [chk(v) for v in x.values()]
        if isinstance(x, list): [chk(v) for v in x]
    chk(o); return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

class Res:
    def __init__(self): self.rows = []
    def add(self, rid, ok, msg): self.rows.append((rid, ok, msg))
    def failed_ids(self): return {r for r, ok, _ in self.rows if not ok}

def pubkey(jwk):
    if jwk.get("kty") == "OKP" and jwk.get("crv") == "Ed25519":
        return ed25519.Ed25519PublicKey.from_public_bytes(b64d(jwk["x"]))
    if jwk.get("kty") == "EC" and jwk.get("crv") == "P-256":
        n = ec.EllipticCurvePublicNumbers(int.from_bytes(b64d(jwk["x"]), "big"), int.from_bytes(b64d(jwk["y"]), "big"), ec.SECP256R1())
        return n.public_key()
    raise ValueError("unsupported JWK")

def check_jws(res, label, jws, jwks, typ):
    """Returns payload dict or None. Records SIG-001/002/003 results."""
    try:
        h64, p64, s64 = jws.split(".")
        hdr = json.loads(b64d(h64)); payload = json.loads(b64d(p64))
    except Exception as e:
        res.add("SIG-002", False, f"{label}: not a parseable compact JWS ({e})"); return None
    alg = hdr.get("alg")
    if alg not in ALGS:
        res.add("SIG-001", False, f"{label}: alg {alg!r} not allowed (EdDSA/ES256 only)"); return None
    res.add("SIG-001", True, f"{label}: alg {alg}")
    missing = [k for k in ("alg", "kid", "typ") if k not in hdr]
    if missing or hdr.get("typ") != typ:
        res.add("SIG-002", False, f"{label}: header missing {missing} or typ != {typ}"); return None
    jwk = next((k for k in jwks.get("keys", []) if k.get("kid") == hdr["kid"]), None)
    if not jwk:
        res.add("SIG-002", False, f"{label}: kid {hdr['kid']!r} not in supplied JWKS"); return None
    try:
        sig = b64d(s64); data = f"{h64}.{p64}".encode(); pk = pubkey(jwk)
        if alg == "EdDSA": pk.verify(sig, data)
        else: pk.verify(encode_dss_signature(int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")), data, ec.ECDSA(hashes.SHA256()))
    except (InvalidSignature, ValueError) as e:
        res.add("SIG-002", False, f"{label}: signature invalid"); return None
    res.add("SIG-002", True, f"{label}: signature valid (kid {hdr['kid']})")
    try:
        canon = jcs(payload) == b64d(p64)
    except ValueError as e:
        canon = False
    res.add("SIG-003", canon, f"{label}: payload is {'' if canon else 'NOT '}RFC 8785 canonical")
    return payload

def ts(v): return int(datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp())

def verify_bundle(b, now=None):
    res = Res(); jwks = b.get("jwks", {})
    now = now if now is not None else (ts(b["verify_at"]) if b.get("verify_at") else int(datetime.now(timezone.utc).timestamp()))
    pca = check_jws(res, "PCA", b["pca_jws"], jwks, "dpdp-pca+jwt")
    if pca is not None:
        errs = schema_errors("pca-payload", pca)
        res.add("PCA-001", not errs, "PCA schema" + (f": {errs[0]}" if errs else " ok"))
        host = urlparse(pca.get("iss", "")).hostname
        res.add("SIG-002", host == pca.get("consent_manager", {}).get("domain"), f"PCA iss host matches consent_manager.domain ({host})")
        ok = pca.get("nbf", 0) <= now + SKEW and pca.get("iat", 0) <= now + SKEW and now - SKEW < pca.get("exp", 0)
        res.add("SIG-004", ok, f"PCA within nbf/iat/exp at {now} (skew {SKEW}s)")
        res.add("SIG-004", pca.get("nbf", 0) <= pca.get("exp", 0), "PCA nbf <= exp")
    prev_jws, prev_ev, state_ok = None, None, True
    evs = []
    for i, jws in enumerate(b.get("events", []), 1):
        ev = check_jws(res, f"event[{i}]", jws, jwks, "dpdp-event+jwt")
        if ev is None: evs.append(None); continue
        errs = schema_errors("consent-event", ev)
        res.add("EVT-001", not errs, f"event[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        chain = ev.get("seq") == i and ev.get("prev_event_sha256") == (sha(prev_jws) if prev_jws else None)
        res.add("EVT-001", chain, f"event[{i}] seq={ev.get('seq')} and prev hash chain")
        if pca is not None:
            res.add("EVT-001", ev.get("artefact_id") == pca.get("artefact_id") and ev.get("pca_sha256") == sha(b["pca_jws"]), f"event[{i}] binds to this PCA")
        if prev_ev is not None and prev_ev["type"] in ("DENIED", "WITHDRAWN", "EXPIRED"):
            state_ok = False; res.add("STA-001", False, f"event[{i}] {ev['type']} follows terminal {prev_ev['type']}")
        if prev_ev is None and ev["type"] not in ("GRANTED", "DENIED"):
            state_ok = False; res.add("STA-001", False, f"first event is {ev['type']}, expected GRANTED/DENIED")
        prev_jws, prev_ev = jws, ev; evs.append(ev)
    if b.get("events") and state_ok: res.add("STA-001", True, "event sequence is a legal state path")
    er = b.get("erasure_request")
    if er:
        errs = schema_errors("erasure-request", er)
        res.add("ERQ-001", not errs, "erasure request schema" + (f": {errs[0]}" if errs else " ok"))
        last = b["events"][-1] if b.get("events") else None
        res.add("ERQ-001", bool(last) and er.get("withdrawn_event_jws") == last and prev_ev and prev_ev["type"] == "WITHDRAWN", "erasure request carries the chain's final WITHDRAWN event")
        if prev_ev and pca:
            res.add("ERQ-001", er.get("artefact_id") == pca.get("artefact_id") and er.get("opaque_subject_token") == pca["principal"]["opaque_subject_token"], "erasure request matches PCA artefact and subject token")
    receipts = b.get("receipts") or ([b["receipt_jws"]] if b.get("receipt_jws") else [])
    prev_r, final_seen = None, False
    for i, rj in enumerate(receipts, 1):
        rc = check_jws(res, f"receipt[{i}]", rj, jwks, "dpdp-receipt+jwt")
        if rc is None: continue
        errs = schema_errors("erasure-receipt", rc)
        res.add("RCP-001", not errs, f"receipt[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        if er: res.add("RCP-001", rc.get("erasure_request_id") == er.get("erasure_request_id") and rc.get("artefact_id") == er.get("artefact_id"), f"receipt[{i}] references the erasure request and artefact")
        chain = rc.get("receipt_seq") == i and rc.get("prev_receipt_sha256") == (sha(prev_r) if prev_r else None) and not final_seen
        res.add("RCP-003", chain, f"receipt[{i}] seq={rc.get('receipt_seq')}, prev hash, and not after a final receipt")
        final_seen = final_seen or rc.get("erasure_status") != "INCOMPLETE_PROCESSOR_UNCONFIRMED"
        prev_r = rj
        for a in rc.get("processor_acks", []):
            if a.get("status") == "CONFIRMED" and a.get("ack_jws"):
                sub = Res(); p = check_jws(sub, f"ack {a['processor_id']}", a["ack_jws"], jwks, "dpdp-ack+jwt")
                good = p is not None and not sub.failed_ids() and p.get("processor_id") == a["processor_id"] and (not er or p.get("erasure_request_id") == er["erasure_request_id"])
                res.add("FAN-002", good, f"receipt[{i}] ack {a['processor_id']} signed and bound to the request")
                res.add("FAN-005", p is not None and not schema_errors("processor-ack", p), f"receipt[{i}] ack {a['processor_id']} payload schema")
    for i, aj in enumerate(b.get("relay_attestations") or [], 1):
        at = check_jws(res, f"relay[{i}]", aj, jwks, "dpdp-relay+jwt")
        if at is None: continue
        errs = schema_errors("relay-attestation", at)
        res.add("RLY-002", not errs, f"relay[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        if errs: continue
        wev = next((e for e in reversed(evs) if e and e.get("type") == "WITHDRAWN"), None)
        wj = er.get("withdrawn_event_jws") if er else None
        bound = bool(er) and at["erasure_request_id"] == er["erasure_request_id"] and at["artefact_id"] == er["artefact_id"] and wj is not None and at["withdrawn_event_sha256"] == sha(wj)
        res.add("RLY-002", bound, f"relay[{i}] binds to the erasure directive and its WITHDRAWN event")
        rcv, dsp = ts(at["received_from_origin_at"]), ts(at["dispatched_to_fiduciary_at"])
        res.add("RLY-002", rcv <= dsp, f"relay[{i}] received_from_origin_at <= dispatched_to_fiduciary_at")
        if wev: res.add("RLY-003", rcv >= wev["iat"] - SKEW, f"relay[{i}] received no earlier than the WITHDRAWN event (skew {SKEW}s)")
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("bundle"); ap.add_argument("--now")
    a = ap.parse_args()
    r = verify_bundle(json.load(open(a.bundle)), ts(a.now) if a.now else None)
    for rid, ok, msg in r.rows: print(("PASS " if ok else "FAIL ") + f"[{rid}] {msg}")
    bad = r.failed_ids(); print("RESULT:", "PASS" if not bad else "FAIL " + ",".join(sorted(bad)))
    sys.exit(1 if bad else 0)

if __name__ == "__main__": main()
