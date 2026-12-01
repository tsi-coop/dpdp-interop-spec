#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# One command for evaluators.
#   ./run-demo.sh          clean up any earlier run, check the machine, provision four nodes, run Rohan's journey, check duplicates are ignored, verify the records, run the tamper test, run the node checks
#   ./run-demo.sh clean    stop the applications and nodes and delete every demo volume and file in state/
set -euo pipefail
cd "$(dirname "$0")"
[ -f demo.env ] || echo "(no demo.env: using environment variables or automatic search; copy demo.env.example to set the DX Node and spec paths)"
if [ "${1:-}" = "clean" ]; then apps/stop.sh || true; python3 provision.py reset; exit 0; fi
# An earlier run of this demo leaves its containers (dpdp-demo-*) holding ports 8101 to 8104. Remove them first. Only this demo's own resources are touched.
if [ -n "$(docker ps -aq --filter name=dpdp-demo- 2>/dev/null)" ] || ls state/logs/*.pid >/dev/null 2>&1 || pgrep -f "dpdp_app.py --role" >/dev/null; then
  echo "An earlier run of this demo is still up. Cleaning it up first, please wait..."
  apps/stop.sh || true; python3 provision.py reset
fi
python3 preflight.py
python3 provision.py all
apps/start.sh
python3 flow.py all
echo
python3 node_checks.py
echo
echo "Done. The nodes and applications are still running. Open the consoles (see README) or run './run-demo.sh clean' to remove everything."
