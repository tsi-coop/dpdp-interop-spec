#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# One command for evaluators.
#   ./run-demo.sh          check the machine, provision four nodes, run Rohan's journey, check duplicates are ignored, verify the records, run the tamper test, run the node checks
#   ./run-demo.sh clean    stop the applications and nodes and delete every demo volume and file in state/
set -euo pipefail
cd "$(dirname "$0")"
[ -f demo.env ] || echo "(no demo.env: using environment variables or automatic search; copy demo.env.example to set the DX Node and spec paths)"
if [ "${1:-}" = "clean" ]; then apps/stop.sh || true; python3 provision.py reset; exit 0; fi
python3 preflight.py
python3 provision.py all
apps/start.sh
python3 flow.py all
echo
python3 node_checks.py
echo
echo "Done. The nodes and applications are still running. Open the consoles (see README) or run './run-demo.sh clean' to remove everything."
