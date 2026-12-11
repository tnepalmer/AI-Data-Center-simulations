#!/usr/bin/env python3
"""
bandwidth_vs_mw.py — is storage sizing irrelevant because of PHYSICS or because
of the SCORE?  (A4.4 follow-up, gates C2.)

THE QUESTION
------------
A4.4's clean 567-run sweep found the slow-ESS design axis had a mean-score
spread of 0.33 points, down from 2.80 before the scenarios became dynamic.
Nine ESS options spanning 112 -> 200 MW and 196 -> 749 MWh — 2x in power, 4x in
energy — land inside a 0.3-point band, against 10.79 for reactor selection.

Two explanations, and they call for completely different C2 work:

  (a) PHYSICS.  The A4.2 events are fast (a 2 s job-launch ramp, a 4.1 s job
      drain, oscillations at 0.2-1 Hz) relative to the storage PLANT
      controller.  If the plant cannot respond inside the event, its RATING is
      irrelevant and only its BANDWIDTH matters.  C2 would then be a
      control-bandwidth problem, not an MW-sizing problem.

  (b) THE SCORE.  The scoring function simply cannot see the difference.  This
      project has been here: the `fs_over` defect had four unclamped terms that
      inverted the fast-layer ranking outright.

WHY THIS EXPERIMENT SETTLES IT
------------------------------
The 567-run sweep already established that **the SCORE does not move** with
rating.  So the only thing left to measure is whether the **PHYSICS** moves:

    physics moves with rating  ->  the score is blind          -> (b)
    physics flat with rating,
      but moves with bandwidth ->  bandwidth is binding        -> (a)
    physics flat with both     ->  the device is not participating at all
                                   (saturation, deadband, or a wiring defect)

That third outcome is the one worth watching for.  It would mean neither
explanation is right and something upstream is broken.

WHAT IS SWEPT
-------------
  A. RATING at fixed bandwidth   112 / 150 / 200 MW   (the span of the 9 ESS
                                                       options in the sweep)
  B. BANDWIDTH at fixed rating   Kpg = 0.02 / 0.1 / 0.5 / 2.0
                                 (0.1 is as-built; ANDES default is 1.0)
  C. LOOP LAG at fixed rating    Tft = Tfv = 1.0 / 0.2   (lead-lag in the plant
                                                          controller)

`_add_storage_plant` sets Kpg=0.1, Kig=0.5 against ANDES defaults of 1.0/0.1 —
a deliberately weak PROPORTIONAL path with the response built by the
INTEGRATOR over roughly two seconds.  That is the specific mechanism under
test, and it matches Track E's MATLAB anchor (plant PI tau ~ 2.2 s, corner
~0.45 Hz).

SCENARIO
--------
S1's A4.2 events: a +75 MW job launch over 2 s, then a 0.2 Hz oscillation of
+/-22.5 MW for 8 cycles.  Islanded (decision A4-a).  **Relays are OFF** so that
load shedding cannot confound the storage response — we want the unprotected
frequency excursion, which is the signal the storage is supposed to reduce.

Author: Track A / A4.4 follow-up   Date: 2026-09-08
"""

# 2026-09-23 (V13 consolidation): the model modules live in the folder ROOT,
# not in Track A/.  These scripts only ever inserted their own directory, so
# they used to import only when launched from the model folder.
import os as _os13, sys as _sys13
_ROOT13 = _os13.path.dirname(_os13.path.dirname(_os13.path.abspath(__file__)))
if _ROOT13 not in _sys13.path:
    _sys13.path.insert(0, _ROOT13)
import contextlib
import io
import logging
import os
import sys
import time
import warnings

os.environ.setdefault("MPLBACKEND", "Agg")
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np
import andes_v13 as v12
import andes_dyn as dyn
import smr_bess_sim_v13 as sim

SMR = "natrium"
BASELINE_RATING_MW = 150.0
BASELINE_KPG = 0.1          # as built in _add_storage_plant
BASELINE_TF = 1.0           # ANDES REPCA1 Tft / Tfv default


def _s1_events():
    sc = sim.scenario_1_training_surge()
    return sc["dyn_events"], sc


def _loads_at(sc):
    """Same pre-event snapshot the pipeline uses."""
    t = np.asarray(sc["t"], float)
    ev = float(sc["dyn_at_min"]) * 60.0
    mid = int(np.clip(np.searchsorted(t, ev) - 2, 0, len(t) - 1))
    F = (0.8456, 0.0846, 0.0685, 0.0012)

    def _ld(k, f):
        a = sc.get(k)
        if a is None or np.all(np.asarray(a) == 0):
            return float(np.asarray(sc["load"])[mid]) * f
        a = np.asarray(a, float)
        return float(a[mid]) if a.ndim else float(a)
    return dict(gpu_mw=_ld("gpu_mw", F[0]), cool_mw=_ld("cool_mw", F[1]),
                net_mw=_ld("net_mw", F[2]), bop_mw=_ld("bop_mw", F[3]))


def run_case(loads, events, rating_mw, kpg, tf, fast_mw=42.5):
    """One case.  Returns physics metrics AND the BESS's own output trace.

    The BESS output is the decisive measurement: if the device delivers the
    same MW regardless of its rating, rating cannot possibly matter, and no
    amount of scoring work will make it matter.
    """
    saved = (v12.SLOW_BESS_RATED_MW, v12.SLOW_BESS_RATED_MWH,
             v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH)
    v12.SLOW_BESS_RATED_MW = rating_mw
    v12.SLOW_BESS_RATED_MWH = rating_mw * 4.0
    v12.FAST_BESS_RATED_MW = fast_mw
    v12.FAST_BESS_RATED_MWH = fast_mw * 0.1
    try:
        ss = v12.build_9bus(SMR, loads["gpu_mw"], loads["cool_mw"],
                            loads["net_mw"], loads["bop_mw"],
                            design="improved",
                            extra_shunts=[dyn.DYN_SHUNT],
                            bess_dynamic=True, tes_dynamic=True)
        # Retune the PLANT controller before setup().  Kpg is the proportional
        # (fast) path; Tft/Tfv are the lead-lag time constants.  Everything
        # else — rating, droop, Imax, REGCA1 Tg, REECA1 Tpord — is untouched,
        # so bandwidth is the only variable in sweep B.
        #
        # ONLY the slow BESS is retuned.  There are three REPCA1 plants
        # (BESS_S, BESS_F, TES); retuning all of them would change three things
        # at once and the sweep would say nothing about any of them.  `.v` is a
        # plain list before setup(), so it is indexed element-wise.
        i_slow = [i for i, x in enumerate(ss.REPCA1.idx.v) if "BESS_S" in str(x)]
        if not i_slow:
            raise RuntimeError("REPC_BESS_S not found - cannot retune the slow "
                               "plant in isolation")
        for i in i_slow:
            ss.REPCA1.Kpg.v[i] = kpg
            ss.REPCA1.Tft.v[i] = tf
            ss.REPCA1.Tfv.v[i] = tf
        v12.v10._apply_island(ss, t_island=dyn.ISLAND_T_S)
        dyn.apply_dyn_events(ss, events, v12.BASE_MVA)
        tf_sim = dyn.horizon(events, v12.BASE_MVA)
        with contextlib.redirect_stdout(io.StringIO()):
            t, f, vb = v12.run_tds(ss, tf=tf_sim)
        outs = v12.device_outputs_mw(ss)
    finally:
        (v12.SLOW_BESS_RATED_MW, v12.SLOW_BESS_RATED_MWH,
         v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH) = saved

    f = np.asarray(f, float)
    t = np.asarray(t, float)
    ok = np.isfinite(f) & (f > 40) & (f < 80)
    slow = None
    for k, (tt, pp) in outs.items():
        if "BESS_S" in str(k):
            slow = np.asarray(pp, float)
    if slow is None:
        p_peak = p_rms = e_mwh = float("nan")
    else:
        ev0 = min(float(e["t"]) for e in events)
        w = t >= ev0
        seg = slow[w] if w.any() else slow
        p_peak = float(np.abs(seg).max())
        p_rms = float(np.sqrt((seg ** 2).mean()))
        e_mwh = float(np.abs(seg).sum() * (t[1] - t[0]) / 3600.0)
    return dict(dev_mhz=float(np.abs(f[ok] - 60).max() * 1000),
                nadir=float(f[ok].min()), fmax=float(f[ok].max()),
                p_peak=p_peak, p_rms=p_rms, e_mwh=e_mwh,
                util=(p_peak / rating_mw * 100.0) if rating_mw else float("nan"))


def table(title, rows, keycol):
    print("\n" + "-" * 96)
    print(f"  {title}")
    print("-" * 96)
    print(f"  {keycol:<26}{'dev mHz':>10}{'nadir':>9}{'BESS peak':>11}"
          f"{'BESS rms':>10}{'energy':>9}{'util':>8}")
    print(f"  {'':<26}{'':>10}{'Hz':>9}{'MW':>11}{'MW':>10}{'MWh':>9}{'% rated':>8}")
    for label, r in rows:
        if r is None:
            print(f"  {label:<26}{'ERROR':>10}")
            continue
        print(f"  {label:<26}{r['dev_mhz']:>10.1f}{r['nadir']:>9.4f}"
              f"{r['p_peak']:>11.2f}{r['p_rms']:>10.2f}{r['e_mwh']:>9.3f}"
              f"{r['util']:>8.1f}")
    vals = [r["dev_mhz"] for _, r in rows if r]
    pk = [r["p_peak"] for _, r in rows if r]
    if len(vals) > 1:
        print(f"  {'':<26}{'spread:':>10} {max(vals)-min(vals):.1f} mHz"
              f"   BESS peak spread {max(pk)-min(pk):.2f} MW")
    return rows


if __name__ == "__main__":
    events, sc = _s1_events()
    loads = _loads_at(sc)
    W = 96
    print("=" * W)
    print("BANDWIDTH vs MW  --  why does storage rating not move the score?")
    print("=" * W)
    print(f"\n  scenario   S1 job launch, islanded, relays OFF, {SMR}")
    print(f"  events     {events}")
    print(f"  loads      {', '.join(f'{k} {v:.1f}' for k, v in loads.items())}"
          f"  = {sum(loads.values()):.1f} MW")
    print(f"  as-built   rating {BASELINE_RATING_MW:.0f} MW, "
          f"Kpg {BASELINE_KPG} (ANDES default 1.0), Kig 0.5 (default 0.1), "
          f"Tft/Tfv {BASELINE_TF}")

    t0 = time.time()

    rows = []
    for mw in (112.0, 150.0, 200.0):
        try:
            r = run_case(loads, events, mw, BASELINE_KPG, BASELINE_TF)
        except Exception as e:
            print(f"    [{mw:.0f} MW] {type(e).__name__}: {e}", flush=True)
            r = None
        rows.append((f"{mw:.0f} MW  (Kpg {BASELINE_KPG})", r))
        print(f"    ...rating {mw:.0f} MW done ({time.time()-t0:.0f}s)", flush=True)
    table("SWEEP A - RATING at as-built bandwidth "
          "(this is the axis the 567-run sweep varies)", rows, "slow BESS rating")

    rows = []
    for kpg in (0.02, 0.1, 0.5, 2.0):
        try:
            r = run_case(loads, events, BASELINE_RATING_MW, kpg, BASELINE_TF)
        except Exception as e:
            print(f"    [Kpg {kpg}] {type(e).__name__}: {e}", flush=True)
            r = None
        tag = f"Kpg {kpg}" + ("  <- as built" if kpg == BASELINE_KPG else "")
        rows.append((tag, r))
        print(f"    ...Kpg {kpg} done ({time.time()-t0:.0f}s)", flush=True)
    table("SWEEP B - PLANT BANDWIDTH at fixed 150 MW rating", rows,
          "plant P-gain")

    rows = []
    for tfv in (1.0, 0.2):
        try:
            r = run_case(loads, events, BASELINE_RATING_MW, BASELINE_KPG, tfv)
        except Exception as e:
            print(f"    [Tf {tfv}] {type(e).__name__}: {e}", flush=True)
            r = None
        tag = f"Tft=Tfv {tfv}" + ("  <- default" if tfv == 1.0 else "")
        rows.append((tag, r))
        print(f"    ...Tf {tfv} done ({time.time()-t0:.0f}s)", flush=True)
    table("SWEEP C - PLANT LOOP LAG at fixed 150 MW rating", rows,
          "lead-lag constant")

    print("\n" + "=" * W)
    print("  HOW TO READ THIS")
    print("=" * W)
    print("  The 567-run sweep already showed the SCORE is flat in rating.")
    print("  So:")
    print("    A spreads, B flat   -> the score is blind; fix the scoring.")
    print("    A flat, B spreads   -> bandwidth is binding; C2 is a CONTROL")
    print("                           problem, not an MW-sizing problem.")
    print("    A and B both flat   -> the device is barely participating at")
    print("                           all.  Check Imax, the frequency deadband")
    print("                           and the droop before concluding anything.")
    print(f"\n  ({time.time()-t0:.0f}s total)")
