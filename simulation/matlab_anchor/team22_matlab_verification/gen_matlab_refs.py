#!/usr/bin/env python3
"""gen_matlab_refs.py -- ANDES references for the Team 22 MATLAB verification (v2, Nov 2026).

Run from anywhere; it finds Current V13 as the parent of matlab_anchor/:
    python matlab_anchor/team22_matlab_verification/gen_matlab_refs.py

Writes andes_reference.json beside this file.  Contents:
  meta     physics fingerprint (v13_full_pipeline.physics_fingerprint), ANDES
           version, date.  The MATLAB driver prints it and compares it with the
           fingerprint you pass it, so a stale reference is caught, not trusted.
  inputs   the ANDES model INPUTS the MATLAB model is written from (machine,
           governor, former, storage, network, loads), read from the built
           systems.  The MATLAB side carries its own transcription of every value
           and checks it against this block -- a parameter changed in andes_v13
           without the MATLAB file being updated is reported by name.
  partA    islanded +50 MW load step, secondary control off (A6.0-c), all three
           reactors: metrics and the full frequency trace.
  partB_rerun  (RERUN=smr:halls,...) whole ladders re-run on the current code,
           kept beside the stored ones when the two differ.
  partB    the 18 inverter ladders of record (Track G/fp_ladders, the S7a scram
           case, every reactor x 6-11 halls), ONLY rungs stamped with the current
           physics fingerprint; plus full traces for a few rungs, re-run here so
           the stored rungs are also reproduced (a reproduction check).
No ANDES output is used as an input to the MATLAB model.
"""
import os, sys, json, glob, time, datetime, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE)) if os.path.basename(os.path.dirname(HERE)) == "matlab_anchor" else os.environ.get("V13_ROOT", os.getcwd())
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np
import andes
import campus_scale as cs
import andes_v13 as v12
import andes_base_v13 as v10
import g2_ladder as L
import c2_freq as c2
import c2_1_former as cf
import v13_full_pipeline as P

FP = P.physics_fingerprint()
OUT = os.path.join(HERE, "andes_reference.json")
TRACE_RUNGS = [("bwrx300", 8, 250), ("bwrx300", 8, 275), ("natrium", 8, 275),
               ("nuscale", 8, 50), ("nuscale", 8, 75), ("bwrx300", 11, 300),
               ("nuscale", 11, 50)]
if os.environ.get("TRACE_RUNGS"):
    TRACE_RUNGS = [tuple(int(x) if i else x for i, x in enumerate(s.split(":")))
                   for s in os.environ["TRACE_RUNGS"].split(",")]
DEC = 2   # keep every 2nd sample of the 1/240 s trace (1/120 s)


def r6(a):
    return [round(float(x), 6) for x in a]


def dump_inputs():
    """Model inputs the MATLAB transcription is checked against."""
    out = {"smr": {}, "consts": {}}
    for k, p in v12.SMR_PARAMS.items():
        out["smr"][k] = dict(rated_mw=p["rated_mw"], H=p["H"], R=p["R"], T1=p["T1"], T2=p["T2"],
                             T3=p["T3_impr"], post_scram_frac=p.get("post_scram_frac"),
                             turbine_survives_scram=p.get("turbine_survives_scram", True),
                             scram_is_electrical_event=p.get("scram_is_electrical_event", True),
                             has_tes=bool(p.get("has_tes", False)),
                             machines=[[s, sh] for s, sh in v12.reactor_machines(k)],
                             upstream=v12.upstream_z_pu(float(p["rated_mw"])))
    c = out["consts"]
    c.update(BASE_MVA=v12.BASE_MVA, FN=v12.FN, MACHINE_PF=v12.MACHINE_PF,
             GENROU_D=2.0, GENROU_xd1=v12.GENROU_DEFAULTS["xd1"],
             GENROU_xd2=v12.GENROU_DEFAULTS["xd2"], TGOV_Dt=0.02, TGOV_VMIN=0.02,
             FAST_BESS_RATED_MW=v12.FAST_BESS_RATED_MW, FAST_BESS_DROOP=v12.FAST_BESS_DROOP,
             SLOW_BESS_RATED_MW=v12.SLOW_BESS_RATED_MW, SLOW_BESS_DROOP=v12.SLOW_BESS_DROOP,
             BESS_IMAX_FAST=v12.BESS_IMAX_FAST, BESS_IMAX_SLOW=v12.BESS_IMAX_SLOW,
             F_DEADBAND_PU=v12.F_DEADBAND_PU, REPCA1_Kpg=0.1, REPCA1_Kig=0.5, REPCA1_femax=0.05,
             REPCA1_Tp=0.02, REPCA1_Tg=0.02, REECA1_Tpord=0.02, REGCA1_Tg=0.02,
             BUSFREQ_Tf=0.02, BUSFREQ_Tw=0.1,
             FAST_VALVE_BAND_FRAC=v10.FAST_VALVE_BAND_FRAC,
             REACTOR_RAMP_PCT_MIN=v10.REACTOR_RAMP_PCT_MIN, HEADROOM_STEP_S=v10.HEADROOM_STEP_S,
             R_REACTOR_HEADROOM=bool(v10.R_REACTOR_HEADROOM), R_NO_PFR=bool(v10.R_NO_PFR),
             SEC_ENABLED=bool(v12.SEC_ENABLED), SEC_KI_STEP=v12.SEC_KI_STEP, SEC_DB_HZ=v12.SEC_DB_HZ,
             SEC_CLAMP_PU=v12.SEC_CLAMP_PU, SEC_T_START_S=v12.SEC_T_START_S,
             GFM_XF=0.20, GFM_TIE_X=0.002, GFM_TR=0.005, GFM_TPM=0.025, GFM_KP=5.0, GFM_KI=30.0,
             GFM_DROOP_DEV=cf.DROOP_DEV, GFM_DW_LIM_HZ=cf.DW_LIM_HZ, GFM_ILIM_PU=cf.ILIM_PU,
             GFM_T_TRACK_S=cf.T_TRACK_S, GFM_SEC_KI=cf.SEC_KI, GFM_SEC_DB_HZ=cf.SEC_DB_HZ,
             GFM_SEC_T_START=cf.SEC_T_START, GFM_SEC_CLAMP=cf.SEC_CLAMP,
             LADDER_TSTEP=L.TSTEP, LADDER_TF=L.TF, CKPT_8H=L.CKPT_8H, T_SHED_MS=L.T_SHED_MS,
             PICKUP=L.PICKUP, HALL_FACILITY_MW=cs.HALL_FACILITY_MW,
             LOAD_S7=dict(v10.LOAD_S7), L_ESS_X=0.004, L_GPU_X_8H=0.13307,
             RECTIFIER_LOAD=bool(v12.RECTIFIER_LOAD), RECT_VBRK_PU=v12.RECT_VBRK_PU)
    return out


def part_a():
    was = v12.SEC_ENABLED
    v12.SEC_ENABLED = False            # A6.0-c: a primary-response anchor
    res = {}
    try:
        cs.set_halls(8)
        for smr in ("natrium", "nuscale", "bwrx300"):
            ld = v10.LOAD_S7
            ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                                design="improved", extra_shunts=[],
                                bess_dynamic=True, tes_dynamic=True)
            v10._apply_island(ss, t_island=1.0)
            # +50 MW of CONSTANT-POWER load on the GPU bus (the A2.10 load model):
            # the same Ppf handle the S7a shed uses, in the other direction.  The
            # Aug-Oct anchor used a constant-impedance shunt, which delivers
            # 50 x V^2 MW and so a smaller step whenever the island voltage sags.
            ss.add("Alter", dict(idx="STEP", model=v12.LOAD_MODEL_PE, dev="PQ_GPU", src="Ppf",
                                 method="=", amount=round((ld["gpu_mw"] + 50.0) / v12.BASE_MVA, 6),
                                 t=10.0))
            c2.add_island_meters(ss)
            ss.setup(); ss.PFlow.run()
            ss.TDS.config.tf = 40.0; ss.TDS.config.tstep = 1 / 240.0; ss.TDS.config.fixt = True
            ss.TDS.init(); v12._unblock_reeca1_charging(ss)
            ok = ss.TDS.run()
            t = np.array(ss.dae.ts.t)
            bf = ss.BusFreq
            f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * v12.FN
            w = np.asarray(ss.dae.ts.get_data([ss.GENROU.omega]))
            w = (w.reshape(len(t), -1)[:, 0]) * v12.FN
            k = list(ss.REGCA1.idx.v)
            pst = (np.asarray(ss.dae.ts.get_data([ss.REGCA1.Pe])).reshape(len(t), -1) * v12.BASE_MVA)
            m = (t >= 10.0)
            nad = float(f[m].min()); tn = float(t[m][np.argmin(f[m])] - 10.0)
            win = (t >= 10.005) & (t <= 10.505)
            ro = float(np.polyfit(t[win], f[win], 1)[0])
            settle = float(f[np.searchsorted(t, 38.0)] - 60.0)
            sel = slice(0, None, DEC)
            res[smr] = dict(ok=bool(ok), load_mw=round(sum(ld.values()), 3), nadir=round(nad, 5),
                            t_nadir=round(tn, 4), rocof_500ms=round(ro, 5), settle=round(settle, 5),
                            storage=k, t=r6(t[sel]), f=r6(f[sel]), rotor_f=r6(w[sel]),
                            p_storage=[r6(pst[sel, j]) for j in range(pst.shape[1])])
            print(f"A {smr}: nadir {nad:.4f} at +{tn:.3f}s, settle {settle:+.4f}", flush=True)
    finally:
        v12.SEC_ENABLED = was
    return res


def run_rung(smr, h, mw):
    cs.set_halls(h)
    ss, meta = L.build(smr, float(mw))
    c2.add_island_meters(ss)
    ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf = L.TF; ss.TDS.config.tstep = L.TSTEP; ss.TDS.config.fixt = True
    ss.TDS.init(); v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=L.TSTEP)
    ok = ss.TDS.run()
    t = np.array(ss.dae.ts.t)
    get = lambda v: np.asarray(ss.dae.ts.get_data([v])).reshape(len(t), -1)
    bf = ss.BusFreq
    f = get(bf.f)[:, list(bf.idx.v).index("BF_ISL8")] * v12.FN
    g = v12.former_model(ss)
    pg = get(g.Pe)[:, 0] * v12.BASE_MVA if g is not None else np.zeros_like(t)
    k = [i for i, x in enumerate(ss.REGCA1.idx.v) if "BESS_F" in str(x)][0]
    pfst = get(ss.REGCA1.Pe)[:, k] * v12.BASE_MVA
    G = ss.GENROU
    on = [i for i, x in enumerate(G.idx.v) if str(x) == "GENROU_SMR"][0]
    pm = get(G.tm)[:, on] * v12.BASE_MVA
    vmin = get(ss.Bus.v)[:, :9].min(axis=1)
    m = t >= 10.0
    s = (t >= 10.0) & (t <= 16.0)
    sel = np.where(s)[0][::DEC]
    return dict(meta, ok=bool(ok), nadir=round(float(f[m].min()), 5),
                t_nadir=round(float(t[m][np.argmin(f[m])] - 10.0), 4),
                peak_pu=round(float(np.abs(pg[m]).max() / max(mw, 1e-9)), 5) if mw else 0.0,
                t=r6(t[sel]), f=r6(f[sel]), p_former=r6(pg[sel]), p_fast=r6(pfst[sel]),
                pm_machine=r6(pm[sel]), vmin=r6(vmin[sel]))


COLS = ("mw", "outcome", "passed", "fails_on", "nadir", "margin_mhz", "ripple_half_mhz",
        "peak_pu", "i_peak_pu", "i_after_100ms_pu", "load_mw", "gpu_mw", "shed_mw",
        "pre_trip_former_mw", "reactor_pre_trip_mw", "vmin")


def columns(rows):
    """Rungs as columns (one array per field) -- jsondecode turns null into NaN."""
    return {c: [r.get(c) if r.get(c) is not None else (None if c not in ("outcome", "fails_on") else "")
                for r in rows] for c in COLS}


def rerun_ladder(smr, h):
    """Re-run a whole ladder on the CURRENT code (reproduction check)."""
    rows = []
    rungs = (tuple(L.LOW_RUNGS) if smr != "bwrx300" else ()) + tuple(L.LADDER)
    for mw in rungs:
        cs.set_halls(h)
        r = L.run(smr, float(mw))
        rows.append(r)
        print(f"R {smr}_{h}_{mw}: {r.get('outcome')} nadir {r.get('nadir')}", flush=True)
    out = dict(smr=smr, halls=h, minimum_mw=L.minimum(rows))
    out.update(columns(rows))
    return out


def part_b():
    lad = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "Track G", "fp_ladders", "ladder_*.json"))):
        d = json.load(open(p))
        for k, v in d.items():
            if not isinstance(v, dict) or v.get("physics_fp") != FP:
                continue
            smr, h, mw = k.split("|")
            key = f"{smr}_{h}"
            row = {x: v.get(x) for x in ("mw", "outcome", "passed", "fails_on", "nadir", "margin_mhz",
                                         "ripple_half_mhz", "peak_pu", "i_peak_pu", "i_after_100ms_pu",
                                         "load_mw", "gpu_mw", "shed_mw", "shed_basis",
                                         "pre_trip_former_mw", "reactor_pre_trip_mw", "vmin")}
            lad.setdefault(key, dict(smr=smr, halls=int(h), rungs=[]))["rungs"].append(row)
    for v in lad.values():
        v["rungs"].sort(key=lambda r: r["mw"])
        v["minimum_mw"] = L.minimum([dict(mw=r["mw"], passed=r["passed"]) for r in v["rungs"]])
        v.update(columns(v.pop("rungs")))
    tr = {}
    for smr, h, mw in TRACE_RUNGS:
        ts = time.time()
        r = run_rung(smr, h, mw)
        key = f"{smr}_{h}_{mw}"
        col = lad.get(f"{smr}_{h}", {})
        r["stored_nadir"] = (col["nadir"][col["mw"].index(float(mw))]
                             if float(mw) in col.get("mw", []) else None)
        tr[key] = r
        print(f"B {key}: nadir {r['nadir']} (stored {r['stored_nadir']}) peak {r['peak_pu']} "
              f"{time.time() - ts:.0f}s", flush=True)
    return lad, tr


if __name__ == "__main__":
    t0 = time.time()
    ref = dict(meta=dict(physics_fp=FP, andes=andes.__version__,
                         generated=datetime.datetime.now().isoformat(timespec="seconds"),
                         generator="gen_matlab_refs.py"),
               inputs=dump_inputs())
    only = os.environ.get("ONLY", "AB")
    if os.path.isfile(OUT):
        old = json.load(open(OUT))
        if old.get("meta", {}).get("physics_fp") == FP:
            ref.update({k: old[k] for k in ("partA", "partB_ladders", "partB_traces", "partB_rerun") if k in old})
    if "A" in only:
        ref["partA"] = part_a()
    if "B" in only:
        ref["partB_ladders"], ref["partB_traces"] = part_b()
    if os.environ.get("RERUN"):                       # e.g. RERUN=bwrx300:11,nuscale:11
        ref.setdefault("partB_rerun", {})
        for item in os.environ["RERUN"].split(","):
            smr, h = item.split(":")
            ref["partB_rerun"][f"{smr}_{h}"] = rerun_ladder(smr, int(h))
    cs.set_halls(8)
    json.dump(ref, open(OUT, "w"), separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT)/1e6:.2f} MB) in {(time.time()-t0)/60:.1f} min, physics {FP}")
