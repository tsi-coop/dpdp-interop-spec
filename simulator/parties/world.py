#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The cast of the reference network, shared by the demo scenario and the Simulator.

Three Consent Managers, two fiduciaries, two processors and a registry, each a separate process on its own port.
`DPDP_HOSTS` "dials" https://<name> URLs to those local ports. Plain HTTP, test keys, synthetic data."""
import json, os, subprocess, sys, time, urllib.error, urllib.request, uuid
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
P = dict(registry=9100, nidhi=9101, kaveri=9102, deccan=9103, crm=9104, sms=9105, tapti=9106, eastern=9107)
DOM = dict(registry="registry.dpdp.example", nidhi="nidhicm.example.in", kaveri="kavericm.example.in", tapti="tapticm.example.in",
           deccan="deccanhotels.example.in", eastern="eastern.example.in", crm="crm.deccanhotels.example.in", sms="sms.deccanhotels.example.in")

DEFAULT_DOM = dict(DOM)
DEFAULT_F = {"fid": "IN-DF-DECCAN-8821", "name": "Deccan Grand Hotels Pvt Ltd", "domain": DOM["deccan"], "desk": "Hotel desk"}
DEFAULT_T = {"fid": "IN-DF-EASTERN-4410", "name": "Eastern Travel Pvt Ltd", "domain": DOM["eastern"]}
CAST_VARIANT = [DEFAULT_F, DEFAULT_T]   # the fiduciary and the transferee of the world last started

def http(svc, method, path, body=None, headers=None, timeout=10):
    h = {"Content-Type": "application/json", "X-Request-ID": str(uuid.uuid4()), "X-Timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    h.update(headers or {})
    req = urllib.request.Request(f"http://127.0.0.1:{P[svc]}{path}", method=method, headers=h, data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: raw, st = r.read(), r.status
    except urllib.error.HTTPError as e: raw, st = e.read(), e.code
    return st, (json.loads(raw) if raw else None)

def start(procs, rundir, trace_url=None, pull=(), variant=None):
    """Start every party. With trace_url, each party also posts every message it sends and receives to it (the Simulator's trace bus)."""
    variant = variant or {}; F = dict(DEFAULT_F, **(variant.get("fiduciary") or {})); T = dict(DEFAULT_T, **(variant.get("transferee") or {})); CAST_VARIANT[:] = [F, T]
    DOM.update(DEFAULT_DOM); DOM.update(deccan=F["domain"], crm="crm." + F["domain"], sms="sms." + F["domain"], eastern=T["domain"])   # a scenario may rename the fiduciary and the transferee
    extra = [x for p_ in variant.get("purposes", []) for x in ("--purpose", p_)]
    base = dict(os.environ, DPDP_RUN_DIR=rundir, PYTHONWARNINGS="ignore", DPDP_HOSTS=",".join(f"{DOM[k]}=127.0.0.1:{P[k]}" for k in DOM))
    if trace_url: base["DPDP_TRACE_URL"] = trace_url
    def run(script, *args):
        name = next(k for k, v in P.items() if str(v) == args[args.index("--port") + 1])
        procs.append(subprocess.Popen([sys.executable, os.path.join(HERE, "ref", script), *args], env=dict(base, DPDP_ACTOR=name)))
    run("registry.py", "--port", str(P["registry"]), "--entry", "IN-DPB-CM-0014:nidhicm.example.in:ACTIVE", "--entry", "IN-DPB-CM-0029:kavericm.example.in:ACTIVE", "--entry", "IN-DPB-CM-0031:tapticm.example.in:ACTIVE",
        "--node", "nidhi:CM:cm_id=IN-DPB-CM-0014", "--node", "kaveri:CM:cm_id=IN-DPB-CM-0029", "--node", "tapti:CM:cm_id=IN-DPB-CM-0031",
        "--node", "deccan:DF:intermediary_cm_id=IN-DPB-CM-0029,declared_processors=crm+sms", "--node", "eastern:DF:intermediary_cm_id=IN-DPB-CM-0031",
        "--node", "crm:DP", "--node", "sms:DP")
    for _ in range(50):
        if os.path.exists(os.path.join(rundir, "registry-jwks.json")): break
        time.sleep(0.1)
    run("cm.py", "--port", str(P["nidhi"]), "--domain", DOM["nidhi"], "--cm-id", "IN-DPB-CM-0014", "--principal", "rohan", "--principal", "asha", "--principal", "priya", "--principal", "vikram", "--principal", "ishaan", "--principal", "divya", "--extension", "representation/1", "--extension", "lifecycle/1", "--extension", "rights-grievance/1", "--extension", "fiduciary-sharing/1")
    run("cm.py", "--port", str(P["tapti"]), "--domain", DOM["tapti"], "--cm-id", "IN-DPB-CM-0031", "--principal", "meera", "--extension", "lifecycle/1", "--extension", "fiduciary-sharing/1")
    run("cm.py", "--port", str(P["kaveri"]), "--domain", DOM["kaveri"], "--cm-id", "IN-DPB-CM-0029", "--extension", "representation/1", "--extension", "lifecycle/1", "--extension", "rights-grievance/1", "--extension", "fiduciary-sharing/1", "--fiduciary", f"{F['fid']}=https://{DOM['deccan']}")
    run("processor.py", "--port", str(P["crm"]), "--id", "proc_crm_01", "--domain", DOM["crm"], "--keeps-logs", "--extension", "lawful-basis/1", "--extension", "rights-grievance/1", *extra)
    run("processor.py", "--port", str(P["sms"]), "--id", "proc_sms_01", "--domain", DOM["sms"], *extra, "--purpose", "LOYALTY_MARKETING", *(["--pull-from", f"https://{DOM['deccan']}"] if "sms" in pull else []))
    run("fiduciary.py", "--port", str(P["deccan"]), "--domain", DOM["deccan"], "--fid", F["fid"], "--name", F["name"], "--extension", "representation/1", "--extension", "lawful-basis/1", "--extension", "lifecycle/1", "--extension", "rights-grievance/1", "--extension", "fiduciary-sharing/1",
        "--cm-domain", DOM["kaveri"], "--cm-id", "IN-DPB-CM-0029", "--processor", f"proc_crm_01=https://{DOM['crm']}", "--processor", f"proc_sms_01=https://{DOM['sms']}", *(["--pull-processor", "proc_sms_01"] if "sms" in pull else []))
    run("fiduciary.py", "--port", str(P["eastern"]), "--domain", DOM["eastern"], "--fid", T["fid"], "--name", T["name"], "--extension", "fiduciary-sharing/1",
        "--cm-domain", DOM["tapti"], "--cm-id", "IN-DPB-CM-0031")   # the transferee: a second fiduciary on a different CM-B

def wait_ready():
    for svc in P:
        for _ in range(100):
            try:
                if http(svc, "GET", "/healthz")[0] == 200: break
            except OSError: time.sleep(0.1)
        else: raise SystemExit(f"{svc} did not start")
