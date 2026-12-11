#!/usr/bin/env python3
"""
C2.4 - the configuration sweep: former rating x shed latency x position,
then the retained-load boundary in hall steps.

This is the deliverable C2 has owed since C2.1: a boundary a reviewer can act
on.  Everything before it measured corners.

WHAT IS DIFFERENT ABOUT THIS RUN, AND WHY IT IS WORTH RE-RUNNING GROUND ALREADY
COVERED

1. THE SOLVER STEP IS SET (C2.3).  `ss.TDS.config.h` is not an ANDES key; the
   step comes from `tstep`, whose default is 33.3 ms.  Every earlier Track C
   number was taken at two cycles of 60 Hz.  The verdicts survived that, but
   nadirs moved by up to 55 mHz -- and a BOUNDARY is a margin-to-pickup number,
   so 55 mHz is the difference between one hall and the next.  Every run here
   uses `tstep = 1/240 s`, converged in C2.3 to ~1 mpu and <1 mHz.

2. tf = 25 s, NOT 40 s.  Measured: nadir and peak are bit-identical at tf = 25
   and tf = 40 (only `settle` differs), because both live in the first seconds.
   That is 21 s per run instead of 36 s, which is what makes a 40-run sweep at
   the resolved step affordable at all.  `settle` is reported but must NOT be
   quoted from these runs.

3. AS-BUILT PLANT GAINS.  Not A4.5's retune (C2.2-b: `Kpg = 2.0` sustains a
   0.28 Hz ripple, and a boundary measured through it resolves to +/-1 hall).

THE PREDICTION THIS SWEEP EXISTS TO FALSIFY

Across 150 / 250 / 350 MW formers the peak output measured 253.84 / 253.85 /
253.89 MW -- a 2.3x rating range and a 0.05 MW spread.  **The peak transfer is
set by the network, not by the former.**  If that holds, the current verdict is
not a curve at all but a hard threshold:

    minimum rating = 253.9 MW / 1.20 pu = 211.6 MW

so 200 MW must fail on current and 225 MW must hold, with nothing in between
depending on shed latency.  200 and 225 MW are in the grid specifically to
break this if it is wrong.
"""
import os, sys, warnings, logging, json, argparse, time
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_base_v13 as v10
import andes_v13 as v12
import c1_regf1 as c1
import c2_freq as c2
import c2_1_former as cf

BASE, FN, ILIM = v12.BASE_MVA, v12.FN, cf.ILIM_PU
TSTEP = 1 / 240.0
TF = 25.0
HALL = 24.99          # A1.2 hall block - the boundary steps in these
CKPT = 58.7           # A1.5 checkpoint floor, 58.7 MW IT; RECTIFIER_EFF = 1.0 (A1.1).
                      # Was 58.7 / 0.945 (audit 14 Oct 2026), reverted 14 Oct 2026 - see andes_v13.GFM_CKPT_RETAIN_MW.

# position presets: list of (tag, host_bus, plant_bus, fraction of total rating)
POSITIONS = {
    "ess":        [("BESS_S", 5, 10, 1.0)],                              # all at the ESS bus
    "gpu":        [("BESS_F", 8, 11, 1.0)],                              # all at the GPU bus
    "split5050":  [("BESS_S", 5, 10, 0.5), ("BESS_F", 8, 11, 0.5)],
    "big_ess":    [("BESS_S", 5, 10, 0.8), ("BESS_F", 8, 11, 0.2)],      # large at ESS, small at GPU
    "big_gpu":    [("BESS_S", 5, 10, 0.2), ("BESS_F", 8, 11, 0.8)],      # the mirror
}


def build(total_mw, t_shed_ms, position="ess", retain_mw=0.0, smr="bwrx300"):
    ld = v10.LOAD_S7
    shed = max(0.0, ld["gpu_mw"] - retain_mw)
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=["Sh_GPU"], bess_dynamic=False,
                        tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
    made = set()
    for tag, hb, pb, frac in POSITIONS[position]:
        mw = total_mw * frac
        c1.add_gfm_plant(ss, tag, host_bus=hb, plant_bus=pb, rated_mw=mw)
        g = ss.REGF1
        i = g.idx.v.index(f"REGF_{tag}")
        g.wdrp.v[i] = cf.wdrp_sys(mw, cf.DROOP_DEV)     # 2 % on THIS device (C2.2-d)
        g.dwmax.v[i] = 2 * np.pi * cf.DW_LIM_HZ
        g.dwmin.v[i] = -2 * np.pi * cf.DW_LIM_HZ
        g.Pmax.v[i], g.Pmin.v[i] = 1.0, -1.0
        g.rf.v[i] = 0.06                                 # C2-a Rev B (device base: set pre-setup)
        made.add(tag)
    # anything not a former stays grid-following, exactly as C1/C2.2-d had it
    if "BESS_S" not in made:
        v12._add_storage_plant(ss, "BESS_S", 5, 10, v12.SLOW_BESS_RATED_MW,
                               v12.SLOW_BESS_DROOP, imax=v12.BESS_IMAX_SLOW)
    if "BESS_F" not in made:
        v12._add_storage_plant(ss, "BESS_F", 8, 11, v12.FAST_BESS_RATED_MW,
                               v12.FAST_BESS_DROOP, imax=v12.BESS_IMAX_FAST)
    v10._apply_island(ss, t_island=5.0)
    ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU", dev="GENROU_SMR", t=10.0))
    if shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=10.0 + t_shed_ms / 1000.0, tag="C24",
                             shunt_dev="Sh_GPU", pq_dev="PQ_GPU", pq_base_mw=ld["gpu_mw"])
    return ss


def run(total_mw, t_shed_ms, position="ess", retain_mw=0.0, tf=TF, tstep=TSTEP):
    key = dict(mw=total_mw, shed_ms=t_shed_ms, pos=position, retain=retain_mw)
    try:
        ss = build(total_mw, t_shed_ms, position, retain_mw)
        c2.add_island_meters(ss)
        ss.setup()
        ss.PFlow.run()
        if not ss.PFlow.converged:
            return dict(**key, outcome="power flow")
        ss.TDS.config.tf = tf
        ss.TDS.config.tstep = tstep        # the key ANDES actually reads (C2.3)
        ss.TDS.config.fixt = True
        ss.TDS.init()
        v12._unblock_reeca1_charging(ss)
        v12._attach_secondary_control(ss)
        cf.install_former_controls(ss, h=tstep)
        if not ss.TDS.run():
            return dict(**key, outcome="collapse")
        t = np.array(ss.dae.ts.t)
        if t[-1] < 0.95 * tf:
            return dict(**key, outcome=f"stopped {t[-1]:.1f}s")
        g = ss.REGF1
        sn = np.array([float(x) for x in g.Sn.v])
        pe = np.asarray(ss.dae.ts.get_data([g.Pe])).reshape(len(t), -1) * BASE
        V = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[:, :9]
        bf = ss.BusFreq
        f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * FN
        m = t >= 10.0
        tm, pm, fm, Vm = t[m], pe[m], f[m], V[m]
        dt = float(np.median(np.diff(tm)))
        peaks = np.max(np.abs(pm), axis=0) / sn
        peak_mw = float(np.max(np.abs(pm).sum(axis=1)))
        s = tm >= tm[-1] - 5.0
        nadir = float(np.min(fm))
        over = (np.abs(pm) > ILIM * sn).any(axis=1)
        ok_i = bool(peaks.max() <= ILIM)
        ok_f = bool(nadir > 59.3)
        return dict(**key, outcome="held" if (ok_i and ok_f) else "fail",
                    n_formers=int(len(sn)), rating_mw=[float(x) for x in sn],
                    nadir=round(nadir, 4), settle_25s=round(float(fm[-1]), 4),
                    ripple=round(float(np.ptp(fm[s])), 4),
                    peak_pu=[round(float(p), 4) for p in peaks],
                    peak_total_mw=round(peak_mw, 2),
                    t_over_ilim_s=round(float(over.sum() * dt), 4),
                    vmin=round(float(np.min(Vm)), 4), vmax=round(float(np.max(Vm)), 4),
                    margin_mhz=round((nadir - 59.3) * 1000, 1),
                    ok_current=ok_i, ok_freq=ok_f,
                    fails_on=("" if (ok_i and ok_f) else
                              ("current+frequency" if not (ok_i or ok_f)
                               else ("current" if not ok_i else "frequency"))))
    except Exception as e:
        return dict(**key, outcome="error", error=str(e)[:120])


def cases(block):
    """Each block is a list of (tag, kwargs)."""
    out = []
    if block in ("A", "all"):
        # A - rating x latency at the reference position, 0 MW retained.
        # 200 and 225 MW straddle the predicted 211.6 MW current threshold.
        for mw in (150, 200, 212, 225, 250, 300, 350):
            for ms in (20, 60, 200):
                out.append((f"A_{mw}_{ms}ms", dict(total_mw=float(mw), t_shed_ms=ms)))
    if block in ("B", "all"):
        # B - latency refinement where the current axis is already satisfied
        for ms in (40, 80, 100, 150):
            out.append((f"B_250_{ms}ms", dict(total_mw=250.0, t_shed_ms=ms)))
    if block in ("C", "all"):
        # C - position, at the two ratings that matter, 20 ms shed
        for mw in (250, 350):
            for pos in ("gpu", "split5050", "big_ess", "big_gpu"):
                out.append((f"C_{mw}_{pos}", dict(total_mw=float(mw), t_shed_ms=20, position=pos)))
    if block in ("E", "all"):
        # E - the minimum former that holds Track A's 58.7 MW checkpoint floor.
        # D bracketed it between 250 (fails, -13 mHz) and 350 (holds, +184 mHz).
        for mw in (260, 275, 300, 325):
            out.append((f"E_{mw}_ckpt", dict(total_mw=float(mw), t_shed_ms=20, retain_mw=CKPT)))
        # and the checkpoint at a 2-hall retained load, for the shed-one-hall option
        out.append(("E_250_2hall_40ms", dict(total_mw=250.0, t_shed_ms=40, retain_mw=2 * HALL)))
    if block in ("F", "all"):
        # F - can a BIGGER former substitute for a SLOWER shed?  The two axes were
        # separable at 0 retained; this asks whether they stay separable at the
        # checkpoint floor, which is the only operating point that matters.
        for mw in (300, 350, 400):
            out.append((f"F_{mw}_40ms_r0", dict(total_mw=float(mw), t_shed_ms=40)))
        for mw in (300, 350, 400):
            out.append((f"F_{mw}_40ms_ckpt", dict(total_mw=float(mw), t_shed_ms=40, retain_mw=CKPT)))
    if block in ("D", "all"):
        # D - the retained-load boundary, in HALL steps plus the checkpoint floor
        for mw in (250, 350):
            for r in (0.0, HALL, CKPT, 2 * HALL, 3 * HALL, 4 * HALL):
                out.append((f"D_{mw}_r{r:.0f}", dict(total_mw=float(mw), t_shed_ms=20,
                                                     retain_mw=round(r, 2))))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default="A")
    ap.add_argument("--json", default="c2_4_sweep.json")
    ap.add_argument("--budget", type=float, default=540.0, help="seconds before stopping cleanly")
    a = ap.parse_args()
    res = {}
    if os.path.exists(a.json):
        res = json.load(open(a.json))
    t0 = time.time()
    todo = [(k, kw) for k, kw in cases(a.block) if k not in res]
    print(f"{len(todo)} case(s) to run in block {a.block}; {len(res)} already done", flush=True)
    for k, kw in todo:
        if time.time() - t0 > a.budget:
            print(f"-- budget reached, {len(todo)} remaining; re-run to resume", flush=True)
            break
        r = run(**kw)
        res[k] = r
        json.dump(res, open(a.json, "w"), indent=1)     # checkpoint every case
        print(f"{k:18s} {r.get('outcome'):9s} nadir={r.get('nadir')} "
              f"margin={r.get('margin_mhz')} mHz peak={r.get('peak_pu')} "
              f"Ptot={r.get('peak_total_mw')} fails_on={r.get('fails_on','')}", flush=True)
    print(f"done: {len(res)} total in {a.json}")
