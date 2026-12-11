#!/usr/bin/env python3
"""
A1.8 - regression delta of the A1.7 constants patch.

Two questions:
  1. Does the patch reach the regression suite at all?
  2. What does the corrected load model do to the S7 / S2 results?

Question 1 has a surprising answer, so the script measures it rather than
assuming it: `run_s7_scram` and `run_s2_islanding` default to
`andes_base_v13.LOAD_S7` / `LOAD_S2`, which are HARDCODED dicts, not computed
from the constants in smr_bess_sim_v13.py.  The load model exists in two
places.  This script derives the correct dicts from the patched constants
and re-runs against both.
"""

# 2026-09-23 (V13 consolidation): the model modules live in the folder ROOT,
# not in Track A/.  These scripts only ever inserted their own directory, so
# they used to import only when launched from the model folder.
import os as _os13, sys as _sys13
_ROOT13 = _os13.path.dirname(_os13.path.dirname(_os13.path.abspath(__file__)))
if _ROOT13 not in _sys13.path:
    _sys13.path.insert(0, _ROOT13)
import os, re, sys, json, time, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import andes_v13 as v12
import andes_base_v13 as v10


def constants(path):
    """Pull the load constants out of a sim file without importing it."""
    src = open(path, encoding="utf-8").read()
    out = {}
    for n in ("RECTIFIER_EFF", "COOLING_RATIO_BASE", "COOLING_LAG_TAU_S",
              "COOLING_MIN_MW", "FACILITY_BOP_MW", "NETWORK_BASE_MW",
              "NETWORK_GPU_FRAC"):
        m = re.search(rf"^{n}\s*=\s*([0-9.]+)", src, re.M)
        out[n] = float(m.group(1))
    return out


def load_dict(gpu_mw, k):
    """Reproduce the scenario builders' own arithmetic (smr_bess_sim_v13
    lines ~1514+): cool = clip(gpu*ratio, MIN, 100); net = base + gpu*frac."""
    cool = float(np.clip(gpu_mw * k["COOLING_RATIO_BASE"], k["COOLING_MIN_MW"], 100.0))
    net = k["NETWORK_BASE_MW"] + gpu_mw * k["NETWORK_GPU_FRAC"]
    return dict(gpu_mw=gpu_mw, cool_mw=round(cool, 2),
                net_mw=round(net, 2), bop_mw=k["FACILITY_BOP_MW"])


OLD = constants(os.path.join(HERE, "smr_bess_sim_v13.py.bak_A1_7_20260903"))
NEW = constants(os.path.join(HERE, "smr_bess_sim_v13.py"))

CASES = {
    "S7": dict(fn=v12.run_s7_scram, hardcoded=v10.LOAD_S7, gpu=160.0),
    "S2": dict(fn=v12.run_s2_islanding, hardcoded=v10.LOAD_S2, gpu=100.0),
}
SMRS = ["natrium", "nuscale", "bwrx300"]


def summarise(res, info=None):
    """run_* return (t, f, v) or ((t,f,v), info)."""
    if isinstance(res, tuple) and len(res) == 2 and isinstance(res[0], tuple):
        (t, f, v), info = res
    else:
        t, f, v = res
    f = np.asarray(f)
    ok = np.isfinite(f) & (f > 40) & (f < 80)
    return dict(nadir=float(f[ok].min()) if ok.any() else None,
                final=float(f[ok][-1]) if ok.any() else None,
                vmin=float(np.nanmin(v)) if v is not None else None,
                events=[e.get("name") for e in (info or {}).get("relay_events", [])])


if __name__ == "__main__":
    print("=" * 78)
    print("A1.8  REGRESSION DELTA  --  does the A1.7 patch reach the model?")
    print("=" * 78)

    print("\n[CONSTANTS]                        old        new")
    for n in OLD:
        flag = "" if OLD[n] == NEW[n] else "   <-- changed"
        print(f"  {n:<22s}{OLD[n]:>10.4g}{NEW[n]:>11.4g}{flag}")

    print("\n[THE SECOND COPY OF THE LOAD MODEL]")
    print("  andes_base_v13.py hardcodes the scenario loads as literal dicts.")
    print("  They were derived from the OLD constants and then frozen.\n")
    hdr = f"  {'':<6}{'source':<34}{'gpu':>7}{'cool':>7}{'net':>7}{'bop':>6}{'TOTAL':>8}"
    print(hdr); print("  " + "-" * (len(hdr) - 2))
    plan = {}
    for tag, c in CASES.items():
        hc = c["hardcoded"]
        d_old = load_dict(c["gpu"], OLD)
        d_new = load_dict(c["gpu"], NEW)
        for lbl, d in (("hardcoded in andes_base_v13", hc),
                       ("recomputed, OLD constants", d_old),
                       ("recomputed, NEW constants", d_new)):
            print(f"  {tag:<6}{lbl:<34}{d['gpu_mw']:>7.1f}{d['cool_mw']:>7.1f}"
                  f"{d['net_mw']:>7.1f}{d['bop_mw']:>6.1f}{sum(d.values()):>8.1f}")
        drift = abs(sum(hc.values()) - sum(d_old.values()))
        print(f"  {'':<6}-> hardcoded vs OLD-recomputed drift: {drift:.2f} MW"
              f"   ({'consistent' if drift < 1.0 else 'ALREADY DRIFTED'})")
        print(f"  {'':<6}-> NEW total is {sum(d_new.values())/sum(hc.values())*100:.0f} %"
              f" of the hardcoded load\n")
        plan[tag] = (hc, d_new)

    print("[RUNNING]  each SMR x {hardcoded, corrected} load, relays in loop")
    rows = []
    for tag, c in CASES.items():
        for smr in SMRS:
            for lbl, ld in (("hardcoded", plan[tag][0]), ("corrected", plan[tag][1])):
                t0 = time.time()
                try:
                    kw = dict(load=ld)
                    if tag == "S7":
                        kw.update(try_reconnect=False, relays=True)
                    r = c["fn"](smr, **kw)
                    s = summarise(r)
                    s.update(case=tag, smr=smr, variant=lbl,
                             total=round(sum(ld.values()), 1),
                             secs=round(time.time() - t0, 1))
                except Exception as e:
                    s = dict(case=tag, smr=smr, variant=lbl,
                             total=round(sum(ld.values()), 1),
                             nadir=None, final=None, vmin=None, events=[],
                             error=f"{type(e).__name__}: {e}"[:90],
                             secs=round(time.time() - t0, 1))
                rows.append(s)
                print(f"    {tag} {smr:<9} {lbl:<10} "
                      f"load {s['total']:>6.1f} MW  "
                      f"nadir {s['nadir'] if s['nadir'] is None else round(s['nadir'],3)}  "
                      f"events {s['events']}  ({s['secs']}s)"
                      + (f"  ERROR {s['error']}" if s.get("error") else ""), flush=True)

    json.dump(rows, open(os.path.join(HERE, "a18_delta.json"), "w"), indent=1)

    print("\n" + "=" * 78)
    print("DELTA TABLE")
    print("=" * 78)
    print(f"  {'case':<5}{'SMR':<10}{'load MW':>18}{'nadir Hz':>20}{'UFLS':>22}")
    print(f"  {'':<5}{'':<10}{'hard -> corr':>18}{'hard -> corr':>20}{'hard -> corr':>22}")
    print("  " + "-" * 74)
    for tag in CASES:
        for smr in SMRS:
            h = next(r for r in rows if r["case"] == tag and r["smr"] == smr and r["variant"] == "hardcoded")
            n = next(r for r in rows if r["case"] == tag and r["smr"] == smr and r["variant"] == "corrected")
            fh = "err" if h["nadir"] is None else f"{h['nadir']:.3f}"
            fn = "err" if n["nadir"] is None else f"{n['nadir']:.3f}"
            d = "" if (h["nadir"] is None or n["nadir"] is None) else f" ({n['nadir']-h['nadir']:+.3f})"
            eh = len(h["events"]); en = len(n["events"])
            print(f"  {tag:<5}{smr:<10}{h['total']:>8.1f} ->{n['total']:>7.1f}"
                  f"{fh:>10} ->{fn:>8}{d:<10}{eh:>6} ->{en:>4}")
    print("=" * 78)
