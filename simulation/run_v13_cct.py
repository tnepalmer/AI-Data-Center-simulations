#!/usr/bin/env python3
"""CCT sweep: 3 SMRs x {islanded, grid-tied}, fault at bus 4 (DataCentre MV).
Resume via CSV; T_BUDGET-bounded."""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, time, csv, warnings, logging
T_BUDGET = float(os.environ.get("T_BUDGET", "30")); T0 = time.monotonic()
sys.path.insert(0, _HERE_)
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np
import andes_v13 as v12

OUT = _os_.path.join(_HERE_, "cct_results.csv")
CYCLES = (2, 4, 6, 8, 10, 12, 15, 18, 21)
COLS = ["smr","islanded","cycles","t_clear_s","stable","nadir_hz","f_max_hz","v_min_pu"]

rows, done = [], set()
if os.path.isfile(OUT):
    rows = list(csv.DictReader(open(OUT)))
    done = {(r["smr"], r["islanded"], int(r["cycles"])) for r in rows}

def save():
    with open(OUT, "w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=COLS); w.writeheader()
        for r in rows: w.writerow(r)

for smr in ("natrium", "nuscale", "bwrx300"):
    for isl in (True, False):
        # skip remaining cycles if an unstable point already recorded
        unstable_seen = any(r["smr"]==smr and r["islanded"]==str(isl)
                            and r["stable"]=="False" for r in rows)
        for cyc in CYCLES:
            if unstable_seen: break
            if (smr, str(isl), cyc) in done: continue
            if time.monotonic() - T0 > T_BUDGET:
                print("BUDGET", flush=True); sys.exit(0)
            t, f, vb, stable = v12.run_s8_fault(smr, cyc / 60.0, islanded=isl)
            r = dict(smr=smr, islanded=str(isl), cycles=cyc,
                     t_clear_s=round(cyc/60.0, 4), stable=str(stable),
                     nadir_hz=round(float(f.min()),3) if stable else "",
                     f_max_hz=round(float(f.max()),3) if stable else "",
                     v_min_pu=round(float(np.min(vb)),4) if stable else "")
            rows.append(r); done.add((smr, str(isl), cyc)); save()
            print(f"{smr} isl={isl} {cyc}cyc: {'STABLE' if stable else 'UNSTABLE'}", flush=True)
            if not stable: unstable_seen = True
print("CCT SWEEP COMPLETE", flush=True)
