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
  role_call     ROL-002 to ROL-008: {"nodes": [registry nodes[] entries], "caller": node_id, "callee": node_id, "live_share": bool (optional),
                "outcome": "ALLOWED"|"ERR_ROLE_NOT_PERMITTED"}. The role comes from the registry entry, never from the caller.
  role_claim    ROL-009: {"nodes": [...], "caller": node_id, "claimed_role": "CM"|"DF"|"DP", "callee": node_id, "outcome": ...}
                A caller's claim of another role is ignored: the registry's role decides.
  role_fixed    ROL-001: {"nodes": [...], "node": node_id, "configured_role": "CM"|"DF"|"DP", "outcome": "ROUTES"|"REFUSED"}
  cm_contract   ROL-010: {"node_role": "CM"|"DF"|"DP", "action": "create_data_contract"|"accept_data_contract"|"host_service", "service_schema": {...} (host_service),
                "outcome": "ALLOWED"|"ERR_ROLE_NOT_PERMITTED"}
  registry_snapshot  DIR-009 to DIR-011: {"snapshot": {payload}, "held_seq": int|null, "mode": "test"|"production", "now": NumericDate,
                "outcome": "ACCEPTED"|"REFUSED", "refused_by": "DIR-009"|"DIR-010"|"DIR-011" (when refused)}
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

def _node(nodes, node_id): return next((n for n in nodes if n["node_id"] == node_id), None)

def reference_role_call(nodes, caller_id, callee_id, role=None, live_share=False):
    """ROL-002 to ROL-009: may the caller call the callee? Returns (requirement id, outcome). Roles come from the registry entries."""
    c, d = _node(nodes, caller_id), _node(nodes, callee_id)
    if c is None or d is None: return "ROL-001", "ERR_ROLE_NOT_PERMITTED"
    cr, dr = (role or c["role"]), d["role"]
    if cr != c["role"]: return "ROL-009", "ERR_ROLE_NOT_PERMITTED"      # a claim that disagrees with the registry is ignored, so the call is judged on the registry's role
    pair = (cr, dr)
    if pair == ("CM", "CM"): return "ROL-002", "ALLOWED"
    if pair == ("CM", "DF"): return "ROL-003", "ALLOWED" if d.get("intermediary_cm_id") == c.get("cm_id") else "ERR_ROLE_NOT_PERMITTED"
    if pair == ("DF", "CM"): return "ROL-004", "ALLOWED" if c.get("intermediary_cm_id") == d.get("cm_id") else "ERR_ROLE_NOT_PERMITTED"
    if pair == ("DF", "DP"): return "ROL-005", "ALLOWED"
    if pair == ("DP", "DF"): return "ROL-006", "ALLOWED" if caller_id in d.get("declared_processors", []) else "ERR_ROLE_NOT_PERMITTED"
    if pair == ("DF", "DF"): return "ROL-007", "ALLOWED" if live_share else "ERR_ROLE_NOT_PERMITTED"
    return "ROL-008", "ERR_ROLE_NOT_PERMITTED"

def _closed(schema):
    """ROL-010: every object level of a service schema is closed (additionalProperties: false)."""
    if isinstance(schema, dict):
        if schema.get("type") == "object" or "properties" in schema:
            if schema.get("additionalProperties") is not False: return False
        return all(_closed(v) for v in schema.values())
    if isinstance(schema, list): return all(_closed(v) for v in schema)
    return True

def reference_cm_contract(case):
    if case["node_role"] != "CM": return "ALLOWED"
    if case["action"] in ("create_data_contract", "accept_data_contract"): return "ERR_ROLE_NOT_PERMITTED"
    return "ALLOWED" if _closed(case.get("service_schema", {})) else "ERR_ROLE_NOT_PERMITTED"

def reference_snapshot(case):
    """DIR-009 to DIR-011: would a verifier accept this snapshot? Returns (outcome, rule). The signature is checked elsewhere (DIR-006)."""
    from verify import schema_errors
    p, mode, now = case["snapshot"], case["mode"], case["now"]
    if schema_errors("registry-snapshot", p) or "nodes" not in p: return "REFUSED", "DIR-009"
    ids = [n["node_id"] for n in p["nodes"]]; cms = [n for n in p["nodes"] if n["role"] == "CM"]
    by = {n["node_id"]: n for n in p["nodes"]}; cm_ids = {n["cm_id"] for n in cms}
    entries = {e["cm_id"]: e for e in p["entries"]}
    if len(ids) != len(set(ids)) or len(cm_ids) != len(cms) or len({n["domain"] for n in cms}) != len(cms): return "REFUSED", "DIR-009"
    for n in p["nodes"]:
        if n["role"] == "DF" and n["intermediary_cm_id"] not in cm_ids: return "REFUSED", "DIR-009"
        if any(by.get(x, {}).get("role") != "DP" for x in n.get("declared_processors", [])): return "REFUSED", "DIR-009"
    for n in cms:
        e = entries.get(n["cm_id"])
        if e is None or any(e.get(k) != n.get(k) for k in ("domain", "status", "successor_cm_id")): return "REFUSED", "DIR-009"
    if not (p["iat"] < p["valid_until"] <= p["iat"] + 86400) or now > p["valid_until"] or p["iat"] > now: return "REFUSED", "DIR-010"
    if case.get("held_seq") is not None and p["seq"] <= case["held_seq"]: return "REFUSED", "DIR-010"
    if p["environment"] != mode: return "REFUSED", "DIR-010"
    for n in p["nodes"]:
        for k in n["artefact_jwks"]["keys"]:
            if k["kid"].startswith("test-") != (p["environment"] == "test"): return "REFUSED", "DIR-011"
    return "ACCEPTED", None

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
    elif k == "role_call":
        rid, want = reference_role_call(case["nodes"], case["caller"], case["callee"], live_share=case.get("live_share", False))
        add(rid, case["outcome"] == want, f"{case['caller']} calling {case['callee']}: the implementation gave {case['outcome']}, the rule gives {want}")
    elif k == "role_claim":
        c = _node(case["nodes"], case["caller"]); rid, want = reference_role_call(case["nodes"], case["caller"], case["callee"], role=c["role"])   # the registry's role, not the claim
        add("ROL-009", case["outcome"] == want, f"{case['caller']} claims to be {case['claimed_role']} but the registry says {c['role']}: the implementation gave {case['outcome']}, the rule gives {want}")
    elif k == "role_fixed":
        n = _node(case["nodes"], case["node"]); want = "ROUTES" if n is not None and n["role"] == case["configured_role"] else "REFUSED"
        add("ROL-001", case["outcome"] == want, f"{case['node']} is set up as {case['configured_role']}: the implementation gave {case['outcome']}, the rule gives {want}")
    elif k == "cm_contract":
        want = reference_cm_contract(case)
        add("ROL-010", case["outcome"] == want, f"a {case['node_role']} node asked to {case['action']}: the implementation gave {case['outcome']}, the rule gives {want}")
    elif k == "registry_snapshot":
        want, rule = reference_snapshot(case)
        add(rule or "DIR-009", case["outcome"] == want and (want == "ACCEPTED" or case.get("refused_by") == rule), f"the verifier gave {case['outcome']}, the rule gives {want}" + (f" ({rule})" if rule else ""))
    else:
        raise ValueError(f"unknown kind {k}")
    return rows
