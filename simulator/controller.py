#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The Simulator's controller: manages the world (the parties), ingests the trace bus, runs scenarios and serves the UI's API.

Local only: it binds to 127.0.0.1. It starts the same reference actors as simulator/run.py --all (simulator/parties/world.py), each posting every message it
sends and receives to /api/trace/ingest. Nothing is faked: a scenario drives real parties and the UI shows what they actually did.
"""
import atexit, glob, json, mimetypes, os, re, sys, tempfile, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import engine as E            # noqa: E402
from engine import V, PEER, P, DOM, wrap, decode   # noqa: E402
import world as W             # noqa: E402

HOST_TO_SVC = {v: k for k, v in DOM.items()}
TYP_SCHEMA = {"dpdp-pca+jwt": "pca-payload", "dpdp-event+jwt": "consent-event", "dpdp-relay+jwt": "relay-attestation", "dpdp-receipt+jwt": "erasure-receipt", "dpdp-ack+jwt": "processor-ack",
              "dpdp-denial+jwt": "consent-denial", "dpdp-withdrawal+jwt": "withdrawal-request", "dpdp-rights+jwt": "rights-record", "dpdp-share-notice+jwt": "share-notice",
              "dpdp-direct+jwt": "direct-consent-payload", "dpdp-import+jwt": "import-attestation", "dpdp-correction-ack+jwt": "correction-ack", "dpdp-registry+jwt": "registry-snapshot"}
PATH_SCHEMA = [(r"/consent/request$", "consent-request"), (r"/consent/artefact$", "artefact-delivery"), (r"/erasure/request$", "erasure-request"), (r"/consent/event$", "event-delivery"),
               (r"/migration/transfer$", "migration-transfer")]
RULES = [   # (method, path regex, requirement ids): the rules a message exercises, shown in the inspector
    ("POST", r"/consent/request$", ["FLO-001", "FLO-002", "FLO-003", "NTC-001", "NTC-002", "DIR-001", "DIR-005", "SEC-002", "SEC-003"]),
    ("POST", r"/consent/artefact$", ["FLO-004", "SIG-001", "SIG-002", "SIG-003", "EVT-001", "EVT-002", "RLY-004"]),
    ("POST", r"/consent/event$", ["EXP-001", "RLY-004"]), ("POST", r"/erasure/request$", ["ERQ-001", "TRG-001", "RLY-001", "RLY-002", "RLY-003", "WFD-004"]),
    ("POST", r"/erasure/receipt$", ["RCP-001", "RCP-003", "RET-001", "RET-002", "RLY-004"]), ("POST", r"/withdrawal/request$", ["WFD-001", "WFD-002", "WFD-003", "WFD-006", "RLY-004"]),
    ("POST", r"/erasure$", ["FAN-001", "FAN-004", "FAN-005", "HLD-001", "HLD-002"]), ("GET", r"/processor/erasure/pending$", ["FAN-006", "FAN-008"]),
    ("POST", r"/processor/erasure/ack$", ["FAN-007"]), ("POST", r"/store$", ["DL-001", "DL-002", "DL-003"]), ("POST", r"/data$", ["SHR-002", "DL-003"]),
    ("POST", r"/rights/record$", ["RGT-001", "RGT-002", "RGT-003", "RLY-004"]), ("POST", r"/correction$", ["RGT-004", "DL-003"]),
    ("POST", r"/share/notice$", ["SHR-005", "REC-003", "RLY-004"]), ("POST", r"/migration/transfer$", ["LCY-009", "LCY-007", "LCY-008"]),
    ("GET", r"/registry$", ["DIR-002", "DIR-006"]), ("GET", r"/\.well-known/dpdp-cm$", ["DIR-001", "DIR-003", "DIR-004", "DIR-008"]), ("GET", r"/\.well-known/jwks\.json$", ["SIG-002", "SIG-005"])]
ERR_RULES = {"ERR_REPLAY_DETECTED": ["SEC-002", "SIG-004"], "ERR_PII_IN_PAYLOAD": ["BLD-001", "BLD-002", "PRI-002"], "ERR_NOTICE_HASH_MISMATCH": ["NTC-001", "NTC-002"],
             "ERR_BASIS_MISSING": ["DL-003"], "ERR_EXTENSION_UNSUPPORTED": ["EXT-002", "EXT-001"], "ERR_CM_NOT_REGISTERED": ["DIR-005", "DIR-002", "CON-005"],
             "ERR_INVALID_JWS_SIGNATURE": ["SIG-001", "SIG-002", "SIG-003"], "ERR_EVENT_CHAIN_BROKEN": ["EVT-001", "RCP-003"], "ERR_INVALID_HANDLE_FORMAT": ["DIR-001"],
             "ERR_PROCESSOR_UNREACHABLE": ["FAN-003"], "ERR_ARTEFACT_EXPIRED": ["SIG-004"], "ERR_ROLE_NOT_PERMITTED": ["ROL-008", "ROL-009", "ROL-011"],
             "ERR_INVALID_REQUEST": []}
ERR_TEXT = {"ERR_REPLAY_DETECTED": "A duplicate X-Request-ID or a stale or future X-Timestamp. Receivers refuse these so a captured request cannot be sent again.",
            "ERR_PII_IN_PAYLOAD": "A Consent Manager payload carried something that looks like personal data. CM payloads carry only opaque tokens, codes and hashes.",
            "ERR_NOTICE_HASH_MISMATCH": "The notice document does not match its hash: what the principal was shown is not what the request commits to.",
            "ERR_BASIS_MISSING": "A data message had no basis reference, or named a purpose outside the receiver's data contract.",
            "ERR_EXTENSION_UNSUPPORTED": "The message belongs to an extension pack this party does not support. It is refused, never silently ignored.",
            "ERR_CM_NOT_REGISTERED": "The Consent Manager is not in the signed registry, or its status is not ACTIVE (suspended, revoked, or retired with no successor).",
            "ERR_INVALID_JWS_SIGNATURE": "A signed record did not verify: altered after signing, signed by another key, or not from the party it claims.",
            "ERR_EVENT_CHAIN_BROKEN": "An event or receipt does not chain from the previous one: a gap, a reordering or a record after a final one.",
            "ERR_INVALID_HANDLE_FORMAT": "The handle is not alias@cm_domain in the permitted characters.", "ERR_PROCESSOR_UNREACHABLE": "A processor could not be reached; the fiduciary retries and escalates.",
            "ERR_ROLE_NOT_PERMITTED": "The caller's role may not call that node (for example a Consent Manager calling a processor). It is refused at both ends, from the registry alone.",
            "ERR_INVALID_REQUEST": "The request is malformed, not permitted here, or fails a rule that has no more specific code."}
PRESETS_DIR = os.path.join(ROOT, "examples")

def load_scenarios():
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, "scenarios", "*.json"))):
        s = json.load(open(f)); s["file"] = os.path.basename(f); out[s["id"]] = s
    return out

class World:
    def __init__(self, port): self.port = port; self.procs = []; self.rundir = None; self.up = False; self.lock = threading.RLock(); self.active = None; self.n = 0; self.jwks_cache = {}; self.pull = (); self.variant = {}
    @property
    def trace_url(self): return f"http://127.0.0.1:{self.port}/api/trace/ingest"
    def start(self):
        with self.lock:
            if self.up: return
            import socket
            for name, port in P.items():   # a leftover party from an earlier, killed simulator would answer instead of a fresh one and carry its old records
                with socket.socket() as sk:
                    sk.settimeout(0.3)
                    if sk.connect_ex(("127.0.0.1", port)) == 0: raise RuntimeError(f"port {port} ({name}) is already in use, probably by parties left over from an earlier simulator. Stop them (pkill -f simulator/parties/ref/) and start again.")
            self.rundir = tempfile.mkdtemp(prefix="dpdp-sim-"); self.procs = []; self.jwks_cache = {}
            W.start(self.procs, self.rundir, self.trace_url, pull=self.pull, variant=self.variant); W.wait_ready(); self.up = True
    def stop(self):
        with self.lock:
            for p in self.procs: p.terminate()
            for p in self.procs:
                try: p.wait(timeout=4)
                except Exception: p.kill()
            self.procs = []; self.up = False
    def reset(self, pull=(), variant=None): self.stop(); self.pull = tuple(pull); self.variant = variant or {}; time.sleep(0.4); self.start()
    def jwks(self, actor):
        if actor not in self.jwks_cache: self.jwks_cache[actor] = W.http(actor, "GET", "/.well-known/jwks.json")[1]
        return self.jwks_cache[actor]
    def lane(self, actor, method, path):
        if path.startswith("/ops/"): return "hotel:" + actor
        if path.startswith("/admin/") and actor in ("nidhi", "tapti", "kaveri"): return "principal:" + actor
        return "operator"
    def call(self, actor, method, path, body=None, headers=None, run=None, label=None, quiet=False):
        run = run or self.active; self.n += 1
        h = dict(headers or {}); 
        if run is not None: h.setdefault("X-Trace-ID", f"{run.id}.{run.cur}.{self.n}")
        t0 = time.time(); st, out = W.http(actor, method, path, body, h)
        if run is not None and not quiet:
            run.add_event({"dir": "ctl", "kind": "app", "from": self.lane(actor, method, path), "to": actor, "actor": actor, "method": method, "url": path, "req": body, "status": st, "resp": out,
                           "req_headers": {k: v for k, v in h.items() if k in ("X-Request-ID", "X-Timestamp", "DPDP-Extension")}, "t0": t0, "t1": time.time(), "label": label})
        return st, out
    def ingest(self, ev):
        run = self.active
        if run is None: return
        d = ev.get("dir")
        if d == "out":
            host = urllib.parse.urlparse(ev["url"]).hostname; path = urllib.parse.urlparse(ev["url"]).path
            ev.update({"from": ev["actor"], "to": {v: k for k, v in DOM.items()}.get(host, host), "url": path + (("?" + urllib.parse.urlparse(ev["url"]).query) if urllib.parse.urlparse(ev["url"]).query else ""), "kind": "msg"})
            if path in ("/registry",) or path.startswith("/.well-known/"): ev["kind"] = "discovery"
        else: ev["kind"] = "hidden"; ev["to"] = ev["actor"]
        run.add_event(ev)

class Controller:
    def __init__(self, port=8700):
        self.port = port; self.world = World(port); self.engine = E.Engine(self.world); self.scenarios = load_scenarios(); self.runs = {}; self.order = []; self.free = None
        self.requirements = json.load(open(os.path.join(ROOT, "spec", "requirements.json")))
    def new_run(self, scenario, mode="play"):
        r = E.Run(scenario, mode); self.runs[r.id] = r; self.order.append(r.id); return r
    def start_scenario(self, sid, mode="play", fresh=True):
        s = self.scenarios[sid]
        if fresh or not self.world.up: self.world.reset(pull=s.get("world", {}).get("pull", ()), variant=s.get("world", {}))
        run = self.new_run(s, mode); self.world.active = run
        threading.Thread(target=self.engine.execute, args=(run,), daemon=True).start(); return run
    def start_freeplay(self):
        self.world.reset(); run = self.new_run({"id": "FREE", "title": "Free play", "goal": "Use the parties directly.", "steps": [], "tags": ["Free play"], "tier": "core"}); run.status = "done"; run.result = None
        self.world.active = run; self.free = run; return run
    def rules_for(self, ev):
        ids = []
        for m, rx, r in RULES:
            if ev.get("method") == m and re.search(rx, ev.get("url", "").split("?")[0]): ids += r
        err = (ev.get("resp") or {}).get("error") if isinstance(ev.get("resp"), dict) else None
        if err: ids += ERR_RULES.get(err, [])
        for h in (ev.get("req_headers") or {}):
            if h == "DPDP-Extension": ids += ["EXT-002"]
        return sorted(set(ids))
    def schema_for(self, ev):
        for rx, name in PATH_SCHEMA:
            if ev.get("method") == "POST" and re.search(rx, ev.get("url", "").split("?")[0]): return name
        return None
    def jws_view(self, jws):
        try: h = json.loads(V.b64d(jws.split(".")[0])); pl = json.loads(V.b64d(jws.split(".")[1]))
        except Exception: return {"error": "not a compact JWS"}
        keys = []
        for a in P:
            try: keys += self.world.jwks(a)["keys"]
            except Exception: pass
        res = V.Res(); payload = V.check_jws(res, "jws", jws, {"keys": keys}, h.get("typ", ""))
        sch = TYP_SCHEMA.get(h.get("typ")); errs = V.schema_errors(sch, pl) if sch else None
        signer = next((a for a in P if any(k["kid"] == h.get("kid") for k in (self.world.jwks_cache.get(a) or {}).get("keys", []))), None)
        return {"header": h, "payload": pl, "signature_ok": payload is not None and "SIG-002" not in res.failed_ids(), "signer": signer, "schema": sch, "schema_errors": errs,
                "checks": [{"id": a, "ok": b, "msg": c} for a, b, c in res.rows]}
    def party(self):
        out = {}
        for a in P:
            try: st, s = W.http(a, "GET", "/admin/state"); out[a] = s
            except Exception as e: out[a] = {"error": str(e)}
        scan = {a: E.contains_pii(s) for a, s in out.items()}
        return {"states": out, "pii_found": scan, "canaries": len(E.CANARIES)}
    def coverage(self):
        exercised, refused, failed = set(), set(), set()
        for r in self.runs.values():
            for s in r.steps:
                for c in s["checks"]:
                    for q in c["req"]:
                        if c["ok"]: (refused if c["kind"] == "refusal" else exercised).add(q)
                        else: failed.add(q)
            for q, ok in r.verifier_ids.items(): (exercised if ok else failed).add(q)
            refused |= r.refused_ids
        rows = []
        for q in self.requirements:
            i = q["id"]; st = "failed" if i in failed else "exercised" if i in exercised else "refused" if i in refused else "not simulated" if i in ("SEC-001", "SEC-006") else "not exercised"
            rows.append({"id": i, "tier": q["tier"], "section": q["section"], "text": re.sub(r"\*\*|`", "", q["text"]).strip()[:170], "status": st})
        return {"rows": rows, "runs": len(self.runs)}
    STAGES = [("Signatures and keys", ("SIG", "CON")), ("Consent and notice", ("PCA", "NTC", "FLO", "REC")), ("Consent event chain", ("EVT", "STA", "EXP", "WFD", "REP", "LBS", "LCY")),
              ("Relay attestations", ("RLY",)), ("Erasure, receipts and holds", ("RCP", "HLD", "RET", "FAN", "ERQ", "TRG")), ("Rights and sharing", ("RGT", "SHR"))]
    def session_verify(self):
        """Verify, from the live world, every artefact the Consent Managers hold: build its audit bundle and run the offline verifier. Nothing here is scripted."""
        run = self.world.active
        if run is None or not self.world.up: return {"error": "no session is running"}
        found = {}
        for cm in ("nidhi", "tapti"):
            try: st, out = W.http(cm, "GET", "/admin/artefacts")
            except Exception: continue
            for x in (out or {}).get("artefacts", []):
                if x["artefact_id"] not in found or x["events"] > found[x["artefact_id"]][1]: found[x["artefact_id"]] = (cm, x["events"])
        arts = []; stages = {n: {"ok": True, "rows": 0, "failed": [], "ids": set()} for n, _ in self.STAGES}
        for aid, (cm, _) in found.items():
            try: bun = self.engine.bundle(run, {"artefact": aid, "cm": cm, "fiduciaries": ["deccan", "eastern"], "name": "session-" + aid})
            except Exception as e: arts.append({"artefact_id": aid, "error": str(e)}); continue
            r = V.verify_bundle(json.loads(json.dumps(E.plain(bun)))); fam = lambda i: i.split("-")[0]
            for rid, ok, msg in r.rows:
                for n, fams in self.STAGES:
                    if fam(rid) in fams:
                        st_ = stages[n]; st_["rows"] += 1; st_["ids"].add(rid); st_.setdefault("detail", []).append({"id": rid, "ok": ok, "msg": msg, "rec": len(arts) + 1})
                        if not ok: st_["ok"] = False; st_["failed"].append({"artefact_id": aid, "id": rid, "msg": msg})
            pca = E.decode(bun["pca_jws"])
            arts.append({"artefact_id": aid, "cm": cm, "fiduciary": pca["data_fiduciary"]["name"], "events": [E.decode(e)["type"] for e in bun["events"]], "ok": not r.failed_ids(), "failed": sorted(r.failed_ids()), "rows": len(r.rows), "bundle": "session-" + aid})
        pii = self.party()["pii_found"]; leak = {a: v for a, v in pii.items() if v and a not in ("deccan", "eastern", "crm", "sms")}
        out = [{"name": n, "reached": stages[n]["rows"] > 0, "ok": stages[n]["ok"], "rows": stages[n]["rows"], "ids": sorted(stages[n]["ids"]), "failed": stages[n]["failed"][:8], "detail": stages[n].get("detail", [])} for n, _ in self.STAGES]
        out.append({"name": "No personal data at the Consent Managers or registry", "reached": True, "ok": not leak, "rows": len(pii), "ids": ["PRI-002", "BLD-002"], "failed": [{"id": "PRI-002", "msg": f"personal data found at {a}"} for a in leak], "detail": [{"id": "PRI-002", "ok": not v, "msg": f"{a}: " + ("personal data found" if v else "none found")} for a, v in sorted(pii.items())]})
        return {"run": run.id, "artefacts": arts, "stages": out, "ok": all(s["ok"] for s in out if s["reached"]) and all(a.get("ok") for a in arts if "error" not in a)}
    def summary_list(self):
        return [{"id": s["id"], "title": s["title"], "goal": s.get("goal", ""), "tags": s.get("tags", []), "tier": s.get("tier", "core"), "requirements": s.get("requirements", []),
                 "steps": len(s.get("steps", [])), "cast": s.get("cast", {}), "industry": s.get("industry"), "world": s.get("world", {})} for s in self.scenarios.values()]
    def run_view(self, run, since=0):
        evs = [e for e in run.trace if e["seq"] > since and e.get("kind") != "hidden"]
        for e in evs:
            if "rules" not in e: e["rules"] = self.rules_for(e); e["schema_name"] = self.schema_for(e)
        return {"awaiting": run.awaiting, "interactive": run.interactive, "deviated": run.deviated, "summary": run.summary(), "bundle_names": sorted(run.bundles), "steps": run.steps, "events": evs, "scenario": {k: v for k, v in run.scenario.items() if k not in ("steps", "setup")}}
    def export(self, run):
        for e in run.trace:
            if "rules" not in e: e["rules"] = self.rules_for(e); e["schema_name"] = self.schema_for(e)
        return {"format": "dpdp-run/1", "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "disclaimer": DISCLAIMER, "scenario": {k: v for k, v in run.scenario.items() if k not in ("setup",)},
                "result": run.result, "steps": run.steps, "trace": [e for e in run.trace if e.get("kind") != "hidden"], "states": run.states, "bundles": run.bundles}

DISCLAIMER = "This tool demonstrates and tests interoperable behaviour against a test trust root, with synthetic data and test keys. It does not certify compliance with the DPDP Act or Rules."

def make_handler(ctl):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def send(self, code, obj, ctype="application/json"):
            data = obj if isinstance(obj, (bytes, bytearray)) else json.dumps(obj, default=str).encode()
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(data)
        def body(self):
            n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(n).decode() if n else ""
            try: return json.loads(raw) if raw else {}
            except ValueError: return {}
        def do_GET(self): self.route("GET")
        def do_POST(self): self.route("POST")
        def route(self, m):
            u = urllib.parse.urlparse(self.path); path = u.path; q = urllib.parse.parse_qs(u.query)
            try:
                if m == "GET" and not path.startswith("/api/"):
                    f = os.path.join(HERE, "ui", "index.html" if path in ("/", "") else path.lstrip("/").replace("ui/", "", 1))
                    if not os.path.abspath(f).startswith(os.path.join(HERE, "ui")) or not os.path.isfile(f): return self.send(404, {"error": "not found"})
                    return self.send(200, open(f, "rb").read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
                if path == "/api/trace/ingest" and m == "POST": ctl.world.ingest(self.body()); return self.send(204, b"")
                if path == "/api/scenarios": return self.send(200, {"scenarios": ctl.summary_list(), "disclaimer": DISCLAIMER})
                mm = re.fullmatch(r"/api/scenarios/([\w-]+)", path)
                if mm: return self.send(200, ctl.scenarios[mm.group(1)])
                if path == "/api/world": return self.send(200, {"up": ctl.world.up, "actors": [{"name": a, "port": P[a], "domain": DOM[a]} for a in P], "active_run": ctl.world.active.id if ctl.world.active else None})
                if path == "/api/world/reset" and m == "POST": run = ctl.start_freeplay(); return self.send(200, ctl.run_view(run))
                if path == "/api/runs" and m == "POST":
                    b = self.body()
                    if b.get("scenario") == "FREE": return self.send(200, ctl.run_view(ctl.start_freeplay()))
                    return self.send(200, ctl.run_view(ctl.start_scenario(b["scenario"], b.get("mode", "play"))))
                if path == "/api/runs": return self.send(200, {"runs": [ctl.runs[i].summary() for i in ctl.order]})
                mm = re.fullmatch(r"/api/runs/(\w+)(?:/(next|stop|export|auto))?", path)
                if mm:
                    run = ctl.runs.get(mm.group(1))
                    if not run: return self.send(404, {"error": "no such run"})
                    if mm.group(2) == "next":
                        with run.cv: run.allow_next += 1; run.cv.notify_all()
                        return self.send(200, run.summary())
                    if mm.group(2) == "stop": run.stop = True; return self.send(200, run.summary())
                    if mm.group(2) == "auto":
                        with run.cv: run.interactive = False; run.cv.notify_all()
                        return self.send(200, run.summary())
                    if mm.group(2) == "export": return self.send(200, ctl.export(run))
                    return self.send(200, ctl.run_view(run, int(q.get("since", ["0"])[0])))
                if path == "/api/call" and m == "POST":
                    b = self.body(); st, out = ctl.world.call(b["actor"], b.get("method", "GET"), b["path"], b.get("body"), b.get("headers"), label=b.get("label"), quiet=b.get("quiet", False))
                    return self.send(200, {"status": st, "body": out})
                if path == "/api/jws" and m == "POST": return self.send(200, ctl.jws_view(self.body()["jws"]))
                if path == "/api/schema/validate" and m == "POST":
                    b = self.body(); return self.send(200, {"errors": V.schema_errors(b["schema"], b["body"])})
                if path == "/api/principal/act" and m == "POST":
                    b = self.body(); run = ctl.runs.get(b.get("run")) or ctl.world.active; cm = b["cm"]; aw = run.awaiting if run else None
                    if b["kind"] == "decide":
                        body = {"request_id": b["request_id"], "grants": b.get("grants", {})}
                        if b.get("decline"): body["deny"] = True
                        st, out = ctl.world.call(cm, "POST", "/admin/respond", body, run=run, label="Principal's app: decide (you)")
                        if aw and aw.get("key") == b["request_id"]:
                            with run.cv: run.decisions[aw["key"]] = dict(out or {}, grants=b.get("grants", {})); run.cv.notify_all()
                        return self.send(200, {"status": st, "body": out})
                    if b["kind"] == "withdraw":
                        st, out = ctl.world.call(cm, "POST", "/admin/withdraw", {"artefact_id": b["artefact_id"]}, run=run, label="Principal's app: withdraw consent (you)")
                        if aw and aw.get("key") == "wd:" + b["artefact_id"]:
                            with run.cv: run.decisions[aw["key"]] = (st, out); run.cv.notify_all()
                        return self.send(200, {"status": st, "body": out})
                if path == "/api/session/verify": return self.send(200, ctl.session_verify())
                if path == "/api/session/stop" and m == "POST": ctl.world.stop(); ctl.world.active = None; return self.send(200, {"stopped": True})
                if path == "/api/party": return self.send(200, ctl.party())
                if path == "/api/coverage": return self.send(200, ctl.coverage())
                if path == "/api/presets":
                    names = sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(PRESETS_DIR, "*.json")) if not os.path.basename(f).startswith("demo-"))
                    return self.send(200, {"presets": [{"name": n, "schema": n.split("__")[0]} for n in names]})
                if path == "/api/preset": 
                    n = q["name"][0]; f = os.path.join(PRESETS_DIR, os.path.basename(n) + ".json"); return self.send(200, json.load(open(f)))
                if path == "/api/principal":
                    alias = q.get("alias", ["rohan"])[0]; cm = q.get("cm", ["nidhi"])[0]
                    _, inbox = W.http(cm, "GET", f"/admin/inbox?alias={alias}"); _, cons = W.http(cm, "GET", f"/admin/consents?alias={alias}")
                    try: _, rts = W.http(cm, "GET", f"/admin/rights?alias={alias}")
                    except Exception: rts = {"records": []}
                    return self.send(200, {"alias": alias, "cm": cm, "handle": f"{alias}@{DOM[cm]}", "inbox": inbox["requests"], "consents": cons["consents"], "denials": cons["denials"], "rights": (rts or {}).get("records", []), "person": E.PEOPLE.get(alias)})
                if path == "/api/verify" and m == "POST":
                    b = self.body(); run = ctl.runs.get(b.get("run")) if b.get("run") else ctl.world.active
                    bundle = b.get("bundle") or (run.bundles.get(b.get("name")) if run else None)
                    if not bundle: return self.send(404, {"error": "no such bundle"})
                    changed = None
                    if b.get("tamper"):
                        bundle = json.loads(json.dumps(bundle)); h, p, s = bundle["pca_jws"].split("."); d = json.loads(V.b64d(p)); changed = {"purpose": d["purposes"][-1].get("purpose_code"), "description": d["purposes"][-1].get("description"), "was": bool(d["purposes"][-1]["granted"]), "now": not d["purposes"][-1]["granted"]}; d["purposes"][-1]["granted"] = not d["purposes"][-1]["granted"]
                        bundle["pca_jws"] = f"{h}.{V.b64u(V.jcs(d)) if hasattr(V, 'b64u') else __import__('base64').urlsafe_b64encode(V.jcs(d)).rstrip(b'=').decode()}.{s}"
                    r = V.verify_bundle(bundle)
                    return self.send(200, {"ok": not r.failed_ids(), "failed": sorted(r.failed_ids()), "rows": [{"id": a, "ok": bb, "msg": c} for a, bb, c in r.rows], "tampered": bool(b.get("tamper")), "changed": changed if b.get("tamper") else None, "total": len(r.rows)})
                if path == "/api/error-text": return self.send(200, ERR_TEXT)
                return self.send(404, {"error": "no such endpoint", "path": path})
            except Exception as e:
                import traceback; self.send(500, {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]})
    return H

def serve(port=8700, open_world=True):
    ctl = Controller(port); atexit.register(ctl.world.stop)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(ctl)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    if open_world: ctl.start_freeplay()
    return ctl, srv
