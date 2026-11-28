#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Drive Rohan's journey through the four running applications, and verify the records with the spec's offline verifier.
   python3 flow.py all          checkin -> decision -> data -> withdrawal -> erasure -> verify -> tamper test
   (or each step on its own: checkin | decide | withdraw | idempotent | verify | tamper)
"""
import json, sys, time, urllib.request, pathlib, subprocess
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "lib")); import config; config.require()
PORT = {"cma": 8201, "cmb": 8202, "df": 8203, "dp": 8204}
def get(r, path): return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT[r]}{path}", timeout=10).read())
def post(r, path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT[r]}{path}", data=json.dumps(body or {}).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())
def wait(what, fn, secs=60):
    for _ in range(secs * 2):
        v = fn()
        if v: return v
        time.sleep(0.5)
    raise SystemExit(f"timed out waiting for: {what}")
say = lambda m: print(f"\n==> {m}", flush=True)
ST = HERE / "state" / "flow.json"
def save(**kw): d = json.loads(ST.read_text()) if ST.exists() else {}; d.update(kw); ST.write_text(json.dumps(d))
def load(): return json.loads(ST.read_text())

def checkin():
    say("Rohan gives his handle at the hotel's front desk")
    r = post("df", "/ops/checkin", {"handle": "rohan@nidhicm.example.in", "name": "Rohan Mehta", "email": "rohan.mehta@example.com", "phone": "9876543210", "id_ref": "AADHAAR-XXXX-1234"})
    save(request_id=r["request_id"]); print("    request", r["request_id"][-8:])
def decide(grant_marketing=False):
    rid = load()["request_id"]
    wait("the consent request to reach Rohan's Consent Manager", lambda: rid in get("cma", "/state")["holds"]["requests waiting for the principal"] and True or any(x["request_id"] == rid for x in get("cma", "/state")["holds"]["requests waiting for the principal"]))
    say("Rohan decides in his Consent Manager's app: yes to check-in verification, no to marketing")
    r = post("cma", "/ops/respond", {"request_id": rid, "grants": {"LOYALTY_MARKETING": grant_marketing}}); save(artefact_id=r["artefact_id"]); print("    artefact", r["artefact_id"])
    wait("the fiduciary to hold the artefact", lambda: any(c.get("artefact") for c in get("df", "/state")["holds"]["customers"]))
    wait("the processor to hold the data", lambda: get("dp", "/state")["holds"]["records by opaque subject token"])
def withdraw():
    say("Rohan withdraws his consent")
    post("cma", "/ops/withdraw", {"artefact_id": load()["artefact_id"]})
    wait("the signed receipt to come back to Rohan's Consent Manager", lambda: get("cma", "/state")["holds"]["consent records"][0]["receipts"] >= 1, 90)
def idempotent():
    say("Idempotency by business id: deliver messages that were already handled a second time (UT-REL-12)")
    plan = [("cmb", "relay.erasure.directive"), ("df", "fid.erasure.directive"), ("dp", "proc.erasure.directive"), ("cma", "relay.erasure.receipt"), ("df", "fid.consent.delivery")]
    ok = True
    for role, service in plan:
        before = {k: v for k, v in get(role, "/state").items() if k != "log"}; n = len(get(role, "/dups"))
        r = post(role, "/ops/replay", {"service": service}); time.sleep(1.5)
        after = {k: v for k, v in get(role, "/state").items() if k != "log"}; same = json.dumps(before, sort_keys=True) == json.dumps(after, sort_keys=True)
        good = r["ignored"] and same and len(get(role, "/dups")) == n + 1; ok &= good
        print(f"    {'ok  ' if good else 'FAIL'} {role}: {service} delivered again -> ignored: {r['ignored']}, party state unchanged: {same}")
    return ok

def verify():
    say("Verify the records offline, with the specification's verifier")
    b = post("cma", "/ops/bundle", {"artefact_id": load()["artefact_id"]})
    b["relay_attestations"] += post("df", "/ops/relay")["relay_attestations"]          # the consent-delivery attestation went to the fiduciary
    b["verify_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()); b["receipt_jws"] = None; del b["receipt_jws"]
    out = HERE / "state" / "bundle.json"; out.write_text(json.dumps(b, indent=1))
    r = subprocess.run([sys.executable, str(config.CONFORMANCE / "verify.py"), str(out)], capture_output=True, text=True)
    lines = r.stdout.strip().splitlines(); print("\n".join(lines[-14:])); return r.returncode == 0 and lines[-1].endswith("PASS")

def tamper():
    say("Tamper test: change one flag in the signed consent and verify again")
    import base64
    sys.path.insert(0, str(config.CONFORMANCE)); import verify as V
    b = json.loads((HERE / "state" / "bundle.json").read_text()); h, pl, sig = b["pca_jws"].split(".")
    p = json.loads(V.b64d(pl)); item = next(x for x in p["purposes"] if not x["granted"]); item["granted"] = True      # marketing: refused -> granted
    b["pca_jws"] = ".".join([h, base64.urlsafe_b64encode(V.jcs(p)).rstrip(b"=").decode(), sig])                          # same signature, edited content
    out = HERE / "state" / "bundle-tampered.json"; out.write_text(json.dumps(b, indent=1))
    print(f"    changed purpose {item['purpose_code']} from refused to granted, signature left as it was")
    r = subprocess.run([sys.executable, str(config.CONFORMANCE / "verify.py"), str(out)], capture_output=True, text=True)
    lines = r.stdout.strip().splitlines(); fails = [l for l in lines if l.startswith("FAIL")]
    print("\n".join(fails[:6])); print(lines[-1]); return bool(fails) and lines[-1].startswith("RESULT: FAIL")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "all": checkin(); decide(); withdraw(); ok = idempotent() and verify() and tamper(); sys.exit(0 if ok else 1)
    {"checkin": checkin, "decide": decide, "withdraw": withdraw, "idempotent": idempotent, "verify": verify, "tamper": tamper}[cmd]()
