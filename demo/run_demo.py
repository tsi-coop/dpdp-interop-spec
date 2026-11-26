#!/usr/bin/env python3
"""Runs the demo scenario end to end against locally started services and checks every step.
   python3 demo/run_demo.py            # starts and stops its own services
   python3 demo/run_demo.py --external # services already running (docker compose); see demo/README.md
"""
import json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request, uuid, copy, base64
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "conformance")); import verify as V  # noqa: E402
P = dict(registry=9100, nidhi=9101, kaveri=9102, deccan=9103, crm=9104, sms=9105, tapti=9106)
DOM = dict(registry="registry.dpdp.example", nidhi="nidhicm.example.in", kaveri="kavericm.example.in", tapti="tapticm.example.in",
           deccan="deccanhotels.example.in", crm="crm.deccanhotels.example.in", sms="sms.deccanhotels.example.in")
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
    run("cm.py", "--port", str(P["nidhi"]), "--domain", DOM["nidhi"], "--cm-id", "IN-DPB-CM-0014", "--principal", "rohan", "--principal", "asha")
    run("cm.py", "--port", str(P["tapti"]), "--domain", DOM["tapti"], "--cm-id", "IN-DPB-CM-0031", "--principal", "meera")
    run("cm.py", "--port", str(P["kaveri"]), "--domain", DOM["kaveri"], "--cm-id", "IN-DPB-CM-0029")
    run("processor.py", "--port", str(P["crm"]), "--id", "proc_crm_01", "--domain", DOM["crm"])
    run("processor.py", "--port", str(P["sms"]), "--id", "proc_sms_01", "--domain", DOM["sms"])
    run("fiduciary.py", "--port", str(P["deccan"]), "--domain", DOM["deccan"], "--fid", "IN-DF-DECCAN-8821", "--name", "Deccan Grand Hotels Pvt Ltd",
        "--cm-domain", DOM["kaveri"], "--cm-id", "IN-DPB-CM-0029", "--processor", f"proc_crm_01=https://{DOM['crm']}", "--processor", f"proc_sms_01=https://{DOM['sms']}")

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
    return {"jwks": {"keys": keys}, "pca_jws": b["pca_jws"], "events": b["events"], "erasure_request": b["erasure_request"], "receipts": b["receipts"], "relay_attestations": b["relay_attestations"]}, b

def checkin(handle, person, cm="nidhi"):
    st, out = http("deccan", "POST", "/ops/checkin", dict(person, handle=handle))
    if st >= 300: raise SystemExit(f"checkin failed {st} {out}")
    rid = out["request_id"]
    pend = poll(lambda: http(cm, "GET", "/admin/pending")[1].get(rid))
    st, r = http(cm, "POST", "/admin/respond", {"request_id": rid, "grants": {"LOYALTY_MARKETING": False}})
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
        c = list(http("deccan", "GET", "/ops/state")[1]["customers"].values())[0]
        say("email" not in c and c["ceased"] and c["invoices"], "fiduciary purged contact data, ceased processing, kept invoices")
        say(http("crm", "GET", "/admin/state")[1]["subjects"] == [] and http("sms", "GET", "/admin/state")[1]["subjects"] == [], "both processors erased and signed acks")

        head("Negative cases")
        valid_req = lambda rid_: {"request_id": rid_, "handle": "rohan@nidhicm.example.in",
            "data_fiduciary": {"fiduciary_id": "IN-DF-DECCAN-8821", "name": "Deccan Grand Hotels Pvt Ltd", "intermediary_cm_id": "IN-DPB-CM-0029"},
            "notice": {"notice_id": "ntc_checkin_v2_en", "notice_sha256": "a" * 64},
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
        say(not V.verify_bundle({"jwks": {"keys": http("tapti", "GET", "/.well-known/jwks.json")[1]["keys"]}, "pca_jws": tbun["pca_jws"], "events": tbun["events"]}).failed_ids(),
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
        relays = [json.loads(V.b64d(x.split(".")[1])) for x in bun["relay_attestations"]]
        for ra_ in relays: ts += [(T(ra_["received_from_origin_at"]), "CM-B (Kaveri) attests: directive received from CM-A"), (T(ra_["dispatched_to_fiduciary_at"]), "CM-B (Kaveri) attests: fiduciary accepted the directive")]
        ok_relay = len(relays) == 1 and withdrawn_at - 300 <= T(relays[0]["received_from_origin_at"]) <= T(relays[0]["dispatched_to_fiduciary_at"])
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
        say(ok_relay, "CM-B's signed relay attestation closes the CM-A -> CM-B -> fiduciary gap: received/dispatched times, bound to the WITHDRAWN event")
        say(V.verify_bundle(bun).failed_ids() == set() and any(r_[0] == "RLY-002" for r_ in V.verify_bundle(bun).rows), "offline verifier checks the attestation (RLY-002/003) together with the rest of the chain")
        forged = copy.deepcopy(bun); forged["relay_attestations"][0] = forged["relay_attestations"][0][:-6] + "AAAAAA"
        say(V.verify_bundle(forged).failed_ids() == {"SIG-002"}, "a tampered relay attestation is detected")
        first = json.loads(V.b64d(bun["receipts"][0].split(".")[1]))
        say([x["processor_id"] for x in first["processor_acks"] if x["status"] != "CONFIRMED"] == ["proc_sms_01"],
            "the signed receipt pins the delay on the one processor that failed to ack")
    finally:
        for p in procs: p.terminate()
    print(f"\n{'ALL STEPS PASSED' if not fails else str(fails) + ' CHECK(S) FAILED'}"); sys.exit(1 if fails else 0)

if __name__ == "__main__": main()
