#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run scenarios headless and print every check. Exit code 0 only if all pass. Usable in CI.

  python3 simulator/run.py --list
  python3 simulator/run.py S01 S04          # these scenarios
  python3 simulator/run.py --all
"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import controller as C

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="*"); ap.add_argument("--all", action="store_true"); ap.add_argument("--list", action="store_true"); ap.add_argument("--port", type=int, default=8701)
    a = ap.parse_args(); scen = C.load_scenarios()
    if a.list:
        for s in scen.values(): print(f"{s['id']:5} {s.get('tier','core'):22} {len(s.get('steps',[])):2} steps  {s['title']}")
        return 0
    ids = list(scen) if a.all or not a.ids else a.ids
    ctl = C.Controller(a.port); srv = C.ThreadingHTTPServer(("127.0.0.1", a.port), C.make_handler(ctl))
    import threading; threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = 0; t0 = time.time()
    try:
        for sid in ids:
            run = ctl.start_scenario(sid)
            while run.status != "done": time.sleep(0.2)
            s = run.summary(); mark = "PASS" if run.result == "PASS" else "FAIL"; bad += run.result != "PASS"
            print(f"{mark}  {sid}  {run.scenario['title']}  ({s['passed']} checks, {s['failed']} failed, {len(run.trace)} messages)")
            for st in run.steps:
                for c in st["checks"]:
                    if not c["ok"]: print(f"      ✗ [{st['id']}] {c['msg']}" + (f"  ({c['detail']})" if c.get("detail") else ""))
            if getattr(run, "error", None): print(run.error)
    finally: ctl.world.stop()
    print(f"\n{len(ids) - bad} of {len(ids)} scenarios passed in {time.time() - t0:.0f}s"); return 1 if bad else 0

if __name__ == "__main__": sys.exit(main())
