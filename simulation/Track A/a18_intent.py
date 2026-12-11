"""A1.8b - is the S7 improvement real, or just a smaller island?

The hardcoded LOAD_S7 was tuned so total = 250 MW, the campus nameplate.
With corrected constants and the SAME gpu=160, total falls to 193 MW - the
scenario quietly stopped islanding a full campus.  Solve for the gpu load
that restores design intent and re-run.
"""
import os,sys,re,warnings,logging,time
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)

# 2026-09-23 (V13 consolidation): model modules live in the folder ROOT.
import os as _os13, sys as _sys13
_ROOT13 = _os13.path.dirname(_os13.path.dirname(_os13.path.abspath(__file__)))
if _ROOT13 not in _sys13.path:
    _sys13.path.insert(0, _ROOT13)
import numpy as np, andes_v13 as v12, andes_base_v13 as v10
from a18_delta import NEW, OLD, load_dict, summarise

# total = gpu*(1+ratio+frac) + net_base + bop   ->  solve for 250 MW
a = 1.0 + NEW["COOLING_RATIO_BASE"] + NEW["NETWORK_GPU_FRAC"]
b = NEW["NETWORK_BASE_MW"] + NEW["FACILITY_BOP_MW"]
gpu_intent = (250.0 - b) / a
print(f"[SOLVE] total = {a:.3f}*gpu + {b:.1f} = 250  ->  gpu = {gpu_intent:.1f} MW")
ld = load_dict(round(gpu_intent,1), NEW)
print(f"[DESIGN-INTENT S7 LOAD] {ld}  total {sum(ld.values()):.1f} MW\n")

for smr in ["natrium","nuscale","bwrx300"]:
    t0=time.time()
    r = v12.run_s7_scram(smr, load=ld, try_reconnect=False, relays=True)
    s = summarise(r)
    print(f"  S7 {smr:<9} design-intent load {sum(ld.values()):.1f} MW  "
          f"nadir {s['nadir']:.3f}  events {s['events']}  ({time.time()-t0:.0f}s)", flush=True)
