#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Standalone offline verifier for "DPDP Consent Managers: A Proposed Interoperability Protocol" (DPDP-REF-001).

Checks a bundle OFFLINE, trusting no server: only the JWKS you supply (obtained out of
band from the CM directory) is a trust anchor.

  python3 conformance/verify.py bundle.json [--now 2026-11-21T00:00:00Z]

Bundle JSON:
  { "jwks": {"keys": [...]}, "pca_jws": "...", "events": ["<jws>", ...],
    "erasure_request": {...} | null, "receipt_jws": "..." | null, "verify_at": "<RFC3339>" (optional) }

Each result line names the spec requirement ID it exercises. Exit code 0 only if all pass.
Relay coverage (RLY-004) is assessed only when the bundle has a "relay_attestations" list (what CM-A retains).
Not covered (needs state or network): jti replay store, directory/registry status (DIR-*),
transport (SEC-*), key rotation overlap (SIG-005). Fiduciary/processor keys must be in the JWKS.
"""
import argparse, base64, glob, hashlib, json, os, sys
from datetime import datetime, timezone
from urllib.parse import urlparse
try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    sys.exit("This needs jsonschema 4.0 or later, and this machine has an older one. Fix (once): sudo apt install python3-venv python3-pip && python3 -m venv ~/dpdp-interop-spec-eval/.venv && source ~/dpdp-interop-spec-eval/.venv/bin/activate && pip install jsonschema cryptography. In a new terminal, run only the source line first. See Install it in the main README.")
try:   # jsonschema 4.18+: the `referencing` library resolves cross-file $refs; older versions use RefResolver
    from referencing import Registry, Resource
except ImportError:
    from jsonschema import RefResolver; Registry = None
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
    if Registry:
        reg = Registry().with_resources((i, Resource.from_contents(d)) for i, d in _store.items())
        v = Draft202012Validator(s, registry=reg, format_checker=FormatChecker())
    else:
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

def check_jws(res, label, jws, jwks, typ, anchored=None):
    """Returns payload dict or None. Records SIG-001/002/003 results, and SEC-004 for a compromised key.
    anchored: {sha256(jws): earliest received_from_origin_at} taken from verified relay attestations."""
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
    if jwk.get("dpdp_status") == "compromised":   # SEC-004: iat is not evidence; only an independent attestation is
        t = (anchored or {}).get(sha(jws))
        ok = t is not None and t < jwk["compromised_since"]
        res.add("SEC-004", ok, f"{label}: signed with compromised key {hdr['kid']}; " + ("a relay attestation places it before compromised_since" if ok else "no independent attestation places it before compromised_since"))
        if not ok: return None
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
    anchored = {}   # SEC-004: relay attestations (signed under keys that are not compromised) pin artefacts in time
    for aj in b.get("relay_attestations") or []:
        sub = Res(); ap = check_jws(sub, "anchor", aj, jwks, "dpdp-relay+jwt")
        if ap is not None and not sub.failed_ids() and not schema_errors("relay-attestation", ap):
            anchored[ap["relayed_sha256"]] = min(anchored.get(ap["relayed_sha256"], 1 << 62), ts(ap["received_from_origin_at"]))
    cj = lambda *args: check_jws(*args, anchored=anchored)
    meta = {k_: v_ for k_, v_ in b.items() if not k_.startswith("_") and k_ != "expect_fail"}   # strip test-harness fields
    errs = schema_errors("audit-bundle", meta)
    res.add("CON-001", not errs, "bundle conforms to audit-bundle.schema.json (embeds the key-set snapshot)" + (f": {errs[0]}" if errs else ""))
    raw_evs = []   # SIG-004: a terminal record is an audit record, so exp is evaluated at the last pre-expiry event (spec 4.3)
    for j_ in b.get("events") or []:
        try: raw_evs.append(json.loads(b64d(j_.split(".")[1])))
        except Exception: pass
    t_exp = now
    if raw_evs and (raw_evs[-1].get("type") in ("WITHDRAWN", "EXPIRED") or (raw_evs[-1].get("type") == "UPDATED" and (raw_evs[-1].get("details") or {}).get("superseded_by"))):
        pre = [e_ for e_ in raw_evs if e_.get("type") != "EXPIRED"]
        if pre and isinstance(pre[-1].get("iat"), int): t_exp = min(now, pre[-1]["iat"])
    if "direct_consent_jws" in b:   # extension pack lawful-basis/1: a fiduciary-issued consent, no CM and no relay
        import packs
        packs.verify_direct(b, {"check_jws": check_jws, "schema_errors": schema_errors, "ts": ts, "sha": sha, "SKEW": SKEW, "now": now}, res)
        return res
    pca = cj(res, "PCA", b["pca_jws"], jwks, "dpdp-pca+jwt")
    if pca is not None:
        errs = schema_errors("pca-payload", pca)
        res.add("PCA-001", not errs, "PCA schema" + (f": {errs[0]}" if errs else " ok"))
        host = urlparse(pca.get("iss", "")).hostname
        res.add("SIG-002", host == pca.get("consent_manager", {}).get("domain"), f"PCA iss host matches consent_manager.domain ({host})")
        ok = pca.get("nbf", 0) <= now + SKEW and pca.get("iat", 0) <= now + SKEW and t_exp - SKEW < pca.get("exp", 0)
        res.add("SIG-004", ok, f"PCA within nbf/iat at {now} and exp at {t_exp} (skew {SKEW}s)")
        res.add("SIG-004", pca.get("nbf", 0) <= pca.get("exp", 0), "PCA nbf <= exp")
    prev_jws, prev_ev, state_ok = None, None, True
    evs = []
    for i, jws in enumerate(b.get("events", []), 1):
        ev = cj(res, f"event[{i}]", jws, jwks, "dpdp-event+jwt")
        if ev is None: evs.append(None); continue
        errs = schema_errors("consent-event", ev)
        res.add("EVT-001", not errs, f"event[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        chain = ev.get("seq") == i and ev.get("prev_event_sha256") == (sha(prev_jws) if prev_jws else None)
        res.add("EVT-001", chain, f"event[{i}] seq={ev.get('seq')} and prev hash chain")
        if pca is not None:
            res.add("EVT-001", ev.get("artefact_id") == pca.get("artefact_id") and ev.get("pca_sha256") == sha(b["pca_jws"]), f"event[{i}] binds to this PCA")
        if ev["type"] == "EXPIRED" and pca is not None:   # EXP-001: not before exp (skew allowed)
            res.add("EXP-001", ev["iat"] >= pca["exp"] - SKEW, f"event[{i}] EXPIRED is not signed before the PCA's exp")
        if prev_ev is not None and prev_ev["type"] in ("DENIED", "WITHDRAWN", "EXPIRED"):
            state_ok = False; res.add("STA-001", False, f"event[{i}] {ev['type']} follows terminal {prev_ev['type']}")
        if prev_ev is None and ev["type"] not in ("GRANTED", "DENIED"):
            state_ok = False; res.add("STA-001", False, f"first event is {ev['type']}, expected GRANTED/DENIED")
        prev_jws, prev_ev = jws, ev; evs.append(ev)
    if b.get("events") and state_ok: res.add("STA-001", True, "event sequence is a legal state path")
    wrj = b.get("withdrawal_request_jws"); wr = None
    wev = next((e_ for e_ in reversed(evs) if e_ and e_.get("type") == "WITHDRAWN"), None)
    via_portal = bool(wev) and wev.get("details", {}).get("initiated_via") == "FIDUCIARY_PORTAL"
    if wrj:
        wr = cj(res, "withdrawal request", wrj, jwks, "dpdp-withdrawal+jwt")
        if wr is not None:
            errs = schema_errors("withdrawal-request", wr)
            res.add("WFD-002", not errs, "withdrawal request schema" + (f": {errs[0]}" if errs else " ok"))
            if errs: wr = None
    if via_portal or wrj:   # WFD-003: CM-A records a fiduciary's request only from the named fiduciary, only to narrow, and signs the event itself
        ok = wr is not None and pca is not None and wr["artefact_id"] == pca["artefact_id"] and wr["opaque_subject_token"] == pca["principal"]["opaque_subject_token"] \
            and wr["fiduciary_id"] == pca["data_fiduciary"]["fiduciary_id"]
        res.add("WFD-003", ok, "withdrawal request names the artefact, its subject token and the fiduciary named in the PCA")
        if wr is not None and pca is not None:
            granted = {p_["purpose_code"] for p_ in pca["purposes"] if p_["granted"]}
            res.add("WFD-003", set(wr["withdrawn_purposes"]) <= granted, "withdrawal request only narrows consent (every purpose was granted)")
        if wev is not None:
            d_ = wev.get("details", {})
            res.add("WFD-003", wr is not None and via_portal and d_.get("withdrawn_purposes") == (wr or {}).get("withdrawn_purposes") and d_.get("requested_at") == (wr or {}).get("requested_at"),
                    "the WITHDRAWN event records initiated_via FIDUCIARY_PORTAL and copies the request's purposes and requested_at")
            if wr is not None: res.add("WFD-003", wev["iat"] >= ts(wr["requested_at"]) - SKEW, "the event is not earlier than the request (skew allowed)")
    er = b.get("erasure_request")
    if er:
        errs = schema_errors("erasure-request", er)
        res.add("ERQ-001", not errs, "erasure request schema" + (f": {errs[0]}" if errs else " ok"))
        last = b["events"][-1] if b.get("events") else None
        res.add("ERQ-001", bool(last) and er.get("withdrawn_event_jws") == last and prev_ev and prev_ev["type"] == "WITHDRAWN", "erasure request carries the chain's final WITHDRAWN event")
        ch = er.get("chain_head")
        if ch is not None:   # EVT-002
            ok = 1 <= ch["seq"] <= len(b.get("events", [])) and sha(b["events"][ch["seq"] - 1]) == ch["hash"]
            res.add("EVT-002", ok, f"erasure request chain_head (seq {ch['seq']}) matches the event at that seq")
        if prev_ev and pca:
            res.add("ERQ-001", er.get("artefact_id") == pca.get("artefact_id") and er.get("opaque_subject_token") == pca["principal"]["opaque_subject_token"], "erasure request matches PCA artefact and subject token")
    receipts = b.get("receipts") or ([b["receipt_jws"]] if b.get("receipt_jws") else [])
    prev_r, final_seen = None, False
    for i, rj in enumerate(receipts, 1):
        rc = cj(res, f"receipt[{i}]", rj, jwks, "dpdp-receipt+jwt")
        if rc is None: continue
        errs = schema_errors("erasure-receipt", rc)
        res.add("RCP-001", not errs, f"receipt[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        if er: res.add("TRG-001", rc.get("trigger") == er.get("trigger"), f"receipt[{i}] carries the directive's trigger ({er.get('trigger')})")
        if rc.get("trigger") == "EXPIRY":
            last_e = b["events"][-1] if b.get("events") else None
            res.add("EXP-003", bool(last_e) and prev_ev is not None and prev_ev["type"] == "EXPIRED" and rc.get("expired_event_sha256") == sha(last_e),
                    f"receipt[{i}] EXPIRY binds to the chain's final EXPIRED event")
            if pca is not None and "processing_stopped_at" in rc:   # EXP-002: the fiduciary stops at exp, told or not
                res.add("EXP-002", ts(rc["processing_stopped_at"]) <= pca["exp"] + SKEW, f"receipt[{i}] processing stopped by the PCA's exp (skew {SKEW}s)")
        if "processing_stopped_at" in rc and "withdrawal_requested_at" in rc and "directive_received_at" in rc:   # WFD-001: the fiduciary did not wait for CM-A
            res.add("WFD-001", ts(rc["processing_stopped_at"]) <= ts(rc["directive_received_at"]), f"receipt[{i}] processing stopped no later than the directive arrived (the fiduciary did not wait for CM-A)")
        if via_portal:   # WFD-004: the receipt reports both times
            res.add("WFD-004", wr is not None and rc.get("withdrawal_requested_at") == wr["requested_at"] and "directive_received_at" in rc, f"receipt[{i}] reports the request time and the directive time")
        if er: res.add("RCP-001", rc.get("erasure_request_id") == er.get("erasure_request_id") and rc.get("artefact_id") == er.get("artefact_id"), f"receipt[{i}] references the erasure request and artefact")
        chain = rc.get("receipt_seq") == i and rc.get("prev_receipt_sha256") == (sha(prev_r) if prev_r else None) and not final_seen
        res.add("RCP-003", chain, f"receipt[{i}] seq={rc.get('receipt_seq')}, prev hash, and not after a final receipt")
        final_seen = final_seen or rc.get("erasure_status") != "INCOMPLETE_PROCESSOR_UNCONFIRMED"
        prev_r = rj
        for a in rc.get("processor_acks", []):
            if a.get("status") == "CONFIRMED" and a.get("ack_jws"):
                sub = Res(); p = cj(sub, f"ack {a['processor_id']}", a["ack_jws"], jwks, "dpdp-ack+jwt")
                good = p is not None and not sub.failed_ids() and p.get("processor_id") == a["processor_id"] and (not er or p.get("erasure_request_id") == er["erasure_request_id"])
                res.add("FAN-002", good, f"receipt[{i}] ack {a['processor_id']} signed and bound to the request")
                res.add("FAN-005", p is not None and not schema_errors("processor-ack", p), f"receipt[{i}] ack {a['processor_id']} payload schema")
                for h in (p or {}).get("retained_under_legal_hold", []) or []:
                    res.add("RET-002", h in rc.get("retained_under_legal_hold", []), f"receipt[{i}] includes the hold reported by {a['processor_id']} ({h.get('data_category')}, {h.get('legal_basis_code')})")
        for h in rc.get("retained_under_legal_hold", []):
            if h.get("legal_basis_code") == "MIN_RETENTION_LOGS" and "completed_at" in rc:
                res.add("RET-001", h["retain_until"] >= rc["completed_at"][:10], f"receipt[{i}] MIN_RETENTION_LOGS hold {h.get('data_category')} retains until {h['retain_until']}, not before completion {rc['completed_at'][:10]}")
    atts = []
    for i, aj in enumerate(b.get("relay_attestations") or [], 1):
        at = cj(res, f"relay[{i}]", aj, jwks, "dpdp-relay+jwt")
        if at is None: continue
        failed = at.get("outcome") == "DISPATCH_FAILED"
        rid = "RLY-005" if failed else "RLY-002"
        errs = schema_errors("relay-attestation", at)
        res.add(rid, not errs, f"relay[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        if errs: continue
        hop, wj = at["hop"], (er.get("withdrawn_event_jws") if er else None)
        wev = next((e for e in reversed(evs) if e and e.get("type") == "WITHDRAWN"), None)
        if hop == "CONSENT_DELIVERY":
            bound = pca is not None and at["relayed_sha256"] == sha(b["pca_jws"]) and at.get("artefact_id", pca["artefact_id"]) == pca["artefact_id"]
            item_t = pca.get("iat") if pca else None; what = "the delivered PCA"
        elif hop == "ERASURE_DIRECTIVE":
            bound = bool(er) and at["erasure_request_id"] == er["erasure_request_id"] and at["artefact_id"] == er["artefact_id"] and wj is not None and at["relayed_sha256"] == sha(wj)
            item_t = wev["iat"] if wev else None; what = "the erasure directive and its WITHDRAWN event"
        elif hop == "RIGHTS_RECORD":   # extension pack rights-grievance/1: each status is a relayed item
            rj_ = next((j_ for j_ in b.get("rights_records", []) if sha(j_) == at["relayed_sha256"]), None)
            pr_ = json.loads(b64d(rj_.split(".")[1])) if rj_ else None
            bound = pr_ is not None and pr_["record_id"] == at["record_id"]
            item_t = pr_["iat"] if pr_ else None; what = "a rights record in this bundle"
        elif hop == "SHARE_NOTICE":   # extension pack fiduciary-sharing/1
            sj_ = next((j_ for j_ in b.get("share_notices", []) if sha(j_) == at["relayed_sha256"]), None)
            ps_ = json.loads(b64d(sj_.split(".")[1])) if sj_ else None
            bound = ps_ is not None and ps_["notice_id"] == at["notice_id"] and ps_["artefact_id"] == at["artefact_id"]
            item_t = ps_["iat"] if ps_ else None; what = "a sharing notice in this bundle"
        elif hop == "LIFECYCLE_EVENT":
            ej_ = next((j_ for j_ in b.get("events", []) if sha(j_) == at["relayed_sha256"]), None)
            pe_ = json.loads(b64d(ej_.split(".")[1])) if ej_ else None
            bound = pe_ is not None and pe_.get("type") == "EXPIRED" and at["artefact_id"] == pe_["artefact_id"]
            item_t = pe_["iat"] if pe_ else None; what = "an EXPIRED event in this bundle"
        elif hop == "WITHDRAWAL_REQUEST":
            bound = wr is not None and at["relayed_sha256"] == sha(wrj) and at["request_id"] == wr["request_id"] and at["artefact_id"] == wr["artefact_id"]
            item_t = ts(wr["requested_at"]) if wr else None; what = "the fiduciary's withdrawal request"
        else:
            rj = next((r_ for r_ in receipts if sha(r_) == at["relayed_sha256"]), None)
            rcp = json.loads(b64d(rj.split(".")[1])) if rj else None
            bound = rcp is not None and at["erasure_request_id"] == rcp.get("erasure_request_id") and at["artefact_id"] == rcp.get("artefact_id") and (not er or at["erasure_request_id"] == er["erasure_request_id"])
            item_t = ts(rcp["completed_at"]) if rcp else None; what = "a receipt in this bundle"
        refused = failed and at.get("reason_code") == "RECIPIENT_REJECTED"   # the recipient refused the item, so no record of it exists to bind to
        if refused and not bound: res.add("RLY-002", True, f"relay[{i}] ({hop}) recipient-rejected statement: evidence of the attempt and the refusal; the refused item is not held, so there is nothing to bind to")
        else: res.add("RLY-002", bound, f"relay[{i}] ({hop}) binds to {what}")
        rcv = ts(at["received_from_origin_at"])
        if failed: res.add("RLY-005", rcv <= ts(at["last_attempt_at"]), f"relay[{i}] received_from_origin_at <= last_attempt_at")
        else: res.add("RLY-002", rcv <= ts(at["dispatched_at"]), f"relay[{i}] received_from_origin_at <= dispatched_at")
        if item_t is not None: res.add("RLY-003", rcv >= item_t - SKEW, f"relay[{i}] ({hop}) received no earlier than the relayed item (skew {SKEW}s)")
        if bound: atts.append((hop, at["relayed_sha256"]))
    if "relay_attestations" in b:   # RLY-004: only assessed when the bundle states which attestations it holds
        want = []
        if pca is not None and pca.get("data_fiduciary", {}).get("intermediary_cm_id"): want.append(("CONSENT_DELIVERY", sha(b["pca_jws"]), "PCA"))
        if er and er.get("withdrawn_event_jws"): want.append(("ERASURE_DIRECTIVE", sha(er["withdrawn_event_jws"]), "erasure directive"))
        want += [("LIFECYCLE_EVENT", sha(j_), "EXPIRED event") for j_, e_ in zip(b.get("events", []), evs) if e_ and e_.get("type") == "EXPIRED"]
        want += [("RIGHTS_RECORD", sha(j_), "rights record") for j_ in b.get("rights_records", [])]
        want += [("SHARE_NOTICE", sha(j_), "sharing notice") for j_ in b.get("share_notices", [])]
        if wrj: want.append(("WITHDRAWAL_REQUEST", sha(wrj), "withdrawal request"))
        want += [("RECEIPT_RETURN", sha(r_), f"receipt {n}") for n, r_ in enumerate(receipts, 1)]
        for hop, h, label in want:
            res.add("RLY-004", (hop, h) in atts, f"{hop} hop for the {label} is covered by a DISPATCHED attestation or a DISPATCH_FAILED statement")
    import packs   # extension-pack checks run only for artefacts the bundle holds
    packs.check(b, {"evs": evs, "wr": wr, "wev": wev, "via_portal": via_portal, "pca": pca, "er": er, "receipts": receipts, "ts": ts, "SKEW": SKEW, "sha": sha,
                    "schema_errors": schema_errors, "jwks": jwks, "cj": cj, "now": now}, res)
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("bundle"); ap.add_argument("--now")
    a = ap.parse_args()
    r = verify_bundle(json.load(open(a.bundle)), ts(a.now) if a.now else None)
    for rid, ok, msg in r.rows: print(("PASS " if ok else "FAIL ") + f"[{rid}] {msg}")
    bad = r.failed_ids(); print("RESULT:", "PASS" if not bad else "FAIL " + ",".join(sorted(bad)))
    sys.exit(1 if bad else 0)

if __name__ == "__main__": main()
