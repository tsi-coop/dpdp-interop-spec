#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check this machine can run the demo. Prints one line per check and exits non-zero if any required check fails."""
import shutil, socket, subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "lib")); import config
bad = []
def row(ok, what, fix=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {what}" + (f"\n       -> {fix}" if not ok and fix else "")); 
    if not ok: bad.append(what)
def run(*c):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=30)
    except Exception: return None

print("Checking this machine for the DPDP four-node demo\n\nSettings in use (change them in demo.env, or with environment variables):")
for k, v in config.SETTINGS: print(f"  {k:15} {v if v else 'NOT FOUND'}")
print()
row(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]} (3.9 or newer)", "install Python 3.9+")
try: import cryptography; row(True, f"python 'cryptography' package {cryptography.__version__}")
except ImportError: row(False, "python 'cryptography' package", "pip install cryptography")
try: import jsonschema; from jsonschema import Draft202012Validator; row(True, "python 'jsonschema' package (version 4 or later)")
except ImportError: row(False, "python 'jsonschema' package, version 4 or later (the spec's verifier uses it)", "Ubuntu 24.04: sudo apt install python3-jsonschema. Older systems, once: sudo apt install python3-venv python3-pip && python3 -m venv ~/dpdp-interop-spec-eval/.venv && source ~/dpdp-interop-spec-eval/.venv/bin/activate && pip install jsonschema cryptography (in a new terminal, run only the source line first)")
row(bool(shutil.which("docker")), "docker command", "install Docker Engine or Docker Desktop")
r = run("docker", "compose", "version"); row(bool(r and r.returncode == 0), "docker compose v2 (" + ((r.stdout.strip() if r else "") or "not found") + ")", "install the Docker Compose v2 plugin")
r = run("docker", "info"); row(bool(r and r.returncode == 0), "docker daemon reachable by this user", "start Docker, or add your user to the docker group")
r = run("docker", "image", "inspect", config.DX_IMAGE); row(bool(r and r.returncode == 0), f"DX Node image {config.DX_IMAGE}",
    "build it: cd <tsi-dx-node checkout> && mvn -q clean package -DskipTests && docker build -t " + config.DX_IMAGE + " .   (needs JDK 17 and Maven; commit 'branding' or later), or set DX_IMAGE")
row(bool(config.SPEC_REPO), f"specification repo with conformance/verify.py ({config.SPEC_REPO or 'not found'})", "set DPDP_SPEC_REPO=/path/to/dpdp-interop-spec")
row(bool(config.DX_NODE_REPO), f"DX Node repo with db/01_init.sql ({config.DX_NODE_REPO or 'not found'})", "set DX_NODE_REPO=/path/to/tsi-dx-node")
# An earlier run of this demo holds these ports. That is not a problem: ./run-demo.sh clears it before it starts.
r = run("docker", "ps", "-aq", "--filter", "name=dpdp-demo-")
pg = run("pgrep", "-f", "dpdp_app.py --role")
earlier = bool(r and r.stdout.strip()) or bool(list((pathlib.Path(__file__).resolve().parent / "state" / "logs").glob("*.pid"))) or bool(pg and pg.stdout.strip())
for port in (8101, 8102, 8103, 8104, 8201, 8202, 8203, 8204, 8301, 8302, 8303, 8304):
    s = socket.socket(); s.settimeout(0.5); busy = s.connect_ex(("127.0.0.1", port)) == 0; s.close()
    if busy and earlier: print(f"  ok   port {port} is held by an earlier run of this demo (./run-demo.sh clears it)")
    else: row(not busy, f"port {port} is free", "another program is listening there. Stop it, then run this again")
print()
if bad: print(f"{len(bad)} check(s) failed. Fix them and run this again."); sys.exit(1)
print("All checks passed.")
