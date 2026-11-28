#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Scenario engine for the Simulator.

A scenario is a data file (simulator/scenarios/*.json): a cast, and steps. A step has `do` actions (calls to the real actors, plus a few
macros such as `checkin`, `bundle`, `verify`) and `expect` checks. A check is a Python expression over the variables the actions saved,
tagged with the requirement ids it demonstrates. Scenario files are trusted, local content (like test code): their expressions are evaluated.

Every message is real: the actors sign, verify and refuse exactly as in simulator/run.py --all. The engine only drives them and records what happened.
"""
import base64, copy, hashlib, json, os, re, sys, threading, time, traceback, uuid
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "conformance")); sys.path.insert(0, os.path.join(ROOT, "simulator", "parties"))
import verify as V      # noqa: E402  (the offline verifier, reused as a library)
import peer as PEER     # noqa: E402
from world import P, DOM, http as _http   # noqa: E402

PEOPLE = {   # synthetic people; every value below is also a "canary" the party view looks for on parties that must not hold personal data
    "rohan": {"name": "Rohan Verma", "email": "rohan.verma@example.com", "phone": "+91 98450 12345", "id_ref": "AADHAAR-REF-7741"},
    "asha": {"name": "Asha Rao", "email": "asha.rao@example.com", "phone": "+91 99001 54321", "id_ref": "PASSPORT-REF-5520"},
    "meera": {"name": "Meera Iyer", "email": "meera.iyer@example.com", "phone": "+91 97000 11122", "id_ref": "DL-REF-3310"},
    "kabir": {"name": "Kabir Rao", "email": "kabir.rao@example.com", "phone": "+91 97000 33344", "id_ref": "VOTER-REF-8802"},
    "priya": {"name": "Priya Nair", "email": "priya.nair@example.com", "phone": "+91 98100 22233", "id_ref": "MRN-REF-4417"},
    "vikram": {"name": "Vikram Shah", "email": "vikram.shah@example.com", "phone": "+91 98200 44455", "id_ref": "PAN-REF-9921"},
    "ishaan": {"name": "Ishaan Menon", "email": "ishaan.menon@example.com", "phone": "+91 98300 66677", "id_ref": "STU-REF-2208"},
    "divya": {"name": "Divya Kulkarni", "email": "divya.kulkarni@example.com", "phone": "+91 98400 88899", "id_ref": "CUST-REF-6631"},
}
CANARIES = sorted({v for p in PEOPLE.values() for v in p.values()} | {"98450 12345", "Surname-Verma-corrected", "asha.new@example.com"}, key=len, reverse=True)
b64d = V.b64d

class D(dict):
    """A dict whose keys are also attributes, so scenario expressions read naturally: c1.aid, r.body.error."""
    def __getattr__(self, k):
        try: return self[k]
        except KeyError: raise AttributeError(k)
def wrap(x):
    if isinstance(x, dict): return D({k: wrap(v) for k, v in x.items()})
    if isinstance(x, list): return [wrap(v) for v in x]
    return x

def decode(jws):
    """The payload of a compact JWS (unverified: for reading what a record says)."""
    return wrap(json.loads(b64d(jws.split(".")[1])))
def header(jws): return wrap(json.loads(b64d(jws.split(".")[0])))
def sha256(s): return hashlib.sha256(s.encode()).hexdigest()
def ts(v): return V.ts(v)
def contains_pii(obj, allow=()):
    blob = json.dumps(obj, default=str)
    return sorted({c for c in CANARIES if c in blob and c not in allow})
def hops(atts): return sorted({decode(x)["hop"] for x in atts})
def types(events): return [decode(e)["type"] for e in events]

def new_id(prefix): return f"{prefix}_{uuid.uuid4()}"
def iso(delta=0): return datetime.fromtimestamp(time.time() + delta, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
NDOC = {"notice_id": "ntc_checkin_v2_en", "language": "en", "withdrawal_url": f"https://{DOM['deccan']}/privacy/withdraw", "text": "Deccan Grand Hotels check-in privacy notice v2 (en)"}
def notice_req(doc=None):
    doc = doc or NDOC; return {"notice_id": doc["notice_id"], "notice_sha256": hashlib.sha256(V.jcs(doc)).hexdigest(), "document": doc}
def valid_request(handle="rohan@nidhicm.example.in", **over):
    """A well-formed consent request, as the hotel's Consent Manager would receive it. Edit a copy to see which rule refuses what."""
    d = {"request_id": new_id("req"), "handle": handle, "data_fiduciary": {"fiduciary_id": "IN-DF-DECCAN-8821", "name": "Deccan Grand Hotels Pvt Ltd", "intermediary_cm_id": "IN-DPB-CM-0029"},
         "notice": notice_req(), "retention": {"max_retention_days_after_purpose_end": 30, "statutory_hold_categories": ["TAX_GST_INVOICE"]},
         "purposes": [{"purpose_code": "HOSPITALITY_CHECKIN_KYC", "description": "Guest identity verification and room allocation", "data_categories": ["GOVERNMENT_ID_REF"], "required": True}],
         "callback_url": f"https://{DOM['deccan']}/dpdp/v1/consent/artefact"}
    d.update(over); return d
def _swap_payload(jws, fn):
    h, p, sg = jws.split("."); d = json.loads(b64d(p)); fn(d)
    return f"{h}.{base64.urlsafe_b64encode(V.jcs(d)).rstrip(b'=').decode()}.{sg}"
def forge_pca(jws):
    """The PCA with one purpose flipped from refused to granted after signing."""
    return _swap_payload(jws, lambda d: d["purposes"][-1].__setitem__("granted", not d["purposes"][-1]["granted"]))
def tamper_bundle(b):
    b = json.loads(json.dumps(b)); b["pca_jws"] = forge_pca(b["pca_jws"]); return b
def drop_event(b, i=0):
    b = json.loads(json.dumps(b)); b["events"].pop(i); return b
def plain(x): return json.loads(json.dumps(x))

SAFE = {"len": len, "set": set, "sorted": sorted, "any": any, "all": all, "sum": sum, "min": min, "max": max, "str": str, "int": int, "float": float, "list": list, "dict": dict,
        "tuple": tuple, "isinstance": isinstance, "abs": abs, "range": range, "enumerate": enumerate, "zip": zip, "True": True, "False": False, "None": None, "bool": bool, "round": round}
HELPERS = {"uuid4": lambda: str(uuid.uuid4()), "decode": decode, "header": header, "sha256": sha256, "ts": ts, "contains_pii": contains_pii, "hops": hops, "types": types, "json": json, "new_id": new_id, "iso": iso,
           "valid_request": valid_request, "notice_req": notice_req, "forge_pca": forge_pca, "tamper_bundle": tamper_bundle, "drop_event": drop_event, "plain": plain, "NDOC": NDOC}

class Fail(Exception): pass

class Run:
    """One execution of one scenario against the live world. `trace` is filled by the controller's ingest endpoint and by the engine's own calls."""
    def __init__(self, scenario, mode="play"):
        self.id = uuid.uuid4().hex[:10]; self.scenario = scenario; self.mode = mode; self.status = "pending"; self.result = None
        self.trace = []; self.seq = 0; self.lock = threading.Lock(); self.cv = threading.Condition()
        self.steps = [{"id": s["id"], "title": s["title"], "narrate": s.get("narrate", ""), "notice": s.get("notice", ""), "status": "pending", "checks": [], "error": None}
                      for s in scenario.get("steps", [])]
        self.cur = -1; self.vars = {}; self.verifier_ids = {}; self.refused_ids = set(); self.interactive = (mode == "step"); self.awaiting = None; self.decisions = {}; self.deviated = False; self.bundles = {}; self.states = {}; self.allow_next = 0; self.stop = False; self.t0 = None; self.t1 = None

    def add_event(self, ev):
        with self.lock:
            self.seq += 1; ev["seq"] = self.seq; ev["step"] = self.steps[self.cur]["id"] if 0 <= self.cur < len(self.steps) else None
            self.trace.append(ev)

    def summary(self):
        checks = [c for s in self.steps for c in s["checks"]]
        return {"id": self.id, "scenario": self.scenario["id"], "title": self.scenario["title"], "status": self.status, "result": self.result, "mode": self.mode,
                "passed": sum(1 for c in checks if c["ok"]), "failed": sum(1 for c in checks if not c["ok"]), "cur": self.cur, "n_events": len(self.trace)}

class Engine:
    def __init__(self, world):
        self.world = world   # object with .call(actor, method, path, body, headers, run, label) -> (status, body) and .jwks_all()

    # ---- expression helpers ------------------------------------------------------------
    def env(self, run):
        e = dict(SAFE); e.update(HELPERS); e.update({k: (wrap(v) if isinstance(v, (dict, list)) else v) for k, v in run.vars.items()})
        e.update({"P": P, "DOM": DOM, "PEOPLE": wrap(PEOPLE)}); return {"__builtins__": {}, **e}
    def desk(self, run): return (run.scenario.get("world", {}).get("fiduciary") or {}).get("desk", "Hotel desk")
    def ev(self, run, expr):
        return eval(expr, self.env(run))
    def sub(self, run, x):
        """Substitute ${expr} in strings, recursively. A string that is exactly one placeholder keeps the value's type."""
        if isinstance(x, str):
            m = re.fullmatch(r"\$\{(.+)\}", x, re.S)
            if m: return self.ev(run, m.group(1))
            return re.sub(r"\$\{(.+?)\}", lambda m: str(self.ev(run, m.group(1))), x)
        if isinstance(x, list): return [self.sub(run, v) for v in x]
        if isinstance(x, dict): return {k: self.sub(run, v) for k, v in x.items()}
        return x

    # ---- calls to the actors -----------------------------------------------------------
    def call(self, run, actor, method, path, body=None, headers=None, label=None, quiet=False):
        return self.world.call(actor, method, path, body, headers, run=run, label=label, quiet=quiet)

    def checkin(self, run, a):
        person = PEOPLE[a["person"]] if isinstance(a["person"], str) else a["person"]
        cm = a.get("cm", "nidhi"); fid = a.get("fiduciary", "deccan")
        prof = a.get("profile", run.scenario.get("profile"))
        body = dict(person, handle=a["handle"], **({"profile": prof} if prof else {}), **({"renews": a["renews"]} if a.get("renews") else {}), **({"share": a["share"]} if a.get("share") else {}))
        st, out = self.call(run, fid, "POST", "/ops/checkin", body, label=a.get("label", f"{self.desk(run)}: ask for consent"))
        if st >= 300: raise Fail(f"check-in refused ({st}): {out}")
        rid = out["request_id"]
        deadline = time.time() + 15; pend = None
        while time.time() < deadline and not pend:
            st2, pending = self.call(run, cm, "GET", "/admin/pending", quiet=True)
            pend = (pending or {}).get(rid)
            if not pend: time.sleep(0.15)
        if not pend: return D({"rid": rid, "aid": None, "queued": False})
        if a.get("wait_only"): return D({"rid": rid, "aid": None, "queued": True})
        opt = {x["purpose_code"]: False for x in (prof or {}).get("purposes", []) if not x.get("required")} if prof else {"LOYALTY_MARKETING": False}
        resp = dict({"request_id": rid, "grants": opt}, **a.get("respond", {}))
        if run.interactive and not a.get("scripted"):
            decline = bool(resp.get("deny")) or any(p.get("required") and resp["grants"].get(p["purpose_code"]) is False for p in pend)
            got = self.await_principal(run, rid, {"kind": "decide", "request_id": rid, "cm": cm, "alias": a["handle"].partition("@")[0], "suggest": {"decline": decline, "grants": resp["grants"]}})
            if got is not None:
                if bool(got.get("denied")) != decline or any(bool(got.get("grants", {}).get(k)) != bool(v) for k, v in resp["grants"].items() if k in got.get("grants", {})): run.deviated = True
                return D({"rid": rid, "aid": got.get("artefact_id"), "queued": True, "denied": bool(got.get("denied")), "status": 200})
        st3, r = self.call(run, cm, "POST", "/admin/respond", resp, label=a.get("respond_label", "Principal's app: decide"))
        return D({"rid": rid, "aid": (r or {}).get("artefact_id"), "queued": True, "denied": bool((r or {}).get("denied")), "status": st3})

    def await_principal(self, run, key, info, timeout=900):
        """Interactive runs hand the principal's decision to the person at the keyboard. Returns what they did, or None if the run went to auto-play (then the script decides)."""
        run.awaiting = dict(info, key=key); end = time.time() + timeout
        with run.cv:
            while key not in run.decisions and run.interactive and not run.stop and time.time() < end: run.cv.wait(0.3)
        run.awaiting = None
        return run.decisions.pop(key, None)

    def bundle(self, run, a):
        aid = a["artefact"]; cm = a.get("cm", "nidhi")
        st, b = self.call(run, cm, "GET", f"/admin/bundle?artefact_id={aid}", quiet=True)
        if st != 200: raise Fail(f"{cm} has no bundle for {aid} ({st})")
        keys = []
        for svc in a.get("jwks_from", ["nidhi", "kaveri", "tapti", "deccan", "eastern", "crm", "sms"]):
            try: keys += self.world.jwks(svc)["keys"]
            except Exception: pass
        rec_ids = {decode(j)["record_id"] for j in b.get("rights_records", [])}
        atts = []
        for f in a.get("fiduciaries", ["deccan"]):
            st2, rel = self.call(run, f, "GET", f"/ops/relay?artefact_id={aid}", quiet=True)
            if st2 == 200: atts += [x for x in rel["relay_attestations"] if decode(x).get("artefact_id") == aid or decode(x).get("record_id") in rec_ids]
        if not a.get("no_attestations"): pass
        out = {"jwks": {"keys": keys}, "pca_jws": b["pca_jws"], "events": b["events"], "erasure_request": b["erasure_request"], "receipts": b["receipts"],
               "relay_attestations": atts + b["relay_attestations"], "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        for k in ("withdrawal_request_jws", "rights_records", "share_notices", "import_attestation_jws"):
            if b.get(k): out[k] = b[k]
        if a.get("drop_attestations"): out.pop("relay_attestations")
        run.bundles[a.get("name", aid)] = out
        return wrap(out)

    def verify(self, run, bundle, negative=False):
        """`negative`: the bundle was altered on purpose, so a failing rule counts as refused, not as a failure."""
        r = V.verify_bundle(json.loads(json.dumps(bundle)))
        ids = {}
        for rid, ok, msg in r.rows: ids.setdefault(rid, True); ids[rid] = ids[rid] and ok
        for rid, ok in ids.items():
            if negative: run.refused_ids.update([rid] if not ok else [])
            else: run.verifier_ids[rid] = run.verifier_ids.get(rid, True) and ok
        return D({"ok": not r.failed_ids(), "failed": sorted(r.failed_ids()), "ids": sorted(ids), "n": len(r.rows),
                  "rows": [D({"id": a, "ok": b, "msg": c}) for a, b, c in r.rows]})

    def peer(self, run, case):
        rows = PEER.verify_peer(json.loads(json.dumps(case)))
        for rid, ok, _ in rows: run.verifier_ids[rid] = run.verifier_ids.get(rid, True) and ok
        return D({"ok": all(ok for _, ok, _ in rows), "failed": sorted({r for r, ok, _ in rows if not ok}), "ids": sorted({r for r, _, _ in rows}),
                  "rows": [D({"id": a, "ok": b, "msg": c}) for a, b, c in rows]})

    # ---- one action ---------------------------------------------------------------------
    def do(self, run, a):
        a = self.sub(run, a); act = a["act"]; out = None
        if act == "http" and a.get("path") == "/admin/withdraw" and a["actor"] in ("nidhi", "tapti") and run.interactive and not a.get("scripted") and a.get("method") == "POST":
            got = self.await_principal(run, "wd:" + a["body"]["artefact_id"], {"kind": "withdraw", "artefact_id": a["body"]["artefact_id"], "cm": a["actor"]})
            st, body = got if got is not None else self.call(run, a["actor"], "POST", a["path"], a.get("body"), None, label=a.get("label"), quiet=False)
            out = D({"status": st, "body": wrap(body)})
        elif act == "http":
            st, body = self.call(run, a["actor"], a.get("method", "GET"), a["path"], a.get("body"), a.get("headers"), label=a.get("label"), quiet=a.get("quiet", False))
            out = D({"status": st, "body": wrap(body)})
            if "refuse" in a or "accept" in a:   # shorthand check: refused with this code, or accepted
                if "refuse" in a: ok = st >= 400 and (not a["refuse"] or (body or {}).get("error") == a["refuse"]); got = (body or {}).get("error") if st >= 400 else f"accepted ({st})"
                else: ok = st < 400; got = f"{st}"
                self.record(run, ok, a.get("msg") or "refused as expected", a.get("req", []), "refusal" if "refuse" in a else "check", detail=f"got {got}")
        elif act == "activity":
            st, body = self.call(run, a.get("actor", "deccan"), "POST", "/ops/activity", {"artefact_id": a["artefact"], "activity": a["activity"]}, label=a.get("label", f"{self.desk(run)}: try \"{a['activity']}\""))
            out = D(body or {})
        elif act == "checkin": out = self.checkin(run, a)
        elif act == "bundle": out = self.bundle(run, a)
        elif act == "verify": out = self.verify(run, run.vars[a["bundle"]] if isinstance(a.get("bundle"), str) else a["bundle"], a.get("negative", False))
        elif act == "peer": out = self.peer(run, a["case"])
        elif act == "poll":
            deadline = time.time() + a.get("timeout", 15); out = None
            while time.time() < deadline:
                st, body = self.call(run, a["actor"], a.get("method", "GET"), a["path"], a.get("body"), quiet=True)
                run.vars["r"] = wrap(body)
                if self.ev(run, a["until"]): out = D({"status": st, "body": wrap(body)}); break
                time.sleep(a.get("every", 0.25))
            if out is None: raise Fail(f"timed out waiting for: {a['until']}")
        elif act == "sleep": time.sleep(a["seconds"])
        elif act == "registry":
            body = {"domain": DOM[a["actor"]] if a["actor"] in DOM else a["domain"], "status": a["status"]}
            for k in ("successor_cm_id", "jwks_uri"):
                if k in a: body[k] = a[k]
            st, out = self.call(run, "registry", "POST", "/admin/status", body, label=a.get("label", f"Registry: {a['actor']} is now {a['status']}")); out = D({"status": st})
        elif act == "clock": st, _ = self.call(run, a["actor"], "POST", "/admin/clock", {"offset": a["offset"]}, label=a.get("label", f"Clock of {a['actor']} moved by {a['offset']}s")); out = D({"status": st})
        elif act == "fault": st, _ = self.call(run, a["actor"], "POST", "/admin/fault", {k: v for k, v in a.items() if k not in ("act", "actor", "as", "label")}, label=a.get("label", f"Fault injected at {a['actor']}")); out = D({"status": st})
        elif act == "behaviour": st, _ = self.call(run, a["actor"], "POST", "/admin/behaviour", {k: v for k, v in a.items() if k in ("mode", "n", "ms")}, label=a.get("label", f"{a['actor']} behaviour: {a.get('mode')}")); out = D({"status": st})
        elif act == "down": st, _ = self.call(run, a["actor"], "POST", "/admin/down", {"down": a.get("down", True)}, label=a.get("label", f"{a['actor']} {'goes down' if a.get('down', True) else 'comes back'}")); out = D({"status": st})
        elif act == "state":
            st, body = self.call(run, a["actor"], "GET", "/admin/state", quiet=True); out = wrap(body)
        elif act == "jwks":
            keys = []
            for svc in a.get("from", ["nidhi", "kaveri", "tapti", "deccan", "eastern", "crm", "sms"]):
                try: keys += self.world.jwks(svc)["keys"]
                except Exception: pass
            out = D({"keys": keys})
        elif act == "set": out = self.ev(run, a["expr"])
        elif act == "note": out = None
        else: raise Fail(f"unknown action {act}")
        if a.get("as") and out is not None: run.vars[a["as"]] = out
        return out

    def record(self, run, ok, msg, req=(), kind="check", detail=None):
        st = run.steps[run.cur] if 0 <= run.cur < len(run.steps) else None
        c = {"ok": bool(ok), "msg": msg, "req": list(req), "kind": kind, "detail": detail}
        if st is not None: st["checks"].append(c)

    # ---- running ------------------------------------------------------------------------
    def execute(self, run):
        run.status = "running"; run.t0 = time.time(); failed_hard = False
        try:
            import world as _w
            run.vars.update(run.scenario.get("vars", {}), F=dict(_w.CAST_VARIANT[0]), T=dict(_w.CAST_VARIANT[1]), PROFILE=run.scenario.get("profile") or {})
            for a in run.scenario.get("setup", []): self.do(run, a)
            for i, s in enumerate(run.scenario["steps"]):
                if run.stop: break
                if run.mode == "step":
                    run.status = "waiting"
                    with run.cv:
                        while run.allow_next <= i and not run.stop: run.cv.wait(0.2)
                    run.status = "running"
                if run.stop: break
                run.cur = i; st = run.steps[i]; st["status"] = "running"; st["t0"] = time.time()
                try:
                    for a in s.get("do", []): self.do(run, a)
                    for c in s.get("expect", []):
                        c = self.sub(run, c) if False else c
                        try: ok = bool(self.ev(run, c["check"])); detail = None
                        except Exception as e: ok = False; detail = f"expression error: {type(e).__name__}: {e}"
                        self.record(run, ok, c["msg"], c.get("req", []), c.get("kind", "check"), detail)
                    st["status"] = "passed" if all(c["ok"] for c in st["checks"]) else "failed"
                except Exception as e:
                    st["status"] = "error"; st["error"] = f"{type(e).__name__}: {e}"; failed_hard = True
                    st["checks"].append({"ok": False, "msg": "the step could not run", "req": [], "kind": "check", "detail": st["error"]})
                st["t1"] = time.time()
                if failed_hard: break
            # snapshot what each party holds at the end (for the party view and the export)
            for actor in run.scenario.get("cast_actors", list(P)):
                try:
                    st, body = self.call(run, actor, "GET", "/admin/state", quiet=True); run.states[actor] = body
                except Exception: pass
        except Exception as e:
            run.error = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"; failed_hard = True
        run.t1 = time.time()
        bad = failed_hard or any(not c["ok"] for s in run.steps for c in s["checks"]) or any(s["status"] in ("pending",) for s in run.steps if not run.stop)
        run.result = "FAIL" if bad else "PASS"; run.status = "done"
        return run
