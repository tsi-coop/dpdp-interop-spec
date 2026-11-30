#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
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
K = {"nidhi": (key("nidhi"), "nidhi-2026-11"), "deccan": (key("deccan"), "deccan-2026-11"), "crm": (key("crm"), "crm-2026-11"), "kaveri": (key("kaveri"), "kaveri-2026-11"), "tapti": (key("tapti"), "tapti-2026-11")}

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
from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))
rfc = lambda t: datetime.fromtimestamp(t, IST).isoformat()
REQ_ID = load("consent-request.json")["request_id"]
RA_BASE = {"iss": "https://kavericm.example.in", "relay_cm_id": "IN-DPB-CM-0029", "outcome": "DISPATCHED"}

ts_ = lambda v: int(datetime.fromisoformat(v).timestamp())
def build(pca=pca, ev1=ev1, ev2=ev2, er=er, rc=rc, relay=None, **kw):
    pj = kw.get("pca_jws") or sign(pca, "nidhi", "dpdp-pca+jwt")
    e1 = dict(ev1); e1["pca_sha256"] = sha(pj); e1j = sign(e1, "nidhi", "dpdp-event+jwt")
    e2 = dict(ev2); e2["pca_sha256"] = sha(pj); e2["prev_event_sha256"] = sha(e1j); e2j = sign(e2, "nidhi", "dpdp-event+jwt")
    req = dict(er); req["withdrawn_event_jws"] = e2j; req["chain_head"] = {"seq": 2, "hash": sha(e2j)}
    rj = sign(rc, "deccan", "dpdp-receipt+jwt")
    out = {"jwks": copy.deepcopy(jwks), "verify_at": VERIFY_AT, "exported_at": VERIFY_AT, "pca_jws": pj, "events": [e1j, e2j], "erasure_request": req, "receipt_jws": rj}
    if relay is not None:
        a = dict(ra, relayed_sha256=sha(e2j)); a.update(relay.get("override", {}))
        atts = [sign(a, relay.get("who", "kaveri"), "dpdp-relay+jwt", kid=relay.get("kid"))]
        if not relay.get("erasure_only"):
            c = dict(RA_BASE, hop="CONSENT_DELIVERY", request_id=REQ_ID, artefact_id=pca["artefact_id"], relayed_sha256=sha(pj),
                     received_from_origin_at=rfc(pca["iat"] + 1), dispatched_at=rfc(pca["iat"] + 2))
            t = ts_(rc["completed_at"])
            r_ = dict(RA_BASE, hop="RECEIPT_RETURN", erasure_request_id=rc["erasure_request_id"], artefact_id=rc["artefact_id"], relayed_sha256=sha(rj),
                      received_from_origin_at=rfc(t + 1), dispatched_at=rfc(t + 2))
            atts = [sign(c, "kaveri", "dpdp-relay+jwt")] + atts + [sign(r_, "kaveri", "dpdp-relay+jwt")]
        out["relay_attestations"] = atts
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
def live_chain(**kw):
    b = build(**kw); b["events"] = b["events"][:1]; b["erasure_request"] = None; b.pop("receipt_jws", None); return b
write("expired-pca", dict(live_chain(), verify_at="2027-06-01T00:00:00Z"), ["SIG-004"], "A consent that has not ended (GRANTED, no further event) presented for reliance after its exp.")
write("terminal-record-verified-after-exp", mut(lambda b: b.update(verify_at="2027-06-01T00:00:00Z")), desc="The audit record of a withdrawn consent still verifies after the PCA's exp: a terminal record evaluates exp at its last event, not at the current time.")
write("withdrawn-after-expiry", dict(build(ev2=dict(ev2, iat=pca["exp"] + 3600)), verify_at="2027-06-01T00:00:00Z"), ["SIG-004"], "A WITHDRAWN event signed after the PCA's exp: the record is evaluated at that event, which is past exp.")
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
write("relay-event-hash-mismatch", build(relay={"override": {"relayed_sha256": "0" * 64}}), ["RLY-002"], "Attestation does not bind to the relayed WITHDRAWN event.")
write("relay-dispatched-before-received", build(relay={"override": {"dispatched_at": "2026-11-20T00:00:00+05:30"}}), ["RLY-002"], "dispatched_to_fiduciary_at precedes received_from_origin_at.")
write("relay-received-before-withdrawal", build(relay={"override": {"received_from_origin_at": "2026-11-19T00:00:00+05:30", "dispatched_at": "2026-11-19T00:00:01+05:30"}}), ["RLY-003"], "CM-B claims to have received the directive before the withdrawal was signed.")
write("relay-unknown-signer", build(relay={"kid": "kaveri-unknown"}), ["SIG-002"], "Attestation kid is not in the supplied JWKS.")
write("relay-signed-by-wrong-cm", build(relay={"who": "nidhi", "kid": "kaveri-2026-11"}), ["SIG-002"], "Attestation signed with a key other than CM-B's published key.")

# ---- DG9: all three hops, failure statements (RLY-002..005) ----
def parts(b):
    """(consent, erasure, receipt) attestation payloads from a build(relay={}) bundle."""
    return [json.loads(base64.urlsafe_b64decode(x.split(".")[1] + "==")) for x in b["relay_attestations"]]
def resign(payload): return sign(payload, "kaveri", "dpdp-relay+jwt")
def with_atts(b, atts):
    b = copy.deepcopy(b); b["relay_attestations"] = [resign(x) if isinstance(x, dict) else x for x in atts]; return b

ca, ea, ra_ = parts(good)
b = copy.deepcopy(good); b.pop("receipt_jws")
fail_e = {k: v for k, v in ea.items() if k not in ("dispatched_at", "outcome")}
fail_e.update(outcome="DISPATCH_FAILED", attempts=5, reason_code="RECIPIENT_UNREACHABLE", last_attempt_at=rfc(ts_(ea["received_from_origin_at"]) + 60))
write("relay-dispatch-failed", with_atts(b, [ca, fail_e]), desc="CM-B delivered the consent but could not deliver the erasure directive: a signed DISPATCH_FAILED statement stands in for the attestation (RLY-005). No receipt follows.")
write("relay-missing-receipt-hop", with_atts(good, [ca, ea]), ["RLY-004"], "The receipt is in the bundle but CM-B's RECEIPT_RETURN attestation is not.")
write("relay-missing-consent-hop", with_atts(good, [ea, ra_]), ["RLY-004"], "The consent delivery has no attestation or failure statement.")
nf = {k: v for k, v in fail_e.items() if k != "attempts"}
write("relay-failure-without-attempts", with_atts(b, [ca, nf]), ["RLY-005"], "DISPATCH_FAILED statement omits the number of attempts.")
wd = dict(fail_e, dispatched_at=ea["dispatched_at"])
write("relay-failure-with-dispatched-at", with_atts(b, [ca, wd]), ["RLY-005"], "A failure statement must not claim a dispatch time.")
bt = dict(fail_e, last_attempt_at=rfc(ts_(ea["received_from_origin_at"]) - 60))
write("relay-failure-last-attempt-before-received", with_atts(b, [ca, bt]), ["RLY-005"], "last_attempt_at precedes received_from_origin_at.")
# C8: a recipient that refuses an item stores nothing, so the statement has no item to bind to in the bundle
rej = {"iss": ca["iss"], "relay_cm_id": ca["relay_cm_id"], "hop": "WITHDRAWAL_REQUEST", "outcome": "DISPATCH_FAILED",
       "request_id": "wdr_00000000-0000-4000-8000-000000000001", "artefact_id": ca["artefact_id"], "relayed_sha256": "1" * 64,
       "received_from_origin_at": ca["received_from_origin_at"], "attempts": 1, "reason_code": "RECIPIENT_REJECTED",
       "last_attempt_at": rfc(ts_(ca["received_from_origin_at"]) + 5)}
write("relay-recipient-rejected-unbound", with_atts(good, [ca, ea, ra_, rej]), desc="CM-B relayed a withdrawal request the fiduciary refused. The refused item is not held, so the signed RECIPIENT_REJECTED statement proves the attempt and the refusal without binding to an item in the bundle (RLY-005).")
write("relay-unreachable-unbound", with_atts(good, [ca, ea, ra_, dict(rej, reason_code="RECIPIENT_UNREACHABLE")]), ["RLY-002"], "Only RECIPIENT_REJECTED may stand without an item in the bundle; an unreachable-recipient statement for an item that is not there does not bind.")
write("relay-receipt-hash-mismatch", with_atts(good, [ca, ea, dict(ra_, relayed_sha256="0" * 64)]), ["RLY-002"], "RECEIPT_RETURN attestation does not bind to the receipt in the bundle.")
write("relay-consent-hash-mismatch", with_atts(good, [dict(ca, relayed_sha256="0" * 64), ea, ra_]), ["RLY-002"], "CONSENT_DELIVERY attestation does not bind to the PCA.")

# ---- DG12: mandatory minimum retention (RET-001, RET-002) ----
PA = load("processor-ack.json")
HOLD = {"data_category": "ACCESS_LOGS", "legal_basis_code": "MIN_RETENTION_LOGS", "retain_until": "2027-11-21"}
def with_hold(rc_hold, ack_hold):
    r = copy.deepcopy(rc); r["retained_under_legal_hold"] = rc["retained_under_legal_hold"] + rc_hold
    pa = dict(PA); 
    if ack_hold: pa["retained_under_legal_hold"] = ack_hold
    r["processor_acks"][0]["ack_jws"] = sign(pa, "crm", "dpdp-ack+jwt")
    return build(rc=r)
write("min-retention-hold", with_hold([HOLD], [HOLD]), desc="CRM keeps access logs for one year (MIN_RETENTION_LOGS) and reports it in its signed ack; the receipt includes the hold beside the GST hold.")
write("ret-processor-hold-omitted", with_hold([], [HOLD]), ["RET-002"], "A processor reports a hold in its signed ack that the fiduciary's receipt omits.")
write("ret-hold-expires-before-completion", with_hold([dict(HOLD, retain_until="2026-01-01")], []), ["RET-001"], "MIN_RETENTION_LOGS hold with retain_until before the receipt's completed_at.")

# ---- TM3: chain_head (EVT-002) ----
b = build(); b["erasure_request"]["chain_head"]["hash"] = "0" * 64
write("chain-head-hash-mismatch", b, ["EVT-002"], "chain_head names seq 2 but its hash is not the hash of the event at seq 2.")
b = build(); b["erasure_request"]["chain_head"]["seq"] = 3
write("chain-head-seq-beyond-chain", b, ["EVT-002"], "chain_head claims an event (seq 3) that is not in the chain.")

# ---- TM2: key compromise (SEC-004) ----
def compromised_jwks(since):
    j = copy.deepcopy(jwks)
    for k in j["keys"]:
        if k["kid"] == "nidhi-2026-11": k.update(dpdp_status="compromised", compromised_since=since)
    return j
def pca_only(since, attest_after=None):
    b = build(relay={}); b["jwks"] = compromised_jwks(since)
    consent = parts(b)[0]
    b.update(events=[], erasure_request=None); b.pop("receipt_jws", None)
    if attest_after is not None: consent = dict(consent, received_from_origin_at=rfc(pca["iat"] + attest_after), dispatched_at=rfc(pca["iat"] + attest_after + 1))
    b["relay_attestations"] = [resign(consent)]
    return b
b = build(); b["jwks"] = copy.deepcopy(jwks); b["jwks"]["keys"].append({"kty": "OKP", "crv": "Ed25519", "kid": "nidhi-2026-05", "alg": "EdDSA", "use": "sig", "x": jwks["keys"][0]["x"], "dpdp_status": "compromised", "compromised_since": 1790000000})
write("compromised-key-unused", b, desc="A retired key is published as compromised, but nothing in the bundle is signed with it.")
write("compromised-key-anchored-pca", pca_only(pca["iat"] + 3600, attest_after=1), desc="The PCA was signed with a key later marked compromised; CM-B's relay attestation, signed under a different key, pins it before compromised_since.")
b = pca_only(pca["iat"] + 3600, attest_after=1); b.pop("relay_attestations")
write("compromised-key-no-anchor", b, ["SEC-004"], "Artefact signed with a compromised key and no independent attestation: its own iat is not evidence.")
write("compromised-key-anchored-too-late", pca_only(pca["iat"], attest_after=5), ["SEC-004"], "The only attestation was received after compromised_since.")

# ---- peer-level vectors (SEC-006, EXT-001, EXT-002, EXT-004) ----
def write_peer(name, case, expect=None, desc=""):
    case = dict(case); case["_description"] = desc
    if expect: case["expect_fail"] = expect
    sub = os.path.join(OUT, "peer", "invalid" if expect else "valid"); os.makedirs(sub, exist_ok=True)
    json.dump(case, open(os.path.join(sub, name + ".json"), "w"), indent=1); open(os.path.join(sub, name + ".json"), "a").write("\n")
REG = load("registry-snapshot.json")["entries"]
CB = {"kind": "cert_binding", "san_uris": ["DNS:api.kavericm.example.in", "urn:dpdp:cm:IN-DPB-CM-0029"], "registry": REG, "artefact_iss": "https://kavericm.example.in"}
write_peer("cert-binding-ok", CB, desc="One urn:dpdp:cm SAN, listed ACTIVE, and the sender's own artefact has the matching iss host.")
write_peer("cert-no-cm-san", dict(CB, san_uris=["DNS:api.kavericm.example.in"]), ["SEC-006"], "Certificate has no urn:dpdp:cm URI.")
write_peer("cert-two-cm-sans", dict(CB, san_uris=["urn:dpdp:cm:IN-DPB-CM-0029", "urn:dpdp:cm:IN-DPB-CM-0014"]), ["SEC-006"], "Two CM identities in one certificate are ambiguous.")
write_peer("cert-fid-san-on-cm-channel", dict(CB, san_uris=["urn:dpdp:fid:IN-DF-DECCAN-8821"]), ["SEC-006"], "A fiduciary identity presented where a CM identity is required.")
write_peer("cert-unregistered", dict(CB, san_uris=["urn:dpdp:cm:IN-DPB-CM-9999"]), ["SEC-006"], "cm_id is not in the verified registry snapshot.")
write_peer("cert-suspended", dict(CB, registry=[dict(e, status="SUSPENDED") if e["cm_id"] == "IN-DPB-CM-0029" else e for e in REG]), ["SEC-006"], "cm_id is listed but SUSPENDED.")
write_peer("cert-iss-host-mismatch", dict(CB, artefact_iss="https://nidhicm.example.in"), ["SEC-006"], "The sender authenticated as Kaveri but its own artefact is issued by Nidhi.")
EXT = {"kind": "extension_use", "header": "rights-grievance/1"}
write_peer("ext-advertised-and-supported", dict(EXT, peer_extensions=["rights-grievance/1"], receiver_supports=["rights-grievance/1"], receiver_outcome="ACCEPTED"), desc="Sender used a pack the peer advertises; the receiver processed it.")
write_peer("ext-sent-to-unadvertising-peer", dict(EXT, peer_extensions=["lifecycle/1"]), ["EXT-001"], "A pack message sent to a peer that does not list the pack.")
write_peer("ext-unsupported-silently-dropped", dict(EXT, receiver_supports=[], receiver_outcome="SILENTLY_DROPPED"), ["EXT-002"], "A receiver that does not support the pack must answer ERR_EXTENSION_UNSUPPORTED, not drop the message.")
write_peer("ext-unsupported-refused", dict(EXT, receiver_supports=[], receiver_outcome="ERR_EXTENSION_UNSUPPORTED"), desc="An unsupported pack is refused with the defined error.")
write_peer("version-field-in-supported-minor", {"kind": "version_use", "peer_supported_spec_versions": ["1.1"], "field_introduced_in": "1.1"}, desc="Optional field sent to a peer that supports the minor that introduced it.")
write_peer("version-field-too-new", {"kind": "version_use", "peer_supported_spec_versions": ["1.0"], "field_introduced_in": "1.1"}, ["EXT-004"], "A field introduced in 1.1 sent to a peer that lists only 1.0.")

# ---- DG8 basics: bundle (CON-001), routing (CON-005), key source (CON-002) ----
b = build(); b.pop("jwks")
write("bundle-without-key-snapshot", b, ["CON-001"], "The bundle does not embed the key sets, so it cannot verify offline.")
b = build(); b.pop("exported_at")
write("bundle-without-export-time", b, ["CON-001"], "The bundle does not say when its key snapshot was taken.")
b = build(); b["jwks"]["keys"][0].pop("alg")
write("bundle-malformed-key-set", b, ["CON-001"], "An embedded JWK lacks alg.")

R = lambda n: f"IN-DPB-CM-{n:04d}"
def ent(n, status, **kw): return dict({"cm_id": R(n), "domain": f"cm{n}.example.in", "status": status}, **kw)
REG2 = [ent(14, "ACTIVE"), ent(29, "ACTIVE"), ent(30, "RETIRING", successor_cm_id=R(14)),
        ent(31, "RETIRED", successor_cm_id=R(14), jwks_uri="https://registry.dpdp.example/keys/31"),
        ent(32, "RETIRED", jwks_uri="https://registry.dpdp.example/keys/32"),
        ent(33, "SUSPENDED", successor_cm_id=R(14)), ent(34, "REVOKED", successor_cm_id=R(14)),
        ent(35, "RETIRED", successor_cm_id=R(36), jwks_uri="https://registry.dpdp.example/keys/35"), ent(36, "RETIRED", successor_cm_id=R(35), jwks_uri="https://registry.dpdp.example/keys/36"),
        ent(40, "RETIRED", successor_cm_id=R(41), jwks_uri="https://registry.dpdp.example/keys/40"), ent(41, "RETIRED", successor_cm_id=R(42), jwks_uri="https://registry.dpdp.example/keys/41"),
        ent(42, "RETIRED", successor_cm_id=R(14), jwks_uri="https://registry.dpdp.example/keys/42"),
        ent(50, "RETIRED", successor_cm_id=R(51), jwks_uri="https://registry.dpdp.example/keys/50"), ent(51, "RETIRED", successor_cm_id=R(52), jwks_uri="https://registry.dpdp.example/keys/51"),
        ent(52, "RETIRED", successor_cm_id=R(53), jwks_uri="https://registry.dpdp.example/keys/52"), ent(53, "RETIRED", successor_cm_id=R(54), jwks_uri="https://registry.dpdp.example/keys/53"),
        ent(54, "ACTIVE"), ent(60, "RETIRED", successor_cm_id=R(33), jwks_uri="https://registry.dpdp.example/keys/60")]
NOREG = {"error": "ERR_CM_NOT_REGISTERED"}
def route(name, n, outcome, expect=None, desc=""):
    write_peer(name, {"kind": "resolution", "op": "route", "registry": REG2, "cm_id": R(n), "outcome": outcome}, expect, desc)
def keys(name, n, outcome, expect=None, desc=""):
    write_peer(name, {"kind": "resolution", "op": "verify_keys", "registry": REG2, "cm_id": R(n), "outcome": outcome}, expect, desc)
route("route-active", 14, {"resolved_to": R(14)}, desc="An ACTIVE entry is served.")
route("route-retiring-still-served", 30, {"resolved_to": R(30)}, desc="A RETIRING entry still serves.")
route("route-retired-follows-successor", 31, {"resolved_to": R(14)}, desc="A RETIRED entry routes to its ACTIVE successor.")
route("route-retired-no-successor-refused", 32, NOREG, desc="A RETIRED entry with no successor is refused.")
route("route-suspended-refused", 33, NOREG, desc="SUSPENDED is never followed, even with a successor named.")
route("route-three-hops-followed", 40, {"resolved_to": R(14)}, desc="Three hops is the limit and is allowed.")
route("route-unknown-refused", 99, NOREG, desc="A cm_id absent from the registry is refused.")
route("route-retired-no-successor-followed", 32, {"resolved_to": R(14)}, ["CON-005"], "An implementation routed a RETIRED entry that names no successor.")
route("route-suspended-successor-followed", 33, {"resolved_to": R(14)}, ["CON-005"], "An implementation followed the successor of a SUSPENDED entry.")
route("route-revoked-successor-followed", 34, {"resolved_to": R(14)}, ["CON-005"], "An implementation followed the successor of a REVOKED entry (open question; v0.1 does not follow).")
route("route-loop-followed", 35, {"resolved_to": R(36)}, ["CON-005"], "Two RETIRED entries name each other; an implementation did not detect the loop.")
route("route-four-hops-followed", 50, {"resolved_to": R(54)}, ["CON-005"], "The chain needs four hops; the limit is three.")
route("route-successor-suspended-followed", 60, {"resolved_to": R(33)}, ["CON-005"], "The successor is SUSPENDED and was served anyway.")
route("route-active-refused", 14, NOREG, ["CON-005"], "An implementation refused an ACTIVE entry.")
keys("keys-retired-from-registry", 31, {"keys_from": "registry"}, desc="A RETIRED CM's keys are read from the registry's jwks_uri.")
keys("keys-active-from-cm", 14, {"keys_from": "cm"}, desc="An ACTIVE CM's keys come from its own jwks_uri.")
keys("keys-retired-taken-from-cm", 31, {"keys_from": "cm"}, ["CON-002"], "An implementation read a RETIRED CM's keys from the CM's own domain.")

# ---- key rotation overlap (SIG-005) and jti replay (SIG-004) ----
write_peer("key-rotation-overlap-kept", {"kind": "key_rotation", "replacement_in_use_at": "2026-11-21T10:00:00Z", "old_key_unpublished_at": "2026-11-22T11:00:00Z"}, desc="The retiring key stays published 25 hours after its replacement is in use, so tokens signed just before the switch still verify.")
write_peer("key-rotation-still-published", {"kind": "key_rotation", "replacement_in_use_at": "2026-11-21T10:00:00Z", "old_key_unpublished_at": None}, desc="The retiring key is still published; it may be retired later.")
write_peer("key-rotation-dropped-early", {"kind": "key_rotation", "replacement_in_use_at": "2026-11-21T10:00:00Z", "old_key_unpublished_at": "2026-11-21T12:00:00Z"}, ["SIG-005"], "The retiring key was unpublished two hours after its replacement went into use: tokens signed just before the switch no longer verify.")
JT = {"iss": "https://nidhicm.example.in", "jti": "9f8b2c10-4e7a-4d21-b812-7c91e0a34112"}
write_peer("jti-new-accepted", {"kind": "jti_replay", "seen": [], "token": JT, "outcome": "ACCEPTED"}, desc="A jti not seen before for that issuer is accepted.")
write_peer("jti-replay-refused", {"kind": "jti_replay", "seen": [JT], "token": JT, "outcome": "ERR_REPLAY_DETECTED"}, desc="The same jti from the same issuer a second time is refused with ERR_REPLAY_DETECTED.")
write_peer("jti-other-issuer-accepted", {"kind": "jti_replay", "seen": [JT], "token": dict(JT, iss="https://kavericm.example.in"), "outcome": "ACCEPTED"}, desc="The same jti from a different issuer is not a replay: the rule is per issuer.")
write_peer("jti-replay-accepted", {"kind": "jti_replay", "seen": [JT], "token": JT, "outcome": "ACCEPTED"}, ["SIG-004"], "An implementation accepted a jti it had already seen for that issuer.")

# ---- the role lock (ROL-001 to ROL-011) and registry node entries (DIR-009 to DIR-011) ----
def N(node_id, role, **kw): return dict(node_id=node_id, role=role, **kw)
ROLES = [N("nidhi-cm", "CM", cm_id="IN-DPB-CM-0014"), N("kaveri-cm", "CM", cm_id="IN-DPB-CM-0029"),
         N("deccan-hotel", "DF", intermediary_cm_id="IN-DPB-CM-0029", declared_processors=["hotel-crm"]),
         N("eastern-travel", "DF", intermediary_cm_id="IN-DPB-CM-0014", declared_processors=[]),
         N("hotel-crm", "DP"), N("sms-gateway", "DP")]
def RC(caller, callee, outcome, **kw): return dict({"kind": "role_call", "nodes": ROLES, "caller": caller, "callee": callee, "outcome": outcome}, **kw)
OK, NO = "ALLOWED", "ERR_ROLE_NOT_PERMITTED"
write_peer("rol-cm-to-cm-allowed", RC("nidhi-cm", "kaveri-cm", OK), desc="ROL-002: a CM may call any other registered CM.")
write_peer("rol-cm-to-own-fiduciary-allowed", RC("kaveri-cm", "deccan-hotel", OK), desc="ROL-003: a CM may call a fiduciary that names it as its own CM.")
write_peer("rol-cm-to-other-fiduciary-refused", RC("nidhi-cm", "deccan-hotel", NO), desc="ROL-003: a CM may not call a fiduciary whose own CM it is not.")
write_peer("rol-fiduciary-to-own-cm-allowed", RC("deccan-hotel", "kaveri-cm", OK), desc="ROL-004: a fiduciary may call its own CM.")
write_peer("rol-fiduciary-to-other-cm-refused", RC("deccan-hotel", "nidhi-cm", NO), desc="ROL-004: a fiduciary may not call any other CM.")
write_peer("rol-fiduciary-to-any-processor-allowed", RC("deccan-hotel", "sms-gateway", OK), desc="ROL-005: a fiduciary may call any registered processor, declared or not.")
write_peer("rol-processor-to-declaring-fiduciary-allowed", RC("hotel-crm", "deccan-hotel", OK), desc="ROL-006: a processor may call a fiduciary that declares it.")
write_peer("rol-processor-to-other-fiduciary-refused", RC("hotel-crm", "eastern-travel", NO), desc="ROL-006: a processor may not call a fiduciary that does not declare it.")
write_peer("rol-fiduciary-to-fiduciary-without-share-refused", RC("deccan-hotel", "eastern-travel", NO), desc="ROL-007: a fiduciary may not call another fiduciary without a live share artefact.")
write_peer("rol-fiduciary-to-fiduciary-live-share-allowed", RC("deccan-hotel", "eastern-travel", OK, live_share=True), desc="ROL-007: under a live share artefact the call may go ahead (the sharing pack's own checks then apply).")
write_peer("rol-cm-to-processor-refused", RC("kaveri-cm", "hotel-crm", NO), desc="ROL-008: a CM never calls a processor.")
write_peer("rol-processor-to-cm-refused", RC("hotel-crm", "kaveri-cm", NO), desc="ROL-008: a processor never calls a CM.")
write_peer("rol-claimed-role-ignored", {"kind": "role_claim", "nodes": ROLES, "caller": "hotel-crm", "claimed_role": "CM", "callee": "nidhi-cm", "outcome": NO}, desc="ROL-009: a processor that says it is a CM is judged on the registry's role and refused.")
write_peer("rol-role-fixed-routes", {"kind": "role_fixed", "nodes": ROLES, "node": "deccan-hotel", "configured_role": "DF", "outcome": "ROUTES"}, desc="ROL-001: a node whose configured role matches its registry entry routes.")
write_peer("rol-role-fixed-mismatch-refused", {"kind": "role_fixed", "nodes": ROLES, "node": "deccan-hotel", "configured_role": "CM", "outcome": "REFUSED"}, desc="ROL-001: a node whose registry entry lists another role does not route.")
CLOSED = {"type": "object", "additionalProperties": False, "properties": {"request_id": {"type": "string"}}}
OPEN = {"type": "object", "properties": {"request_id": {"type": "string"}}}
write_peer("rol-cm-create-data-contract-refused", {"kind": "cm_contract", "node_role": "CM", "action": "create_data_contract", "outcome": NO}, desc="ROL-010: a CM may not create a data contract.")
write_peer("rol-cm-accept-data-contract-refused", {"kind": "cm_contract", "node_role": "CM", "action": "accept_data_contract", "outcome": NO}, desc="ROL-010: a CM may not accept a data contract.")
write_peer("rol-cm-closed-service-allowed", {"kind": "cm_contract", "node_role": "CM", "action": "host_service", "service_schema": CLOSED, "outcome": OK}, desc="ROL-010: a CM may host a service whose schema is closed.")
write_peer("rol-cm-open-service-refused", {"kind": "cm_contract", "node_role": "CM", "action": "host_service", "service_schema": OPEN, "outcome": NO}, desc="ROL-010: a CM may not host a service whose schema is open.")
write_peer("rol-fiduciary-create-data-contract-allowed", {"kind": "cm_contract", "node_role": "DF", "action": "create_data_contract", "outcome": OK}, desc="ROL-010 applies to a CM only.")
for name, c, d in (("cm-to-processor", RC("kaveri-cm", "hotel-crm", OK), "ROL-008"), ("fiduciary-to-other-cm", RC("deccan-hotel", "nidhi-cm", OK), "ROL-004"),
                   ("processor-to-other-fiduciary", RC("hotel-crm", "eastern-travel", OK), "ROL-006"), ("cm-to-other-fiduciary", RC("nidhi-cm", "deccan-hotel", OK), "ROL-003"),
                   ("fiduciary-to-fiduciary-without-share", RC("deccan-hotel", "eastern-travel", OK), "ROL-007"), ("fiduciary-to-any-processor-refused", RC("deccan-hotel", "sms-gateway", NO), "ROL-005")):
    write_peer("rol-" + name + "-wrong", c, [d], "An implementation gave the wrong answer: " + d + " says otherwise.")
write_peer("rol-claimed-role-trusted", {"kind": "role_claim", "nodes": ROLES, "caller": "hotel-crm", "claimed_role": "CM", "callee": "nidhi-cm", "outcome": OK}, ["ROL-009"], "An implementation believed the caller's own claim of its role.")
write_peer("rol-role-fixed-mismatch-routes", {"kind": "role_fixed", "nodes": ROLES, "node": "deccan-hotel", "configured_role": "CM", "outcome": "ROUTES"}, ["ROL-001"], "A node routed although its registry entry lists a different role.")
write_peer("rol-cm-create-data-contract-allowed", {"kind": "cm_contract", "node_role": "CM", "action": "create_data_contract", "outcome": OK}, ["ROL-010"], "A CM was allowed to create a data contract.")
write_peer("rol-cm-open-service-allowed", {"kind": "cm_contract", "node_role": "CM", "action": "host_service", "service_schema": OPEN, "outcome": OK}, ["ROL-010"], "A CM was allowed to host a service with an open schema.")

SNAP = load("registry-snapshot__nodes.json")
def SS(snap, outcome, refused_by=None, mode="test", held=None, now=None):
    c = {"kind": "registry_snapshot", "snapshot": snap, "held_seq": held, "mode": mode, "now": now if now is not None else snap["iat"] + 3600, "outcome": outcome}
    if refused_by: c["refused_by"] = refused_by
    return c
def mod(**kw):
    import copy; s = copy.deepcopy(SNAP); s.update(kw); return s
def mod_nodes(fn):
    import copy; s = copy.deepcopy(SNAP); fn(s["nodes"]); return s
write_peer("dir-snapshot-accepted", SS(SNAP, "ACCEPTED"), desc="A well-formed snapshot of the right environment, in its validity window, with a higher seq, is accepted.")
write_peer("dir-snapshot-seq-not-higher-refused", SS(SNAP, "REFUSED", "DIR-010", held=SNAP["seq"]), desc="DIR-010: a snapshot whose seq is not greater than the one held is refused.")
write_peer("dir-snapshot-expired-refused", SS(SNAP, "REFUSED", "DIR-010", now=SNAP["valid_until"] + 1), desc="DIR-010: after valid_until a snapshot is refused (fail closed).")
write_peer("dir-snapshot-validity-too-long-refused", SS(mod(valid_until=SNAP["iat"] + 86401), "REFUSED", "DIR-010"), desc="DIR-010: valid_until more than 24 hours after iat is refused.")
write_peer("dir-snapshot-wrong-environment-refused", SS(SNAP, "REFUSED", "DIR-010", mode="production"), desc="DIR-010: a node refuses a snapshot for the other environment.")
write_peer("dir-snapshot-test-key-in-production-refused", SS(mod(environment="production"), "REFUSED", "DIR-011", mode="production"), desc="DIR-011: a key id starting test- in a production snapshot is refused.")
write_peer("dir-snapshot-duplicate-node-refused", SS(mod_nodes(lambda n: n[3].update(node_id=n[2]["node_id"])), "REFUSED", "DIR-009"), desc="DIR-009: a duplicate node_id is refused.")
write_peer("dir-snapshot-unknown-intermediary-refused", SS(mod_nodes(lambda n: n[2].update(intermediary_cm_id="IN-DPB-CM-9999")), "REFUSED", "DIR-009"), desc="DIR-009: an intermediary_cm_id that names no CM is refused.")
write_peer("dir-snapshot-declared-non-processor-refused", SS(mod_nodes(lambda n: n[2].update(declared_processors=["nidhi-cm"])), "REFUSED", "DIR-009"), desc="DIR-009: a declared processor that is not a DP node is refused.")
def _drop_entry(): import copy; s = copy.deepcopy(SNAP); s["entries"] = s["entries"][:1]; return s
write_peer("dir-snapshot-cm-without-entry-refused", SS(_drop_entry(), "REFUSED", "DIR-009"), desc="DIR-009: a CM node with no matching entries item is refused.")
for name, snap, rule, kw in (("seq-not-higher", SNAP, "DIR-010", {"held": SNAP["seq"]}), ("expired", SNAP, "DIR-010", {"now": SNAP["valid_until"] + 1}),
                             ("wrong-environment", SNAP, "DIR-010", {"mode": "production"}), ("test-key-in-production", mod(environment="production"), "DIR-011", {"mode": "production"}),
                             ("duplicate-node", mod_nodes(lambda n: n[3].update(node_id=n[2]["node_id"])), "DIR-009", {})):
    write_peer("dir-snapshot-" + name + "-accepted", SS(snap, "ACCEPTED", **kw), [rule], "A verifier accepted a snapshot that " + rule + " requires it to refuse.")

# ---- DG1: withdrawal at the fiduciary's portal (WFD-001..006) ----
WR = load("withdrawal-request.json"); EVP = load("consent-event__withdrawn-via-portal.json")
def portal(wr_over=None, details_over=None, rc_over=None, drop_wr=False, drop_att=False, second_event=False, event_iat=None):
    wr = dict(WR, **(wr_over or {}))
    details = dict(EVP["details"], **(details_over or {}))
    for k_ in [k_ for k_, v_ in (details_over or {}).items() if v_ is None]: details.pop(k_)   # an override of None removes the member
    evp = dict(EVP, details=details, **({"iat": event_iat} if event_iat else {}))
    erp = dict(er, withdrawn_purposes=details["withdrawn_purposes"])
    rcp = dict(rc, processing_stopped_at=wr["requested_at"], withdrawal_requested_at=wr["requested_at"], directive_received_at=rfc(ts_(wr["requested_at"]) + 7))
    rcp.update(rc_over or {})
    for k_ in [k_ for k_, v_ in (rc_over or {}).items() if v_ is None]: rcp.pop(k_)   # an override of None removes the field
    b = build(ev2=evp, er=erp, rc=rcp, relay={})
    wrj = sign(wr, "deccan", "dpdp-withdrawal+jwt")
    if not drop_wr: b["withdrawal_request_jws"] = wrj
    if not drop_att:
        att = dict(RA_BASE, hop="WITHDRAWAL_REQUEST", request_id=wr["request_id"], artefact_id=wr["artefact_id"], relayed_sha256=sha(wrj),
                   received_from_origin_at=rfc(ts_(wr["requested_at"]) + 1), dispatched_at=rfc(ts_(wr["requested_at"]) + 3))
        b["relay_attestations"].insert(1, resign(att))
    if second_event:
        e2 = json.loads(base64.urlsafe_b64decode(b["events"][1].split(".")[1] + "=="))
        e3 = dict(e2, event_id="evt_3b1f6a52-0c7d-47a9-9a21-5d6e8f90ab14", seq=3, prev_event_sha256=sha(b["events"][1]), iat=e2["iat"] + 2)
        b["events"].append(sign(e3, "nidhi", "dpdp-event+jwt")); b["erasure_request"] = None; b["receipts"] = []; b.pop("receipt_jws", None); b["relay_attestations"] = []
    return b
write("withdrawal-at-fiduciary", portal(), desc="The principal withdrew at the fiduciary's portal: it stopped first, sent a signed request, CM-A signed the WITHDRAWN event (initiated_via FIDUCIARY_PORTAL), the directive and receipt followed. Four hops attested.")
write("wfd-request-from-other-fiduciary", portal(wr_over={"fiduciary_id": "IN-DF-OTHER-0001"}), ["WFD-003"], "The request names a fiduciary other than the one in the PCA.")
write("wfd-request-wrong-subject-token", portal(wr_over={"opaque_subject_token": "sub_000000000000"}), ["WFD-003"], "The request does not hold the artefact's subject token.")
write("wfd-request-widens-consent", portal(wr_over={"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"]}, details_over={"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"]}), ["WFD-003"], "A withdrawal names LOYALTY_MARKETING, which was never granted: a request can only narrow consent.")
write("wfd-event-purposes-differ-from-request", portal(details_over={"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"]}), ["WFD-003"], "The WITHDRAWN event records different purposes from the request it claims to record.")
write("wfd-event-requested-at-differs", portal(details_over={"requested_at": "2026-01-01T00:00:00+05:30"}), ["WFD-003"], "The event's requested_at is not the request's.")
write("wfd-portal-event-without-request", portal(drop_wr=True), ["WFD-003"], "The event says FIDUCIARY_PORTAL but no signed request is in the bundle.")
write("wfd-event-before-request", portal(event_iat=ts_(WR["requested_at"]) - 3600), ["WFD-003"], "CM-A's event predates the request it records by an hour.")
write("wfd-stopped-shortly-after-request", portal(rc_over={"processing_stopped_at": rfc(ts_(WR["requested_at"]) + 3)}), desc="The fiduciary stopped three seconds after the principal withdrew, before CM-A's directive arrived: allowed. How long is reasonable is for an auditor to judge from the two times.")
write("wfd-processing-stopped-after-directive", portal(rc_over={"processing_stopped_at": rfc(ts_(WR["requested_at"]) + 60)}), ["WFD-001"], "The fiduciary records stopping a minute after the principal withdrew, after CM-A's directive had arrived: it waited for CM-A.")
write("wfd-receipt-without-request-time", portal(rc_over={"withdrawal_requested_at": None}), ["WFD-004"], "A portal withdrawal whose receipt does not report the request time.")
write("wfd-receipt-request-time-mismatch", portal(rc_over={"withdrawal_requested_at": rfc(ts_(WR["requested_at"]) - 30), "processing_stopped_at": rfc(ts_(WR["requested_at"]) - 30)}), ["WFD-004"], "The receipt's request time is not the request's requested_at.")
write("relay-missing-withdrawal-hop", portal(drop_att=True), ["RLY-004"], "CM-B's WITHDRAWAL_REQUEST attestation is missing.")
write("wfd-second-withdrawn-event", portal(second_event=True), ["STA-001"], "Withdrawn at both ends: CM-A signed a second WITHDRAWN event instead of returning the existing one (WFD-006).")

# ---- DG2: expiry (EXP-001..004) ----
EXPIRED_EV = load("consent-event__expired.json"); RCX = load("erasure-receipt__expiry.json")
def expiry(ev_over=None, rc_over=None, drop=(), stop_only=False, withdrawn_chain=False):
    b = build(relay={}); consent_att = parts(b)[0]; pj = b["pca_jws"]; e1j = b["events"][0]
    ex = dict(EXPIRED_EV, pca_sha256=sha(pj), prev_event_sha256=sha(e1j)); ex.update(ev_over or {}); exj = sign(ex, "nidhi", "dpdp-event+jwt")
    events = [e1j, exj]
    if withdrawn_chain: events = [e1j, b["events"][1]]
    rcx = dict(RCX, expired_event_sha256=sha(exj)); rcx.update(rc_over or {})
    for k_ in [k_ for k_, v_ in (rc_over or {}).items() if v_ is None]: rcx.pop(k_)
    rj = sign(rcx, "deccan", "dpdp-receipt+jwt")
    lc = dict(RA_BASE, hop="LIFECYCLE_EVENT", artefact_id=ex["artefact_id"], relayed_sha256=sha(exj), received_from_origin_at=rfc(ex["iat"] + 1), dispatched_at=rfc(ex["iat"] + 2))
    rr = dict(RA_BASE, hop="RECEIPT_RETURN", erasure_request_id=rcx["erasure_request_id"], artefact_id=rcx["artefact_id"], relayed_sha256=sha(rj),
              received_from_origin_at=rfc(ts_(rcx["completed_at"]) + 1), dispatched_at=rfc(ts_(rcx["completed_at"]) + 2))
    atts = [consent_att] + ([] if "lifecycle" in drop else [lc]) + ([] if stop_only else [] if "receipt" in drop else [rr])
    out = {k_: v_ for k_, v_ in b.items() if k_ not in ("erasure_request", "receipt_jws", "relay_attestations", "events")}
    out.update(events=events, erasure_request=None, verify_at="2027-06-01T00:00:00Z", relay_attestations=[resign(x) for x in atts])
    if not stop_only: out["receipts"] = [rj]
    return out
write("expiry-erasure", expiry(), desc="CM-A signed EXPIRED after exp; the fiduciary had already stopped at exp, erased on its own initiative and sent a receipt with trigger EXPIRY bound to the event. Three hops attested.")
write("expiry-stop-only", expiry(stop_only=True), desc="The fiduciary stopped at exp and kept the data under its retention policy: no receipt, which is a legitimate outcome (EXP-003 is conditional).")
write("exp-expired-signed-early", expiry(ev_over={"iat": EXPIRED_EV["iat"] - 7200}, stop_only=True), ["EXP-001"], "CM-A signed EXPIRED two hours before exp.")
write("exp-processing-continued-past-exp", expiry(rc_over={"processing_stopped_at": rfc(pca["exp"] + 3600)}), ["EXP-002"], "The fiduciary records stopping an hour after exp: it waited to be told.")
write("exp-receipt-wrong-event-hash", expiry(rc_over={"expired_event_sha256": "0" * 64}), ["EXP-003"], "The EXPIRY receipt does not bind to CM-A's EXPIRED event.")
write("exp-receipt-without-expired-event", expiry(withdrawn_chain=True), ["EXP-003"], "A receipt with trigger EXPIRY for a chain that ends WITHDRAWN.")
write("relay-missing-lifecycle-hop", expiry(drop=("lifecycle",)), ["RLY-004"], "CM-B's LIFECYCLE_EVENT attestation for the EXPIRED event is missing.")

# ---- DG18: the notice (NTC-001, NTC-002) ----
ND = load("notice.json"); NREQ = load("consent-request.json")["notice"]; PN = pca["notice"]
nsha = lambda d: hashlib.sha256(jcs(d)).hexdigest()
def notice(name, request_notice=None, pca_notice=None, expect=None, desc=""):
    case = {"kind": "notice", "request_notice": request_notice or NREQ}
    if pca_notice is not False: case["pca_notice"] = pca_notice or PN
    write_peer(name, case, expect, desc)
notice("notice-ok", desc="The document is well formed, the hash covers it, and the PCA copies its language, link and hash.")
swapped = dict(ND, withdrawal_url="https://phishing.example.com/withdraw")
notice("notice-link-swapped-after-hashing", dict(NREQ, document=swapped), expect=["NTC-001"], desc="The withdrawal link was changed after the hash was computed: the hash no longer covers the document.")
notice("notice-id-mismatch", dict(NREQ, notice_id="ntc_other"), expect=["NTC-001"], desc="notice.notice_id differs from document.notice_id.")
nl = {k: v for k, v in ND.items() if k != "withdrawal_url"}
notice("notice-no-withdrawal-link", dict(NREQ, document=nl, notice_sha256=nsha(nl)), expect=["NTC-001"], desc="A consistent hash over a document that has no withdrawal link.")
nh = dict(ND, withdrawal_url="http://deccanhotels.example.in/privacy/withdraw")
notice("notice-http-link", dict(NREQ, document=nh, notice_sha256=nsha(nh)), expect=["NTC-001"], desc="The withdrawal link is not https.")
notice("notice-pca-link-differs", pca_notice=dict(PN, withdrawal_url="https://phishing.example.com/withdraw"), expect=["NTC-002"], desc="CM-A put a different link in the PCA from the one in the notice.")
notice("notice-pca-language-differs", pca_notice=dict(PN, language="hi"), expect=["NTC-002"], desc="CM-A put a different language in the PCA.")
ndl = dict(ND, languages=["hi", "ta"], contact_url="https://deccanhotels.example.in/privacy/contact")
PNL = dict(PN, notice_sha256=nsha(ndl), languages=["hi", "ta"], contact_url="https://deccanhotels.example.in/privacy/contact")
notice("notice-languages-and-contact", dict(NREQ, document=ndl, notice_sha256=nsha(ndl)), PNL, desc="The notice lists other languages and a contact link (Act s.5(3), s.6(3)); the PCA copies both verbatim.")
notice("notice-pca-contact-differs", dict(NREQ, document=ndl, notice_sha256=nsha(ndl)), dict(PNL, contact_url="https://phishing.example.com/contact"), expect=["NTC-002"], desc="CM-A put a different contact link in the PCA from the one in the notice.")
nhc = dict(ND, contact_url="http://deccanhotels.example.in/privacy/contact")
notice("notice-contact-not-https", dict(NREQ, document=nhc, notice_sha256=nsha(nhc)), False, expect=["NTC-001"], desc="The contact link is not https.")
notice("notice-pca-hash-differs", pca_notice=dict(PN, notice_sha256="0" * 64), expect=["NTC-002"], desc="The PCA commits to a different notice from the one in the request.")

# ---- the data leg (DL-002, DL-003) ----
DC = load("data-contract.json"); DR = load("data-ref.json")
def dmsg(name, message, outcome, expect=None, desc="", contract=None, with_pca=True):
    case = {"kind": "data_message", "contract": contract or DC, "message": message, "outcome": outcome}
    if with_pca: case["pca"] = pca
    write_peer(name, case, expect, desc)
GOOD = {"dpdp_ref": DR, "data": {"email": "rohan.verma@example.com", "phone": "+91 98000 00000"}}
dmsg("dl-message-accepted", GOOD, "ACCEPTED", desc="A message with a basis reference for a purpose in the contract and a granted purpose in the PCA is accepted. The data itself (an email) is allowed here: this is the data leg, not the CM channel.")
dmsg("dl-no-basis-refused", {"data": {"email": "rohan.verma@example.com"}}, "ERR_BASIS_MISSING", desc="A message with no basis reference is refused.")
dmsg("dl-purpose-outside-contract-refused", {"dpdp_ref": dict(DR, purpose_code="LOYALTY_MARKETING"), "data": {}}, "ERR_BASIS_MISSING", desc="A purpose the contract does not serve is refused.")
dmsg("dl-ungranted-purpose-refused", {"dpdp_ref": dict(DR, purpose_code="LOYALTY_MARKETING"), "data": {}}, "ERR_INVALID_REQUEST", contract=dict(DC, purpose_codes=["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"]), desc="The purpose is in the contract but was not granted in the PCA (granted: false).")
dmsg("dl-handle-as-subject-refused", {"dpdp_ref": dict(DR, subject_ref={"scheme": "CM_TOKEN", "id": "rohan@nidhicm.example.in"}), "data": {}}, "ERR_BASIS_MISSING", desc="The handle used as the subject reference is a malformed basis reference: the handle never leaves the CM channel (PRI-002).")
dmsg("dl-no-basis-accepted", {"data": {"email": "x@example.com"}}, "ACCEPTED", ["DL-003"], "An implementation accepted a message with no basis reference.")
dmsg("dl-purpose-outside-contract-accepted", {"dpdp_ref": dict(DR, purpose_code="LOYALTY_MARKETING"), "data": {}}, "ACCEPTED", ["DL-003"], "An implementation accepted a purpose outside its own contract.")
dmsg("dl-handle-accepted", {"dpdp_ref": dict(DR, subject_ref={"scheme": "CM_TOKEN", "id": "rohan@nidhicm.example.in"}), "data": {}}, "ACCEPTED", ["DL-003"], "An implementation accepted the handle as subject reference.")
dmsg("dl-wrong-subject-accepted", {"dpdp_ref": dict(DR, subject_ref={"scheme": "CM_TOKEN", "id": "sub_000000000000"}), "data": {}}, "ACCEPTED", ["DL-003"], "A subject token that is not the artefact's was accepted.")
dmsg("dl-contract-without-purposes", GOOD, "ACCEPTED", ["DL-002"], "A contract that names no purpose.", contract=dict(DC, purpose_codes=[]))

# ---- extension pack representation/1 (REP-001 to REP-004) ----
GUARD = load("acted-by.json"); NOM = load("acted-by__nominee.json")
def granted_by(ab): return build(ev1=dict(ev1, details={"acted_by": ab}))
write("rep-guardian-grant", granted_by(GUARD), desc="A parent or guardian consents for a child: the GRANTED event carries acted_by GUARDIAN with the fiduciary's verification (method, time, evidence hash). No identity appears.")
write("rep-guardian-without-verification", granted_by({k: v for k, v in GUARD.items() if k != "verification"}), ["REP-002"], "A guardian acts with no verification.")
write("rep-guardian-verified-after-event", granted_by(dict(GUARD, verification=dict(GUARD["verification"], verified_at=rfc(ev1["iat"] + 3600)))), ["REP-002"], "The guardian was verified an hour after the event that relies on it.")
write("rep-nominee-with-verification", granted_by(dict(NOM, verification=GUARD["verification"])), ["REP-002"], "Verification is for guardians only.")
write("rep-acted-by-identity", granted_by(dict(NOM, ref="meera.iyer@example.com")), ["REP-001"], "An identity where an opaque reference belongs (ERR_PII_IN_PAYLOAD).")
write("rep-portal-withdrawal-by-nominee", portal(wr_over={"acted_by": NOM}, details_over={"acted_by": NOM}), desc="A nominee withdraws at the fiduciary's portal; CM-A copies acted_by verbatim into the WITHDRAWN event.")
write("rep-acted-by-not-copied", portal(wr_over={"acted_by": NOM}), ["REP-003"], "The request carries acted_by but the WITHDRAWN event does not.")
write("rep-event-invents-acted-by", portal(details_over={"acted_by": NOM}), ["REP-003"], "The event records an acted_by the request did not carry.")

# ---- extension pack lawful-basis/1 ----
DIRECT = load("direct-consent-payload.json")
def direct(ev_over=None, w_over=None, rc_over=None, art_over=None, receipt=True, expire=False):
    dj = sign(dict(DIRECT, **(art_over or {})), "deccan", "dpdp-direct+jwt")
    g = {"event_id": "evt_a1b2c3d4-0000-4000-8000-000000000001", "artefact_id": DIRECT["artefact_id"], "type": "GRANTED", "seq": 1, "prev_event_sha256": None,
         "pca_sha256": sha(dj), "iss": DIRECT["iss"], "iat": DIRECT["iat"], "details": {}}
    g.update(ev_over or {}); gj = sign(g, "deccan", "dpdp-event+jwt")
    if expire: e2 = {"event_id": "evt_a1b2c3d4-0000-4000-8000-000000000002", "artefact_id": DIRECT["artefact_id"], "type": "EXPIRED", "seq": 2, "prev_event_sha256": sha(gj),
                     "pca_sha256": sha(dj), "iss": DIRECT["iss"], "iat": DIRECT["exp"] + 5, "details": {}}
    else: e2 = {"event_id": "evt_a1b2c3d4-0000-4000-8000-000000000002", "artefact_id": DIRECT["artefact_id"], "type": "WITHDRAWN", "seq": 2, "prev_event_sha256": sha(gj),
                "pca_sha256": sha(dj), "iss": DIRECT["iss"], "iat": DIRECT["iat"] + 86400, "details": {"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC"]}}
    e2.update(w_over or {}); wj = sign(e2, "deccan", "dpdp-event+jwt")
    out = {"jwks": copy.deepcopy(jwks), "verify_at": "2027-06-01T00:00:00Z" if expire else VERIFY_AT, "exported_at": VERIFY_AT, "direct_consent_jws": dj, "events": [gj, wj]}
    if receipt:
        stop = rfc(DIRECT["exp"]) if expire else rfc(e2["iat"])
        rcp = {k_: v_ for k_, v_ in dict(rc, artefact_id=DIRECT["artefact_id"], erasure_request_id="ers_req_6c2d1e0f-5a4b-4c3d-9e8f-7a6b5c4d3e2f",
               trigger="EXPIRY" if expire else "WITHDRAWAL", processing_stopped_at=stop, completed_at=rfc(e2["iat"] + 3600)).items() if k_ != "directive_received_at"}
        rcp["expired_event_sha256" if expire else "withdrawn_event_sha256"] = sha(wj)
        rcp.update(rc_over or {}); out["receipts"] = [sign(rcp, "deccan", "dpdp-receipt+jwt")]
    else: out["events"] = [gj]
    return out
write("direct-consent-withdrawn-erased", direct(), desc="A principal with no handle consented directly. The fiduciary signed the artefact and every event, erased on withdrawal, and signed a receipt bound to its own WITHDRAWN event. No Consent Manager, no relay.")
write("direct-consent-expired-erased", direct(expire=True), desc="Direct consent that expired: the fiduciary stopped at exp and erased; the receipt (trigger EXPIRY) binds to its own EXPIRED event.")
write("direct-consent-live", direct(receipt=False), desc="A live direct consent: artefact and GRANTED event only.")
write("lbs-event-signed-by-other-issuer", direct(w_over={"iss": "https://evilfiduciary.example.in"}), ["LBS-002"], "A WITHDRAWN event whose iss is not the artefact's issuer.")
write("lbs-event-binds-other-artefact", direct(w_over={"pca_sha256": "0" * 64}), ["LBS-002"], "An event that does not bind to this direct consent artefact.")
write("lbs-receipt-unbound", direct(rc_over={"withdrawn_event_sha256": "0" * 64}), ["LBS-003"], "The receipt does not bind to the fiduciary's WITHDRAWN event.")
write("lbs-receipt-wrong-trigger", direct(rc_over={"trigger": "EXPIRY", "expired_event_sha256": "0" * 64, "withdrawn_event_sha256": None}), ["LBS-003"], "A receipt with trigger EXPIRY for a chain that ends WITHDRAWN.")
write("lbs-artefact-has-handle", direct(art_over={"principal": {"opaque_subject_token": "sub_c0ffee001234", "handle": "rohan@nidhicm.example.in"}}), ["LBS-001"], "A direct consent artefact that carries a handle.")
write("lbs-artefact-issuer-role-cm", direct(art_over={"issuer_role": "CM"}), ["LBS-001"], "A direct consent artefact claiming a CM as issuer.")
LB = {"dpdp_ref": dict(DR, basis={"type": "LAWFUL_BASIS", "code": "LEGAL_OBLIGATION"}), "data": {"email": "x@example.com"}}
def lbmsg(name, code, supports, outcome, expect=None, desc=""):
    write_peer(name, {"kind": "data_message", "contract": DC, "message": {"dpdp_ref": dict(DR, basis={"type": "LAWFUL_BASIS", "code": code}), "data": {"email": "x@example.com"}},
                      "receiver_supports": supports, "outcome": outcome}, expect, desc)
lbmsg("dl008-lawful-basis-accepted", "LEGAL_OBLIGATION", ["lawful-basis/1"], "ACCEPTED", desc="A use that does not rest on consent carries a lawful-basis code to a receiver that supports the pack.")
lbmsg("dl008-section17-exemption-accepted", "EXEMPT_LEGAL_CLAIM", ["lawful-basis/1"], "ACCEPTED", desc="A use under a section 17(1) exemption (enforcing a legal claim) carries an EXEMPT_ code on the data leg, to a receiver that supports the pack.")
lbmsg("dl008-unsupported-pack-refused", "LEGAL_OBLIGATION", [], "ERR_EXTENSION_UNSUPPORTED", desc="A receiver without the pack answers ERR_EXTENSION_UNSUPPORTED.")
lbmsg("dl008-unknown-code-refused", "WHIM", ["lawful-basis/1"], "ERR_BASIS_MISSING", desc="A code outside the enumeration is not a basis.")
lbmsg("dl008-unsupported-pack-accepted", "LEGAL_OBLIGATION", [], "ACCEPTED", ["DL-008"], "An implementation without the pack accepted a lawful-basis message.")
lbmsg("dl008-unknown-code-accepted", "WHIM", ["lawful-basis/1"], "ACCEPTED", ["DL-008"], "An implementation accepted an unknown lawful-basis code.")

# ---- extension pack lifecycle/1 ----
TRX = load("consent-event__transferred.json"); IA = load("import-attestation.json"); TISS = TRX["details"]["successor_iss"]
def migrated(t_over=None, w_over=None, ia_over=None, no_ia=False, ia_key="tapti"):
    b = build(); pj = b["pca_jws"]; e1j = b["events"][0]
    t = dict(TRX, pca_sha256=sha(pj), prev_event_sha256=sha(e1j)); t.update(t_over or {}); tj = sign(t, "nidhi", "dpdp-event+jwt")
    wv = {"event_id": "evt_a1b2c3d4-0000-4000-8000-0000000000a3", "artefact_id": ev1["artefact_id"], "type": "WITHDRAWN", "seq": 3, "prev_event_sha256": sha(tj), "pca_sha256": sha(pj),
          "iss": TISS, "iat": t["iat"] + 60, "details": {"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC"]}}
    wv.update(w_over or {}); wj = sign(wv, "tapti", "dpdp-event+jwt")
    out = {k_: v_ for k_, v_ in b.items() if k_ not in ("erasure_request", "receipt_jws", "events")}
    out.update(events=[e1j, tj, wj])
    if not no_ia: out["import_attestation_jws"] = sign(dict(IA, **(ia_over or {})), ia_key, "dpdp-import+jwt")
    return out
write("migration-transferred-then-withdrawn", migrated(), desc="The principal's record moved from Nidhi to Tapti. Nidhi signed a final TRANSFERRED event; the successor's first event chains from it with its own issuer; the successor's signed import attestation is in the bundle. Nothing earlier was re-signed.")
write("lcy-successor-event-wrong-iss", migrated(w_over={"iss": "https://evilcm.example.in"}), ["LCY-008"], "The first event after TRANSFERRED is not issued by the named successor_iss.")
write("lcy-transferred-signed-by-other", migrated(t_over={"iss": "https://kavericm.example.in"}), ["LCY-007"], "TRANSFERRED signed by an issuer that did not sign the chain so far.")
write("lcy-successor-chain-not-linked", migrated(w_over={"prev_event_sha256": "0" * 64}), ["EVT-001"], "The successor's first event does not chain from TRANSFERRED.")
write("lcy-import-attestation-wrong-successor", migrated(ia_over={"successor_cm_id": "IN-DPB-CM-0099"}), ["LCY-009"], "The attestation names a different successor from the TRANSFERRED event.")
write("lcy-import-attestation-other-artefact", migrated(ia_over={"artefacts": ["pca_00000000-0000-4000-8000-000000000000"]}), ["LCY-009"], "The attestation does not cover this artefact.")

def renewed(extra=None, upd_over=None):
    b = build(); e1j = b["events"][0]
    u = {"event_id": "evt_a1b2c3d4-0000-4000-8000-0000000000b2", "artefact_id": ev1["artefact_id"], "type": "UPDATED", "seq": 2, "prev_event_sha256": sha(e1j), "pca_sha256": sha(b["pca_jws"]),
         "iss": ev1["iss"], "iat": ev2["iat"], "details": {"superseded_by": "pca_7e1d0c2b-4a3f-4b5c-9d6e-8f0a1b2c3d4e"}}
    u.update(upd_over or {}); uj = sign(u, "nidhi", "dpdp-event+jwt")
    out = {k_: v_ for k_, v_ in b.items() if k_ not in ("erasure_request", "receipt_jws", "events")}; out["events"] = [e1j, uj]
    if extra: out["events"].append(sign(dict(u, event_id="evt_a1b2c3d4-0000-4000-8000-0000000000b3", type="WITHDRAWN", seq=3, prev_event_sha256=sha(uj), details={"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC"]}), "nidhi", "dpdp-event+jwt"))
    return out
write("renewal-old-chain-ends-updated", dict(renewed(), verify_at="2027-06-01T00:00:00Z"), desc="A renewed artefact's chain ends in UPDATED naming the new artefact; verified after the old PCA's exp, because that event ends the record.")
write("lcy-updated-not-last", renewed(extra=True), ["LCY-003"], "A WITHDRAWN event follows the UPDATED event that superseded the artefact.")
write("lcy-updated-names-itself", renewed(upd_over={"details": {"superseded_by": ev1["artefact_id"]}}), ["LCY-003"], "UPDATED says the artefact was superseded by itself.")

def served(rc_over=None, drop_ret=False):
    b = build(relay={}); consent_att = parts(b)[0]; e1j = b["events"][0]
    rcp = dict(PSR, **(rc_over or {}))
    for k_ in [k_ for k_, v_ in (rc_over or {}).items() if v_ is None]: rcp.pop(k_)
    rj = sign(rcp, "deccan", "dpdp-receipt+jwt")
    rr = dict(RA_BASE, hop="RECEIPT_RETURN", erasure_request_id=rcp["erasure_request_id"], artefact_id=rcp["artefact_id"], relayed_sha256=sha(rj),
              received_from_origin_at=rfc(ts_(rcp["completed_at"]) + 1), dispatched_at=rfc(ts_(rcp["completed_at"]) + 2))
    out = {k_: v_ for k_, v_ in b.items() if k_ not in ("erasure_request", "receipt_jws", "relay_attestations", "events")}
    out.update(events=[e1j], relay_attestations=[resign(consent_att), resign(rr)], receipts=[rj])
    return out
PSR = load("erasure-receipt__purpose-served.json")
write("purpose-served-erasure", served(), desc="The fiduciary erased the data of a purpose that is served (Third Schedule inactivity) on its own initiative. No directive, no consent state change; the receipt returns through CM-B.")
write("lcy-served-purpose-not-in-artefact", served(rc_over={"served_purposes": ["NEWSLETTER_X"]}), ["LCY-005"], "A purpose the artefact never had.")

# peer-level: renewal terms and chunked hand-over
NEWP = dict(pca, artefact_id="pca_7e1d0c2b-4a3f-4b5c-9d6e-8f0a1b2c3d4e", supersedes=pca["artefact_id"], jti="7e1d0c2b-4a3f-4b5c-9d6e-8f0a1b2c3d4e", exp=pca["exp"] + 180 * 86400)
UPD = load("consent-event__updated-superseded.json")
def renewal(name, new=None, upd=None, expect=None, desc=""):
    write_peer(name, {"kind": "renewal", "old_pca": pca, "new_pca": new or NEWP, "old_update_event": upd or UPD}, expect, desc)
renewal("renewal-ok", desc="A renewal: supersedes the old artefact, expires later, identical terms; the old chain ends in UPDATED naming it.")
renewal("lcy-renewal-expires-earlier", dict(NEWP, exp=pca["exp"] - 1), expect=["LCY-001"], desc="The renewal does not extend the consent.")
renewal("lcy-renewal-changes-purposes", dict(NEWP, purposes=[dict(NEWP["purposes"][0], granted=False)] + NEWP["purposes"][1:]), expect=["LCY-001"], desc="A change of terms is a new consent, not a renewal.")
renewal("lcy-renewal-wrong-supersedes", dict(NEWP, supersedes="pca_00000000-0000-4000-8000-000000000000"), expect=["LCY-001"], desc="The renewal does not name the artefact it renews.")
renewal("lcy-renewal-update-names-other", upd=dict(UPD, details={"superseded_by": "pca_00000000-0000-4000-8000-000000000000"}), expect=["LCY-003"], desc="The old chain's UPDATED event names a different artefact.")

import base64 as _b64
BUN = [migrated()]; RAW = json.dumps(BUN, sort_keys=True, separators=(",", ":")).encode(); BSHA = hashlib.sha256(RAW).hexdigest()
def chunks(raw, n=3):
    sz = -(-len(raw) // n); parts_ = [raw[i:i + sz] for i in range(0, len(raw), sz)]
    return [{"index": i, "total": len(parts_), "data": _b64.b64encode(x).decode()} for i, x in enumerate(parts_)]
def transfer(name, chunk_list=None, bsha=None, att_sha=None, bundles=None, expect=None, desc=""):
    ch = chunk_list or chunks(RAW)
    write_peer(name, {"kind": "migration_transfer", "bundles": BUN, "bundle_sha256": bsha or BSHA, "chunks": ch,
                      "attestation": dict(IA, bundle_sha256=att_sha or bsha or BSHA)}, expect, desc)
transfer("migration-transfer-ok", desc="Three chunks reassemble to the bundle array whose hash is announced; every bundle verifies offline; the attestation names the same hash.")
transfer("lcy-transfer-missing-chunk", chunk_list=chunks(RAW)[:-1], expect=["LCY-009"], desc="The last chunk never arrived.")
transfer("lcy-transfer-hash-mismatch", bsha="0" * 64, att_sha="0" * 64, expect=["LCY-009"], desc="The reassembled bytes do not hash to the announced bundle_sha256.")
transfer("lcy-transfer-attestation-other-hash", att_sha="0" * 64, expect=["LCY-009"], desc="The import attestation names a different hash from the transfer.")
BAD = [migrated(w_over={"iss": "https://evilcm.example.in"})]; BRAW = json.dumps(BAD, sort_keys=True, separators=(",", ":")).encode(); BBS = hashlib.sha256(BRAW).hexdigest()
write_peer("lcy-transfer-bundle-fails-verification", {"kind": "migration_transfer", "bundles": BAD, "bundle_sha256": BBS, "chunks": chunks(BRAW), "attestation": dict(IA, bundle_sha256=BBS)}, ["LCY-009"],
           "The hash matches, but a bundle in it does not verify: the successor must verify before it imports, so it must not attest.")

# ---- extension pack rights-grievance/1 ----
RR = load("rights-record.json")
def rec_chain(steps, base=None, **kw):
    """steps: list of (status, overrides). Returns signed JWS list; each status chains from the previous."""
    out, prev_j = [], None
    for n, (st, ov) in enumerate(steps, 1):
        rec = dict(base or RR, seq=n, status=st, prev_record_sha256=sha(prev_j) if prev_j else None, iat=RR["iat"] + 60 * (n - 1))
        if st == "REJECTED": rec["reason_code"] = "OUT_OF_SCOPE"
        rec.update(ov); rj = sign(rec, "deccan", "dpdp-rights+jwt"); out.append(rj); prev_j = rj
    return out
def rbundle(records, **kw):
    b = live_chain(**kw); b["rights_records"] = records; return b
write("rights-grievance-chain", rbundle(rec_chain([("RECEIVED", {}), ("IN_PROGRESS", {}), ("COMPLETED", {})])), desc="A grievance made at the fiduciary: three chained statuses, each signed, each moving legally, the same received_at throughout. Metadata only.")
write("rights-grievance-rejected", rbundle(rec_chain([("RECEIVED", {}), ("REJECTED", {})])), desc="A rejected request carries a reason code and no free text.")
write("rgt-record-seq-gap", rbundle(rec_chain([("RECEIVED", {}), ("IN_PROGRESS", {"seq": 3})])), ["RGT-002"], "The second status claims seq 3.")
write("rgt-record-prev-hash-mismatch", rbundle(rec_chain([("RECEIVED", {}), ("IN_PROGRESS", {"prev_record_sha256": "0" * 64})])), ["RGT-002"], "prev_record_sha256 does not match the previous status.")
write("rgt-illegal-transition", rbundle(rec_chain([("RECEIVED", {}), ("COMPLETED", {}), ("IN_PROGRESS", {})])), ["RGT-002"], "A completed record is reopened.")
write("rgt-received-at-changes", rbundle(rec_chain([("RECEIVED", {}), ("IN_PROGRESS", {"received_at": rfc(ev1["iat"] + 99999)})])), ["RGT-002"], "received_at differs between statuses: the 90-day clock was moved.")
write("rgt-record-other-artefact", rbundle(rec_chain([("RECEIVED", {"artefact_id": "pca_00000000-0000-4000-8000-000000000000"})])), ["RGT-007"], "A record in the bundle names a different artefact.")
write("rgt-free-text-field", rbundle(rec_chain([("RECEIVED", {"note": "the guest says the surname on file is misspelt"})])), ["RGT-001"], "A free-text member: refused, because free text can carry personal data.")

ER_ID = "rgt_6e5d4c3b-2a19-4f8e-9d7c-6b5a49382716"; ERR_BASE = dict(RR, record_id=ER_ID, type="ERASURE", category_code="ERASURE_OF_CONTACT_DATA")
PER = load("erasure-receipt__principal-erasure-request.json")
def perase(records, rc_over=None):
    b = rbundle(records); rcp = dict(PER, artefact_id=ev1["artefact_id"], processing_stopped_at=rfc(RR["iat"] + 100), completed_at=rfc(RR["iat"] + 3700)); rcp.update(rc_over or {})
    b["receipts"] = [sign(rcp, "deccan", "dpdp-receipt+jwt")]; return b
write("principal-erasure-at-fiduciary", perase(rec_chain([("RECEIVED", {}), ("COMPLETED", {})], base=ERR_BASE)), desc="The principal asked the fiduciary to erase data held under a consent that stays in force: an ERASURE rights record, then a receipt (trigger PRINCIPAL_ERASURE_REQUEST) naming it. No event, no directive.")
write("rgt-erasure-receipt-unknown-record", perase(rec_chain([("RECEIVED", {}), ("COMPLETED", {})], base=ERR_BASE), {"rights_record_id": "rgt_00000000-0000-4000-8000-000000000000"}), ["RGT-006"], "The receipt names a rights record that is not in the bundle.")
write("rgt-erasure-receipt-wrong-type", perase(rec_chain([("RECEIVED", {}), ("COMPLETED", {})], base=dict(ERR_BASE, type="GRIEVANCE"))), ["RGT-006"], "The record the receipt names is a grievance, not an erasure request.")

KYC_CN = {"data_category": "CONTACT_NUMBER", "purpose_code": "HOSPITALITY_CHECKIN_KYC"}
write("principal-erasure-purpose-retained", perase(rec_chain([("RECEIVED", {}), ("COMPLETED", {})], base=ERR_BASE), {"erasure_status": "PARTIAL_PURPOSE_RETAINED", "purged_categories": ["EMAIL"], "retained_for_purpose": [KYC_CN]}),
      desc="An erasure request answered under Act s.12(3): the email is erased; the contact number is kept because the check-in purpose, which stays granted, still needs it. The receipt says so and names the purpose.")
write("rgt-retained-for-refused-purpose", perase(rec_chain([("RECEIVED", {}), ("COMPLETED", {})], base=ERR_BASE), {"erasure_status": "PARTIAL_PURPOSE_RETAINED", "retained_for_purpose": [{"data_category": "EMAIL", "purpose_code": "LOYALTY_MARKETING"}]}), ["RGT-006"],
      "Data kept for a purpose the principal refused.")
write("rgt-retained-category-not-in-purpose", perase(rec_chain([("RECEIVED", {}), ("COMPLETED", {})], base=ERR_BASE), {"erasure_status": "PARTIAL_PURPOSE_RETAINED", "retained_for_purpose": [{"data_category": "EMAIL", "purpose_code": "HOSPITALITY_CHECKIN_KYC"}]}), ["RGT-006"],
      "Data kept for a granted purpose that does not list that category.")

# peer-level: correction, notice links, principal export
CQ = load("correction-request.json"); CA = load("correction-ack.json")
def corr(name, rq=None, ak=None, expect=None, desc=""): write_peer(name, {"kind": "correction", "request": rq or CQ, "ack_payload": ak or CA}, expect, desc)
corr("correction-ok", desc="A correction directive on the data leg with its basis reference, and the processor's acknowledgement naming the request and the artefact.")
corr("rgt-correction-ack-other-request", ak=dict(CA, correction_request_id="cor_00000000-0000-4000-8000-000000000000"), expect=["RGT-004"], desc="The acknowledgement names a different request.")
corr("rgt-correction-ack-other-artefact", ak=dict(CA, artefact_id="pca_00000000-0000-4000-8000-000000000000"), expect=["RGT-004"], desc="The acknowledgement names a different artefact.")
corr("rgt-correction-without-basis", rq={k: v for k, v in CQ.items() if k != "dpdp_ref"}, expect=["RGT-004"], desc="A correction with no basis reference (DL-003).")
ND2 = load("notice__with-rights-links.json"); PN2 = dict(pca["notice"], rights_url=ND2["rights_url"], complaint_url=ND2["complaint_url"])
write_peer("notice-rights-links-ok", {"kind": "notice", "rights_pack": True, "request_notice": dict(NREQ, document=ND2, notice_sha256=nsha(ND2)), "pca_notice": dict(PN2, notice_sha256=nsha(ND2))}, desc="A fiduciary that supports the pack: the notice carries both https links and CM-A copied them.")
NO_COMPLAINT = {k: v for k, v in ND2.items() if k != "complaint_url"}
write_peer("rgt-notice-missing-complaint-link", {"kind": "notice", "rights_pack": True, "request_notice": dict(NREQ, document=NO_COMPLAINT, notice_sha256=nsha(NO_COMPLAINT)), "pca_notice": dict(PN2)}, ["RGT-008"], "No complaint link in the notice (Rules, rule 3(c)(iii)).")
write_peer("rgt-notice-pca-drops-rights-link", {"kind": "notice", "rights_pack": True, "request_notice": dict(NREQ, document=ND2, notice_sha256=nsha(ND2)), "pca_notice": dict(pca["notice"], notice_sha256=nsha(ND2))}, ["RGT-008"], "CM-A did not copy the links into the PCA.")

DENIAL = sign(load("consent-denial.json"), "nidhi", "dpdp-denial+jwt")
def export(bundles=None, denials=None, records=None, drop=None):
    e = {"exported_at": VERIFY_AT, "jwks": copy.deepcopy(jwks), "bundles": bundles if bundles is not None else [build(), live_chain()], "denials": denials if denials is not None else [DENIAL]}
    if records is not None: e["rights_records"] = records
    for k_ in (drop or []): e.pop(k_)
    return e
write_peer("principal-export-ok", {"kind": "export", "export": export(records=rec_chain([("RECEIVED", {}), ("COMPLETED", {})]))}, desc="The whole record at CM-A in one machine-readable export: every artefact's bundle, the denial notice, the rights records and the key sets. It verifies offline.")
write_peer("rec-export-without-denials", {"kind": "export", "export": export(drop=["denials"])}, ["REC-002"], "An export that omits the denials (REC-001) cannot be a complete record of consents given, denied and withdrawn.")
h_, p_, s_ = DENIAL.split("."); TAMP = f"{h_}.{b64u(jcs({'request_id': 'req_00000000-0000-4000-8000-000000000000', 'decision': 'DENIED', 'iss': ev1['iss'], 'iat': 1}))}.{s_}"
write_peer("rec-export-tampered-denial", {"kind": "export", "export": export(denials=[TAMP])}, ["REC-001"], "A denial notice altered after signing.")
write_peer("rec-export-bundle-fails", {"kind": "export", "export": export(bundles=[mut(lambda b: b.update(pca_jws=tamper(b["pca_jws"])))])}, ["REC-002"], "A bundle in the export does not verify.")

# ---- extension pack fiduciary-sharing/1 ----
SRC_F = pca["data_fiduciary"]; TRF_F = {"fiduciary_id": "IN-DF-EASTERN-4410", "name": "Eastern Travel Pvt Ltd", "intermediary_cm_id": "IN-DPB-CM-0031"}
SPCA = dict(pca, data_fiduciary=TRF_F, share={"source": SRC_F}); SN = load("share-notice.json")
def snotice(**ov): return sign(dict(SN, **ov), "deccan", "dpdp-share-notice+jwt")
def sbundle(notices, p=None, chain="live", rc_over=None):
    b = live_chain(pca=p or SPCA) if chain == "live" else build(pca=p or SPCA, rc=dict(rc, **(rc_over or {})))
    b["share_notices"] = notices; return b
write("sharing-notices-recorded", sbundle([snotice(), snotice(notice_id="shn_2b3c4d5e-6f70-4a81-92b3-c4d5e6f70820", shared_at=rfc(ev1["iat"] + 90), iat=ev1["iat"] + 90)]), desc="One PCA names the source and the transferee; the source's signed, metadata-only sharing notices are in the record.")
write("sharing-withdrawn-with-role", sbundle([snotice()], chain="ended", rc_over={"fiduciary_role": "TRANSFEREE"}), desc="After withdrawal, the transferee's receipt says it is the transferee; the source's only notice predates the withdrawal.")
write("shr-source-is-transferee", sbundle([], p=dict(SPCA, share={"source": TRF_F})), ["SHR-001"], "A shared consent whose source and transferee are the same fiduciary.")
write("shr-notice-for-plain-pca", sbundle([snotice()], p=pca), ["SHR-001"], "A sharing notice for a PCA that names no source.")
write("shr-notice-wrong-source", sbundle([snotice(source_fiduciary_id="IN-DF-OTHER-0001")]), ["SHR-005"], "The notice names a source the PCA does not.")
write("shr-notice-wrong-artefact", sbundle([snotice(artefact_id="pca_00000000-0000-4000-8000-000000000000")]), ["SHR-005"], "The notice names a different artefact.")
write("shr-notice-category-not-consented", sbundle([snotice(data_categories=["EMAIL"])]), ["SHR-005"], "EMAIL belongs only to LOYALTY_MARKETING, which the principal declined.")
write("shr-notice-after-withdrawal", sbundle([snotice(shared_at=rfc(ev2["iat"] + 3600))], chain="ended", rc_over={"fiduciary_role": "TRANSFEREE"}), ["SHR-004"], "The source reports sending data an hour after the withdrawal.")
write("shr-receipt-without-role", sbundle([snotice()], chain="ended"), ["SHR-004"], "A receipt for a shared consent does not say which fiduciary signed it.")

def smsg(name, outcome, expect=None, desc="", **ov):
    case = {"kind": "share_message", "pca": SPCA, "sender": SRC_F["fiduciary_id"], "receiver": TRF_F["fiduciary_id"], "state": "LIVE",
            "message": {"dpdp_ref": dict(DR, basis={"type": "CONSENT", "artefact_id": pca["artefact_id"]})}, "outcome": outcome}; case.update(ov)
    write_peer(name, case, expect, desc)
smsg("share-message-accepted", "ACCEPTED", desc="The source sends data to the transferee under the live share artefact, for a granted purpose, with the transferee's subject token.")
smsg("share-message-wrong-sender-refused", "ERR_INVALID_REQUEST", sender="IN-DF-OTHER-0001", desc="Only the source named in the artefact may send.")
smsg("share-message-wrong-receiver-refused", "ERR_INVALID_REQUEST", receiver="IN-DF-OTHER-0001", desc="Only the transferee named in the artefact may receive.")
smsg("share-message-after-withdrawal-refused", "ERR_INVALID_REQUEST", state="WITHDRAWN", desc="The contract and its messages end with the artefact.")
smsg("share-message-ungranted-purpose-refused", "ERR_INVALID_REQUEST", message={"dpdp_ref": dict(DR, purpose_code="LOYALTY_MARKETING", basis={"type": "CONSENT", "artefact_id": pca["artefact_id"]})}, desc="LOYALTY_MARKETING was declined.")
smsg("share-message-plain-pca-refused", "ERR_INVALID_REQUEST", pca=pca, desc="A PCA that does not name a source authorises no fiduciary-to-fiduciary sharing.")
smsg("shr-message-accepted-after-withdrawal", "ACCEPTED", ["SHR-002"], "An implementation kept accepting data after the consent was withdrawn.", state="WITHDRAWN")
smsg("shr-message-accepted-from-stranger", "ACCEPTED", ["SHR-002"], "An implementation accepted data from a fiduciary the artefact does not name.", sender="IN-DF-OTHER-0001")
smsg("shr-message-accepted-wrong-subject", "ACCEPTED", ["SHR-002"], "An implementation accepted a subject token that is not the artefact's.", message={"dpdp_ref": dict(DR, subject_ref={"scheme": "CM_TOKEN", "id": "sub_000000000000"}, basis={"type": "CONSENT", "artefact_id": pca["artefact_id"]})})
print("vectors written")
