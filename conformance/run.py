#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the verifier over conformance/vectors: valid vectors must pass; each invalid vector
must fail with at least its expected requirement IDs. vectors/peer holds peer-level cases (peer.py).
Prints a result by tier: Core, and each extension pack once packs exist (spec/requirements.json `tier`)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from verify import verify_bundle
from peer import verify_peer
D = os.path.join(HERE, "vectors"); bad = 0
reqs = {r["id"]: r.get("tier", "core") for r in json.load(open(os.path.join(os.path.dirname(HERE), "spec", "requirements.json")))}
exercised, failed_req = set(), set()
def run(kind, p, rows, expect):
    global bad
    failed = {r for r, ok, _ in rows if not ok}; exercised.update(r for r, _, _ in rows)
    if expect is None: ok = not failed; failed_req.update(failed); label = "valid  "; tail = "" if ok else sorted(failed)
    else: ok = set(expect) <= failed; label = "invalid"; tail = f"expected {sorted(expect)} got {sorted(failed)}"
    bad += not ok
    print(("PASS" if ok else "FAIL"), label, os.path.basename(p), tail)
for p in sorted(glob.glob(D + "/valid/*.json")):
    r = verify_bundle(json.load(open(p))); run("bundle", p, r.rows, None)
for p in sorted(glob.glob(D + "/invalid/*.json")):
    b = json.load(open(p)); r = verify_bundle(b); run("bundle", p, r.rows, b["expect_fail"])
for p in sorted(glob.glob(D + "/peer/valid/*.json")): run("peer", p, verify_peer(json.load(open(p))), None)
for p in sorted(glob.glob(D + "/peer/invalid/*.json")):
    c = json.load(open(p)); run("peer", p, verify_peer(c), c["expect_fail"])
tiers = sorted({reqs.get(r, "core") for r in exercised}, key=lambda t: (t != "core", t))
print("RESULT", "; ".join(f"{t}: {'FAIL' if any(reqs.get(r, 'core') == t for r in failed_req) else 'PASS'} ({sum(1 for r in exercised if reqs.get(r, 'core') == t)} requirements exercised)" for t in tiers) + ("" if len(tiers) > 1 else "; packs: none exercised"))
sys.exit(1 if bad else 0)
