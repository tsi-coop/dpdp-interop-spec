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
NOTICE_SHA = hashlib.sha256("Deccan Grand Hotels check-in privacy notice v2 (en)".encode()).hexdigest()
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
  "notice": {"notice_id": "ntc_checkin_v2_en", "language": "en", "notice_sha256": NOTICE_SHA},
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
  "notice": {"notice_id": "ntc_checkin_v2_en", "notice_sha256": NOTICE_SHA},
  "purposes": [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF", "CONTACT_NUMBER"], "required": True},
               {"purpose_code": "LOYALTY_MARKETING", "description": "Promotional offers and loyalty program updates", "data_categories": ["EMAIL", "CONTACT_NUMBER"], "required": False}],
  "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]},
  "callback_url": "https://api.kavericm.example.in/dpdp/v1/consent/artefact"})
w(os.path.join(EX, "artefact-delivery.json"), {"request_id": REQ, "pca_jws": pca_jws, "event_jws": ev1_jws})

ERQ = "ers_req_88201a4b-331c-4d90-a112-9f0e1c2b3a4d"
w(os.path.join(EX, "erasure-request.json"), {
  "erasure_request_id": ERQ, "artefact_id": ART, "opaque_subject_token": "sub_7a91d4e2f801",
  "trigger": "PRINCIPAL_WITHDRAWAL", "withdrawn_purposes": ["HOSPITALITY_CHECKIN_KYC", "LOYALTY_MARKETING"],
  "withdrawn_event_jws": ev2_jws})

from datetime import datetime, timezone, timedelta
IST = timezone(timedelta(hours=5, minutes=30))
rfc = lambda t: datetime.fromtimestamp(t, IST).isoformat()
w(os.path.join(EX, "relay-attestation.json"), {
  "iss": "https://kavericm.example.in", "relay_cm_id": "IN-DPB-CM-0029", "erasure_request_id": ERQ, "artefact_id": ART,
  "withdrawn_event_sha256": sha(ev2_jws), "received_from_origin_at": rfc(ev2["iat"] + 1), "dispatched_to_fiduciary_at": rfc(ev2["iat"] + 2)})

def ack(pid, k, kid):
    return {"processor_id": pid, "status": "CONFIRMED",
            "ack_jws": sign({"processor_id": pid, "erasure_request_id": ERQ, "artefact_id": ART, "deleted": True, "iat": 1795304400, "iss": f"https://{pid[5:].replace('_','-')}.deccanhotels.example.in"}, k, kid, "dpdp-ack+jwt")}
receipt = {
  "receipt_id": "ers_4410b9e2-119c-4a88-9012-3f8d71c00291", "iss": "https://deccanhotels.example.in", "receipt_seq": 1, "prev_receipt_sha256": None, "erasure_request_id": ERQ, "artefact_id": ART,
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
print("examples written")
