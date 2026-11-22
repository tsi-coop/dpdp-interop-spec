#!/usr/bin/env python3
"""Build conformance/vectors/*.json from examples/ (run tools/gen_examples.py first).
Uses the public DEMO keys (deterministic; never for real use). Each negative vector
lists the requirement IDs a conforming verifier MUST report as failed ("expect_fail")."""
import base64, copy, hashlib, json, os
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples"); OUT = os.path.join(ROOT, "conformance", "vectors")
b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
jcs = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
load = lambda n: json.load(open(os.path.join(EX, n)))
key = lambda l: Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"dpdp-interop-demo:" + l.encode()).digest())
K = {"nidhi": (key("nidhi"), "nidhi-2026-11"), "deccan": (key("deccan"), "deccan-2026-11"), "crm": (key("crm"), "crm-2026-11"), "kaveri": (key("kaveri"), "kaveri-2026-11")}

def sign(payload, who, typ, canonical=True, alg="EdDSA", kid=None):
    k, kid0 = K[who]
    h = b64u(jcs({"alg": alg, "kid": kid or kid0, "typ": typ}))
    raw = jcs(payload) if canonical else json.dumps(payload, indent=2, sort_keys=True).encode()
    p = b64u(raw)
    return f"{h}.{p}.{b64u(k.sign(f'{h}.{p}'.encode()))}"

def write(name, bundle, expect=None, desc=""):
    bundle = dict(bundle); bundle["_description"] = desc
    if expect is not None: bundle["expect_fail"] = expect
    sub = "invalid" if expect else "valid"
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    json.dump(bundle, open(os.path.join(OUT, sub, name + ".json"), "w"), indent=1); open(os.path.join(OUT, sub, name + ".json"), "a").write("\n")

pca = load("pca-payload.json"); ev1 = load("consent-event__granted.json"); ev2 = load("consent-event__withdrawn.json")
er = load("erasure-request.json"); rc = load("erasure-receipt.json"); ra = load("relay-attestation.json"); jwks = load("demo-jwks.json")
VERIFY_AT = "2026-11-21T10:00:00Z"

def build(pca=pca, ev1=ev1, ev2=ev2, er=er, rc=rc, relay=None, **kw):
    pj = kw.get("pca_jws") or sign(pca, "nidhi", "dpdp-pca+jwt")
    e1 = dict(ev1); e1["pca_sha256"] = sha(pj); e1j = sign(e1, "nidhi", "dpdp-event+jwt")
    e2 = dict(ev2); e2["pca_sha256"] = sha(pj); e2["prev_event_sha256"] = sha(e1j); e2j = sign(e2, "nidhi", "dpdp-event+jwt")
    req = dict(er); req["withdrawn_event_jws"] = e2j
    rj = sign(rc, "deccan", "dpdp-receipt+jwt")
    out = {"jwks": jwks, "verify_at": VERIFY_AT, "pca_jws": pj, "events": [e1j, e2j], "erasure_request": req, "receipt_jws": rj}
    if relay is not None:
        a = dict(ra, withdrawn_event_sha256=sha(e2j)); a.update(relay.get("override", {}))
        out["relay_attestations"] = [sign(a, relay.get("who", "kaveri"), "dpdp-relay+jwt", kid=relay.get("kid"))]
    return out

good = build(relay={})
write("withdrawal-partial-hold", good, desc="Grant, withdraw, erasure with GST legal hold; every artefact validly signed.")

def mut(fn):
    b = copy.deepcopy(good); fn(b); return b
def tamper(jws):
    h, p, s = jws.split("."); d = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))); d["purposes"][1]["granted"] = True
    return f"{h}.{b64u(jcs(d))}.{s}"

write("tampered-pca-payload", mut(lambda b: b.update(pca_jws=tamper(b["pca_jws"]))), ["SIG-002"], "PCA payload altered after signing.")
write("alg-rs256-rejected", build(pca_jws=sign(pca, "nidhi", "dpdp-pca+jwt", alg="RS256")), ["SIG-001"], "Header alg RS256 is not allowed.")
write("unknown-kid", build(pca_jws=sign(pca, "nidhi", "dpdp-pca+jwt", kid="nidhi-unknown")), ["SIG-002"], "kid not in the supplied JWKS.")
write("non-canonical-payload", build(pca_jws=sign(pca, "nidhi", "dpdp-pca+jwt", canonical=False)), ["SIG-003"], "Signed payload is pretty-printed, not RFC 8785 canonical.")
write("expired-pca", mut(lambda b: b.update(verify_at="2027-06-01T00:00:00Z")), ["SIG-004"], "Verified after exp.")
p = copy.deepcopy(pca); p["iss"] = "https://evilcm.example.in"
write("wrong-issuer", build(pca=p), ["SIG-002"], "iss host differs from consent_manager.domain.")
p = copy.deepcopy(pca); p["status"] = "GRANTED"
write("pca-has-lifecycle-status", build(pca=p), ["PCA-001"], "PCA carries a lifecycle status; PCAs are immutable.")
e = copy.deepcopy(ev2); e["seq"] = 3
write("event-seq-gap", build(ev2=e), ["EVT-001"], "Second event claims seq 3.")
b = build(); e2 = json.loads(base64.urlsafe_b64decode(b["events"][1].split(".")[1] + "==")); e2["prev_event_sha256"] = "0" * 64
b["events"][1] = sign(e2, "nidhi", "dpdp-event+jwt"); b["erasure_request"]["withdrawn_event_jws"] = b["events"][1]
write("event-prev-hash-mismatch", b, ["EVT-001"], "prev_event_sha256 does not match the previous event.")
b = build(); e3 = json.loads(base64.urlsafe_b64decode(b["events"][1].split(".")[1] + "==")); e3.update(event_id="evt_3b1f6a52-0c7d-47a9-9a21-5d6e8f90ab13", type="UPDATED", seq=3, prev_event_sha256=sha(b["events"][1]), details={})
b["events"].append(sign(e3, "nidhi", "dpdp-event+jwt")); b["erasure_request"] = None; b["receipt_jws"] = None
write("event-after-withdrawn", b, ["STA-001"], "UPDATED event after WITHDRAWN.")
r = dict(rc); r["erasure_request_id"] = "ers_req_00000000-0000-4000-8000-000000000000"
write("receipt-wrong-request", build(rc=r), ["RCP-001"], "Receipt references a different erasure request.")
r = copy.deepcopy(rc); r["processor_acks"][0]["ack_jws"] = r["processor_acks"][0]["ack_jws"][:-4] + "AAAA"
write("receipt-bad-processor-ack", build(rc=r), ["FAN-002"], "A processor ack signature is corrupted.")
r = dict(rc); r["erasure_status"] = "COMPLETED_FULL"
write("receipt-full-with-holds", build(rc=r), ["RCP-001"], "COMPLETED_FULL while legal holds are listed.")

# ---- receipt chains (RCP-003) ----
def chain(receipts, **kw):
    b = build(**kw); b.pop("receipt_jws"); b["receipts"] = receipts; return b
inc = copy.deepcopy(rc); inc.update(erasure_status="INCOMPLETE_PROCESSOR_UNCONFIRMED", retained_under_legal_hold=[])
inc["processor_acks"][1] = {"processor_id": "proc_sms_01", "status": "UNCONFIRMED"}
r1 = sign(inc, "deccan", "dpdp-receipt+jwt")
fin = copy.deepcopy(rc); fin.update(receipt_seq=2, prev_receipt_sha256=sha(r1), receipt_id="ers_4410b9e2-119c-4a88-9012-3f8d71c00292")
r2 = sign(fin, "deccan", "dpdp-receipt+jwt")
write("incomplete-then-final-receipts", chain([r1, r2]), desc="Receipt 1 INCOMPLETE (SMS unconfirmed); receipt 2 supersedes with PARTIAL_WITH_LEGAL_HOLD.")
write("receipt-after-final", chain([sign(rc, "deccan", "dpdp-receipt+jwt"), sign({**rc, "receipt_seq": 2, "prev_receipt_sha256": sha(sign(rc, "deccan", "dpdp-receipt+jwt")), "receipt_id": "ers_4410b9e2-119c-4a88-9012-3f8d71c00293"}, "deccan", "dpdp-receipt+jwt")]), ["RCP-003"], "A receipt follows an already-final receipt.")
gap = copy.deepcopy(fin); gap["receipt_seq"] = 3
write("receipt-seq-gap", chain([r1, sign(gap, "deccan", "dpdp-receipt+jwt")]), ["RCP-003"], "Second receipt claims seq 3.")
bad = copy.deepcopy(fin); bad["prev_receipt_sha256"] = "0" * 64
write("receipt-prev-hash-mismatch", chain([r1, sign(bad, "deccan", "dpdp-receipt+jwt")]), ["RCP-003"], "prev_receipt_sha256 does not match receipt 1.")
# ---- relay attestation (RLY-002/003) ----
write("relay-wrong-directive", build(relay={"override": {"erasure_request_id": "ers_req_00000000-0000-4000-8000-000000000000"}}), ["RLY-002"], "Attestation names a different erasure request.")
write("relay-event-hash-mismatch", build(relay={"override": {"withdrawn_event_sha256": "0" * 64}}), ["RLY-002"], "Attestation does not bind to the relayed WITHDRAWN event.")
write("relay-dispatched-before-received", build(relay={"override": {"dispatched_to_fiduciary_at": "2026-11-20T00:00:00+05:30"}}), ["RLY-002"], "dispatched_to_fiduciary_at precedes received_from_origin_at.")
write("relay-received-before-withdrawal", build(relay={"override": {"received_from_origin_at": "2026-11-19T00:00:00+05:30", "dispatched_to_fiduciary_at": "2026-11-19T00:00:01+05:30"}}), ["RLY-003"], "CM-B claims to have received the directive before the withdrawal was signed.")
write("relay-unknown-signer", build(relay={"kid": "kaveri-unknown"}), ["SIG-002"], "Attestation kid is not in the supplied JWKS.")
write("relay-signed-by-wrong-cm", build(relay={"who": "nidhi", "kid": "kaveri-2026-11"}), ["SIG-002"], "Attestation signed with a key other than CM-B's published key.")
print("vectors written")
