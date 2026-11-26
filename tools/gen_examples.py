#!/usr/bin/env python3
"""Generate the example payloads with REAL Ed25519 JWS signatures.

The key below is a public, deterministic DEMO key. Never use it for anything real.
Canonicalisation is a minimal JCS (RFC 8785) subset: sorted keys, no whitespace,
UTF-8; sufficient here because examples contain only strings, integers, booleans, null.
"""
import base64, hashlib, json, os, sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples")

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def jcs(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def key(seed_label):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b"dpdp-interop-demo:" + seed_label.encode()).digest())

def jwk(k, kid):
    raw = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return {"kty": "OKP", "crv": "Ed25519", "kid": kid, "alg": "EdDSA", "use": "sig", "x": b64u(raw)}

def sign(payload, k, kid, typ):
    h = b64u(jcs({"alg": "EdDSA", "kid": kid, "typ": typ}))
    p = b64u(jcs(payload))
    sig = k.sign(f"{h}.{p}".encode())
    return f"{h}.{p}.{b64u(sig)}"

def w(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False); f.write("\n")

NIDHI = key("nidhi"); KAVERI = key("kaveri"); DECCAN = key("deccan"); CRM = key("crm"); SMS = key("sms")
KID_N, KID_D, KID_C, KID_S, KID_K = "nidhi-2026-11", "deccan-2026-11", "crm-2026-11", "sms-2026-11", "kaveri-2026-11"
w(os.path.join(EX, "demo-jwks.json"), {"keys": [jwk(NIDHI, KID_N), jwk(DECCAN, KID_D), jwk(CRM, KID_C), jwk(SMS, KID_S), jwk(KAVERI, KID_K)]})

ART = "pca_9f8b2c10-4e7a-4d21-b812-7c91e0a34112"
NOTICE_DOC = {"notice_id": "ntc_checkin_v2_en", "language": "en", "withdrawal_url": "https://deccanhotels.example.in/privacy/withdraw",
              "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"}
NOTICE_SHA = hashlib.sha256(jcs(NOTICE_DOC)).hexdigest()   # NTC-001: SHA-256 of the RFC 8785 serialisation
FID = {"fiduciary_id": "IN-DF-DECCAN-8821", "name": "Deccan Grand Hotels Pvt Ltd", "intermediary_cm_id": "IN-DPB-CM-0029"}
ISS = "https://nidhicm.example.in"

w(os.path.join(EX, "cm-directory-entry.json"), {
    "cm_id": "IN-DPB-CM-0014", "legal_name": "Nidhi Consent Services Pvt Ltd", "domain": "nidhicm.example.in",
    "status": "ACTIVE", "api_base_url": "https://api.nidhicm.example.in/dpdp/v1",
    "jwks_uri": "https://api.nidhicm.example.in/.well-known/jwks.json", "supported_spec_versions": ["1.0"],
    "registered_at": "2026-11-18T10:00:00+05:30", "updated_at": "2026-11-18T10:00:00+05:30"})

pca = {
  "pca_version": "1.0", "artefact_id": ART, "supersedes": None, "iss": ISS,
  "jti": "9f8b2c10-4e7a-4d21-b812-7c91e0a34112", "iat": 1795165200, "nbf": 1795165200, "exp": 1810803600,
  "principal": {"handle": "rohan@nidhicm.example.in", "opaque_subject_token": "sub_7a91d4e2f801"},
  "consent_manager": {"cm_id": "IN-DPB-CM-0014", "domain": "nidhicm.example.in"},
  "data_fiduciary": FID,
  "notice": {"notice_id": "ntc_checkin_v2_en", "language": "en", "notice_sha256": NOTICE_SHA, "withdrawal_url": NOTICE_DOC["withdrawal_url"]},
  "purposes": [
    {"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation",
     "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "lawful_basis": "CONSENT", "granted": True},
    {"purpose_code": "LOYALTY_MARKETING", "description": "Promotional offers and loyalty program updates",
     "data_categories": ["EMAIL", "CONTACT_NUMBER"], "lawful_basis": "CONSENT", "granted": False}],
  "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]}}
w(os.path.join(EX, "pca-payload.json"), pca)
pca_jws = sign(pca, NIDHI, KID_N, "dpdp-pca+jwt")

ev1 = {"event_id": "evt_3b1f6a52-0c7d-47a9-9a21-5d6e8f90ab11", "artefact_id": ART, "type": "GRANTED", "seq": 1,
       "prev_event_sha256": None, "pca_sha256": sha(pca_jws), "iss": ISS, "iat": 1795165200, "details": {}}
ev1_jws = sign(ev1, NIDHI, KID_N, "dpdp-event+jwt")
ev2 = {"event_id": "evt_3b1f6a52-0c7d-47a9-9a21-5d6e8f90ab12", "artefact_id": ART, "type": "WITHDRAWN", "seq": 2,
       "prev_event_sha256": sha(ev1_jws), "pca_sha256": sha(pca_jws), "iss": ISS, "iat": 1795251600,
       "details": {"withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"]}}
ev2_jws = sign(ev2, NIDHI, KID_N, "dpdp-event+jwt")
w(os.path.join(EX, "consent-event__granted.json"), ev1)
w(os.path.join(EX, "consent-event__withdrawn.json"), ev2)

REQ = "req_1129a8f0-7c3e-4b11-9012-4e8a1b2c3d4e"
w(os.path.join(EX, "consent-request.json"), {
  "request_id": REQ, "handle": "rohan@nidhicm.example.in", "data_fiduciary": FID,
  "notice": {"notice_id": "ntc_checkin_v2_en", "notice_sha256": NOTICE_SHA, "document": NOTICE_DOC},
  "purposes": [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "required": True},
               {"purpose_code": "LOYALTY_MARKETING", "description": "Promotional offers and loyalty program updates", "data_categories": ["EMAIL", "CONTACT_NUMBER"], "required": False}],
  "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]},
  "callback_url": "https://api.kavericm.example.in/dpdp/v1/consent/artefact"})
w(os.path.join(EX, "artefact-delivery.json"), {"request_id": REQ, "pca_jws": pca_jws, "event_jws": ev1_jws, "chain_head": {"seq": 1, "hash": sha(ev1_jws)}})

ERQ = "ers_req_88201a4b-331c-4d90-a112-9f0e1c2b3a4d"
w(os.path.join(EX, "erasure-request.json"), {
  "erasure_request_id": ERQ, "artefact_id": ART, "opaque_subject_token": "sub_7a91d4e2f801",
  "trigger": "WITHDRAWAL", "withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"],
  "withdrawn_event_jws": ev2_jws, "chain_head": {"seq": 2, "hash": sha(ev2_jws)}})

from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))
rfc = lambda t: datetime.fromtimestamp(t, IST).isoformat()
RA = {
  "iss": "https://kavericm.example.in", "relay_cm_id": "IN-DPB-CM-0029", "hop": "ERASURE_DIRECTIVE", "outcome": "DISPATCHED",
  "erasure_request_id": ERQ, "artefact_id": ART, "relayed_sha256": sha(ev2_jws),
  "received_from_origin_at": rfc(ev2["iat"] + 1), "dispatched_at": rfc(ev2["iat"] + 2)}
w(os.path.join(EX, "relay-attestation.json"), RA)
RF = {
  "iss": "https://kavericm.example.in", "relay_cm_id": "IN-DPB-CM-0029", "hop": "ERASURE_DIRECTIVE", "outcome": "DISPATCH_FAILED",
  "erasure_request_id": ERQ, "artefact_id": ART, "relayed_sha256": sha(ev2_jws),
  "received_from_origin_at": rfc(ev2["iat"] + 1), "attempts": 5, "reason_code": "RECIPIENT_UNREACHABLE", "last_attempt_at": rfc(ev2["iat"] + 61)}
w(os.path.join(EX, "relay-attestation__failure.json"), RF)

def ack(pid, k, kid):
    return {"processor_id": pid, "status": "CONFIRMED",
            "ack_jws": sign({"processor_id": pid, "erasure_request_id": ERQ, "artefact_id": ART, "deleted": True, "iat": 1795304400, "iss": f"https://{pid[5:].replace('_','-')}.deccanhotels.example.in"}, k, kid, "dpdp-ack+jwt")}
receipt = {
  "receipt_id": "ers_4410b9e2-119c-4a88-9012-3f8d71c00291", "iss": "https://deccanhotels.example.in", "receipt_seq": 1, "prev_receipt_sha256": None, "erasure_request_id": ERQ, "artefact_id": ART, "trigger": "WITHDRAWAL",
  "processing_stopped_at": rfc(ev2["iat"] + 2), "directive_received_at": rfc(ev2["iat"] + 2),
  "erasure_status": "PARTIAL_WITH_LEGAL_HOLD", "completed_at": "2026-11-21T09:15:00+05:30",
  "purged_categories": ["CONTACT_NUMBER", "EMAIL", "LOYALTY_PROFILE"],
  "processor_acks": [ack("proc_crm_01", CRM, KID_C), ack("proc_sms_01", SMS, KID_S)],
  "retained_under_legal_hold": [{"data_category": "TAX_GST_INVOICE", "legal_basis_code": "IN_CGST_ACT_2017_SEC_36", "retain_until": "2033-03-31"}]}
w(os.path.join(EX, "erasure-receipt.json"), receipt)

w(os.path.join(EX, "consent-denial.json"), {"request_id": REQ, "decision": "DENIED", "iss": ISS, "iat": 1795165300})
w(os.path.join(EX, "artefact-delivery__denial.json"), {"request_id": REQ, "denial_jws": sign({"request_id": REQ, "decision": "DENIED", "iss": ISS, "iat": 1795165300}, NIDHI, KID_N, "dpdp-denial+jwt")})
w(os.path.join(EX, "processor-erasure-request.json"), {"erasure_request_id": ERQ, "artefact_id": ART, "opaque_subject_token": "sub_7a91d4e2f801"})
w(os.path.join(EX, "processor-erasure-pending.json"), {"items": [{"erasure_request_id": ERQ, "artefact_id": ART, "opaque_subject_token": "sub_7a91d4e2f801"}], "next_cursor": "c_0001"})
w(os.path.join(EX, "processor-ack.json"), {"processor_id": "proc_crm_01", "iss": "https://crm-01.deccanhotels.example.in", "erasure_request_id": ERQ, "artefact_id": ART, "deleted": True, "iat": 1795304400})
w(os.path.join(EX, "registry-snapshot.json"), {"iss": "https://registry.dpdp.example", "iat": 1795165200, "entries": [
  {"cm_id": "IN-DPB-CM-0014", "domain": "nidhicm.example.in", "status": "ACTIVE"}, {"cm_id": "IN-DPB-CM-0029", "domain": "kavericm.example.in", "status": "ACTIVE"}]})

# ---- negative examples (must FAIL schema validation) ----
bad = dict(pca); bad["status"] = "GRANTED"
w(os.path.join(EX, "invalid", "pca-payload__lifecycle-status-present.json"), bad)
bad = json.loads(json.dumps(pca)); bad["principal"]["email"] = "rohan@example.com"
w(os.path.join(EX, "invalid", "pca-payload__pii-extra-field.json"), bad)
bad = json.loads(json.dumps(pca)); bad["principal"]["handle"] = "Rohan@nidhicm"
w(os.path.join(EX, "invalid", "pca-payload__bad-handle.json"), bad)
bad = dict(ev2); bad["prev_event_sha256"] = None
w(os.path.join(EX, "invalid", "consent-event__seq2-null-prev.json"), bad)
bad = dict(ev2); bad["details"] = {}
w(os.path.join(EX, "invalid", "consent-event__withdrawn-no-purposes.json"), bad)
bad = dict(receipt); bad["erasure_status"] = "COMPLETED_FULL"
w(os.path.join(EX, "invalid", "erasure-receipt__full-but-holds-present.json"), bad)
bad = json.loads(json.dumps(receipt)); bad["processor_acks"][0] = {"processor_id": "proc_crm_01", "status": "CONFIRMED"}
w(os.path.join(EX, "invalid", "erasure-receipt__confirmed-without-ack.json"), bad)
w(os.path.join(EX, "invalid", "error__unknown-code.json"), {"error": "ERR_SOMETHING_ELSE", "message": "x"})
req = load_json = json.load(open(os.path.join(EX, "consent-request.json")))
bad = dict(req); del bad["retention"]
w(os.path.join(EX, "invalid", "consent-request__no-retention.json"), bad)
bad = json.loads(json.dumps(req)); del bad["purposes"][0]["description"]
w(os.path.join(EX, "invalid", "consent-request__purpose-without-description.json"), bad)
w(os.path.join(EX, "invalid", "artefact-delivery__both-grant-and-denial.json"), {"request_id": REQ, "pca_jws": pca_jws, "event_jws": ev1_jws, "denial_jws": pca_jws})
bad = dict(ev1); bad["type"] = "DENIED"
w(os.path.join(EX, "invalid", "consent-event__denied-is-not-an-event.json"), bad)
bad = dict(receipt); bad["receipt_seq"] = 2
w(os.path.join(EX, "invalid", "erasure-receipt__seq2-null-prev.json"), bad)
bad = {"items": [{"erasure_request_id": ERQ, "artefact_id": ART, "opaque_subject_token": "sub_7a91d4e2f801", "user_id": "patient_rahul_99"}]}
w(os.path.join(EX, "invalid", "processor-erasure-pending__pii-user-id.json"), bad)
bad = dict(RF); del bad["attempts"]
w(os.path.join(EX, "invalid", "relay-attestation__failure-no-attempts.json"), bad)
bad = dict(RF); bad["dispatched_at"] = RA["dispatched_at"]
w(os.path.join(EX, "invalid", "relay-attestation__failure-with-dispatched-at.json"), bad)
bad = dict(RA); del bad["dispatched_at"]
w(os.path.join(EX, "invalid", "relay-attestation__dispatched-without-time.json"), bad)
bad = dict(RA); del bad["erasure_request_id"]
w(os.path.join(EX, "invalid", "relay-attestation__erasure-hop-without-request-id.json"), bad)

# ---- extensions, key state, chain_head (EX1, TM2, TM3) ----
dentry = json.load(open(os.path.join(EX, "cm-directory-entry.json")))
w(os.path.join(EX, "cm-directory-entry__with-extensions.json"), dict(dentry, extensions=["rights-grievance/1", "lifecycle/1"]))
w(os.path.join(EX, "error__extension-unsupported.json"), {"error": "ERR_EXTENSION_UNSUPPORTED", "message": "rights-grievance/1 is not supported by this Consent Manager"})
old_key = dict(jwk(key("nidhi-retired"), "nidhi-2026-05"), dpdp_status="compromised", compromised_since=1790000000)
active = dict(jwk(NIDHI, KID_N), dpdp_status="active")
w(os.path.join(EX, "jwks__compromised.json"), {"keys": [active, old_key]})
w(os.path.join(EX, "invalid", "jwks__compromised-without-time.json"), {"keys": [{k: v for k, v in old_key.items() if k != "compromised_since"}]})
w(os.path.join(EX, "invalid", "jwks__active-with-compromised-since.json"), {"keys": [dict(active, compromised_since=1790000000)]})
w(os.path.join(EX, "invalid", "cm-directory-entry__bad-extension-id.json"), dict(dentry, extensions=["RightsGrievance"]))
w(os.path.join(EX, "invalid", "cm-directory-entry__duplicate-extension.json"), dict(dentry, extensions=["lifecycle/1", "lifecycle/1"]))
bad = json.load(open(os.path.join(EX, "erasure-request.json"))); bad["chain_head"] = {"seq": 0, "hash": sha(ev2_jws)}
w(os.path.join(EX, "invalid", "erasure-request__chain-head-seq-zero.json"), bad)
bad = json.load(open(os.path.join(EX, "erasure-request.json"))); bad["chain_head"] = {"seq": 2}
w(os.path.join(EX, "invalid", "erasure-request__chain-head-no-hash.json"), bad)

# ---- CM exit basics (CON-005, CON-002) ----
snap = json.load(open(os.path.join(EX, "registry-snapshot.json")))
retired = {"cm_id": "IN-DPB-CM-0031", "domain": "oldcm.example.in", "status": "RETIRED", "successor_cm_id": "IN-DPB-CM-0014", "jwks_uri": "https://registry.dpdp.example/keys/IN-DPB-CM-0031"}
w(os.path.join(EX, "registry-snapshot__retired.json"), dict(snap, entries=snap["entries"] + [retired, {"cm_id": "IN-DPB-CM-0030", "domain": "leavingcm.example.in", "status": "RETIRING", "successor_cm_id": "IN-DPB-CM-0014"}]))
w(os.path.join(EX, "cm-directory-entry__retiring.json"), dict(dentry, status="RETIRING", successor_cm_id="IN-DPB-CM-0029"))
w(os.path.join(EX, "invalid", "registry-snapshot__retired-without-keys.json"), dict(snap, entries=snap["entries"] + [{k: v for k, v in retired.items() if k != "jwks_uri"}]))
w(os.path.join(EX, "invalid", "registry-snapshot__active-with-successor.json"), dict(snap, entries=[dict(snap["entries"][0], successor_cm_id="IN-DPB-CM-0029")]))
w(os.path.join(EX, "invalid", "registry-snapshot__unknown-status.json"), dict(snap, entries=[dict(snap["entries"][0], status="CANCELLED")]))
w(os.path.join(EX, "invalid", "cm-directory-entry__retired-status.json"), dict(dentry, status="RETIRED"))

# ---- triggers (TRG-001) ----
erq_ex = json.load(open(os.path.join(EX, "erasure-request.json")))
bad = {k: v for k, v in erq_ex.items() if k != "trigger"}
w(os.path.join(EX, "invalid", "erasure-request__missing-trigger.json"), bad)
w(os.path.join(EX, "invalid", "erasure-request__old-trigger-name.json"), dict(erq_ex, trigger="PRINCIPAL_WITHDRAWAL"))
w(os.path.join(EX, "invalid", "erasure-request__pack-trigger-without-pack.json"), dict(erq_ex, trigger="PRINCIPAL_ERASURE_REQUEST"))
bad = {k: v for k, v in receipt.items() if k != "trigger"}
w(os.path.join(EX, "invalid", "erasure-receipt__missing-trigger.json"), bad)

# ---- DG1: withdrawal at the fiduciary's portal (WFD-*) ----
WRID = "wdr_5b0f1c2d-3e4a-4b5c-8d6e-7f8091a2b3c4"
WR = {"request_id": WRID, "iss": "https://deccanhotels.example.in", "fiduciary_id": FID["fiduciary_id"], "artefact_id": ART, "opaque_subject_token": "sub_7a91d4e2f801",
      "withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC"], "requested_at": rfc(ev2["iat"] - 5), "initiated_via": "FIDUCIARY_PORTAL", "iat": ev2["iat"] - 5}
w(os.path.join(EX, "withdrawal-request.json"), WR)
PD = {"withdrawn_purposes": WR["withdrawn_purposes"], "initiated_via": "FIDUCIARY_PORTAL", "requested_at": WR["requested_at"]}
w(os.path.join(EX, "consent-event__withdrawn-via-portal.json"), dict(ev2, details=PD))
w(os.path.join(EX, "relay-attestation__withdrawal-request.json"), {
  "iss": "https://kavericm.example.in", "relay_cm_id": "IN-DPB-CM-0029", "hop": "WITHDRAWAL_REQUEST", "outcome": "DISPATCHED", "request_id": WRID, "artefact_id": ART,
  "relayed_sha256": sha(sign(WR, DECCAN, KID_D, "dpdp-withdrawal+jwt")), "received_from_origin_at": rfc(ev2["iat"] - 4), "dispatched_at": rfc(ev2["iat"] - 2)})
w(os.path.join(EX, "invalid", "withdrawal-request__no-purposes.json"), dict(WR, withdrawn_purposes=[]))
w(os.path.join(EX, "invalid", "withdrawal-request__initiated-via-cm.json"), dict(WR, initiated_via="CM"))
w(os.path.join(EX, "invalid", "withdrawal-request__bad-id.json"), dict(WR, request_id="req_5b0f1c2d-3e4a-4b5c-8d6e-7f8091a2b3c4"))
w(os.path.join(EX, "invalid", "withdrawal-request__pii-extra-field.json"), dict(WR, email="rohan@example.com"))
w(os.path.join(EX, "invalid", "consent-event__portal-without-requested-at.json"), dict(ev2, details={k: v for k, v in PD.items() if k != "requested_at"}))
w(os.path.join(EX, "invalid", "consent-event__requested-at-without-portal.json"), dict(ev2, details={"withdrawn_purposes": WR["withdrawn_purposes"], "requested_at": WR["requested_at"]}))
bad = json.load(open(os.path.join(EX, "relay-attestation__withdrawal-request.json"))); del bad["artefact_id"]
w(os.path.join(EX, "invalid", "relay-attestation__withdrawal-hop-without-artefact.json"), bad)
w(os.path.join(EX, "invalid", "erasure-receipt__requested-without-directive-time.json"), dict({k: v for k, v in receipt.items() if k != "directive_received_at"}, withdrawal_requested_at=WR["requested_at"]))
w(os.path.join(EX, "invalid", "erasure-receipt__no-stop-time.json"), {k: v for k, v in receipt.items() if k != "processing_stopped_at"})

# ---- DG2: expiry (EXP-001..004) ----
EXPIRED = {"event_id": "evt_3b1f6a52-0c7d-47a9-9a21-5d6e8f90ab15", "artefact_id": ART, "type": "EXPIRED", "seq": 2, "prev_event_sha256": sha(ev1_jws), "pca_sha256": sha(pca_jws),
           "iss": ISS, "iat": pca["exp"] + 5, "details": {}}
exj = sign(EXPIRED, NIDHI, KID_N, "dpdp-event+jwt")
w(os.path.join(EX, "consent-event__expired.json"), EXPIRED)
w(os.path.join(EX, "event-delivery.json"), {"event_jws": exj, "chain_head": {"seq": 2, "hash": sha(exj)}})
w(os.path.join(EX, "relay-attestation__lifecycle-event.json"), {
  "iss": "https://kavericm.example.in", "relay_cm_id": "IN-DPB-CM-0029", "hop": "LIFECYCLE_EVENT", "outcome": "DISPATCHED", "artefact_id": ART,
  "relayed_sha256": sha(exj), "received_from_origin_at": rfc(pca["exp"] + 6), "dispatched_at": rfc(pca["exp"] + 7)})
RCX = dict(receipt, receipt_id="ers_4410b9e2-119c-4a88-9012-3f8d71c00299", erasure_request_id="ers_req_6c2d1e0f-5a4b-4c3d-9e8f-7a6b5c4d3e2f", trigger="EXPIRY",
           expired_event_sha256=sha(exj), processing_stopped_at=rfc(pca["exp"]), completed_at=rfc(pca["exp"] + 3600))
RCX.pop("directive_received_at", None)
w(os.path.join(EX, "erasure-receipt__expiry.json"), RCX)
w(os.path.join(EX, "invalid", "erasure-receipt__expiry-without-event-hash.json"), {k: v for k, v in RCX.items() if k != "expired_event_sha256"})
w(os.path.join(EX, "invalid", "erasure-receipt__expiry-with-directive-time.json"), dict(RCX, directive_received_at=rfc(pca["exp"] + 10)))
w(os.path.join(EX, "invalid", "erasure-receipt__withdrawal-with-event-hash.json"), dict(receipt, expired_event_sha256=sha(exj)))
w(os.path.join(EX, "invalid", "event-delivery__no-event.json"), {"chain_head": {"seq": 2, "hash": sha(exj)}})
bad = json.load(open(os.path.join(EX, "relay-attestation__lifecycle-event.json"))); del bad["artefact_id"]
w(os.path.join(EX, "invalid", "relay-attestation__lifecycle-hop-without-artefact.json"), bad)

# ---- DG18: the notice and its withdrawal link (NTC-001, NTC-002) ----
w(os.path.join(EX, "notice.json"), NOTICE_DOC)
w(os.path.join(EX, "invalid", "notice__no-withdrawal-url.json"), {k: v for k, v in NOTICE_DOC.items() if k != "withdrawal_url"})
w(os.path.join(EX, "invalid", "notice__http-withdrawal-url.json"), dict(NOTICE_DOC, withdrawal_url="http://deccanhotels.example.in/privacy/withdraw"))
w(os.path.join(EX, "invalid", "notice__bad-language.json"), dict(NOTICE_DOC, language="English"))
bad = json.load(open(os.path.join(EX, "consent-request.json"))); del bad["notice"]["document"]
w(os.path.join(EX, "invalid", "consent-request__notice-without-document.json"), bad)
bad = json.load(open(os.path.join(EX, "consent-request.json"))); del bad["notice"]["document"]["withdrawal_url"]
w(os.path.join(EX, "invalid", "consent-request__notice-without-withdrawal-link.json"), bad)
bad = json.loads(json.dumps(pca)); del bad["notice"]["withdrawal_url"]
w(os.path.join(EX, "invalid", "pca-payload__notice-without-withdrawal-url.json"), bad)
print("examples written")
