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

# ---- DG1: withdrawal at the fiduciary's portal (WFD-001..006) ----
WR = load("withdrawal-request.json"); EVP = load("consent-event__withdrawn-via-portal.json")
def portal(wr_over=None, details_over=None, rc_over=None, drop_wr=False, drop_att=False, second_event=False, event_iat=None):
    wr = dict(WR, **(wr_over or {}))
    details = dict(EVP["details"], **(details_over or {}))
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
write("wfd-processing-stopped-after-request", portal(rc_over={"processing_stopped_at": rfc(ts_(WR["requested_at"]) + 60)}), ["WFD-001"], "The fiduciary records stopping a minute after the principal withdrew: it asked before it stopped.")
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
notice("notice-pca-hash-differs", pca_notice=dict(PN, notice_sha256="0" * 64), expect=["NTC-002"], desc="The PCA commits to a different notice from the one in the request.")
print("vectors written")
