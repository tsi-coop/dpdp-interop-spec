#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verifier checks for extension packs. Each runs only when the bundle holds that pack's artefacts, so a Core-only bundle is
checked exactly as before. Called from verify.verify_bundle with a context; results name the pack's requirement ids."""

def check(b, cx, res):
    representation(b, cx, res)
    lifecycle(b, cx, res)
    rights(b, cx, res)
    sharing(b, cx, res)

def representation(b, cx, res):
    """representation/1: REP-001 to REP-004."""
    evs, wr, ts, SKEW = cx["evs"], cx["wr"], cx["ts"], cx["SKEW"]
    for i, ev in enumerate(evs, 1):
        ab = ((ev or {}).get("details") or {}).get("acted_by")
        if ab is None: continue
        errs = cx["schema_errors"]("acted-by", ab)
        res.add("REP-001", not errs, f"event[{i}] acted_by is a role and an opaque ref" + (f": {errs[0]}" if errs else ""))
        v = ab.get("verification") if isinstance(ab, dict) else None
        if isinstance(ab, dict) and ab.get("role") == "GUARDIAN":
            ok = bool(v) and ts(v["verified_at"]) <= ev["iat"] + SKEW if isinstance(v, dict) and "verified_at" in v else False
            res.add("REP-002", ok, f"event[{i}] guardian verification is present and not later than the event")
        elif isinstance(ab, dict):
            res.add("REP-002", v is None, f"event[{i}] a {ab.get('role')} carries no verification")
    wev = cx["wev"]
    if wr is not None and wev is not None and cx["via_portal"] and "acted_by" in wr:
        res.add("REP-003", (wev.get("details") or {}).get("acted_by") == wr["acted_by"], "CM-A copied the request's acted_by verbatim into the WITHDRAWN event")
    elif wr is not None and wev is not None and cx["via_portal"] and (wev.get("details") or {}).get("acted_by") is not None:
        res.add("REP-003", False, "the WITHDRAWN event records an acted_by the request did not carry")
    first = evs[0] if evs else None
    if first and first.get("type") == "GRANTED" and (first.get("details") or {}).get("acted_by", {}).get("role") == "GUARDIAN":
        res.add("REP-004", True, "a GRANTED event given on behalf of another carries GUARDIAN and its verification")


def verify_direct(b, h, res):
    """lawful-basis/1: a direct consent bundle (LBS-001 to LBS-003). No Consent Manager, no relay: the fiduciary signs everything."""
    jwks, ts, sha, SKEW, now, cj = b["jwks"], h["ts"], h["sha"], h["SKEW"], h["now"], h["check_jws"]
    art = cj(res, "direct consent", b["direct_consent_jws"], jwks, "dpdp-direct+jwt")
    if art is not None:
        errs = h["schema_errors"]("direct-consent-payload", art)
        res.add("LBS-001", not errs, "direct consent artefact schema (issuer_role DF, no handle, no consent_manager)" + (f": {errs[0]}" if errs else " ok"))
    evs, prev_jws, prev, terminal_ok = [], None, None, True
    for i, jws in enumerate(b.get("events", []), 1):
        ev = cj(res, f"event[{i}]", jws, jwks, "dpdp-event+jwt"); evs.append(ev)
        if ev is None: continue
        errs = h["schema_errors"]("consent-event", ev)
        res.add("EVT-001", not errs, f"event[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        res.add("EVT-001", ev.get("seq") == i and ev.get("prev_event_sha256") == (sha(prev_jws) if prev_jws else None), f"event[{i}] seq={ev.get('seq')} and prev hash chain")
        if art is not None:
            res.add("LBS-002", ev.get("artefact_id") == art["artefact_id"] and ev.get("pca_sha256") == sha(b["direct_consent_jws"]), f"event[{i}] binds to the direct consent artefact")
            res.add("LBS-002", ev.get("iss") == art["iss"], f"event[{i}] is signed by the artefact's issuer, the fiduciary")
        if prev is not None and prev["type"] in ("DENIED", "WITHDRAWN", "EXPIRED"):
            terminal_ok = False; res.add("STA-001", False, f"event[{i}] {ev['type']} follows terminal {prev['type']}")
        if prev is None and ev["type"] != "GRANTED": terminal_ok = False; res.add("STA-001", False, f"first event is {ev['type']}, expected GRANTED")
        prev_jws, prev = jws, ev
    if evs and terminal_ok: res.add("STA-001", True, "event sequence is a legal state path")
    if art is not None:   # SIG-004: nbf/iat now; exp at the last pre-expiry event for a terminal record (spec 4.3)
        t_exp = now
        if prev and prev["type"] in ("WITHDRAWN", "EXPIRED"):
            pre = [e for e in evs if e and e["type"] != "EXPIRED"]
            if pre: t_exp = min(now, pre[-1]["iat"])
        res.add("SIG-004", art["nbf"] <= now + SKEW and art["iat"] <= now + SKEW and t_exp - SKEW < art["exp"], f"direct consent within nbf/iat at {now} and exp at {t_exp}")
    prev_r, final = None, False
    for i, rj in enumerate(b.get("receipts", []), 1):
        rc = cj(res, f"receipt[{i}]", rj, jwks, "dpdp-receipt+jwt")
        if rc is None: continue
        errs = h["schema_errors"]("erasure-receipt", rc)
        res.add("RCP-001", not errs, f"receipt[{i}] schema" + (f": {errs[0]}" if errs else " ok"))
        res.add("RCP-003", rc.get("receipt_seq") == i and rc.get("prev_receipt_sha256") == (sha(prev_r) if prev_r else None) and not final, f"receipt[{i}] seq and prev hash, and not after a final receipt")
        final = final or rc.get("erasure_status") != "INCOMPLETE_PROCESSOR_UNCONFIRMED"; prev_r = rj
        last = b["events"][-1] if b.get("events") else None
        want = {"WITHDRAWAL": ("WITHDRAWN", "withdrawn_event_sha256"), "EXPIRY": ("EXPIRED", "expired_event_sha256")}.get(rc.get("trigger"))
        if want and prev:
            res.add("LBS-003", prev["type"] == want[0] and rc.get(want[1]) == sha(last), f"receipt[{i}] {rc['trigger']} binds to the fiduciary's own {want[0]} event")
        if art is not None:
            res.add("LBS-003", rc.get("artefact_id") == art["artefact_id"], f"receipt[{i}] names the direct consent artefact")
            if rc.get("trigger") == "EXPIRY" and "processing_stopped_at" in rc:
                res.add("EXP-002", ts(rc["processing_stopped_at"]) <= art["exp"] + SKEW, f"receipt[{i}] processing stopped by exp")
        for a in rc.get("processor_acks", []):
            if a.get("status") == "CONFIRMED" and a.get("ack_jws"):
                from_ = type(res)(); p = cj(from_, f"ack {a['processor_id']}", a["ack_jws"], jwks, "dpdp-ack+jwt")
                res.add("FAN-002", p is not None and not from_.failed_ids() and p.get("processor_id") == a["processor_id"], f"receipt[{i}] ack {a['processor_id']} signed")


def lifecycle(b, cx, res):
    """lifecycle/1: LCY-003 (UPDATED supersession), LCY-005 (purpose served), LCY-007 to LCY-009 (chain continuity and import attestation)."""
    from urllib.parse import urlparse
    evs, pca, ts, sha, SKEW = cx["evs"], cx["pca"], cx["ts"], cx["sha"], cx["SKEW"]
    for i, ev in enumerate(evs):
        if not ev: continue
        d = ev.get("details") or {}
        if ev["type"] == "UPDATED" and "superseded_by" in d:
            res.add("LCY-003", d["superseded_by"] != ev["artefact_id"] and i == len(evs) - 1, f"event[{i+1}] UPDATED names a different artefact and is the last event of the old chain")
        if ev["type"] == "TRANSFERRED":
            prev = evs[i - 1] if i else None
            res.add("LCY-007", prev is not None and prev.get("iss") == ev.get("iss"), f"event[{i+1}] TRANSFERRED is signed by the issuer of the chain so far")
            if i + 1 < len(evs) and evs[i + 1]:
                res.add("LCY-008", evs[i + 1].get("iss") == d.get("successor_iss"), f"event[{i+2}] after TRANSFERRED is issued by the named successor_iss")
    last_t = next((e for e in reversed(evs) if e and e["type"] == "TRANSFERRED"), None)
    ia = b.get("import_attestation_jws")
    if ia:
        sub = type(res)(); at = cx["cj"](sub, "import attestation", ia, cx["jwks"], "dpdp-import+jwt")
        res.add("LCY-009", at is not None and not sub.failed_ids(), "the import attestation is signed by a published key")
        if at is not None:
            errs = cx["schema_errors"]("import-attestation", at)
            res.add("LCY-009", not errs, "import attestation schema" + (f": {errs[0]}" if errs else " ok"))
            if not errs and last_t is not None and pca is not None:
                d = last_t["details"]
                res.add("LCY-009", at["successor_cm_id"] == d["successor_cm_id"] and pca["artefact_id"] in at["artefacts"] and urlparse(at["iss"]).hostname == urlparse(d["successor_iss"]).hostname,
                        "the attestation is the named successor's and covers this artefact")
    for i, rj in enumerate(cx["receipts"], 1):
        import json, base64
        rc = json.loads(base64.urlsafe_b64decode(rj.split(".")[1] + "=" * (-len(rj.split(".")[1]) % 4)))
        if rc.get("trigger") == "PURPOSE_SERVED" and pca is not None:
            have = {p["purpose_code"] for p in pca["purposes"]}
            res.add("LCY-005", set(rc.get("served_purposes", [])) <= have, f"receipt[{i}] serves only purposes of the artefact")


MOVES = {"RECEIVED": {"IN_PROGRESS", "COMPLETED", "REJECTED", "ESCALATED"}, "IN_PROGRESS": {"COMPLETED", "REJECTED", "ESCALATED"}, "ESCALATED": {"IN_PROGRESS", "COMPLETED", "REJECTED"}}

def rights_chain(records, jwks, cj, schema_errors, sha, res, label="rights", artefact_id=None):
    """RGT-001, RGT-002, RGT-007 over a list of rights-record JWS. Returns {record_id: [payloads]}."""
    groups, order = {}, {}
    for i, j in enumerate(records, 1):
        rec = cj(res, f"{label}[{i}]", j, jwks, "dpdp-rights+jwt")
        if rec is None: continue
        errs = schema_errors("rights-record", rec)
        res.add("RGT-001", not errs, f"{label}[{i}] is metadata only and well formed" + (f": {errs[0]}" if errs else ""))
        if errs: continue
        groups.setdefault(rec["record_id"], []).append((j, rec))
        if artefact_id is not None and "artefact_id" in rec: res.add("RGT-007", rec["artefact_id"] == artefact_id, f"{label}[{i}] names this bundle's artefact")
    for rid, items in groups.items():
        prev_j, prev = None, None
        for n, (j, rec) in enumerate(items, 1):
            ok = rec["seq"] == n and rec["prev_record_sha256"] == (sha(prev_j) if prev_j else None)
            ok = ok and (prev is None or (rec["received_at"] == prev["received_at"] and rec["status"] in MOVES.get(prev["status"], set())))
            res.add("RGT-002", ok, f"{rid[:12]} status {n} ({rec['status']}): seq, prev hash, a permitted move, same received_at")
            prev_j, prev = j, rec
    return {rid: [r for _, r in items] for rid, items in groups.items()}

def rights(b, cx, res):
    """rights-grievance/1: RGT-001, RGT-002, RGT-006, RGT-007."""
    recs = b.get("rights_records") or []
    pca = cx["pca"]
    groups = rights_chain(recs, b["jwks"], cx["cj"], cx["schema_errors"], cx["sha"], res, artefact_id=pca["artefact_id"] if pca else None) if recs else {}
    import json, base64
    for i, rj in enumerate(cx["receipts"], 1):
        rc = json.loads(base64.urlsafe_b64decode(rj.split(".")[1] + "=" * (-len(rj.split(".")[1]) % 4)))
        if rc.get("trigger") == "PRINCIPAL_ERASURE_REQUEST":
            chain = groups.get(rc.get("rights_record_id"), [])
            res.add("RGT-006", bool(chain) and chain[0]["type"] == "ERASURE" and chain[0].get("artefact_id") == rc["artefact_id"], f"receipt[{i}] answers an ERASURE rights record for its artefact")
            for k, rp in enumerate(rc.get("retained_for_purpose") or []):   # Act s.12(3): kept only for a purpose that stays in force
                purpose = next((x for x in (pca or {}).get("purposes", []) if x.get("purpose_code") == rp["purpose_code"]), None)
                live = bool(cx["evs"]) and (cx["evs"][-1] or {}).get("type") not in ("WITHDRAWN", "EXPIRED", "TRANSFERRED")
                ok = purpose is not None and bool(purpose.get("granted")) and rp["data_category"] in purpose.get("data_categories", []) and live
                res.add("RGT-006", ok, f"receipt[{i}] keeps {rp['data_category']} only for purpose {rp['purpose_code']}, which is granted, lists that category, and is still live")


def sharing(b, cx, res):
    """fiduciary-sharing/1: SHR-001, SHR-004, SHR-005."""
    import json, base64
    pca, evs, ts, SKEW = cx["pca"], cx["evs"], cx["ts"], cx["SKEW"]
    share = (pca or {}).get("share")
    if share is not None:
        res.add("SHR-001", share["source"]["fiduciary_id"] != pca["data_fiduciary"]["fiduciary_id"], "the source and the transferee are different fiduciaries")
        for i, rj in enumerate(cx["receipts"], 1):
            rc = json.loads(base64.urlsafe_b64decode(rj.split(".")[1] + "=" * (-len(rj.split(".")[1]) % 4)))
            res.add("SHR-004", rc.get("fiduciary_role") in ("SOURCE", "TRANSFEREE"), f"receipt[{i}] for a shared consent says whether the source or the transferee signed it")
    ended = next((e for e in evs if e and e["type"] in ("WITHDRAWN", "EXPIRED")), None)
    for i, j in enumerate(b.get("share_notices") or [], 1):
        sn = cx["cj"](res, f"share notice[{i}]", j, b["jwks"], "dpdp-share-notice+jwt")
        if sn is None: continue
        errs = cx["schema_errors"]("share-notice", sn)
        res.add("SHR-005", not errs, f"share notice[{i}] is metadata only and well formed" + (f": {errs[0]}" if errs else ""))
        if errs: continue
        if share is None or pca is None:
            res.add("SHR-001", False, f"share notice[{i}] belongs to a PCA that names no source"); continue
        granted = {c for p_ in pca["purposes"] if p_["granted"] for c in p_["data_categories"]}
        res.add("SHR-005", sn["artefact_id"] == pca["artefact_id"] and sn["source_fiduciary_id"] == share["source"]["fiduciary_id"] and sn["transferee_fiduciary_id"] == pca["data_fiduciary"]["fiduciary_id"],
                f"share notice[{i}] names this artefact, its source and its transferee")
        res.add("SHR-005", set(sn["data_categories"]) <= granted, f"share notice[{i}] shares only categories of purposes the principal granted")
        if ended is not None: res.add("SHR-004", ts(sn["shared_at"]) <= ended["iat"] + SKEW, f"share notice[{i}] is not dated after the event that ended the consent")
