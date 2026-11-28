#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
cd "$(dirname "$0")/.."; for r in cma cmb df dp; do [ -f state/logs/$r.pid ] && kill "$(cat state/logs/$r.pid)" 2>/dev/null; rm -f state/logs/$r.pid; done; echo stopped
