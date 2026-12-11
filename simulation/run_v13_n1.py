#!/usr/bin/env python3
"""Bridge N-1: S7 SCRAM with one storage asset offline at a time."""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, time, csv, warnings, logging
T_BUDGET = float(os.environ.get("T_BUDGET", "30")); T0 = time.monotonic()
sys.path.insert(0, _HERE_)
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np
import andes_v13 as v12

OUT = _os_.path.join(_HERE_, "n1_relay_results.csv")
BASE = dict(slow=150.0, fast=75.0, tes=155.0)   # recommended sizing
CASES = [("all assets", dict()),
         ("slow BESS out", dict(slow=0.0)),
         ("fast BESS out", dict(fast=0.0)),
         ("TES out", dict(tes=0.0))]
COLS = ["smr","case","slow_mw","fast_mw","tes_mw","nadir_hz","settle45_hz",
        "f_max_hz","v_min_pu","ufls_s1","ufls_s2","shed_mw","relay_ops",
        "reconnect_blocked"]

rows, done = [], set()
if os.path.isfile(OUT):
    rows = list(csv.DictReader(open(OUT)))
    done = {(r["smr"], r["case"]) for r in rows}

def save():
    with open(OUT,"w",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=COLS); w.writeheader()
        for r in rows: w.writerow(r)

for smr in ("natrium","nuscale","bwrx300"):
    for name, over in CASES:
        if name == "TES out" and smr != "natrium": continue
        if (smr, name) in done: continue
        if time.monotonic() - T0 > T_BUDGET:
            print("BUDGET", flush=True); sys.exit(0)
        cfg = dict(BASE); cfg.update(over)
        v12.SLOW_BESS_RATED_MW, v12.SLOW_BESS_RATED_MWH = cfg["slow"], cfg["slow"]
        v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = cfg["fast"], cfg["fast"]*0.1
        v12.TES_RATED_MW = cfg["tes"]
        (t, f, vb), info = v12.run_s7_scram(smr)
        i45 = np.searchsorted(t, 45.0)
        m = v12.extract_metrics(t, f, vb, t_dist=10.0)
        rows.append(dict(smr=smr, case=name, slow_mw=cfg["slow"], fast_mw=cfg["fast"],
                         tes_mw=cfg["tes"] if smr=="natrium" else 0,
                         nadir_hz=round(float(f.min()),3),
                         settle45_hz=round(float(f[i45]),3),
                         f_max_hz=round(float(f.max()),3),
                         v_min_pu=round(float(vb.min()),4),
                         ufls_s1=int(m["ufls_s1"]), ufls_s2=int(m["ufls_s2"]),
                         shed_mw=round(sum(e["shed_mw"] for e in info.get("relay_events",[])),1),
                         relay_ops="+".join(e["name"] for e in info.get("relay_events",[])),
                         reconnect_blocked=int(info["reconnect_blocked"])))
        done.add((smr,name)); save()
        print(f"{smr} | {name}: nadir={rows[-1]['nadir_hz']} settle={rows[-1]['settle45_hz']} "
              f"S1={rows[-1]['ufls_s1']} S2={rows[-1]['ufls_s2']}", flush=True)
print("N-1 COMPLETE", flush=True)
