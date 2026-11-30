# SPDX-License-Identifier: Apache-2.0
"""The DPDP profile (version 1) for DX Node: the services each role hosts, with closed JSON Schemas.

Written from the specification's message flows (spec 5.1, 6.1 to 6.4). Four services are on the sync lane, as the design says:
the consent request (the hotel needs an instant "received, pending") and the erasure directive (the relaying Consent Manager's
attestation that the fiduciary accepted it comes back in the same call). The rest are async. A sync service has no responder in
the profile: each node sets its own (provision.py, `set_profile_responder`). Bodies carry plain fields only; every signed
artefact travels in `artefacts[]`.
"""
import json, pathlib

def obj(props, req=None):
    return {"type": "object", "additionalProperties": False, "required": list(req if req is not None else props), "properties": props}
S = {"type": "string"}
STRS = {"type": "array", "items": S}
INT = {"type": "integer"}
BOOL = {"type": "boolean"}

NOTICE_DOC = obj({"notice_id": S, "language": S, "withdrawal_url": S, "rights_url": S, "complaint_url": S, "text": S})
CONSENT_REQUEST = obj({
    "request_id": S, "handle": S,
    "data_fiduciary": obj({"fiduciary_id": S, "name": S, "intermediary_cm_id": S}),
    "notice": obj({"notice_id": S, "notice_sha256": S, "document": NOTICE_DOC}),
    "retention": obj({"max_retention_days_after_purpose_end": INT, "statutory_hold_categories": STRS}),
    "purposes": {"type": "array", "items": obj({"purpose_code": S, "description": S, "data_categories": STRS, "required": BOOL})},
})
CHAIN_HEAD = obj({"seq": INT, "hash": S})
DECISION = obj({"request_id": S, "denied": BOOL, "chain_head": {"anyOf": [CHAIN_HEAD, {"type": "null"}]}})
DIRECTIVE = obj({"erasure_request_id": S, "artefact_id": S, "opaque_subject_token": S, "trigger": S, "withdrawn_purposes": STRS, "chain_head": CHAIN_HEAD})
BY_ERASURE = obj({"erasure_request_id": S})
PROC_DIRECTIVE = obj({"erasure_request_id": S, "artefact_id": S, "opaque_subject_token": S})
RETRY = {"attempts": 5, "schedule_seconds": [5, 15, 60, 240]}

def envelope_schema(sid, body):
    """The node validates a whole profile message against request_schema (finding F2, settled: the schema describes the envelope, as in schemas/message-envelope.schema.json), so this wraps the body schema."""
    return obj({"dpdp": S, "service": {"type": "string", "const": sid}, "message_id": S, "correlation_id": S, "sent_at": S,
                "artefacts": {"type": "array", "items": S}, "body": body},
               req=["dpdp", "service", "message_id", "correlation_id", "sent_at", "artefacts", "body"])

RECEIVED = obj({"request_id": S, "status": {"type": "string", "enum": ["RECEIVED", "REFUSED"]}})
ACCEPTED = obj({"erasure_request_id": S, "status": {"type": "string", "enum": ["ACCEPTED"]}})
SYNC_TIMEOUT_MS = 10000

def svc(sid, caller, rule, schema, reply=None, key="request_id"):
    """An async service, or a sync one when `reply` (the body schema of the reply envelope) is given."""
    base = {"id": sid, "caller_roles": [caller], "relationship": rule, "lane": "async", "request_schema": envelope_schema(sid, schema)}
    if reply is None: return {**base, "retry": RETRY, "ordering": "NONE", "idempotency_key": key}
    return {**base, "lane": "sync", "response_schema": envelope_schema(sid, reply), "timeout_ms": SYNC_TIMEOUT_MS, "ordering": "NONE", "idempotency_key": key}

DF_TO_OWN_CM = "caller.intermediary_cm_id == owner.cm_id"
ANY_CM = "any registered CM"
CM_TO_OWN_DF = "owner.intermediary_cm_id == caller.cm_id"
DP_TO_DF = "caller in owner.declared_processors"
DF_TO_DP = "owner in caller.declared_processors"

PACKS = {
    "CM": [
        svc("cm.consent.request", "DF", DF_TO_OWN_CM, CONSENT_REQUEST, RECEIVED),  # sync: the fiduciary asks its own CM (CM-B)
        svc("cm.erasure.receipt", "DF", DF_TO_OWN_CM, BY_ERASURE, key="artefact_digest"),            # the fiduciary's signed receipt, to CM-B
        svc("relay.consent.request", "CM", ANY_CM, CONSENT_REQUEST, RECEIVED),     # sync: CM-B to CM-A
        svc("relay.consent.decision", "CM", ANY_CM, DECISION),                # CM-A to CM-B: PCA + event, or a denial
        svc("relay.erasure.directive", "CM", ANY_CM, DIRECTIVE, ACCEPTED, key="erasure_request_id"),          # sync: CM-A to CM-B; the reply carries CM-B's relay attestation
        svc("relay.erasure.receipt", "CM", ANY_CM, BY_ERASURE, key="artefact_digest"),               # CM-B to CM-A: the receipt, with CM-B's statement
    ],
    "DF": [
        svc("fid.consent.delivery", "CM", CM_TO_OWN_DF, DECISION),            # CM-B to the fiduciary: PCA + event + relay attestation
        svc("fid.erasure.directive", "CM", CM_TO_OWN_DF, DIRECTIVE, ACCEPTED, key="erasure_request_id"),   # sync: CM-B to the fiduciary
        svc("fid.processor.ack", "DP", DP_TO_DF, BY_ERASURE, key="artefact_digest"),                 # the processor's signed acknowledgement
    ],
    "DP": [
        svc("proc.erasure.directive", "DF", DF_TO_DP, PROC_DIRECTIVE, key="erasure_request_id"),
    ],
}

def write(out_dir, version="1"):
    d = pathlib.Path(out_dir) / version
    d.mkdir(parents=True, exist_ok=True)
    for role, services in PACKS.items():
        (d / f"{role}.json").write_text(json.dumps({"profile_version": version, "role": role, "services": services}, indent=1))
    return d
