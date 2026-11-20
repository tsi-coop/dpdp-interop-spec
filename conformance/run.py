#!/usr/bin/env python3
"""Run the verifier over conformance/vectors: valid vectors must pass; each invalid vector
must fail with at least its expected requirement IDs."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify import verify_bundle
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors"); bad = 0
for p in sorted(glob.glob(D + "/valid/*.json")):
    r = verify_bundle(json.load(open(p))); ok = not r.failed_ids(); bad += not ok
    print(("PASS" if ok else "FAIL"), "valid  ", os.path.basename(p), "" if ok else sorted(r.failed_ids()))
for p in sorted(glob.glob(D + "/invalid/*.json")):
    b = json.load(open(p)); r = verify_bundle(b); exp = set(b["expect_fail"])
    ok = exp <= r.failed_ids(); bad += not ok
    print(("PASS" if ok else "FAIL"), "invalid", os.path.basename(p), f"expected {sorted(exp)} got {sorted(r.failed_ids())}")
sys.exit(1 if bad else 0)
