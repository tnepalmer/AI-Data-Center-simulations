#!/usr/bin/env python3
"""v12 sizing sweep: 3 SMRs x 9 BESS combos x {S2, S7} = 54 runs on the
corrected physics.  Scoring formula identical to run_v11_native_batch for
comparability.  Adds: converged + reconnect_blocked columns; failed runs
are recorded as failures, never scored from garbage (FIX 4/5)."""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import csv, os, sys, time, warnings, logging
T_BUDGET = float(os.environ.get("T_BUDGET", "30"))
T_START = time.monotonic()
sys.path.insert(0, _HERE_)
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np
import andes_v13 as v12
from andes_v13 import extract_metrics, TDSFailed

SMRS = [("natrium","Natrium SFR"), ("nuscale","NuScale PWR"), ("bwrx300","BWRX-300 BWR")]
COMBOS = [(s,f) for s in (100,150,200) for f in (50,75,100)]
OUT = _os_.path.join(_HERE_, "batch_v13_relay_results.csv")

def score(m):
    pa = max(0.0, 25.0*(1.0 - max(0.0, 60.0-m["nadir_hz"])/1.5))
    fs = max(0.0, 25.0*(1.0 - m["rocof_hz_s"]/2.0 - max(0.0, m["f_max_hz"]-60.5)/2.0))
    vq = max(0.0, 20.0*(1.0 - max(0.0, 0.95-m["v_min_pu"])/0.10))
    tc, ee = 15.0, 15.0
    w = pa+fs+vq+tc+ee
    if m["ufls_s2"]: w = max(0.0, w-30.0)
    if m["ufls_s1"]: w = max(0.0, w-15.0)
    verdict = "PASS" if w>=75 else ("DEGRADED" if w>=45 else "FAIL")
    return w, verdict, dict(pa=pa, fs=fs, vq=vq, tc=tc, ee=ee)

def run_one(smr, slow, fast, sc):
    v12.SLOW_BESS_RATED_MW, v12.SLOW_BESS_RATED_MWH = float(slow), float(slow)
    v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = float(fast), float(fast)*0.1
    t0 = time.perf_counter()
    recon_blocked = ""
    if sc == "s7":
        r = v12.run_s7_scram(smr); t_dist = 10.0
        if r is None: return None
        (t,f,vb), info = r
        recon_blocked = int(info["reconnect_blocked"])
        relay_ev = info.get("relay_events", [])
    else:
        t,f,vb = v12.run_s2_islanding(smr); t_dist = 5.0
        relay_ev = []
    m = extract_metrics(t, f, vb, t_dist=t_dist)
    w, verdict, cats = score(m)
    return dict(smr=smr, slow_mw=slow, fast_mw=fast, scenario=sc,
                weighted_score=round(w,1), verdict=verdict,
                nadir_hz=round(m["nadir_hz"],3), f_max_hz=round(m["f_max_hz"],3),
                v_min_pu=round(m["v_min_pu"],4), v_gpu_min_pu=round(m["v_gpu_min_pu"],4),
                rocof_hz_s=round(m["rocof_hz_s"],4),
                ufls_s1=int(m["ufls_s1"]), ufls_s2=int(m["ufls_s2"]),
                ufls_shed_mw=round(sum(e["shed_mw"] for e in relay_ev if e["name"].startswith("UFLS")),1),
                uv_shed_mw=round(sum(e["shed_mw"] for e in relay_ev if e["name"]=="UV_GPU"),1),
                relay_ops="+".join(e["name"] for e in relay_ev),
                reconnect_blocked=recon_blocked, converged=1,
                cat_pa=round(cats["pa"],1), cat_fs=round(cats["fs"],1),
                cat_vq=round(cats["vq"],1),
                elapsed_s=round(time.perf_counter()-t0,1))

rows = []
done = set()
if os.path.isfile(OUT):
    rows = list(csv.DictReader(open(OUT)))
    done = {(r["smr"], int(r["slow_mw"]), int(r["fast_mw"]), r["scenario"]) for r in rows}

KEYS = ["smr","slow_mw","fast_mw","scenario","weighted_score","verdict","nadir_hz",
        "f_max_hz","v_min_pu","v_gpu_min_pu","rocof_hz_s","ufls_s1","ufls_s2",
        "ufls_shed_mw","uv_shed_mw","relay_ops",
        "reconnect_blocked","converged","cat_pa","cat_fs","cat_vq","elapsed_s","smr_label"]
def save():
    with open(OUT,"w",newline="") as fp:
        wcsv = csv.DictWriter(fp, fieldnames=KEYS, extrasaction="ignore")
        wcsv.writeheader(); [wcsv.writerow(r) for r in rows]

for smr, label in SMRS:
    for slow, fast in COMBOS:
        for sc in ("s7","s2"):
            if (smr, slow, fast, sc) in done: continue
            if time.monotonic() - T_START > T_BUDGET:
                print(f"BUDGET REACHED ({len(rows)} rows)", flush=True); sys.exit(0)
            tag = f"{smr} {slow}/{fast} {sc}"
            try:
                row = run_one(smr, slow, fast, sc)
                if row is None: continue
            except TDSFailed as e:
                row = dict(smr=smr, slow_mw=slow, fast_mw=fast, scenario=sc,
                           weighted_score="", verdict="NO-CONVERGE", converged=0,
                           reconnect_blocked="", elapsed_s="")
            except Exception as e:
                print(f"{tag} ERROR {type(e).__name__}: {e}", flush=True); continue
            row["smr_label"] = label
            rows.append(row); save()
            print(f"{tag}: {row.get('verdict')} score={row.get('weighted_score')} "
                  f"nadir={row.get('nadir_hz')} rb={row.get('reconnect_blocked')}", flush=True)
print("BATCH DONE", len(rows))
