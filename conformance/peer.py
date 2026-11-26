#!/usr/bin/env python3
"""Reference checks for rules about a *peer*, which cannot be seen in an artefact bundle.

A case is a JSON object with a "kind":
  cert_binding  SEC-006: {"san_uris": [...], "registry": [{cm_id, domain, status}], "artefact_iss": "https://..." (optional)}
  extension_use EXT-001/EXT-002: {"header": "name/1", "peer_extensions": [...] (sender view),
                "receiver_supports": [...], "receiver_outcome": "ACCEPTED"|"ERR_EXTENSION_UNSUPPORTED"|"SILENTLY_DROPPED" (receiver view)}
  version_use   EXT-004: {"peer_supported_spec_versions": ["1.0"], "field_introduced_in": "1.1"}
  notice        NTC-001 / NTC-002: {"request_notice": {notice_id, notice_sha256, document}, "pca_notice": {language, withdrawal_url, ...} (optional)}
  resolution    CON-005 / CON-002: {"op": "route"|"verify_keys", "registry": [...entries...], "cm_id": "...",
                "outcome": {"resolved_to": id} | {"keys_from": "cm"|"registry"} | {"error": "ERR_CM_NOT_REGISTERED"}}
                The case states what an implementation did; the check compares it with the reference algorithm below.
Each result names the requirement it exercises. Used by conformance/run.py; also importable.
"""
import hashlib
from urllib.parse import urlparse

CM_URN = "urn:dpdp:cm:"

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
        if "pca_notice" in case:
            pn = case["pca_notice"]
            add("NTC-002", pn.get("withdrawal_url") == doc.get("withdrawal_url") and pn.get("language") == doc.get("language") and pn.get("notice_sha256") == n.get("notice_sha256"),
                "the PCA copies language, withdrawal_url and the hash from the document verbatim")
    elif k == "resolution":
        want = reference_resolution(case["registry"], case["cm_id"], case["op"])
        add("CON-005" if case["op"] == "route" else "CON-002", case["outcome"] == want, f"{case['op']} {case['cm_id']}: implementation gave {case['outcome']}, the rule gives {want}")
    else:
        raise ValueError(f"unknown kind {k}")
    return rows
