#!/usr/bin/env python3
"""Tiny local server for the recording: serves stage.html and runs a fixed set of demo commands, streaming their output."""
import json, pathlib, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = sys.executable
CMDS = {
    "reset": [PY, "provision.py", "reset"], "up": [PY, "provision.py", "up"], "setup": [PY, "provision.py", "setup"], "identity": [PY, "provision.py", "identity"],
    "registry": [PY, "provision.py", "registry"], "data": [PY, "provision.py", "data"], "apps": [PY, "provision.py", "apps"], "start_apps": ["bash", "apps/start.sh"],
    "checkin": [PY, "flow.py", "checkin"], "decide": [PY, "flow.py", "decide"], "withdraw": [PY, "flow.py", "withdraw"], "verify": [PY, "flow.py", "verify"],
}
BUF, STATE = [], {"running": None, "n": 0}
def run(name):
    STATE["running"] = name; BUF.append(f"$ {' '.join(CMDS[name][1:]) if CMDS[name][0]==PY else ' '.join(CMDS[name])}")
    p = subprocess.Popen(CMDS[name], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        line = line.rstrip()
        if line.startswith((" Container", " Volume", " Network")) : continue
        BUF.append(line)
    p.wait(); STATE["running"] = None
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def j(self, o, c=200):
        b = json.dumps(o).encode(); self.send_response(c); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path in ("/", "/stage.html"):
            b = (pathlib.Path(__file__).parent / "stage.html").read_bytes(); self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        if u.path == "/api/run":
            name = q.get("cmd", [""])[0]
            if name not in CMDS or STATE["running"]: return self.j({"error": "unknown or busy"}, 400)
            threading.Thread(target=run, args=(name,), daemon=True).start(); time.sleep(0.05); return self.j({"started": name})
        if u.path == "/api/out":
            since = int(q.get("since", ["0"])[0]); return self.j({"lines": BUF[since:], "next": len(BUF), "running": STATE["running"]})
        if u.path == "/api/clear": BUF.clear(); return self.j({"ok": True})
        self.j({"error": "not found"}, 404)
if __name__ == "__main__": ThreadingHTTPServer(("127.0.0.1", 8300), H).serve_forever()
