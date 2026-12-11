#!/usr/bin/env python3
"""
a25b_upstream_z_sens.py -- A2.5-b / A2.3-d (7 Oct 2026): do the three underived
upstream impedances in the ANDES 9-bus change any result?

The dispatch layer (pandapower) carries real T1 GSU and T2 main transformers;
the ANDES 9-bus carries placeholders on the same three branches (pu on 500 MVA):
    L_SMR (GSU)              x = 0.020   derived: 8 %Z on machine MVA  -> 0.104-0.120
    L_MV  (138/34.5 kV main) x = 0.008   derived: 2 x 200 MVA at 12 %Z in parallel -> 0.150
    L_ESS (storage step-up)  x = 0.004   derived: skid transformers 6 %Z on 1.1 x fleet MW
Same defect class as A2.3's L_GPU x21.  X/R = 10 on the derived branches.

Runs G5 grid-forming points (architecture A, 8 halls) twice -- record and derived
impedances -- each in a fresh empty ANDES cache; the record arm must reproduce the
stored G5 records.  Never writes to a run store.  -> Track A/a25b_upstream_z_sens.json
"""
import os, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.environ.setdefault("ARCHITECTURE", "A")
os.environ.setdefault("CAMPUS_HALLS", "8")
sys.path.insert(0, ROOT); os.chdir(ROOT)
import multiprocessing as mp
import g5_gfm as G
import v13_full_pipeline as P
import andes_v13 as v

MODE = {"m": "record"}
_orig_build = v.build_9bus

def _derive(ss, smr_key, gfm_mw):
    sn = v.machine_sn(v.SMR_PARAMS[smr_key])
    new = {"L_SMR": 0.08 * v.BASE_MVA / sn,
           "L_MV": 0.12 * v.BASE_MVA / 200.0 / 2.0,
           "L_ESS": 0.06 * v.BASE_MVA / (1.1 * float(gfm_mw or 150.0))}
    idx = list(ss.Line.idx.v)
    for name, x in new.items():
        i = idx.index(name)
        ss.Line.x.v[i] = round(x, 5); ss.Line.r.v[i] = round(x / 10.0, 5)

def build_wrapped(smr_key, *a, **k):
    ss = _orig_build(smr_key, *a, **k)
    if ss is not None and MODE["m"] == "derived":
        _derive(ss, smr_key, v.GFM_SLOW_DEFAULT_MW)
    return ss

v.build_9bus = build_wrapped

PICK = {"make_nuscale_set1": "CleanSource", "make_bwrx300": "Supercapacitor +", "make_natrium": "Supercapacitor +"}
POINTS = []
for cid, (smr_f, fast_f, ess_f, mw) in G.COMBOS.items():
    lab = G.dash._label(fast_f, G.dash.FAST_LABELS)
    if PICK[smr_f.__name__].lower() in lab.lower():
        for sc in ("S1", "S2", "S4", "S7a"):
            POINTS.append((cid, sc))

def run(task):
    mode, cid, scp = task
    MODE["m"] = mode
    P.ACACHE = tempfile.mkdtemp(prefix=f"acache_{mode}_")
    sc_i = next(i for i, (_f, n) in enumerate(G.SCENARIOS) if n.startswith(scp))
    _c, sc_name, rd, err = G.work((cid, sc_i))
    if err:
        return dict(mode=mode, combo=cid, scenario=scp, error=err[:400])
    m = rd.get("metrics") or {}
    rel = rd.get("andes_relay") or {}
    stored = os.path.join(G.RUNS_DIR, G.safe_run_name(cid, sc_name))
    s_score = json.load(open(stored)).get("weighted_score") if os.path.isfile(stored) else None
    return dict(mode=mode, combo=cid, scenario=scp, smr=rd.get("smr"), fast=rd.get("fast"),
                score=rd.get("weighted_score"), verdict=rd.get("verdict"), stored_score=s_score,
                f_min=m.get("f_min_hz"), f_max=m.get("f_max_hz"), v_min=rd.get("pf_v_min") and min(rd["pf_v_min"]),
                cat_volt=m.get("cat_volt"), cat_freq=m.get("cat_freq"),
                gfm_peak=rd.get("gfm_peak_pu"), relays=[e.get("name") for e in (rel.get("events") or [])],
                collapsed=rd.get("andes_collapsed"))

if __name__ == "__main__":
    print("points:", POINTS, flush=True)
    tasks = [(m, c, s) for (c, s) in POINTS for m in ("record", "derived")]
    if os.environ.get("REVERSE"):
        tasks.reverse()                     # a second process works from the other end
    tasks = tasks[int(os.environ.get("START", "0")):]
    out = []
    with mp.Pool(int(os.environ.get("WORKERS", "2"))) as pool:
        for r in pool.imap_unordered(run, tasks):
            print(r, flush=True); out.append(r)
    json.dump(out, open(os.path.join(HERE, "a25b_upstream_z_sens%s_%s.json" % ("_rev" if os.environ.get("REVERSE") else "", os.environ.get("START", "0"))), "w"), indent=1, default=float)
