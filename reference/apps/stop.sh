#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Stop the four demo applications. Uses the pid files, then any dpdp_app.py left over from another checkout of this demo (the ports are shared).
cd "$(dirname "$0")/.."; for r in cma cmb df dp; do [ -f state/logs/$r.pid ] && kill "$(cat state/logs/$r.pid)" 2>/dev/null; rm -f state/logs/$r.pid; done
pkill -f "dpdp_app.py --role" 2>/dev/null; sleep 1; echo stopped
