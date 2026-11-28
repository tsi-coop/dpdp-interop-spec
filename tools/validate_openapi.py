#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the OpenAPI descriptions in openapi/ against the OpenAPI 3.1 meta-schema, resolving their $refs into schemas/.
Needs: pip install openapi-spec-validator pyyaml"""
import glob, os, pathlib, sys
import yaml
from openapi_spec_validator import validate
ROOT = pathlib.Path(__file__).resolve().parent.parent
bad = 0
for f in sorted(glob.glob(str(ROOT / "openapi" / "*.yaml"))):
    try:
        validate(yaml.safe_load(open(f)), base_uri=pathlib.Path(f).resolve().as_uri())
        print("PASS", os.path.relpath(f, ROOT))
    except Exception as e:
        bad += 1; print("FAIL", os.path.relpath(f, ROOT), "::", type(e).__name__, str(e).splitlines()[0][:300])
sys.exit(1 if bad else 0)
