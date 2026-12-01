# SPDX-License-Identifier: Apache-2.0
"""Where the two repositories this demo needs live, and which node image to run.

Settings come from, in this order: environment variables, then the file demo.env next to this folder (copy demo.env.example),
then automatic search (folders next to this one, ~/opensource, ~).

  DPDP_SPEC_REPO   the dpdp-interop-spec checkout (for conformance/verify.py and the JSON Schemas)
  DX_NODE_REPO     the tsi-dx-node checkout (only its db/ folder is used here, to create each node's database)
  DX_IMAGE         the DX Node image to run (default tsi-dx-node:v0.4-sync)
"""
import os, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent

def _load_env_file():
    f = HERE / "demo.env"
    if not f.exists(): return
    for line in f.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line: continue
        k, v = line.split("=", 1); k = k.strip(); v = v.strip().strip('"').strip("'")
        if v and k not in os.environ: os.environ[k] = os.path.expandvars(os.path.expanduser(v))
_load_env_file()

def _find(env, names, marker):
    v = os.environ.get(env)
    # search: next to the spec checkout this folder lives in (the evaluator's own folder), then ~/opensource, then ~
    cands = [pathlib.Path(v).expanduser()] if v else [p / n for p in (HERE.parent, HERE.parent.parent, pathlib.Path.home() / "opensource", pathlib.Path.home()) for n in names]
    for c in cands:
        if (c / marker).exists(): return c.resolve()
    return None

SPEC_REPO = pathlib.Path(os.environ["DPDP_SPEC_REPO"]).expanduser().resolve() if os.environ.get("DPDP_SPEC_REPO") else None
if not SPEC_REPO and (HERE / "conformance" / "verify.py").exists(): SPEC_REPO = HERE   # this folder lives inside the spec repo: use that checkout
if not SPEC_REPO: SPEC_REPO = _find("DPDP_SPEC_REPO", ["dpdp-interop-spec"], "conformance/verify.py")
DX_NODE_REPO = _find("DX_NODE_REPO", ["tsi-dx-node"], "db/01_init.sql")
DX_IMAGE = os.environ.get("DX_IMAGE", "tsi-dx-node:v0.4-sync")
CONFORMANCE = (SPEC_REPO / "conformance") if SPEC_REPO else None
SETTINGS = [("DPDP_SPEC_REPO", SPEC_REPO), ("DX_NODE_REPO", DX_NODE_REPO), ("DX_IMAGE", DX_IMAGE), ("settings file", (HERE / "demo.env") if (HERE / "demo.env").exists() else "none (using environment or automatic search)")]

def require():
    miss = []
    if not SPEC_REPO: miss.append("DPDP_SPEC_REPO (a dpdp-interop-spec checkout containing conformance/verify.py)")
    if not DX_NODE_REPO: miss.append("DX_NODE_REPO (a tsi-dx-node checkout containing db/01_init.sql)")
    if miss: raise SystemExit("Cannot find: " + "; ".join(miss) + ". Set the environment variable(s) and run again.")
