# SPDX-License-Identifier: Apache-2.0
"""Shared plumbing for the ILLUSTRATIVE reference implementation (not production code).

Deliberate demo shortcuts (each is a deviation from the spec, listed in simulator/parties/README.md):
  * plain HTTP between services; the DPDP_HOSTS map "dials" https://<name> URLs to local ports
    while names, schemes and host rules are still validated as in the spec (no mTLS: SEC-001);
  * state is in memory; keys are random per run.
"""
import base64, hashlib, json, os, queue, re, sys, threading, time, urllib.error, urllib.request, uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "conformance"))
import verify as V  # noqa: E402  (offline verifier, reused as a library)
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
jcs, sha = V.jcs, V.sha
# Simulator hooks (all inert unless the simulator sets them): an injectable clock and a trace bus.
OFFSET = [float(os.environ.get("DPDP_CLOCK_OFFSET", "0"))]   # seconds; changed at run time through POST /admin/clock
now = lambda: int(time.time() + OFFSET[0])
rfc3339 = lambda t=None: datetime.fromtimestamp(t if t is not None else time.time() + OFFSET[0], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
uid = lambda prefix: f"{prefix}_{uuid.uuid4()}"

TRACE_URL = os.environ.get("DPDP_TRACE_URL"); ACTOR = [os.environ.get("DPDP_ACTOR", "")]
_tl = threading.local(); _q = queue.Queue()
def _trace_worker():
    while True:
        ev = _q.get()
        try: urllib.request.urlopen(urllib.request.Request(TRACE_URL, data=json.dumps(ev, default=str).encode(), headers={"Content-Type": "application/json"}), timeout=2).read()
        except Exception: pass
if TRACE_URL: threading.Thread(target=_trace_worker, daemon=True).start()
def trace(ev):
    """Record one message for the simulator's trace bus. A no-op when DPDP_TRACE_URL is unset, so the demo is unchanged."""
    if TRACE_URL: ev["actor"] = ACTOR[0]; ev["trace"] = getattr(_tl, "trace", None); _q.put(ev)

class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message); self.status, self.code, self.message = status, code, message

class Signer:
    def __init__(self, name):
        self.key = Ed25519PrivateKey.generate(); self.kid = f"{name}-{time.strftime('%Y-%m')}"
    @property
    def jwks(self):
        raw = self.key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return {"keys": [{"kty": "OKP", "crv": "Ed25519", "kid": self.kid, "alg": "EdDSA", "use": "sig", "x": b64u(raw)}]}
    def sign(self, payload, typ):
        h = b64u(jcs({"alg": "EdDSA", "kid": self.kid, "typ": typ})); p = b64u(jcs(payload))
        return f"{h}.{p}.{b64u(self.key.sign(f'{h}.{p}'.encode()))}"

def peek(jws):
    """Unverified payload read, ONLY to find which issuer's key to fetch."""
    try: return json.loads(V.b64d(jws.split(".")[1]))
    except Exception: raise ApiError(400, "ERR_INVALID_REQUEST", "not a compact JWS")

# ---- outbound HTTP (demo dialer) -------------------------------------------------
HOSTS = dict(p.split("=", 1) for p in os.environ.get("DPDP_HOSTS", "").split(",") if "=" in p)

def call(method, url, body=None, timeout=5, ext=None):
    u = urlparse(url)
    if u.hostname not in HOSTS: raise ConnectionError(f"cannot resolve {u.hostname}")
    real = f"http://{HOSTS[u.hostname]}{u.path}" + (f"?{u.query}" if u.query else "")
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {"Content-Type": "application/json", "X-Request-ID": str(uuid.uuid4()), "X-Timestamp": rfc3339(), **({"DPDP-Extension": ext} if ext else {})}
    if TRACE_URL: hdrs["X-Sim-From"] = ACTOR[0]; hdrs.update({"X-Trace-ID": _tl.trace} if getattr(_tl, "trace", None) else {})   # simulator-only headers, not part of the protocol
    req = urllib.request.Request(real, data=data, method=method, headers=hdrs); t0 = time.time()
    shown = {k: v for k, v in hdrs.items() if k in ("X-Request-ID", "X-Timestamp", "DPDP-Extension")}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: raw, status = r.read(), r.status
    except urllib.error.HTTPError as e: raw, status = e.read(), e.code
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        trace({"dir": "out", "method": method, "url": url, "req_headers": shown, "req": body, "status": 0, "resp": {"error": "connection failed", "message": str(e)}, "t0": t0, "t1": time.time()})
        raise ConnectionError(str(e))
    try: parsed = json.loads(raw) if raw else None
    except ValueError: parsed = raw.decode(errors="replace")
    trace({"dir": "out", "method": method, "url": url, "req_headers": shown, "req": body, "status": status, "resp": parsed, "t0": t0, "t1": time.time()})
    return status, parsed

# ---- directory resolution (spec 3.2) ---------------------------------------------
REGISTRY_URL = os.environ.get("DPDP_REGISTRY_URL", "https://registry.dpdp.example/registry")
def registry_jwks():
    return json.load(open(os.path.join(os.environ["DPDP_RUN_DIR"], "registry-jwks.json")))

def _snapshot():
    """DIR-006, DIR-010: signed snapshot, verified against the pinned registry JWKS, at most 24 hours old, and inside its own valid_until."""
    try:
        st, snap = call("GET", REGISTRY_URL)
        res = V.Res(); pl = V.check_jws(res, "registry", snap["snapshot_jws"], registry_jwks(), "dpdp-registry+jwt")
    except (ConnectionError, KeyError, TypeError):
        raise ApiError(503, "ERR_CM_NOT_REGISTERED", "registry unavailable")
    if res.failed_ids() or pl is None or V.schema_errors("registry-snapshot", pl) or now() - pl["iat"] > 86400 or now() > pl.get("valid_until", pl["iat"] + 86400):
        raise ApiError(503, "ERR_CM_NOT_REGISTERED", "registry snapshot invalid or stale")
    return pl

def registry_entries(): return _snapshot()["entries"]

_ROLES = {"t": 0.0, "nodes": []}
def registry_nodes():
    """DIR-009: every party's role, from the verified snapshot. Roles are fixed (ROL-001), so the answer is kept for 30 seconds."""
    if time.time() - _ROLES["t"] > 30: _ROLES.update(t=time.time(), nodes=_snapshot().get("nodes", []))
    return _ROLES["nodes"]

PEER_PATHS = ("/dpdp/v1/", "/processor/")
def peer_facing(path): return path.startswith(PEER_PATHS) or path in ("/erasure", "/correction")

def role_lock(caller, callee):
    """ROL-002 to ROL-009 at the receiving end, from the registry's roles. The caller is named by the simulator's X-Sim-From header, which stands in for
    the mTLS peer identity (SEC-001) that the demo does not do. A fiduciary calling a fiduciary is left to the sharing pack's own checks (ROL-007, SHR-002)."""
    nodes = registry_nodes()
    if not nodes: return   # a registry without nodes[] says nothing about roles
    from peer import reference_role_call
    rid, outcome = reference_role_call(nodes, caller, callee, live_share=True)
    if outcome != "ALLOWED":
        by = {n["node_id"]: n["role"] for n in nodes}
        raise ApiError(403, "ERR_ROLE_NOT_PERMITTED", f"a {by.get(caller, 'unregistered')} node may not call a {by.get(callee, 'unregistered')} node ({rid})")

def resolve_cm(domain=None, cm_id=None):
    """DIR-001/002/005/007 and CON-005: registry status, then the CM's own directory entry (by domain or by cm_id).
    A RETIRED entry routes to its successor (at most three hops); SUSPENDED and REVOKED are never followed."""
    entries = registry_entries()
    reg = next((e for e in entries if (e["domain"] == domain if domain else e["cm_id"] == cm_id)), None)
    seen, follows = set(), 0
    while reg and reg["status"] == "RETIRED":
        nxt = reg.get("successor_cm_id")
        if not nxt or follows == 3 or reg["cm_id"] in seen: reg = None; break
        seen.add(reg["cm_id"]); follows += 1
        reg = next((e for e in entries if e["cm_id"] == nxt), None)
    if not reg or reg["status"] not in ("ACTIVE", "RETIRING"): raise ApiError(403, "ERR_CM_NOT_REGISTERED", "consent manager not registered or not active")
    domain = reg["domain"]
    try: st, entry = call("GET", f"https://{domain}/.well-known/dpdp-cm")
    except ConnectionError: raise ApiError(403, "ERR_CM_NOT_REGISTERED", "directory entry unreachable")
    ok = st == 200 and isinstance(entry, dict) and not V.schema_errors("cm-directory-entry", entry) \
        and entry["domain"] == domain and entry["cm_id"] == reg["cm_id"] and entry["status"] in ("ACTIVE", "RETIRING") \
        and all(urlparse(entry[k]).hostname == domain or (urlparse(entry[k]).hostname or "").endswith("." + domain) for k in ("api_base_url", "jwks_uri"))
    if not ok: raise ApiError(403, "ERR_CM_NOT_REGISTERED", "directory entry invalid or inconsistent with registry")
    st, jwks = call("GET", entry["jwks_uri"])
    return entry, jwks

def host_on(url, domain):
    h = urlparse(url).hostname or ""; return h == domain or h.endswith("." + domain)

def jwks_for_iss(iss):
    st, jwks = call("GET", iss.rstrip("/") + "/.well-known/jwks.json"); return jwks

# ---- PII guard (BLD-001/002 + ERR_PII_IN_PAYLOAD) ------------------------------------
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_SKIP = re.compile(r"^([0-9a-f]{64}|[\w-]+\.[\w-]+\.[\w-]+|https://\S+)$")  # sha256, compact JWS, URL
_PII = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?<!\w)\+?\d[\d -]{8,}\d(?!\w)")  # heuristic: e-mail or phone-like digit run
def looks_like_pii(s): return not _SKIP.match(s) and bool(_PII.search(_UUID.sub("", s)))
def _walk(o, skip=("handle",)):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in skip: yield from _walk(v)
    elif isinstance(o, list):
        for v in o: yield from _walk(v)
    elif isinstance(o, str): yield o

def validate_body(schema, body):
    if any(looks_like_pii(s) for s in _walk(body)): raise ApiError(400, "ERR_PII_IN_PAYLOAD", "payload appears to contain personal data")
    errs = V.schema_errors(schema, body)
    if errs:
        if any("Additional properties" in e for e in errs): raise ApiError(400, "ERR_PII_IN_PAYLOAD", "unexpected fields in payload")
        if isinstance(body, dict) and "handle" in body and \
           not re.match(r"^[a-z0-9._-]{1,64}@([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$", str(body.get("handle"))):
            raise ApiError(400, "ERR_INVALID_HANDLE_FORMAT", "invalid consent handle")
        raise ApiError(400, "ERR_INVALID_REQUEST", errs[0][:200])

# ---- tiny HTTP server --------------------------------------------------------------
class App:
    def __init__(self, name, port):
        self.name, self.port, self.routes, self.seen, self.log, self.lock = name, port, {}, {}, [], threading.Lock()
        self.extensions = []   # extension packs supported (DIR-008); the demo implements Core only
        self.faults = []       # simulator: injected faults [{"path", "action", "ms", "status", "code", "remaining"}]
        self.state_fn = None   # simulator: what this party holds, for the party view
        self.route("GET", "/admin/clock")(lambda b, q: (200, {"offset": OFFSET[0]}))
        def set_clock(b, q): OFFSET[0] = float((b or {}).get("offset", 0)); return 200, {"offset": OFFSET[0]}
        self.route("POST", "/admin/clock")(set_clock)
        self.route("GET", "/admin/fault")(lambda b, q: (200, {"faults": self.faults}))
        def add_fault(b, q):
            if (b or {}).get("clear"): self.faults.clear(); return 200, {"faults": []}
            self.faults.append({"path": b.get("path", "/dpdp/v1/"), "action": b.get("action", "error"), "ms": b.get("ms", 0), "status": b.get("status", 503),
                                "code": b.get("code", "ERR_PROCESSOR_UNREACHABLE"), "remaining": b.get("count", -1)}); return 200, {"faults": self.faults}
        self.route("POST", "/admin/fault")(add_fault)
        def admin_call(b, q):   # simulator: make this party send a call, as a party that has gone wrong or been misconfigured might. The status and body come back as they were.
            try: return call((b or {}).get("method", "POST"), b["url"], b.get("body"))
            except ConnectionError as e: raise ApiError(502, "ERR_INVALID_REQUEST", str(e))
        self.route("POST", "/admin/call")(admin_call)
        self.route("GET", "/admin/state")(lambda b, q: (200, self.state_fn() if self.state_fn else {"note": "this party publishes no state"}))
    def route(self, method, path):
        def deco(fn): self.routes[(method, path)] = fn; return fn
        return deco
    def serve(self):
        app = self
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def _do(self, method):
                u = urlparse(self.path); n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n).decode() if n else ""
                status, out = 200, None; t0 = time.time(); body = None
                _tl.trace = self.headers.get("X-Trace-ID")
                try:
                    fn = app.routes.get((method, u.path))
                    if not fn: raise ApiError(404, "ERR_INVALID_REQUEST", "no such endpoint")
                    if TRACE_URL and ACTOR[0] != "registry" and self.headers.get("X-Sim-From") and peer_facing(u.path): role_lock(self.headers["X-Sim-From"], ACTOR[0])   # ROL-009
                    if not (u.path.startswith("/admin/") or u.path == "/healthz"):   # simulator fault injection never touches the control plane
                        for f in list(app.faults):
                            if u.path.startswith(f["path"]) and f["remaining"] != 0:
                                if f["remaining"] > 0: f["remaining"] -= 1
                                if f["action"] == "delay": time.sleep(f["ms"] / 1000)
                                elif f["action"] == "drop": self.close_connection = True; return   # the caller sees a dropped connection
                                else: raise ApiError(f["status"], f["code"], "injected fault")
                    ext = self.headers.get("DPDP-Extension")   # EXT-002: the demo supports Core only, so any pack header is refused, never ignored
                    if ext and not re.fullmatch(r"[a-z][a-z0-9-]{1,40}/[1-9][0-9]{0,2}", ext): raise ApiError(400, "ERR_INVALID_REQUEST", "malformed DPDP-Extension header")
                    if ext and ext not in app.extensions: raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", f"{ext} is not supported by this service")
                    if method == "POST" and (u.path.startswith("/dpdp/v1/") or u.path == "/erasure"): app.replay_check(self.headers)
                    try: body = json.loads(raw) if raw else None
                    except ValueError: raise ApiError(400, "ERR_INVALID_REQUEST", "body is not JSON")
                    shown = raw if not any(looks_like_pii(x) for x in _walk(body)) else json.dumps({"redacted": "payload failed the PII guard and is not logged (BLD-002)"})
                    with app.lock: app.log.append({"t": rfc3339(), "method": method, "path": u.path, "body": shown})
                    status, out = fn(body, parse_qs(u.query))
                except ApiError as e: status, out = e.status, {"error": e.code, "message": e.message}
                except Exception as e: status, out = 500, {"error": "ERR_INVALID_REQUEST", "message": f"internal: {type(e).__name__}"}
                if TRACE_URL and not (u.path.startswith("/admin/") or u.path.startswith("/ops/") or u.path == "/healthz" or u.path == "/.well-known/jwks.json"):
                    trace({"dir": "in", "method": method, "url": u.path + (("?" + u.query) if u.query else ""), "from": self.headers.get("X-Sim-From"),
                           "req_headers": {k: v for k, v in self.headers.items() if k in ("X-Request-ID", "X-Timestamp", "DPDP-Extension")}, "req": body, "status": status, "resp": out, "t0": t0, "t1": time.time()})
                data = json.dumps(out).encode() if out is not None else b""
                self.send_response(status); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
            def do_GET(self): self._do("GET")
            def do_POST(self): self._do("POST")
        ThreadingHTTPServer((os.environ.get("DPDP_BIND", "127.0.0.1"), self.port), H).serve_forever()
    def replay_check(self, h):
        """SEC-002: X-Request-ID (UUIDv4) + X-Timestamp; duplicates rejected within 15 minutes."""
        rid, ts = h.get("X-Request-ID"), h.get("X-Timestamp")
        try: uuid.UUID(rid, version=4); t = V.ts(ts)
        except Exception: raise ApiError(400, "ERR_INVALID_REQUEST", "missing or invalid X-Request-ID / X-Timestamp")
        if abs(t - now()) > 900: raise ApiError(400, "ERR_REPLAY_DETECTED", "stale or future X-Timestamp")
        with self.lock:
            self.seen = {k: v for k, v in self.seen.items() if v > time.time() - 900}
            if rid in self.seen: raise ApiError(409, "ERR_REPLAY_DETECTED", "duplicate X-Request-ID")
            self.seen[rid] = time.time()
        # NOTE: also the place a real CM enforces mTLS peer identity (SEC-001): not done in the demo.

def verify_chain(pca_jws, event_jwss, jwks):
    """Full offline check via the conformance verifier; map failures to protocol error codes."""
    r = V.verify_bundle({"jwks": jwks, "pca_jws": pca_jws, "events": event_jwss, "exported_at": rfc3339()})
    bad = r.failed_ids()
    if "SIG-004" in bad: raise ApiError(409, "ERR_ARTEFACT_EXPIRED", "artefact outside its validity window")
    if bad & {"EVT-001", "STA-001"}: raise ApiError(409, "ERR_EVENT_CHAIN_BROKEN", "event chain invalid")
    if bad: raise ApiError(401, "ERR_INVALID_JWS_SIGNATURE", "artefact failed verification: " + ",".join(sorted(bad)))

def pack_call(entry, ext, path, body, method="POST"):
    """EXT-001: never send a pack's message to a peer whose directory entry does not list the pack."""
    if ext not in entry.get("extensions", []): raise ApiError(501, "ERR_EXTENSION_UNSUPPORTED", f"peer does not advertise {ext}")
    return call(method, entry["api_base_url"] + path, body, ext=ext)

def main_args(extra):
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--extension", action="append", default=[], help="an extension pack this service implements, name/major")
    for a in extra: ap.add_argument(a[0], **a[1])
    return ap.parse_args()
