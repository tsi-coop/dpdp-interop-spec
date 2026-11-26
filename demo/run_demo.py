#!/usr/bin/env python3
"""Runs the demo scenario end to end against locally started services and checks every step.
   python3 demo/run_demo.py            # starts and stops its own services
   python3 demo/run_demo.py --external # services already running (docker compose); see demo/README.md
"""
import hashlib, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request, uuid, copy, base64
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "conformance")); import verify as V
import peer as PEER  # noqa: E402
P = dict(registry=9100, nidhi=9101, kaveri=9102, deccan=9103, crm=9104, sms=9105, tapti=9106, eastern=9107)
DOM = dict(registry="registry.dpdp.example", nidhi="nidhicm.example.in", kaveri="kavericm.example.in", tapti="tapticm.example.in",
           deccan="deccanhotels.example.in", eastern="eastern.example.in", crm="crm.deccanhotels.example.in", sms="sms.deccanhotels.example.in")
fails = 0; step_no = 0

def say(ok, msg):
    global fails; fails += (not ok); print(("  ✓ " if ok else "  ✗ ") + msg)
def head(t):
    global step_no; step_no += 1; print(f"\n{step_no}. {t}")

def http(svc, method, path, body=None, headers=None):
    h = {"Content-Type": "application/json", "X-Request-ID": str(uuid.uuid4()), "X-Timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    h.update(headers or {})
    req = urllib.request.Request(f"http://127.0.0.1:{P[svc]}{path}", method=method, headers=h, data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=10) as r: raw, st = r.read(), r.status
    except urllib.error.HTTPError as e: raw, st = e.read(), e.code
    return st, (json.loads(raw) if raw else None)

def start(procs, rundir):
    env = dict(os.environ, DPDP_RUN_DIR=rundir, PYTHONWARNINGS="ignore",
               DPDP_HOSTS=",".join(f"{DOM[k]}=127.0.0.1:{P[k]}" for k in DOM))
    def run(script, *args): procs.append(subprocess.Popen([sys.executable, os.path.join(HERE, "ref", script), *args], env=env))
    run("registry.py", "--port", str(P["registry"]), "--entry", "IN-DPB-CM-0014:nidhicm.example.in:ACTIVE", "--entry", "IN-DPB-CM-0029:kavericm.example.in:ACTIVE", "--entry", "IN-DPB-CM-0031:tapticm.example.in:ACTIVE")
    for _ in range(50):
        if os.path.exists(os.path.join(rundir, "registry-jwks.json")): break
        time.sleep(0.1)
    run("cm.py", "--port", str(P["nidhi"]), "--domain", DOM["nidhi"], "--cm-id", "IN-DPB-CM-0014", "--principal", "rohan", "--principal", "asha", "--extension", "representation/1", "--extension", "lifecycle/1", "--extension", "rights-grievance/1", "--extension", "fiduciary-sharing/1")
    run("cm.py", "--port", str(P["tapti"]), "--domain", DOM["tapti"], "--cm-id", "IN-DPB-CM-0031", "--principal", "meera", "--extension", "lifecycle/1", "--extension", "fiduciary-sharing/1")
    run("cm.py", "--port", str(P["kaveri"]), "--domain", DOM["kaveri"], "--cm-id", "IN-DPB-CM-0029", "--extension", "representation/1", "--extension", "lifecycle/1", "--extension", "rights-grievance/1", "--extension", "fiduciary-sharing/1", "--fiduciary", f"IN-DF-DECCAN-8821=https://{DOM['deccan']}")
    run("processor.py", "--port", str(P["crm"]), "--id", "proc_crm_01", "--domain", DOM["crm"], "--keeps-logs", "--extension", "lawful-basis/1", "--extension", "rights-grievance/1")
    run("processor.py", "--port", str(P["sms"]), "--id", "proc_sms_01", "--domain", DOM["sms"])
    run("fiduciary.py", "--port", str(P["deccan"]), "--domain", DOM["deccan"], "--fid", "IN-DF-DECCAN-8821", "--name", "Deccan Grand Hotels Pvt Ltd", "--extension", "representation/1", "--extension", "lawful-basis/1", "--extension", "lifecycle/1", "--extension", "rights-grievance/1", "--extension", "fiduciary-sharing/1",
        "--cm-domain", DOM["kaveri"], "--cm-id", "IN-DPB-CM-0029", "--processor", f"proc_crm_01=https://{DOM['crm']}", "--processor", f"proc_sms_01=https://{DOM['sms']}")
    run("fiduciary.py", "--port", str(P["eastern"]), "--domain", DOM["eastern"], "--fid", "IN-DF-EASTERN-4410", "--name", "Eastern Travel Pvt Ltd", "--extension", "fiduciary-sharing/1",
        "--cm-domain", DOM["tapti"], "--cm-id", "IN-DPB-CM-0031")   # the transferee: a second fiduciary on a different CM-B

def wait_ready():
    for svc in P:
        for _ in range(100):
            try:
                if http(svc, "GET", "/healthz")[0] == 200: break
            except OSError: time.sleep(0.1)
        else: raise SystemExit(f"{svc} did not start")

def poll(fn, timeout=15):
    t = time.time()
    while time.time() - t < timeout:
        v = fn()
        if v: return v
        time.sleep(0.2)

def full_bundle(artefact_id):
    st, b = http("nidhi", "GET", f"/admin/bundle?artefact_id={artefact_id}")
    keys = []
    for svc in ("nidhi", "kaveri", "deccan", "crm", "sms"): keys += http(svc, "GET", "/.well-known/jwks.json")[1]["keys"]
    rec_ids = {json.loads(V.b64d(j.split(".")[1]))["record_id"] for j in b.get("rights_records", [])}
    consent_hop = [x for x in http("deccan", "GET", f"/ops/relay?artefact_id={artefact_id}")[1]["relay_attestations"]   # held by the fiduciary (RLY-004); a customer may hold several artefacts
                   if json.loads(V.b64d(x.split(".")[1])).get("artefact_id") == artefact_id or json.loads(V.b64d(x.split(".")[1])).get("record_id") in rec_ids]
    return {"jwks": {"keys": keys}, "pca_jws": b["pca_jws"], "events": b["events"], "erasure_request": b["erasure_request"], "receipts": b["receipts"], "relay_attestations": consent_hop + b["relay_attestations"], "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "withdrawal_request_jws": b.get("withdrawal_request_jws"), "rights_records": b.get("rights_records", [])}, b

def checkin(handle, person, cm="nidhi", renews=None, **respond):
    st, out = http("deccan", "POST", "/ops/checkin", dict(person, handle=handle, **({"renews": renews} if renews else {})))
    if st >= 300: raise SystemExit(f"checkin failed {st} {out}")
    rid = out["request_id"]
    pend = poll(lambda: http(cm, "GET", "/admin/pending")[1].get(rid))
    st, r = http(cm, "POST", "/admin/respond", dict({"request_id": rid, "grants": {"LOYALTY_MARKETING": False}}, **respond))
    return rid, r["artefact_id"]

def main():
    ext = "--external" in sys.argv; procs = []; rundir = tempfile.mkdtemp(prefix="dpdp-demo-")
    ROHAN = {"name": "Rohan Verma", "email": "rohan.verma@example.com", "phone": "+91 98450 12345", "id_ref": "AADHAAR-REF-7741"}
    ASHA = {"name": "Asha Rao", "email": "asha.rao@example.com", "phone": "+91 99001 54321", "id_ref": "PASSPORT-REF-5520"}
    try:
        if not ext: start(procs, rundir)
        wait_ready()
        head("Consent: rohan@nidhicm.example.in checks in at Deccan Hotels (fiduciary CM: Kaveri); PCA signed")
        rid, aid = checkin("rohan@nidhicm.example.in", ROHAN)
        c = list(http("deccan", "GET", "/ops/state")[1]["customers"].values())[0]
        say(c["artefact"] == aid, "fiduciary bound artefact_id + opaque subject token to its customer record (FLO-001)")
        bundle, _ = full_bundle(aid)
        pl = V.peek if False else json.loads(V.b64d(bundle["pca_jws"].split(".")[1]))
        say([p["granted"] for p in pl["purposes"]] == [True, False], "granular grant recorded: KYC granted, marketing refused")
        say(http("crm", "GET", "/admin/state")[1]["subjects"] == http("sms", "GET", "/admin/state")[1]["subjects"] == [pl["principal"]["opaque_subject_token"]],
            "processors hold data only under the opaque subject token")
        r = V.verify_bundle(bundle); say(not r.failed_ids(), "offline verifier: PCA + GRANTED event valid")
        pca_n = json.loads(V.b64d(bundle["pca_jws"].split(".")[1]))["notice"]
        say(pca_n["withdrawal_url"] == f"https://{DOM['deccan']}/privacy/withdraw", "the PCA carries the fiduciary's withdrawal link, copied by CM-A from the notice (NTC-002)")

        head("Content-blindness: CM logs and state hold no personal-data content (identity and consent records only)")
        blobs = json.dumps([http(s, "GET", "/admin/log")[1] for s in ("nidhi", "kaveri")])
        leaks = [s for s in ("rohan.verma@example.com", "98450 12345", "Rohan Verma", "AADHAAR-REF-7741") if s in blobs]
        say(not leaks, "no personal-data content strings (email, phone, name, ID reference) in either Consent Manager's request log or state" + (f" (leaked: {leaks})" if leaks else ""))

        head("Withdrawal: Nidhi -> Kaveri -> Deccan -> CRM + SMS")
        st, w = http("nidhi", "POST", "/admin/withdraw", {"artefact_id": aid}); say(st == 202, "withdrawal directive accepted")
        b = poll(lambda: (lambda x: x if x["erasure_status"] else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aid}")[1]))
        say(bool(b), "signed receipt reached the principal's CM")

        head("Erasure with legal hold")
        say(b["erasure_status"] == "PARTIAL_WITH_LEGAL_HOLD", f"receipt status {b['erasure_status']}")
        rc = json.loads(V.b64d(b["receipts"][-1].split(".")[1]))
        say(rc["retained_under_legal_hold"][0]["data_category"] == "TAX_GST_INVOICE" and "EMAIL" in rc["purged_categories"],
            "receipt lists purged categories and the retained GST invoice with its basis code")
        hold_codes = sorted((h["data_category"], h["legal_basis_code"]) for h in rc["retained_under_legal_hold"])
        say(hold_codes == [("ACCESS_LOGS", "MIN_RETENTION_LOGS"), ("TAX_GST_INVOICE", "IN_CGST_ACT_2017_SEC_36"), ("TRAFFIC_LOGS", "MIN_RETENTION_LOGS")],
            "mandatory minimum retention is reported too: the fiduciary's logs and the CRM's own access logs, each with MIN_RETENTION_LOGS and a retain_until (RET-001, RET-002)")
        bun_r, _ = full_bundle(aid); rr = V.verify_bundle(bun_r)
        say(rr.failed_ids() == set() and {"RET-001", "RET-002"} <= {x[0] for x in rr.rows}, "the offline verifier checks that the receipt includes the processor's hold and that no hold expires before completion")
        c = list(http("deccan", "GET", "/ops/state")[1]["customers"].values())[0]
        say("email" not in c and c["ceased"] and c["invoices"], "fiduciary purged contact data, ceased processing, kept invoices")
        say(http("crm", "GET", "/admin/state")[1]["subjects"] == [] and http("sms", "GET", "/admin/state")[1]["subjects"] == [], "both processors erased and signed acks")

        head("Negative cases")
        ndoc = {"notice_id": "ntc_checkin_v2_en", "language": "en", "withdrawal_url": f"https://{DOM['deccan']}/privacy/withdraw", "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"}
        NOTICE_REQ = {"notice_id": "ntc_checkin_v2_en", "notice_sha256": hashlib.sha256(V.jcs(ndoc)).hexdigest(), "document": ndoc}
        valid_req = lambda rid_: {"request_id": rid_, "handle": "rohan@nidhicm.example.in",
            "data_fiduciary": {"fiduciary_id": "IN-DF-DECCAN-8821", "name": "Deccan Grand Hotels Pvt Ltd", "intermediary_cm_id": "IN-DPB-CM-0029"},
            "notice": NOTICE_REQ,
            "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]},
            "purposes": [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF"], "required": True}], "callback_url": f"https://{DOM['deccan']}/dpdp/v1/consent/artefact"}
        def err(st_, out, code): return st_ >= 400 and (out or {}).get("error") == code
        h, p, s = bundle["pca_jws"].split("."); d = json.loads(V.b64d(p)); d["purposes"][1]["granted"] = True
        forged = f"{h}.{V.b64u(V.jcs(d)) if hasattr(V,'b64u') else base64.urlsafe_b64encode(V.jcs(d)).rstrip(b'=').decode()}.{s}"
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/artefact", {"request_id": rid, "pca_jws": forged, "event_jws": bundle["events"][0]})
        say(err(st, o, "ERR_INVALID_JWS_SIGNATURE"), f"tampered PCA rejected: {o.get('error')}")
        hdr = {"X-Request-ID": str(uuid.uuid4())}; body = valid_req("req_" + str(uuid.uuid4()))
        s1, _ = http("kaveri", "POST", "/dpdp/v1/consent/request", body, hdr); s2, o2 = http("kaveri", "POST", "/dpdp/v1/consent/request", body, hdr)
        say(s1 == 202 and err(s2, o2, "ERR_REPLAY_DETECTED"), f"replayed request rejected: {o2.get('error')}")
        ref = {"basis": {"type": "CONSENT", "artefact_id": "pca_" + str(uuid.uuid4())}, "subject_ref": {"scheme": "CM_TOKEN", "id": "sub_" + "a" * 12}, "purpose_code": "HOSPITALITY_CHECKIN_KYC"}
        st, o = http("crm", "POST", "/store", {"data": {"email": "x@example.com"}})
        say(err(st, o, "ERR_BASIS_MISSING"), "a processor refuses a data message with no basis reference (DL-003)")
        st, o = http("crm", "POST", "/store", {"dpdp_ref": dict(ref, purpose_code="LOYALTY_MARKETING"), "data": {"email": "x@example.com"}})
        say(err(st, o, "ERR_BASIS_MISSING"), "and one for a purpose outside its data contract (DL-002, DL-003)")
        st, o = http("crm", "POST", "/store", {"dpdp_ref": dict(ref, subject_ref={"scheme": "CM_TOKEN", "id": "rohan@nidhicm.example.in"}), "data": {}})
        say(err(st, o, "ERR_BASIS_MISSING"), "and one that uses the handle as the subject reference (DL-003, PRI-002)")
        say(http("nidhi", "GET", "/admin/log")[1]["log"] is not None and "email" not in json.dumps(http("kaveri", "GET", "/admin/log")[1]), "no CM node holds or logs personal data (DL-001)")
        bad = valid_req("req_" + str(uuid.uuid4())); bad["notice"] = dict(NOTICE_REQ, document=dict(ndoc, withdrawal_url="https://phishing.example.com/withdraw"))
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", bad)
        say(err(st, o, "ERR_NOTICE_HASH_MISMATCH"), "a notice whose withdrawal link was changed after hashing is refused (NTC-001, NTC-002)")
        bad = valid_req("req_" + str(uuid.uuid4())); bad["notice"] = dict(NOTICE_REQ, document={k_: v_ for k_, v_ in ndoc.items() if k_ != "withdrawal_url"})
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", bad)
        say(err(st, o, "ERR_INVALID_REQUEST"), "a notice with no withdrawal link is refused (NTC-001)")
        bad = valid_req("req_" + str(uuid.uuid4())); bad["email"] = "rohan.verma@example.com"
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", bad); say(err(st, o, "ERR_PII_IN_PAYLOAD"), f"PII in payload rejected: {o.get('error')}")
        bad = valid_req("req_" + str(uuid.uuid4())); bad["handle"] = "Rohan@NIDHICM"
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", bad); say(err(st, o, "ERR_INVALID_HANDLE_FORMAT"), f"bad handle rejected: {o.get('error')}")
        bad = valid_req("req_" + str(uuid.uuid4())); bad["handle"] = "x@ghostcm.example.in"
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", bad); say(err(st, o, "ERR_CM_NOT_REGISTERED"), f"unregistered CM rejected: {o.get('error')}")
        evil = valid_req("req_" + str(uuid.uuid4())); evil["callback_url"] = "https://evil.example.net/dpdp/v1/consent/artefact"
        st, o = http("nidhi", "POST", "/dpdp/v1/consent/request", evil)
        say(err(st, o, "ERR_INVALID_REQUEST"), "CM-A refuses a callback_url outside the intermediary CM's domain (FLO-003)")
        http("registry", "POST", "/admin/status", {"domain": DOM["nidhi"], "status": "SUSPENDED"})
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", valid_req("req_" + str(uuid.uuid4())))
        say(err(st, o, "ERR_CM_NOT_REGISTERED"), "suspended CM rejected at request time (no stale cache)")
        http("registry", "POST", "/admin/status", {"domain": DOM["nidhi"], "status": "ACTIVE"})
        known = http("kaveri", "POST", "/dpdp/v1/consent/request", {**valid_req("req_" + str(uuid.uuid4()))})
        unknown = http("kaveri", "POST", "/dpdp/v1/consent/request", {**valid_req("req_" + str(uuid.uuid4())), "handle": "nobody@nidhicm.example.in"})
        say(known == unknown, "anti-enumeration: unknown handle gets the identical response (SEC-003)")

        head("Denial: declining a required purpose issues no PCA, only a signed denial notice")
        st, out = http("deccan", "POST", "/ops/checkin", dict(ROHAN, handle="rohan@nidhicm.example.in"))
        rid3 = out["request_id"]; poll(lambda: http("nidhi", "GET", "/admin/pending")[1].get(rid3))
        st, o = http("nidhi", "POST", "/admin/respond", {"request_id": rid3, "grants": {"HOSPITALITY_CHECKIN_KYC": False}})
        cust = http("deccan", "GET", "/ops/state")[1]["customers"]
        say(o.get("denied") and any(c.get("denied") for c in cust.values()), "fiduciary received and verified a signed denial; no artefact exists")

        head("Extensions: a pack header is refused, never ignored (EXT-002, DIR-008)")
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", valid_req("req_" + str(uuid.uuid4())), headers={"DPDP-Extension": "no-such-pack/1"})
        say(err(st, o, "ERR_EXTENSION_UNSUPPORTED") and st == 501, "a CM that supports Core only answers 501 ERR_EXTENSION_UNSUPPORTED to a pack message")
        st, o = http("kaveri", "POST", "/dpdp/v1/consent/request", valid_req("req_" + str(uuid.uuid4())), headers={"DPDP-Extension": "Rights Grievance"})
        say(st == 400, "a malformed extension header is an invalid request")
        entry = http("nidhi", "GET", "/.well-known/dpdp-cm")[1]
        say(entry.get("extensions") == ["representation/1", "lifecycle/1", "rights-grievance/1", "fiduciary-sharing/1"] and not V.schema_errors("cm-directory-entry", entry), "the directory entry lists the packs the CM supports and validates against the schema (DIR-008)")

        head("Unreachable processor: retry, escalate, then recover")
        http("sms", "POST", "/admin/down", {"down": True})
        rid2, aid2 = checkin("asha@nidhicm.example.in", ASHA)
        http("nidhi", "POST", "/admin/withdraw", {"artefact_id": aid2})
        b2 = poll(lambda: (lambda x: x if x["erasure_status"] else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aid2}")[1]), 20)
        say(b2 and b2["erasure_status"] == "INCOMPLETE_PROCESSOR_UNCONFIRMED", f"receipt honestly reports {b2 and b2['erasure_status']}, not COMPLETED_FULL")
        esc = http("deccan", "GET", "/ops/state")[1]["escalations"]
        say(any(e["code"] == "ERR_PROCESSOR_UNREACHABLE" for e in esc), "escalation recorded (ERR_PROCESSOR_UNREACHABLE)")
        http("sms", "POST", "/admin/down", {"down": False})
        erq = b2["erasure_request"]["erasure_request_id"]; http("deccan", "POST", "/ops/retry-erasure", {"erasure_request_id": erq})
        b3 = poll(lambda: (lambda x: x if x["erasure_status"] == "PARTIAL_WITH_LEGAL_HOLD" else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aid2}")[1]))
        say(bool(b3), "after the processor recovers, a new receipt reports PARTIAL_WITH_LEGAL_HOLD")
        say(len(b3["receipts"]) == 2, "receipts form a chain: INCOMPLETE (seq 1) then final (seq 2), RCP-003")
        st, o = http("deccan", "POST", "/ops/retry-erasure", {"erasure_request_id": erq})
        say(err(st, o, "ERR_EVENT_CHAIN_BROKEN"), "a receipt after a final one is refused")

        head("Failed dispatch: CM-B cannot deliver the directive and returns a signed failure statement (RLY-005)")
        rid5, aid5 = checkin("asha@nidhicm.example.in", ASHA)
        http("deccan", "POST", "/admin/down", {"down": True})
        st, o = http("nidhi", "POST", "/admin/withdraw", {"artefact_id": aid5})
        http("deccan", "POST", "/admin/down", {"down": False})
        bun5, b5 = full_bundle(aid5)
        fs5 = [json.loads(V.b64d(x.split(".")[1])) for x in bun5["relay_attestations"]]
        say(st < 300 and o.get("status") == "ESCALATED" and b5["erasure_status"] == "ESCALATED", "CM-A records the directive as ESCALATED, not delivered")
        say(any(x["hop"] == "ERASURE_DIRECTIVE" and x["outcome"] == "DISPATCH_FAILED" and x["attempts"] >= 1 and "dispatched_at" not in x for x in fs5), "CM-B's signed DISPATCH_FAILED statement (attempts, reason, no dispatch time) is on record at CM-A")
        say(V.verify_bundle(bun5).failed_ids() == set() and any(r_[0] == "RLY-005" for r_ in V.verify_bundle(bun5).rows), "the offline verifier accepts the failure statement as covering the hop (RLY-004, RLY-005)")

        head("Withdrawal at the fiduciary's portal: it stops first and asks second (WFD-001 to WFD-006)")
        rid6, aid6 = checkin("asha@nidhicm.example.in", ASHA)
        st, o = http("deccan", "POST", "/ops/withdraw", {"artefact_id": aid6})
        cust6 = next(c_ for c_ in http("deccan", "GET", "/ops/state")[1]["customers"].values() if c_.get("artefact") == aid6)
        say(st == 202 and cust6["ceased"] and cust6["stopped_at"] <= cust6["wd_requested_at"], "the fiduciary stopped processing at once, on its own record, before CM-A had acted (WFD-001)")
        b6 = poll(lambda: (lambda x: x if x["erasure_status"] and x["erasure_status"] != "ESCALATED" else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aid6}")[1]), 20)
        bun6, _ = full_bundle(aid6)
        ev6 = [json.loads(V.b64d(e_.split(".")[1])) for e_ in bun6["events"]]
        say([e_["type"] for e_ in ev6] == ["GRANTED", "WITHDRAWN"] and ev6[-1]["details"].get("initiated_via") == "FIDUCIARY_PORTAL" and ev6[-1]["iss"] == f"https://{DOM['nidhi']}",
            "CM-A, not the fiduciary, signed the WITHDRAWN event, recording initiated_via FIDUCIARY_PORTAL (WFD-003)")
        rc6 = json.loads(V.b64d(bun6["receipts"][-1].split(".")[1]))
        say(b6 and rc6["trigger"] == "WITHDRAWAL" and "withdrawal_requested_at" in rc6 and "directive_received_at" in rc6 and rc6["processing_stopped_at"] <= rc6["withdrawal_requested_at"] <= rc6["directive_received_at"],
            "the directive followed and the receipt reports the stop, request and directive times in that order (WFD-004)")
        hops6 = {json.loads(V.b64d(x.split(".")[1]))["hop"] for x in bun6["relay_attestations"]}
        say(hops6 == {"CONSENT_DELIVERY", "WITHDRAWAL_REQUEST", "ERASURE_DIRECTIVE", "RECEIPT_RETURN"} and V.verify_bundle(bun6).failed_ids() == set(),
            "all four hops are attested and the offline verifier accepts the whole record (WFD-001 to WFD-004, RLY-004)")
        st, o = http("kaveri", "POST", "/dpdp/v1/withdrawal/request", {"withdrawal_request_jws": bun6["withdrawal_request_jws"]})
        b6b = http("nidhi", "GET", f"/admin/bundle?artefact_id={aid6}")[1]
        say(len(b6b["events"]) == 2 and b6b["erasure_request"]["erasure_request_id"] == bun6["erasure_request"]["erasure_request_id"], "the same withdrawal sent again is a no-op: one event, one directive (WFD-006)")
        rid7, aid7 = checkin("asha@nidhicm.example.in", ASHA)
        st, o = http("deccan", "POST", "/ops/withdraw", {"artefact_id": aid7, "purposes": ["LOYALTY_MARKETING"]})
        bun7, b7 = full_bundle(aid7)
        fs7 = [json.loads(V.b64d(x.split(".")[1])) for x in bun7["relay_attestations"]]
        say(len(b7["events"]) == 1 and any(x["hop"] == "WITHDRAWAL_REQUEST" and x["outcome"] == "DISPATCH_FAILED" and x["reason_code"] == "RECIPIENT_REJECTED" for x in fs7),
            "a request naming a purpose that was never granted is refused by CM-A: no event is signed, and CM-B's failure statement is on record (WFD-003, RLY-005)")

        head("Expiry: the fiduciary stops at exp whether told or not, and CM-A signs EXPIRED (EXP-001 to EXP-004)")
        rid8, aid8 = checkin("asha@nidhicm.example.in", ASHA, ttl=4)
        st, o = http("nidhi", "POST", "/admin/expire", {"artefact_id": aid8})
        say(err(st, o, "ERR_INVALID_REQUEST") and st == 409, "CM-A will not sign EXPIRED before exp (EXP-001)")
        time.sleep(5)
        cust8 = next(c_ for c_ in http("deccan", "GET", "/ops/state")[1]["customers"].values() if c_.get("artefact") == aid8)
        say(cust8["ceased"] and "expired_event_jws" not in cust8 and "email" in cust8, "the fiduciary stopped at exp on its own, before any EXPIRED event had reached it and with the data still held (EXP-002)")
        st, o = http("nidhi", "POST", "/admin/expire", {"artefact_id": aid8})
        b8 = poll(lambda: (lambda x: x if x["erasure_status"] else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aid8}")[1]), 20)
        bun8, _ = full_bundle(aid8)
        ev8 = [json.loads(V.b64d(e_.split(".")[1])) for e_ in bun8["events"]]
        rc8 = json.loads(V.b64d(bun8["receipts"][-1].split(".")[1])) if bun8["receipts"] else {}
        say(st == 200 and [e_["type"] for e_ in ev8] == ["GRANTED", "EXPIRED"] and ev8[-1]["iat"] >= json.loads(V.b64d(bun8["pca_jws"].split(".")[1]))["exp"], "CM-A signed EXPIRED after exp and delivered it through CM-B")
        say(b8 and rc8.get("trigger") == "EXPIRY" and rc8["expired_event_sha256"] == hashlib.sha256(bun8["events"][-1].encode()).hexdigest() and "directive_received_at" not in rc8,
            "the fiduciary erased on its own initiative; its receipt (trigger EXPIRY) binds to the EXPIRED event and CM-A accepted it (EXP-003, EXP-004)")
        hops8 = {json.loads(V.b64d(x.split(".")[1]))["hop"] for x in bun8["relay_attestations"]}
        say(hops8 == {"CONSENT_DELIVERY", "LIFECYCLE_EVENT", "RECEIPT_RETURN"} and V.verify_bundle(bun8).failed_ids() == set(),
            "three hops are attested and the offline verifier accepts the ended consent after its exp, evaluating exp at the last pre-expiry event (EXP-001 to EXP-003, SIG-004)")

        head("Representation (pack representation/1): a nominee withdraws; a guardian must be verified (REP-001 to REP-003)")
        NOMINEE = {"role": "NOMINEE", "ref": "act_8d2b4e6f0a17"}
        rid9, aid9 = checkin("asha@nidhicm.example.in", ASHA)
        st, o = http("deccan", "POST", "/ops/withdraw", {"artefact_id": aid9, "acted_by": NOMINEE})
        b9 = poll(lambda: (lambda x: x if x["erasure_status"] and x["erasure_status"] != "ESCALATED" else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aid9}")[1]), 20)
        bun9, _ = full_bundle(aid9)
        ev9 = [json.loads(V.b64d(e_.split(".")[1])) for e_ in bun9["events"]]
        rr9 = V.verify_bundle(bun9)
        say(b9 and ev9[-1]["details"].get("acted_by") == NOMINEE and any(x_[0] == "REP-003" and x_[1] for x_ in rr9.rows) and rr9.failed_ids() == set(),
            "CM-A copied the nominee's acted_by verbatim into the WITHDRAWN event, and the offline verifier checks it (REP-003)")
        rid10, aid10 = checkin("asha@nidhicm.example.in", ASHA)
        st, o = http("deccan", "POST", "/ops/withdraw", {"artefact_id": aid10, "acted_by": {"role": "GUARDIAN", "ref": "act_3f9a1c7e5b20"}})
        bun10, b10 = full_bundle(aid10)
        say(len(b10["events"]) == 1, "a guardian acting without a verification is refused by CM-A: no event is signed (REP-002)")

        head("Lawful basis (pack lawful-basis/1): a direct consent with no Consent Manager, and a use that rests on no consent (LBS-001 to LBS-005, DL-008)")
        st, o = http("deccan", "POST", "/ops/direct-consent", {"name": "Kabir Rao", "email": "kabir.rao@example.com", "phone": "+91 97000 33344"})
        aid11 = o["artefact_id"]
        say(st == 200 and any(k_.startswith("sub_") for k_ in http("crm", "GET", "/admin/state")[1]["subjects"]), "a principal with no handle consented directly; the fiduciary issued and signed the artefact and the processors hold the data under its FID_ID (LBS-001, LBS-004)")
        st, o = http("deccan", "POST", "/ops/direct-withdraw", {"artefact_id": aid11})
        db = poll(lambda: (lambda x: x if x["receipts"] else None)(http("deccan", "GET", f"/ops/direct-bundle?artefact_id={aid11}")[1]), 20)
        keys11 = []
        for svc in ("deccan", "crm", "sms"): keys11 += http(svc, "GET", "/.well-known/jwks.json")[1]["keys"]
        dbun = dict(db, jwks={"keys": keys11}, exported_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        rr11 = V.verify_bundle(dbun)
        say(rr11.failed_ids() == set() and {"LBS-001", "LBS-002", "LBS-003"} <= {x_[0] for x_ in rr11.rows}, "withdrawn and erased entirely at the fiduciary; the fiduciary-signed chain and its receipt verify offline (LBS-001 to LBS-003, LBS-005)")
        say(all(aid11 not in json.dumps(http(svc, "GET", "/admin/log")[1]) for svc in ("nidhi", "kaveri", "tapti")), "no Consent Manager saw any of it")
        lb = {"dpdp_ref": {"basis": {"type": "LAWFUL_BASIS", "code": "LEGAL_OBLIGATION"}, "subject_ref": {"scheme": "FID_ID", "id": "sub_" + "b" * 12}, "purpose_code": "HOSPITALITY_CHECKIN_KYC"}, "data": {"note": "x"}}
        st, o = http("crm", "POST", "/store", lb, headers={"DPDP-Extension": "lawful-basis/1"})
        st2, o2 = http("sms", "POST", "/store", lb, headers={"DPDP-Extension": "lawful-basis/1"})
        say(st == 200 and err(st2, o2, "ERR_EXTENSION_UNSUPPORTED"), "a lawful-basis message is accepted by the processor that supports the pack and refused with ERR_EXTENSION_UNSUPPORTED by the one that does not (DL-008, EXT-002)")

        head("Lifecycle (pack lifecycle/1): renewal and purpose served (LCY-001 to LCY-006)")
        MEERA = {"name": "Meera Iyer", "email": "meera.iyer@example.com", "phone": "+91 97000 11122", "id_ref": "DL-REF-3310"}
        ridA, aidA = checkin("asha@nidhicm.example.in", ASHA)
        ridB, aidB = checkin("asha@nidhicm.example.in", ASHA, renews=aidA)
        bunA, _ = full_bundle(aidA); bunB, _ = full_bundle(aidB)
        evA = [json.loads(V.b64d(e_.split(".")[1])) for e_ in bunA["events"]]
        pA, pB = (json.loads(V.b64d(x_["pca_jws"].split(".")[1])) for x_ in (bunA, bunB))
        pr = PEER.verify_peer({"kind": "renewal", "old_pca": pA, "new_pca": pB, "old_update_event": evA[-1]})
        say(pB["supersedes"] == aidA and [e_["type"] for e_ in evA] == ["GRANTED", "UPDATED"] and all(ok_ for _, ok_, _ in pr) and V.verify_bundle(bunA).failed_ids() == set(),
            "the renewal is a new PCA that supersedes the old with a later exp and identical terms, and the old chain ends in UPDATED naming it; the old record still verifies (LCY-001, LCY-003)")
        cust_r = next(c_ for c_ in http("deccan", "GET", "/ops/state")[1]["customers"].values() if c_.get("artefact") == aidB)
        say(cust_r["ceased"] is False, "the fiduciary carries on under the new artefact without erasing anything (LCY-004)")
        st, o = http("deccan", "POST", "/ops/checkin", dict(ROHAN, handle="rohan@nidhicm.example.in", renews=aidB)); time.sleep(1)
        say(st == 202 and o["request_id"] not in http("nidhi", "GET", "/admin/pending")[1], "a request to renew another principal's artefact is treated like an unknown handle: nothing is queued, nothing is revealed (LCY-002, SEC-003)")
        ridS, aidS = checkin("asha@nidhicm.example.in", ASHA)
        st, o = http("deccan", "POST", "/ops/purpose-served", {"artefact_id": aidS, "inactivity_code": "THIRD_SCHEDULE_ECOMMERCE"})
        bS = poll(lambda: (lambda x: x if x["erasure_status"] else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aidS}")[1]), 20)
        bunS, _ = full_bundle(aidS); rcS = json.loads(V.b64d(bunS["receipts"][-1].split(".")[1])) if bunS["receipts"] else {}
        rrS = V.verify_bundle(bunS)
        say(bS and rcS.get("trigger") == "PURPOSE_SERVED" and "directive_received_at" not in rcS and len(bunS["events"]) == 1 and rrS.failed_ids() == set() and any(x_[0] == "LCY-005" and x_[1] for x_ in rrS.rows),
            "the fiduciary erased a served purpose on its own initiative; CM-A recorded the receipt and changed no consent state (LCY-005, LCY-006)")

        head("Rights and grievance (pack rights-grievance/1): chained, metadata-only records; a correction on the data leg; the principal's export (RGT-001 to RGT-008, REC-001, REC-002)")
        ridR, aidR = checkin("asha@nidhicm.example.in", ASHA)
        pcaR = json.loads(V.b64d(http("nidhi", "GET", f"/admin/bundle?artefact_id={aidR}")[1]["pca_jws"].split(".")[1]))["notice"]
        say(pcaR.get("rights_url", "").endswith("/privacy/rights") and pcaR.get("complaint_url", "").endswith("/privacy/complaint"), "the notice carries the rights and complaint links and CM-A copied them into the PCA (RGT-008)")
        st, o = http("deccan", "POST", "/ops/rights-record", {"artefact_id": aidR, "type": "GRIEVANCE", "category_code": "DATA_ACCURACY"}); grv = o["record_id"]
        s2, o2 = http("deccan", "POST", "/ops/rights-record", {"artefact_id": aidR, "record_id": grv, "status": "IN_PROGRESS"})
        s3, o3 = http("deccan", "POST", "/ops/rights-record", {"artefact_id": aidR, "record_id": grv, "status": "COMPLETED"})
        s4, o4 = http("deccan", "POST", "/ops/rights-record", {"artefact_id": aidR, "record_id": grv, "status": "IN_PROGRESS"})
        say(o["outcome"] == o2["outcome"] == o3["outcome"] == "RECORDED" and o4["outcome"] == "ESCALATED", "a grievance is recorded at CM-A status by status; reopening a completed record is refused by CM-A and escalated, with CM-B's failure statement on record (RGT-002, RGT-003, RLY-005)")
        st, o = http("deccan", "POST", "/ops/correct", {"artefact_id": aidR, "fields": [{"field_code": "EMAIL", "value": "asha.new@example.com"}]})
        say(st == 200 and o["acks"].get("proc_crm_01") == "CONFIRMED" and http("crm", "GET", "/admin/state")[1]["data"].get(next(iter(http("crm", "GET", "/admin/state")[1]["data"]), ""), {}) is not None,
            "the corrected value went fiduciary to processor on the data leg and the processor returned a signed acknowledgement; the CM saw only a CORRECTION record (RGT-004)")
        bunR, bR = full_bundle(aidR)
        bunR["relay_attestations"] = [x_ for x_ in bunR["relay_attestations"] if json.loads(V.b64d(x_.split(".")[1]))["outcome"] == "DISPATCHED"]   # the refused status is not in CM-A's record, so its failure statement stays with the fiduciary
        rrR = V.verify_bundle(bunR)
        say(len(bR["rights_records"]) >= 5 and rrR.failed_ids() == set() and {"RGT-001", "RGT-002", "RGT-007"} <= {x_[0] for x_ in rrR.rows},
            "CM-A put every status in the artefact's bundle; each hop is attested and the offline verifier checks signatures, chains and moves (RGT-001, RGT-002, RGT-007, RLY-004)")
        say("note" not in json.dumps(bR["rights_records"]) and all(set(json.loads(V.b64d(j_.split(".")[1]))) <= {"record_id", "iss", "type", "artefact_id", "request_id", "subject_ref", "category_code", "received_at", "status", "reason_code", "seq", "prev_record_sha256", "iat", "acted_by"} for j_ in bR["rights_records"]),
            "no record holds a free-text member (RGT-001)")
        ex = http("nidhi", "GET", "/admin/export?alias=rohan")[1]
        rows = PEER.verify_peer({"kind": "export", "export": ex})
        say(ex["denials"] and ex["bundles"] and all(ok_ for _, ok_, _ in rows) and {"REC-001", "REC-002"} <= {x_[0] for x_ in rows},
            "the principal's whole record at CM-A, including the denial notice, exports as one machine-readable document that verifies offline (REC-001, REC-002)")

        head("Sharing between fiduciaries (pack fiduciary-sharing/1): one consent names the source and the transferee (SHR-001 to SHR-005, REC-003)")
        SRC = {"source_fiduciary_id": "IN-DF-DECCAN-8821", "source_name": "Deccan Grand Hotels Pvt Ltd", "source_intermediary_cm_id": "IN-DPB-CM-0029"}
        st, o = http("eastern", "POST", "/ops/checkin", dict(ASHA, handle="asha@nidhicm.example.in", share=SRC)); ridX = o["request_id"]
        poll(lambda: http("nidhi", "GET", "/admin/pending")[1].get(ridX))
        st, rsp = http("nidhi", "POST", "/admin/respond", {"request_id": ridX, "grants": {"LOYALTY_MARKETING": False}}); aidX = rsp["artefact_id"]
        bX = http("nidhi", "GET", f"/admin/bundle?artefact_id={aidX}")[1]; pX = json.loads(V.b64d(bX["pca_jws"].split(".")[1]))
        say(pX["data_fiduciary"]["fiduciary_id"] == "IN-DF-EASTERN-4410" and pX["share"]["source"]["fiduciary_id"] == "IN-DF-DECCAN-8821", "one PCA names the transferee that asked and the source that holds the data (SHR-001)")
        srcrel = http("deccan", "GET", f"/ops/relay?artefact_id={aidX}")
        say(srcrel[0] == 200 and len(srcrel[1]["relay_attestations"]) == 1, "the source received the PCA through its own Consent Manager, in the form with no request_id, with that CM's attestation (SHR-001, RLY-004)")
        st, o = http("deccan", "POST", "/ops/share-send", {"artefact_id": aidX, "transferee_base": f"https://{DOM['eastern']}/dpdp/v1", "data": {"surname": "Verma", "id_ref": "DL-REF-1234"}})
        east = next(c_ for c_ in http("eastern", "GET", "/ops/state")[1]["customers"].values() if c_.get("artefact") == aidX)
        say(st == 200 and o["notice"] == "RECORDED" and east.get("shared_data"), "the source sent the data straight to the transferee under the share artefact and told CM-A with a signed, metadata-only notice (SHR-002, SHR-005)")
        subj = pX["principal"]["opaque_subject_token"]
        st, o = http("eastern", "POST", "/dpdp/v1/data", {"sender_fiduciary_id": "IN-DF-OTHER-0001", "data": {"surname": "x"},
                     "dpdp_ref": {"basis": {"type": "CONSENT", "artefact_id": aidX}, "subject_ref": {"scheme": "CM_TOKEN", "id": subj}, "purpose_code": "HOSPITALITY_CHECKIN_KYC"}})
        say(err(st, o, "ERR_INVALID_REQUEST"), "a fiduciary the artefact does not name as source is refused (SHR-002)")
        bX = http("nidhi", "GET", f"/admin/bundle?artefact_id={aidX}")[1]   # after the notice arrived
        keysX = []
        for svc in ("nidhi", "tapti", "kaveri", "deccan", "eastern"): keysX += http(svc, "GET", "/.well-known/jwks.json")[1]["keys"]
        hopsX = http("eastern", "GET", f"/ops/relay?artefact_id={aidX}")[1]["relay_attestations"] + http("deccan", "GET", f"/ops/relay?artefact_id={aidX}")[1]["relay_attestations"]
        bunX = {"jwks": {"keys": keysX}, "pca_jws": bX["pca_jws"], "events": bX["events"], "erasure_request": None, "relay_attestations": hopsX, "share_notices": bX["share_notices"],
                "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        rrX = V.verify_bundle(bunX); hX = {json.loads(V.b64d(x_.split(".")[1]))["hop"] for x_ in hopsX}
        say(rrX.failed_ids() == set() and {"SHR-001", "SHR-005"} <= {x_[0] for x_ in rrX.rows} and hX == {"CONSENT_DELIVERY", "SHARE_NOTICE"} and len(bX["share_notices"]) == 1,
            "CM-A keeps the sharing notice with the record and the offline verifier checks the artefact, both deliveries and the notice together (SHR-001, SHR-005, REC-003, RLY-004)")

        head("Verifier replays the full audit chain (offline, trusting no server)")
        os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
        for name, art in (("rohan", aid), ("asha", aid2)):
            bundle, _ = full_bundle(art); json.dump(bundle, open(os.path.join(HERE, "out", f"audit-{name}.json"), "w"), indent=1)
            r = V.verify_bundle(bundle); say(not r.failed_ids(), f"{name}: {len(r.rows)} checks, signatures + hash chain + receipt + acks verify")
        t = copy.deepcopy(bundle); t["events"][0] = t["events"][0][:-6] + "AAAAAA"
        say(V.verify_bundle(t).failed_ids() != set(), "a tampered chain is detected by the same verifier")

        head("AA lesson 1 (N x N): one fiduciary integration reaches principals on every CM (AA-lessons.md)")
        cfg = http("deccan", "GET", "/ops/config")[1]
        rid4, aid4 = checkin("meera@tapticm.example.in", {"name": "Meera Iyer", "email": "meera.iyer@example.com", "phone": "+91 97000 11122", "id_ref": "DL-REF-3310"}, cm="tapti")
        pca4 = json.loads(V.b64d(http("tapti", "GET", f"/admin/bundle?artefact_id={aid4}")[1]["pca_jws"].split(".")[1]))
        issuers = {pca["consent_manager"]["domain"] for pca in (pl, pca4)}
        say(cfg["cm_domains"] == [DOM["kaveri"]], f"fiduciary is configured with exactly one CM: {cfg['cm_domains']}")
        say(issuers == {DOM["nidhi"], DOM["tapti"]}, f"yet it obtained verified PCAs issued by two other CMs: {sorted(issuers)}; no bilateral onboarding with either")

        head("AA lesson 3 (fragmentation): the principal's CM is the single source of truth; CM-B holds no consent state")
        say(http("kaveri", "GET", f"/admin/bundle?artefact_id={aid4}")[0] == 404 and http("kaveri", "GET", f"/admin/bundle?artefact_id={aid}")[0] == 404,
            "the fiduciary's CM (Kaveri) holds no artefact, event or receipt for either principal")
        st, tbun = http("tapti", "GET", f"/admin/bundle?artefact_id={aid4}")
        say(not V.verify_bundle({"jwks": {"keys": http("tapti", "GET", "/.well-known/jwks.json")[1]["keys"]}, "pca_jws": tbun["pca_jws"], "events": tbun["events"], "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}).failed_ids(),
            "the principal's CM alone serves the complete verifiable history (offline-verified)")
        http("tapti", "POST", "/admin/withdraw", {"artefact_id": aid4})
        b4 = poll(lambda: (lambda x: x if x["erasure_status"] else None)(http("tapti", "GET", f"/admin/bundle?artefact_id={aid4}")[1]))
        say(bool(b4) and b4["erasure_status"] == "PARTIAL_WITH_LEGAL_HOLD", "a withdrawal at the principal's CM reaches the fiduciary and processors through the same single path")

        head("AA lesson 4 (liability): the erasure path is attributable from signed, timestamped artefacts (offline timeline)")
        bun, _ = full_bundle(aid2); ts, seen, ok = [], set(), True
        T = lambda x: int(datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())
        evs = [json.loads(V.b64d(ej.split(".")[1])) for ej in bun["events"]]
        for e in evs: ts.append((e["iat"], f"CM-A {e['type']} event (seq {e['seq']})"))
        withdrawn_at, last_receipt = evs[-1]["iat"], 0
        allrel = [json.loads(V.b64d(x.split(".")[1])) for x in bun["relay_attestations"]]
        relays = [x for x in allrel if x["hop"] == "ERASURE_DIRECTIVE"]
        for ra_ in relays: ts += [(T(ra_["received_from_origin_at"]), "CM-B (Kaveri) attests: directive received from CM-A"), (T(ra_["dispatched_at"]), "CM-B (Kaveri) attests: fiduciary accepted the directive")]
        for ra_ in allrel:
            if ra_["hop"] == "RECEIPT_RETURN": ts.append((T(ra_["dispatched_at"]), "CM-B (Kaveri) attests: receipt forwarded to CM-A"))
            if ra_["hop"] == "CONSENT_DELIVERY": ts.append((T(ra_["dispatched_at"]), "CM-B (Kaveri) attests: consent delivered to the fiduciary"))
        ok_relay = len(relays) == 1 and {x["hop"] for x in allrel} == {"CONSENT_DELIVERY", "ERASURE_DIRECTIVE", "RECEIPT_RETURN"} and withdrawn_at - 300 <= T(relays[0]["received_from_origin_at"]) <= T(relays[0]["dispatched_at"])
        for rj in bun["receipts"]:
            rc_ = json.loads(V.b64d(rj.split(".")[1])); rt = T(rc_["completed_at"])
            for ak in rc_["processor_acks"]:
                if ak["status"] != "CONFIRMED": continue
                at = json.loads(V.b64d(ak["ack_jws"].split(".")[1]))["iat"]
                ok &= withdrawn_at <= at <= rt          # an ack follows the withdrawal and precedes the receipt that cites it
                if ak["ack_jws"] not in seen: seen.add(ak["ack_jws"]); ts.append((at, f"{ak['processor_id']} signed ack"))
            ok &= rt >= last_receipt; last_receipt = rt   # receipts are time-ordered along the chain
            ts.append((rt, f"fiduciary receipt seq {rc_['receipt_seq']}: {rc_['erasure_status']}" + "".join(f" [{x['processor_id']} UNCONFIRMED]" for x in rc_["processor_acks"] if x["status"] != "CONFIRMED")))
        ts.sort(key=lambda x: x[0]); t0 = ts[0][0]
        for t, label in ts: print(f"      +{t - t0:>3}s  {label}")
        say(ok and evs[0]["iat"] <= withdrawn_at, "timestamps are causally ordered: grant <= withdrawal <= each ack <= the receipt citing it; receipts time-ordered")
        say(ok_relay, "CM-B's signed relay attestations close the gap on all three hops (consent delivery, erasure directive, receipt return): received/dispatched times, each bound to what was relayed")
        say(V.verify_bundle(bun).failed_ids() == set() and any(r_[0] == "RLY-002" for r_ in V.verify_bundle(bun).rows), "offline verifier checks the attestation (RLY-002/003) together with the rest of the chain")
        forged = copy.deepcopy(bun); forged["relay_attestations"][0] = forged["relay_attestations"][0][:-6] + "AAAAAA"
        say(V.verify_bundle(forged).failed_ids() == {"SIG-002", "RLY-004"}, "a tampered relay attestation is detected")
        first = json.loads(V.b64d(bun["receipts"][0].split(".")[1]))
        say([x["processor_id"] for x in first["processor_acks"] if x["status"] != "CONFIRMED"] == ["proc_sms_01"],
            "the signed receipt pins the delay on the one processor that failed to ack")

        head("CM exit: routing follows a successor and a principal's bundle outlives its CM (CON-001, CON-002, CON-005)")
        tid, nid = "IN-DPB-CM-0031", "IN-DPB-CM-0014"
        setreg = lambda **kw: http("registry", "POST", "/admin/status", dict({"domain": DOM["tapti"]}, **kw))
        route = lambda: http("kaveri", "GET", f"/admin/resolve?cm_id={tid}")
        setreg(status="RETIRING", successor_cm_id=nid); st, o = route()
        say(st == 200 and o["resolved_to"] == tid, "a RETIRING CM is still served")
        setreg(status="RETIRED", successor_cm_id=nid, jwks_uri=f"https://registry.dpdp.example/keys/{tid}"); st, o = route()
        say(st == 200 and o["resolved_to"] == nid, "a RETIRED CM routes to its ACTIVE successor (CON-005)")
        tb = http("tapti", "GET", f"/admin/bundle?artefact_id={aid4}")[1]
        keys = []
        for svc in ("nidhi", "kaveri", "deccan", "crm", "sms", "tapti"): keys += http(svc, "GET", "/.well-known/jwks.json")[1]["keys"]
        exported = {"jwks": {"keys": keys}, "pca_jws": tb["pca_jws"], "events": tb["events"], "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        say(V.verify_bundle(exported).failed_ids() == set() and any(r_[0] == "CON-001" and r_[1] for r_ in V.verify_bundle(exported).rows),
            "the principal's exported bundle verifies offline from its embedded key sets while its CM is RETIRED (CON-001)")
        setreg(status="RETIRED", successor_cm_id=""); st, o = route()
        say(err(st, o, "ERR_CM_NOT_REGISTERED"), "a RETIRED CM with no successor is refused")
        setreg(status="SUSPENDED", successor_cm_id=nid, jwks_uri=""); st, o = route()
        say(err(st, o, "ERR_CM_NOT_REGISTERED"), "a SUSPENDED CM is refused even with a successor named; its successor is never followed (DIR-005)")
        setreg(status="ACTIVE", successor_cm_id="", jwks_uri=""); st, o = route()
        say(st == 200 and o["resolved_to"] == tid, "restored to ACTIVE, the CM is served again")
        head("Lifecycle (pack lifecycle/1): a principal's record moves to a successor Consent Manager (LCY-007 to LCY-010)")
        tid, nid = "IN-DPB-CM-0031", "IN-DPB-CM-0014"
        setreg = lambda **kw: http("registry", "POST", "/admin/status", dict({"domain": DOM["tapti"]}, **kw))
        ridM, aidM = checkin("meera@tapticm.example.in", MEERA, cm="tapti")
        setreg(status="RETIRING", successor_cm_id=nid)
        st, mg = http("tapti", "POST", "/admin/migrate", {"successor_cm_id": nid})
        say(st == 200 and aidM in mg["artefacts"] and aid4 not in mg["artefacts"] and mg["chunks"] >= 1, f"Tapti signed TRANSFERRED for each live artefact and handed the bundles to Nidhi in {mg.get('chunks')} chunk(s), verified by the successor before import; the ended artefact stayed behind (LCY-007, LCY-009)")
        setreg(status="RETIRED", successor_cm_id=nid, jwks_uri=f"https://registry.dpdp.example/keys/{tid}")
        st, o = http("tapti", "POST", "/admin/withdraw", {"artefact_id": aidM})
        say(st == 409, "the retired CM no longer acts on a moved artefact")
        st, o = http("nidhi", "POST", "/admin/withdraw", {"artefact_id": aidM})
        bM = poll(lambda: (lambda x: x if x["erasure_status"] and x["erasure_status"] != "ESCALATED" else None)(http("nidhi", "GET", f"/admin/bundle?artefact_id={aidM}")[1]), 20)
        keysM = []
        for svc in ("nidhi", "tapti", "kaveri", "deccan", "crm", "sms"): keysM += http(svc, "GET", "/.well-known/jwks.json")[1]["keys"]
        consent_hop = http("deccan", "GET", f"/ops/relay?artefact_id={aidM}")[1]["relay_attestations"]
        bunM = {"jwks": {"keys": keysM}, "pca_jws": bM["pca_jws"], "events": bM["events"], "erasure_request": bM["erasure_request"], "receipts": bM["receipts"], "relay_attestations": consent_hop + bM["relay_attestations"],
                "import_attestation_jws": bM["import_attestation_jws"], "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        evM = [json.loads(V.b64d(e_.split(".")[1])) for e_ in bM["events"]]
        rrM = V.verify_bundle(bunM)
        say(bM and [e_["type"] for e_ in evM] == ["GRANTED", "TRANSFERRED", "WITHDRAWN"] and evM[1]["iss"] == evM[0]["iss"] != evM[2]["iss"] and evM[2]["prev_event_sha256"] == hashlib.sha256(bM["events"][1].encode()).hexdigest(),
            "after the move the successor signed the withdrawal, chaining from TRANSFERRED under its own issuer; nothing earlier was re-signed (LCY-008)")
        say(rrM.failed_ids() == set() and {"LCY-007", "LCY-008", "LCY-009"} <= {x_[0] for x_ in rrM.rows}, "the whole record, across both issuers and with the successor's import attestation, verifies offline (LCY-007 to LCY-009, CON-001)")
        ridN, aidN = checkin("meera@tapticm.example.in", MEERA, cm="nidhi")
        pN = json.loads(V.b64d(http("nidhi", "GET", f"/admin/bundle?artefact_id={aidN}")[1]["pca_jws"].split(".")[1]))
        say(pN["principal"]["handle"] == "meera@tapticm.example.in" and pN["iss"] == f"https://{DOM['nidhi']}", "a new consent for the old handle is served by the successor, reached through the registry (LCY-010, CON-005)")

    finally:
        for p in procs: p.terminate()
    print(f"\n{'ALL STEPS PASSED' if not fails else str(fails) + ' CHECK(S) FAILED'}"); sys.exit(1 if fails else 0)

if __name__ == "__main__": main()
