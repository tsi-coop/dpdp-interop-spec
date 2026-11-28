#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reference checks for rules about a *peer*, which cannot be seen in an artefact bundle.

A case is a JSON object with a "kind":
  cert_binding  SEC-006: {"san_uris": [...], "registry": [{cm_id, domain, status}], "artefact_iss": "https://..." (optional)}
  extension_use EXT-001/EXT-002: {"header": "name/1", "peer_extensions": [...] (sender view),
                "receiver_supports": [...], "receiver_outcome": "ACCEPTED"|"ERR_EXTENSION_UNSUPPORTED"|"SILENTLY_DROPPED" (receiver view)}
  version_use   EXT-004: {"peer_supported_spec_versions": ["1.0"], "field_introduced_in": "1.1"}
  notice        NTC-001 / NTC-002: {"request_notice": {notice_id, notice_sha256, document}, "pca_notice": {language, withdrawal_url, ...} (optional)}
  data_message  DL-002 / DL-003: {"contract": {...}, "message": {"dpdp_ref": {...}, ...}, "pca": {payload} (optional), "outcome": "ACCEPTED"|"ERR_BASIS_MISSING"|"ERR_INVALID_REQUEST"}
  renewal       LCY-001 / LCY-003: {"old_pca": {payload}, "new_pca": {payload}, "old_update_event": {payload}}
  migration_transfer  LCY-009: {"bundles": [...], "bundle_sha256": "...", "chunks": [{"index","total","data"}], "attestation": {payload}}
  export        REC-001 / REC-002 / RGT-001: {"export": {principal export}}
  correction    RGT-004: {"request": {...}, "ack_payload": {...}}
  share_message SHR-002: {"pca": {payload}, "sender": "<fiduciary_id>", "receiver": "<fiduciary_id>", "state": "LIVE"|"WITHDRAWN"|"EXPIRED", "message": {"dpdp_ref": {...}}, "outcome": "ACCEPTED"|"ERR_INVALID_REQUEST"}
  resolution    CON-005 / CON-002: {"op": "route"|"verify_keys", "registry": [...entries...], "cm_id": "...",
                "outcome": {"resolved_to": id} | {"keys_from": "cm"|"registry"} | {"error": "ERR_CM_NOT_REGISTERED"}}
                The case states what an implementation did; the check compares it with the reference algorithm below.
  key_rotation  SIG-005: {"replacement_in_use_at": "...Z", "old_key_unpublished_at": "...Z" | null (still published)}
                The case states when a publisher stopped publishing a retiring key; the rule is at least 24 hours after its replacement is in use.
  jti_replay    SIG-004: {"seen": [{"iss", "jti"}], "token": {"iss", "jti"}, "outcome": "ACCEPTED"|"ERR_REPLAY_DETECTED"}
                A jti already seen for that iss is refused; the same jti from another issuer is not a replay.
Each result names the requirement it exercises. Used by conformance/run.py; also importable.
"""
import hashlib
from urllib.parse import urlparse

CM_URN = "urn:dpdp:cm:"
LAWFUL_BASIS_CODES = {"VOLUNTARY_PROVISION", "STATE_BENEFIT", "STATE_FUNCTION", "LEGAL_OBLIGATION", "JUDICIAL_ORDER", "MEDICAL_EMERGENCY", "PUBLIC_HEALTH", "DISASTER_RESPONSE", "EMPLOYMENT",
                      "EXEMPT_LEGAL_CLAIM", "EXEMPT_COURT_OR_REGULATOR", "EXEMPT_OFFENCE_PREVENTION", "EXEMPT_OFFSHORE_CONTRACT", "EXEMPT_COURT_APPROVED_SCHEME", "EXEMPT_DEFAULTER_ASSETS"}   # spec 08, illustrative

def reference_resolution(registry, cm_id, op):
    """The CON-005 routing rule and the CON-002 key-source rule, as a function."""
    by = {e["cm_id"]: e for e in registry}; err = {"error": "ERR_CM_NOT_REGISTERED"}
    if op == "verify_keys":
        e = by.get(cm_id)
        if e is None: return err
        if e["status"] == "RETIRED": return {"keys_from": "registry"} if e.get("jwks_uri") else err
        return {"keys_from": "cm"}
    cur, seen, follows = cm_id, set(), 0
    while True:
        e = by.get(cur)
        if e is None or cur in seen: return err
        if e["status"] in ("ACTIVE", "RETIRING"): return {"resolved_to": cur}
        nxt = e.get("successor_cm_id")
        if e["status"] != "RETIRED" or not nxt or follows == 3: return err   # SUSPENDED and REVOKED are never followed (DIR-005)
        seen.add(cur); cur = nxt; follows += 1

def reference_data_message(case):
    """What a receiving party does with a data-leg message (DL-003). Imported lazily: verify.py is the heavier module."""
    from verify import schema_errors
    ref = (case.get("message") or {}).get("dpdp_ref")
    if not isinstance(ref, dict) or schema_errors("data-ref", ref): return "ERR_BASIS_MISSING"
    if ref["purpose_code"] not in case["contract"]["purpose_codes"]: return "ERR_BASIS_MISSING"
    if ref["basis"].get("type") == "LAWFUL_BASIS":   # DL-008, extension pack lawful-basis/1
        if "lawful-basis/1" not in case.get("receiver_supports", []): return "ERR_EXTENSION_UNSUPPORTED"
        return "ACCEPTED" if ref["basis"]["code"] in LAWFUL_BASIS_CODES else "ERR_BASIS_MISSING"
    pca = case.get("pca")
    if pca is not None and ref["basis"].get("type") == "CONSENT":
        granted = {p["purpose_code"] for p in pca["purposes"] if p["granted"]}
        if pca["artefact_id"] != ref["basis"]["artefact_id"] or pca["principal"]["opaque_subject_token"] != ref["subject_ref"]["id"] or ref["purpose_code"] not in granted:
            return "ERR_INVALID_REQUEST"
    return "ACCEPTED"

def reference_share_message(case):
    """What the transferee does with a fiduciary-to-fiduciary data message (SHR-002)."""
    from verify import schema_errors
    pca, ref = case["pca"], (case.get("message") or {}).get("dpdp_ref"); share = pca.get("share")
    if share is None or case["state"] != "LIVE" or not isinstance(ref, dict) or schema_errors("data-ref", ref) or ref["basis"].get("type") != "CONSENT": return "ERR_INVALID_REQUEST"
    granted = {p["purpose_code"] for p in pca["purposes"] if p["granted"]}
    ok = ref["basis"]["artefact_id"] == pca["artefact_id"] and case["sender"] == share["source"]["fiduciary_id"] and case["receiver"] == pca["data_fiduciary"]["fiduciary_id"] \
        and ref["subject_ref"]["id"] == pca["principal"]["opaque_subject_token"] and ref["purpose_code"] in granted
    return "ACCEPTED" if ok else "ERR_INVALID_REQUEST"

def verify_peer(case):
    rows, k = [], case["kind"]
    add = lambda rid, ok, msg: rows.append((rid, ok, msg))
    if k == "cert_binding":
        ours = [u for u in case["san_uris"] if u.startswith(CM_URN)]
        add("SEC-006", len(ours) == 1, f"certificate carries exactly one {CM_URN}<cm_id> URI (found {len(ours)})")
        if len(ours) == 1:
            cm_id = ours[0][len(CM_URN):]
            entry = next((e for e in case["registry"] if e["cm_id"] == cm_id), None)
            add("SEC-006", entry is not None and entry["status"] == "ACTIVE", f"{cm_id} is listed as ACTIVE in the verified registry snapshot")
            if entry is not None and case.get("artefact_iss"):
                add("SEC-006", urlparse(case["artefact_iss"]).hostname == entry["domain"], "the sender's own artefact has an iss host equal to the matched entry's domain")
    elif k == "extension_use":
        if "peer_extensions" in case:
            add("EXT-001", case["header"] in case["peer_extensions"], f"{case['header']} is advertised by the peer's directory entry")
        if "receiver_supports" in case:
            if case["header"] in case["receiver_supports"]: add("EXT-002", case["receiver_outcome"] == "ACCEPTED", "a supported pack is processed")
            else: add("EXT-002", case["receiver_outcome"] == "ERR_EXTENSION_UNSUPPORTED", f"an unsupported pack is refused with ERR_EXTENSION_UNSUPPORTED, not {case['receiver_outcome']}")
    elif k == "version_use":
        mm = lambda v: tuple(int(x) for x in v.split("."))
        need = mm(case["field_introduced_in"])
        add("EXT-004", any(mm(v)[0] == need[0] and mm(v) >= need for v in case["peer_supported_spec_versions"]), f"peer supports a version at or after {case['field_introduced_in']} before it is sent a field introduced there")
    elif k == "notice":
        from verify import schema_errors, jcs   # imported here: verify.py is the heavier module
        n = case["request_notice"]; doc = n.get("document", {})
        errs = schema_errors("notice", doc)
        add("NTC-001", not errs, "the notice document conforms to notice.schema.json (withdrawal_url is an https link)" + (f": {errs[0]}" if errs else ""))
        add("NTC-001", n.get("notice_sha256") == hashlib.sha256(jcs(doc)).hexdigest(), "notice_sha256 is the SHA-256 of the RFC 8785 serialisation of the document")
        add("NTC-001", n.get("notice_id") == doc.get("notice_id"), "document.notice_id equals notice.notice_id")
        if case.get("rights_pack"):   # RGT-008
            add("RGT-008", bool(doc.get("rights_url")) and bool(doc.get("complaint_url")) and not errs, "the notice carries https rights_url and complaint_url")
            if "pca_notice" in case: add("RGT-008", case["pca_notice"].get("rights_url") == doc.get("rights_url") and case["pca_notice"].get("complaint_url") == doc.get("complaint_url"), "the PCA copies both links verbatim")
        if "pca_notice" in case:
            pn = case["pca_notice"]
            add("NTC-002", pn.get("withdrawal_url") == doc.get("withdrawal_url") and pn.get("language") == doc.get("language") and pn.get("notice_sha256") == n.get("notice_sha256")
                and all(pn.get(k_) == doc.get(k_) for k_ in ("languages", "contact_url")),
                "the PCA copies language, withdrawal_url, the hash, and languages and contact_url where present, from the document verbatim")
    elif k == "data_message":
        from verify import schema_errors
        errs = schema_errors("data-contract", case["contract"])
        add("DL-002", not errs, "the data contract conforms to data-contract.schema.json" + (f": {errs[0]}" if errs else ""))
        want = reference_data_message(case)
        lb = ((case.get("message") or {}).get("dpdp_ref") or {}).get("basis", {}).get("type") == "LAWFUL_BASIS"
        add("DL-008" if lb else "DL-003", case["outcome"] == want, f"the receiver gave {case['outcome']}, the rule gives {want}")
    elif k == "renewal":
        o, n, u = case["old_pca"], case["new_pca"], case["old_update_event"]
        same = lambda f: o[f] == n[f]
        terms = all(same(f) for f in ("data_fiduciary", "consent_manager", "retention")) and o["principal"] == n["principal"] and \
            [(p["purpose_code"], p["description"], p["data_categories"], p["granted"]) for p in o["purposes"]] == [(p["purpose_code"], p["description"], p["data_categories"], p["granted"]) for p in n["purposes"]]
        add("LCY-001", n.get("supersedes") == o["artefact_id"] and n["exp"] > o["exp"] and terms, "the renewal supersedes the old artefact, expires later, and has identical terms")
        add("LCY-003", u.get("type") == "UPDATED" and u["details"].get("superseded_by") == n["artefact_id"] and u["artefact_id"] == o["artefact_id"], "the old chain ends in an UPDATED event that names the renewal")
    elif k == "migration_transfer":
        from verify import verify_bundle, schema_errors
        import base64, json as _j
        ch = sorted(case["chunks"], key=lambda c: c["index"])
        complete = bool(ch) and all(c["total"] == len(ch) for c in ch) and [c["index"] for c in ch] == list(range(len(ch)))
        add("LCY-009", complete, "the chunks are complete and in one numbering")
        raw = b"".join(base64.b64decode(c["data"]) for c in ch) if complete else b""
        add("LCY-009", complete and hashlib.sha256(raw).hexdigest() == case["bundle_sha256"], "the reassembled bytes hash to bundle_sha256")
        try: bundles = _j.loads(raw) if raw else []
        except ValueError: bundles = []
        add("LCY-009", bool(bundles) and all(not verify_bundle(x).failed_ids() for x in bundles), "every bundle verifies offline before import")
        at = case["attestation"]; errs = schema_errors("import-attestation", at)
        add("LCY-009", not errs and at["bundle_sha256"] == case["bundle_sha256"], "the import attestation names the same hash" + (f": {errs[0]}" if errs else ""))
    elif k == "export":
        from verify import verify_bundle, schema_errors, check_jws, Res
        e = case["export"]; errs = schema_errors("principal-export", e)
        add("REC-002", not errs, "the principal export conforms to principal-export.schema.json" + (f": {errs[0]}" if errs else ""))
        if not errs:
            add("REC-002", all(not verify_bundle(x).failed_ids() for x in e["bundles"]), "every bundle in the export verifies offline")
            for i, dj in enumerate(e["denials"], 1):
                sub = Res(); dn = check_jws(sub, "denial", dj, e["jwks"], "dpdp-denial+jwt")
                add("REC-001", dn is not None and not sub.failed_ids() and not schema_errors("consent-denial", dn), f"denial notice {i} is a signed, well-formed denial")
            from packs import rights_chain
            sub = Res(); rights_chain(e.get("rights_records", []), e["jwks"], lambda res_, label, j, jw, typ: check_jws(res_, label, j, jw, typ), schema_errors, lambda x: hashlib.sha256(x.encode()).hexdigest(), sub)
            for rid_, ok_, msg_ in sub.rows: add(rid_, ok_, msg_)
    elif k == "correction":
        from verify import schema_errors
        rq, ak = case["request"], case["ack_payload"]
        e1, e2 = schema_errors("correction-request", rq), schema_errors("correction-ack", ak)
        add("RGT-004", not e1 and not e2, "the correction request and the acknowledgement conform to their schemas" + (f": {(e1 or e2)[0]}" if (e1 or e2) else ""))
        add("RGT-004", not e1 and not e2 and ak["correction_request_id"] == rq["correction_request_id"] and ak["artefact_id"] == rq["dpdp_ref"]["basis"].get("artefact_id"), "the acknowledgement names the request and the artefact")
    elif k == "share_message":
        want = reference_share_message(case)
        add("SHR-002", case["outcome"] == want, f"the receiver gave {case['outcome']}, the rule gives {want}")
    elif k == "key_rotation":
        from datetime import datetime
        t = lambda v: datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
        un = case.get("old_key_unpublished_at")
        add("SIG-005", un is None or t(un) - t(case["replacement_in_use_at"]) >= 24 * 3600, "a retiring key stays published for at least 24 hours after its replacement is in use")
    elif k == "jti_replay":
        tok = case["token"]; want = "ERR_REPLAY_DETECTED" if any(s["iss"] == tok["iss"] and s["jti"] == tok["jti"] for s in case["seen"]) else "ACCEPTED"
        add("SIG-004", case["outcome"] == want, f"the verifier gave {case['outcome']}, the rule gives {want}")
    elif k == "resolution":
        want = reference_resolution(case["registry"], case["cm_id"], case["op"])
        add("CON-005" if case["op"] == "route" else "CON-002", case["outcome"] == want, f"{case['op']} {case['cm_id']}: implementation gave {case['outcome']}, the rule gives {want}")
    else:
        raise ValueError(f"unknown kind {k}")
    return rows
