#!/usr/bin/env python3
"""F2-b helper: run a named subset of the falsification suite under the 180 s
call cap.  Does NOT modify any check.  The suite-level state-leak detector is
skipped by construction when a subset is run -- noted, not worked around."""
import sys, os, time, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_v13_regression as R
want = sys.argv[1].split(",")
d = dict(R.CHECKS)
for nm in want:
    if nm not in d:
        print(f"[????] {nm}: NOT IN SUITE"); continue
    t0 = time.time()
    try:
        ok, msg = d[nm]()
    except Exception as e:
        ok, msg = False, f"EXCEPTION {type(e).__name__}: {e}"
    print(f"[{'PASS' if ok else 'FAIL'}] {nm} ({time.time()-t0:.0f}s): {str(msg)[:160]}",
          flush=True)
