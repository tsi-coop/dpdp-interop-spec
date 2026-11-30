#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Start the four applications (one per node). Logs go to state/logs. Stop with apps/stop.sh.
cd "$(dirname "$0")/.."; mkdir -p state/logs
for r in cma cmb df dp; do
  [ -f state/logs/$r.pid ] && kill "$(cat state/logs/$r.pid)" 2>/dev/null
  nohup python3 apps/dpdp_app.py --role $r > state/logs/$r.log 2>&1 & echo $! > state/logs/$r.pid
done
# wait until each application answers (a cold start can take longer than a fixed pause)
for port in 8201 8202 8203 8204; do
  for _ in $(seq 1 40); do curl -s -o /dev/null "http://127.0.0.1:$port/state" && break; sleep 0.5; done
done
for r in cma cmb df dp; do tail -n 1 state/logs/$r.log; done
