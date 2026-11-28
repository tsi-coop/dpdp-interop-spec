#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Start the Simulator & Verifier: python3 simulator/serve.py  then open http://127.0.0.1:8700 (local only)."""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import controller as C

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8700); a = ap.parse_args()
    print("Starting the parties (three Consent Managers, two fiduciaries, two processors, a registry)...")
    ctl, srv = C.serve(a.port)
    print(f"\nSimulator & Verifier ready: http://127.0.0.1:{a.port}   (local only; Ctrl-C to stop)\n{C.DISCLAIMER}\n")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt: ctl.world.stop()

if __name__ == "__main__": main()
