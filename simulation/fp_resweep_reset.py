#!/usr/bin/env python3
"""
fp_resweep_reset.py -- 18 Oct 2026.  Prepare the CORRECTED Final-processes re-sweep.

The first re-sweep (17-18 Oct) re-used pre-FP ANDES windows from acache/ for every
run whose loads matched an old entry: the cache key carries the physics
fingerprint only OFF the published state, and the published value had just been
moved to the FP physics, so new physics landed on the old keys.  Only 112 windows
(the new inverter ratings) were computed fresh.  The dispatch half of the fixes
was applied; the ANDES half (FP-1 network, FP-3 current limit) mostly was not.

v13_full_pipeline now stamps every cache entry with the fingerprint it was
computed under and treats any other entry as a miss, so this cannot recur.

This script (run once, with nothing else running):
  1. moves each of the 25 stores to full/<store>_FPstale_20261018 (kept);
  2. moves the sweep / count / regression-after markers and logs to
     logs/fp_stale_20261018/ so fp_resweep.py re-runs those steps;
  3. leaves the regression, backup and ladder steps marked done -- the ladders
     never use the cache (direct time-domain runs), so their minima stand;
  4. leaves acache/ in place: old entries are now misses and are overwritten.
Then run:  python fp_resweep.py
"""
import os, glob, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
import fp_resweep as R
TAG = "20261018"
moved = 0
for store, _, _ in R.SWEEPS:
    src = os.path.join("full", store)
    dst = os.path.join("full", f"{store}_FPstale_{TAG}")
    if os.path.isdir(src) and not os.path.isdir(dst):
        shutil.move(src, dst); moved += 1
    os.makedirs(src, exist_ok=True)
print(f"{moved} stores moved to full/*_FPstale_{TAG}")
q = os.path.join("logs", f"fp_stale_{TAG}")
os.makedirs(q, exist_ok=True)
n = 0
for p in glob.glob(os.path.join("logs", "fp_20261017_*")):
    b = os.path.basename(p)
    if b.startswith(("fp_20261017_sweep_", "fp_20261017_count", "fp_20261017_regression_after")):
        shutil.move(p, os.path.join(q, b)); n += 1
print(f"{n} sweep markers/logs moved to {q}")
print("now run:  python fp_resweep.py")
