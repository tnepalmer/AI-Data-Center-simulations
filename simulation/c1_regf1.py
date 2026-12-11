#!/usr/bin/env python3
"""
C1 — grid-forming (REGF1) prototype.   Track C, first experiment.

THE QUESTION, as A5.2 reframed it:

    A5.2 established that on any scram BWRX-300 loses its ONLY synchronous
    source, because reactor and turbine trip are interlocked and a single-unit
    plant has no other steam supply.  With a grid-FOLLOWING storage fleet the
    island then has nothing to set voltage and frequency, and the TDS diverges.
    27 of 567 runs in A6.0 do exactly that.

    So C1 is no longer "does grid-forming help?".  It is:

        Is grid-forming capability the PRECONDITION for a single-unit reactor
        to have an island at all?

Method: rebuild the slow BESS as a REGF1 droop-based grid-forming inverter
instead of the REGCA1+REECA1+REPCA1 grid-following stack, run the BWRX-300
S7 scram that collapses today, and see whether the island survives.

Deliberately a PROTOTYPE, kept outside andes_v13.py:
  * andes_v13 is under the 19-check regression gate and W5 is 10 days out.
  * C1's exit criterion is a yes/no, not a model change.
A positive result earns the integration; a negative one costs nothing.

NULL TEST (C4 in miniature, run here because a positive result with no null
test is exactly the v11 failure mode): the same case with REGF1 replaced by
the existing grid-following plant must still collapse.  If both survive, the
collapse was never about grid-forming and the result means nothing.
"""
import os, sys, warnings, logging, argparse
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import andes_base_v13 as v10

BASE_MVA = v12.BASE_MVA

# ── REGF1 tuning, and where each number comes from ───────────────────────────
# wdrp is REGF1's frequency droop in PERCENT-style pu (default 0.033 = 3.3%).
# The grid-following fleet runs REPCA1 Ddn/Dup = 50 -> 2% droop, so 0.02 keeps
# the grid-forming device on the SAME droop characteristic as the fleet it
# replaces.  That matters: if GFM were given a stiffer droop it would look
# better for a reason that has nothing to do with being grid-forming.
GFM_WDRP = 0.02
GFM_QDRP = 0.045      # ANDES default voltage droop
GFM_XF   = 0.20       # filter reactance, ANDES default


def add_gfm_plant(ss, tag, host_bus, plant_bus, rated_mw,
                  wdrp=GFM_WDRP, qdrp=GFM_QDRP):
    """Grid-FORMING counterpart of andes_v13._add_storage_plant.

    Same plant-bus + tie-line topology so the comparison is like-for-like;
    REGF1 replaces REGCA1+REECA1+REPCA1.  REGF1 needs no plant controller —
    it IS the reference, so there is no Pline loop and no REPCA1 PI.  (Which
    also removes the tau = 2.2 s plant-PI lag the MATLAB anchor identified as
    the reason the storage fleet is not arresting the nadir.)
    """
    ss.add("Bus", dict(idx=plant_bus, Vn=110.0, v0=1.0, a0=0.0,
                       name=f"{tag} GFM Plant Bus"))
    ss.add("Line", dict(idx=f"L_{tag}", bus1=host_bus, bus2=plant_bus,
                        Sn=BASE_MVA, fn=v12.FN, Vn1=110.0, Vn2=110.0,
                        r=0.0005, x=0.002))
    pv_idx = f"PV_{tag}"
    ss.add("PV", dict(idx=pv_idx, bus=plant_bus, Sn=rated_mw,
                      p0=0.0, q0=0.0, v0=1.0,
                      pmax=rated_mw / BASE_MVA, pmin=-rated_mw / BASE_MVA,
                      qmax=0.4, qmin=-0.4))
    # FP-3: the current-limited former when andes_v13.GFM_ILIM_IN_LOOP is on
    _m, _x = (("REGF1L", dict(Ilim=v12.GFM_I_LIMIT_PU)) if v12.GFM_ILIM_IN_LOOP
              else ("REGF1", {}))
    ss.add(_m, dict(idx=f"REGF_{tag}", bus=plant_bus, gen=pv_idx, **_x,
                         Sn=rated_mw, fn=v12.FN,
                         rf=0.0, xf=GFM_XF,
                         wdrp=wdrp, Qdrp=qdrp,
                         Pmax=1.0, Pmin=-1.0,     # discharge AND charge
                         Qmax=1.0, Qmin=-1.0))
    return pv_idx


def build_case(smr_key, gfm=True, ld=None, tes_dynamic=True):
    """S7 scram case with the slow BESS built grid-forming or grid-following.

    `gfm=False` is the null test: identical in every other respect.
    """
    ld = ld or v10.LOAD_S7
    gen_pu = sum(ld.values()) / BASE_MVA

    # Build with bess_dynamic=False so build_9bus does not add its own slow
    # and fast plants, then add them back the way this run wants them.  The
    # `ess_*_mw = 0` keeps it from substituting the static shunts.
    ss = v12.build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_GPU"],
                        bess_dynamic=False, tes_dynamic=tes_dynamic,
                        ess_slow_mw=0.0, ess_fast_mw=0.0)

    if gfm:
        add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                      rated_mw=v12.SLOW_BESS_RATED_MW)
    else:
        v12._add_storage_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                               rated_mw=v12.SLOW_BESS_RATED_MW,
                               droop_ddn=v12.SLOW_BESS_DROOP,
                               imax=v12.BESS_IMAX_SLOW)
    # Fast layer stays grid-following in both arms — C2 sweeps the fraction.
    v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                           rated_mw=v12.FAST_BESS_RATED_MW,
                           droop_ddn=v12.FAST_BESS_DROOP,
                           imax=v12.BESS_IMAX_FAST)

    v10._apply_island(ss, t_island=5.0)
    v12._apply_scram_v12(ss, smr_key, gen_pu, "improved", t0=10.0,
                         total_load_mw=sum(ld.values()), gpu_mw=ld["gpu_mw"],
                         islanded=True, bess_dynamic=True,
                         tes_dynamic=tes_dynamic)
    return ss


def run(smr_key, gfm, tf=40.0, tes_dynamic=True):
    ss = build_case(smr_key, gfm=gfm, tes_dynamic=tes_dynamic)
    try:
        t, f, vb = v12.run_tds(ss, tf=tf, h=1 / 240.0)
    except v12.TDSFailed as e:
        return dict(ok=False, reason=str(e), t=None, f=None, v=None)
    m = t >= 10.0
    return dict(ok=True, reason=None, t=t, f=f, v=vb,
                nadir=float(np.min(f[m])),
                t_nadir=float(t[m][np.argmin(f[m])]) - 10.0,
                f_end=float(f[-1]),
                v_min=float(np.min(vb[m])),
                t_end=float(t[-1]))


def fmt(tag, r):
    if not r["ok"]:
        return f"  {tag:34s} ISLAND COLLAPSE — {r['reason'][:70]}"
    return (f"  {tag:34s} nadir {r['nadir']:7.4f} Hz @ t+{r['t_nadir']:.2f}s"
            f"   end {r['f_end']:7.4f}   v_min {r['v_min']:.4f} pu"
            f"   survived to t={r['t_end']:.0f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smr", default="bwrx300")
    ap.add_argument("--tf", type=float, default=40.0)
    a = ap.parse_args()

    print(f"\nC1 — grid-forming prototype · {a.smr} · S7 scram, islanded\n"
          + "=" * 78)
    print(f"Load: {sum(v10.LOAD_S7.values()):.1f} MW   "
          f"slow BESS {v12.SLOW_BESS_RATED_MW:.0f} MW   "
          f"fast {v12.FAST_BESS_RATED_MW:.0f} MW   "
          f"GFM droop {GFM_WDRP*100:.1f}%\n")

    r_gff = run(a.smr, gfm=False, tf=a.tf)
    print(fmt("NULL TEST — grid-following", r_gff))
    r_gfm = run(a.smr, gfm=True, tf=a.tf)
    print(fmt("REGF1 — grid-forming", r_gfm))

    print("\n" + "=" * 78)
    if not r_gff["ok"] and r_gfm["ok"]:
        print("RESULT: grid-forming is the difference.  The null test collapses,")
        print("        the grid-forming island survives.  C1 answers YES.")
    elif not r_gff["ok"] and not r_gfm["ok"]:
        print("RESULT: BOTH collapse.  Grid-forming alone does not save this")
        print("        island — the deficit, not the reference, may be binding.")
    elif r_gff["ok"] and r_gfm["ok"]:
        print("RESULT: BOTH survive.  The null test did NOT reproduce the A6.0")
        print("        collapse — this harness differs from the sweep and the")
        print("        comparison proves nothing until that is explained.")
    else:
        print("RESULT: grid-following survives and grid-forming does not.")
        print("        Investigate before reporting anything.")


# ═════════════════════════════════════════════════════════════════════════════
#  C1-b — how much GPU load can a grid-forming island actually HOLD?
# ═════════════════════════════════════════════════════════════════════════════
# The first C1 run returned "island survives" and that reading was too
# generous.  Inspecting the end state showed PQ_GPU.Ppf = 0: under A4-c-3 the
# BWRX-300 post-scram deficit is the whole campus, so the shed clamps at 100 %
# of the GPU tier and the island that "survives" is carrying cooling, network
# and BOP only -- 38.6 MW, no revenue load, the data centre off.
#
# Surviving is not serving.  The useful question is the boundary:
#
#     With a grid-forming island and no synchronous source, how much GPU load
#     can be RETAINED before the island stops holding?
#
# SCOPE LIMIT, stated because it decides what this number means: v12 has no
# state of charge.  This measures how much load the island can PICK UP, not
# how long it can hold it.  Duration is C3 and needs SOC first.

def build_retained(smr_key, retain_mw, gfm=True, ld=None, tes_dynamic=True):
    """Same case, but shed only down to `retain_mw` of GPU load."""
    ld = ld or v10.LOAD_S7
    gen_pu = sum(ld.values()) / BASE_MVA
    shed = max(0.0, ld["gpu_mw"] - retain_mw)

    ss = v12.build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_GPU"],
                        bess_dynamic=False, tes_dynamic=tes_dynamic,
                        ess_slow_mw=0.0, ess_fast_mw=0.0)
    if gfm:
        add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                      rated_mw=v12.SLOW_BESS_RATED_MW)
    else:
        v12._add_storage_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                               rated_mw=v12.SLOW_BESS_RATED_MW,
                               droop_ddn=v12.SLOW_BESS_DROOP,
                               imax=v12.BESS_IMAX_SLOW)
    v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                           rated_mw=v12.FAST_BESS_RATED_MW,
                           droop_ddn=v12.FAST_BESS_DROOP,
                           imax=v12.BESS_IMAX_FAST)
    v10._apply_island(ss, t_island=5.0)

    # Trip the machine exactly as _apply_scram_v12 does for a reactor whose
    # turbine does not survive (A5.2), then apply OUR shed instead of the
    # policy's, so retain_mw is the only thing varying.
    ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU",
                          dev="GENROU_SMR", t=10.0))
    if shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=10.2, tag="C1",
                             shunt_dev="Sh_GPU", pq_dev="PQ_GPU",
                             pq_base_mw=ld["gpu_mw"])
    return ss


def hold_test(smr_key, retain_mw, gfm=True, tf=40.0):
    ss = build_retained(smr_key, retain_mw, gfm=gfm)
    try:
        t, f, vb = v12.run_tds(ss, tf=tf, h=1 / 240.0)
    except v12.TDSFailed as e:
        return dict(ok=False, retain=retain_mw, reason=str(e))
    m = t >= 10.0
    return dict(ok=True, retain=retain_mw,
                nadir=float(np.min(f[m])), f_end=float(f[-1]),
                v_min=float(np.min(vb[m])), v_end=float(np.min(vb[-1])))
