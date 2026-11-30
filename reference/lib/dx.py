# SPDX-License-Identifier: Apache-2.0
"""Small helpers over the DX Node HTTP API (admin and client), standard library only."""
import json, urllib.request, urllib.error, uuid, base64, time

NS = uuid.UUID("99f8fe07-6f09-5ea5-8ff1-cb63ce471299")
def contract_id(service, owner_node_id, version="1"): return str(uuid.uuid5(NS, f"{version}|{service}|{owner_node_id}"))

def post(url, body, headers=None, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: raw, code = r.read(), r.status
    except urllib.error.HTTPError as e: raw, code = e.read(), e.code
    try: return code, json.loads(raw) if raw else None
    except ValueError: return code, raw.decode(errors="replace")

class Node:
    def __init__(self, name, url, node_id, role, token, email="admin@example.org", password="Passw0rd!x"):
        self.name, self.url, self.node_id, self.role, self.token = name, url, node_id, role, token
        self.email, self.password, self.jwt = email, password, None
    def setup(self, fqdn, port=8080):
        code, r = post(self.url + "/api/admin/registeradmin", {"node_id": self.node_id, "node_role": self.role, "fqdn": fqdn, "network_port": port,
                       "username": "admin", "email": self.email, "password": self.password, "confirm": self.password, "setup_token": self.token})
        if code not in (201, 409): raise RuntimeError(f"{self.name} setup failed {code}: {r}")
        return code
    def login(self):
        code, r = post(self.url + "/api/admin/login", {"_func": "admin_login", "email": self.email, "password": self.password})
        if code != 200: raise RuntimeError(f"{self.name} login failed {code}: {r}")
        self.jwt = r["token"]; return self.jwt
    def admin(self, endpoint, func, **kw):
        if not self.jwt: self.login()
        code, r = post(f"{self.url}/api/admin/{endpoint}", {"_func": func, **kw}, {"Authorization": f"Bearer {self.jwt}"})
        if code == 401: self.login(); code, r = post(f"{self.url}/api/admin/{endpoint}", {"_func": func, **kw}, {"Authorization": f"Bearer {self.jwt}"})
        return code, r
    def must(self, endpoint, func, **kw):
        code, r = self.admin(endpoint, func, **kw)
        if code >= 400: raise RuntimeError(f"{self.name} {func} failed {code}: {r}")
        return r

class Client:
    """An application's view of its own node (Client API)."""
    def __init__(self, url, key, secret): self.url, self.h = url + "/api/client/dx", {"X-API-Key": key, "X-API-Secret": secret}
    def call(self, func, **kw): return post(self.url, {"_func": func, **kw}, self.h)
    def send(self, service, owner_node_id, envelope, name=None):
        data = base64.b64encode(json.dumps(envelope).encode()).decode()
        code, r = self.call("initiate_transfer", contract_id=contract_id(service, owner_node_id),
                            file_name=(name or f"{service}-{envelope['message_id'][:8]}") + ".json", file_data=data)
        if code >= 300: raise RuntimeError(f"send {service} to {owner_node_id}: {code} {r}")
        return r
    def sync(self, service, owner_node_id, envelope, trace_id=None, deadline_ms=None):
        """A sync call to a profile service: the node forwards it to the owner's responder and returns the reply envelope."""
        kw = {k: v for k, v in (("trace_id", trace_id), ("deadline_ms", deadline_ms)) if v}
        code, r = self.call("execute_sync_request", contract_id=contract_id(service, owner_node_id), request_payload=envelope, **kw)
        if code >= 300 or not isinstance(r, dict) or "response_payload" not in r: raise RuntimeError(f"sync {service} to {owner_node_id}: {code} {r}")
        return r["response_payload"]
    def collect(self, limit=50):
        code, r = self.call("collect", limit=limit)
        return r if code == 200 else {"arrivals": []}
    def ack(self, seqs): return self.call("acknowledge", arrival_seqs=seqs)

def responder_verified(secret, contract, headers, body, max_skew_ms=300000):
    """A responder's check on a call from its node (C10): v1= HMAC-SHA256 over 'v1', contract id, timestamp and the body's SHA-256, within the allowed skew."""
    import hashlib, hmac
    ts, sig = headers.get("X-DX-Timestamp") or "", headers.get("X-DX-Signature") or ""
    if headers.get("X-DX-Contract-Id") != contract or not ts.isdigit() or abs(time.time() * 1000 - int(ts)) > max_skew_ms: return False
    want = "v1=" + hmac.new(secret.encode(), f"v1\n{contract}\n{ts}\n{hashlib.sha256(body).hexdigest()}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(want, sig)

def envelope(service, body, artefacts=None, correlation_id=None):
    return {"dpdp": "1.0", "service": service, "message_id": str(uuid.uuid4()), "correlation_id": correlation_id or str(uuid.uuid4()),
            "sent_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "artefacts": artefacts or [], "body": body}
