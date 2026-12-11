#!/usr/bin/env python3
"""
C2.3 - the 0.768 pu voltage minimum (Q5), open since C1.

Q5 has sat in the open-questions list since C1: every surviving run bottoms out
near 0.768 pu, which is close to the 0.70 pu GPU undervoltage element and inside
ERCOT's mandatory ride-through band (0.50-0.80 pu for 0.5 s).  C3.0 made it more
urgent, not less: the 350 MW former that HOLDS the checkpoint does so at
0.729 pu -- a BIGGER former produced a DEEPER sag, which is backwards if the
voltage were simply a capacity problem.

Three things are measured here, in order:

1. WHERE AND WHEN.  `run_case` and `hold_test` both reported min over all nine
   buses over the whole post-event window, which cannot distinguish a sustained
   depression from one sample at a switching instant.  Per-bus traces, the
   argmin bus, the time of the minimum, and the DURATION below 0.90 / 0.80 /
   0.70 pu -- because every standard that applies here is a voltage-time pair,
   not a voltage.

2. WHETHER IT IS THE SHED.  Same island, shed at 20 ms / 200 ms / never.  If
   the minimum moves with the shed instant it is a switching transient on the
   shunt path; if it does not, it is an operating point.

3. WHETHER `Qdrp` HAS THE `wdrp` DEFECT.  REGF1's voltage loop closes as

       vref2 = (PIqlim_y - Qsen_y) * Qdrp + vref
       Qe    = -vd*Iq + vq*Id          <- the NETWORK injection, system base

   so `Qdrp` multiplies a SYSTEM-base reactive error exactly as `wdrp` multiplies
   a system-base power error (C2.0).  The device-base voltage droop actually in
   force is therefore

       qdrp_dev = Qdrp * Sn / BASE_MVA

   C1's 0.045 is 1.35 % on a 150 MW unit and 3.15 % on a 350 MW one: the SAME
   parameter is a different machine at every rating, and the softer droop goes
   with the bigger former.  That predicts the sign of the C3.0 observation.
   Falsifiable: hold the DEVICE-base droop constant across ratings and the
   rating-dependence of vmin should collapse.  If it does not, this explanation
   is wrong and the sag is something else.
"""
import os, sys, warnings, logging, json, argparse
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import andes_base_v13 as v10
import c1_regf1 as c1
import c2_freq as c2
import c2_1_former as cf

BASE = v12.BASE_MVA
FN = v12.FN
BUSNAMES = {1: "SMR gen", 2: "substation", 3: "grid tie", 4: "DC MV",
            5: "ESS", 6: "cooling", 7: "IT network", 8: "GPU", 9: "BOP"}


def qdrp_sys(sn_mw, qdrp_dev):
    """System-base Qdrp that delivers `qdrp_dev` on the device's own rating."""
    return qdrp_dev * BASE / sn_mw


def build(retain_mw, t_shed=10.02, former_mw=250.0, qdrp=None, xf=None,
          smr="bwrx300"):
    ld = v10.LOAD_S7
    shed = max(0.0, ld["gpu_mw"] - retain_mw)
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_GPU"], bess_dynamic=False,
                        tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
    c1.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10, rated_mw=former_mw)
    g = ss.REGF1
    i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw)          # C2-a: device-base 2 %
    g.dwmax.v[i] = 2 * np.pi * cf.DW_LIM_HZ
    g.dwmin.v[i] = -2 * np.pi * cf.DW_LIM_HZ
    g.Pmax.v[i], g.Pmin.v[i] = 1.0, -1.0
    g.rf.v[i] = 0.06                               # C2-a Rev B
    if qdrp is not None:
        g.Qdrp.v[i] = qdrp
    if xf is not None:
        g.xf.v[i] = xf
    v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                           rated_mw=v12.FAST_BESS_RATED_MW,
                           droop_ddn=v12.FAST_BESS_DROOP,
                           imax=v12.BESS_IMAX_FAST)
    v10._apply_island(ss, t_island=5.0)
    ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU",
                          dev="GENROU_SMR", t=10.0))
    if t_shed is not None and shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=t_shed, tag="C23",
                             shunt_dev="Sh_GPU", pq_dev="PQ_GPU",
                             pq_base_mw=ld["gpu_mw"])
    return ss


def run(tag, retain_mw=0.0, t_shed=10.02, former_mw=250.0, qdrp=None,
        xf=None, tf=40.0, h=1 / 240.0, keep=False):
    ss = build(retain_mw, t_shed, former_mw, qdrp, xf)
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    if not ss.PFlow.converged:
        return dict(tag=tag, collapsed="power flow")
    ss.TDS.config.tf, ss.TDS.config.h, ss.TDS.config.fixt = tf, h, True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    if not ss.TDS.run():
        return dict(tag=tag, collapsed="TDS")
    t = np.array(ss.dae.ts.t)
    if t[-1] < 0.95 * tf:
        return dict(tag=tag, collapsed=f"stopped at {t[-1]:.1f}s")

    V = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[:, :9]     # buses 1..9 only
    g = ss.REGF1
    sn = float(g.Sn.v[0])
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * BASE
    qe = np.asarray(ss.dae.ts.get_data([g.Qe])).flatten() * BASE
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * FN

    m = t >= 10.0
    tm, Vm, qm, pm, fm = t[m], V[m], qe[m], pe[m], f[m]
    k = np.unravel_index(np.argmin(Vm), Vm.shape)
    vmin, bus_min, t_min = float(Vm[k]), int(k[1]) + 1, float(tm[k[0]]) - 10.0

    # duration below each threshold, per bus, using the sample spacing
    dt = float(np.median(np.diff(tm)))
    dur = {}
    for thr in (0.90, 0.80, 0.70):
        per_bus = (Vm < thr).sum(axis=0) * dt
        dur[f"t_below_{thr:.2f}_s"] = round(float(per_bus.max()), 4)
        dur[f"bus_below_{thr:.2f}"] = (int(np.argmax(per_bus)) + 1
                                       if per_bus.max() > 0 else None)
    out = dict(tag=tag, retain=retain_mw, former_mw=sn,
               t_shed=(None if t_shed is None else round(t_shed - 10.0, 3)),
               qdrp=float(g.Qdrp.v[0]),
               qdrp_dev=round(float(g.Qdrp.v[0]) * sn / BASE, 5),
               xf=float(g.xf.v[0]),
               vmin=round(vmin, 4), vmin_bus=bus_min,
               vmin_bus_name=BUSNAMES[bus_min], t_vmin=round(t_min, 4),
               v_end_min=round(float(np.min(Vm[-1])), 4),
               q_peak_mvar=round(float(np.max(np.abs(qm))), 2),
               q_peak_pu=round(float(np.max(np.abs(qm))) / sn, 4),
               q_at_vmin_mvar=round(float(qm[k[0]]), 2),
               p_peak_pu=round(float(np.max(np.abs(pm))) / sn, 4),
               nadir=round(float(np.min(fm)), 4),
               **dur)
    if keep:
        out["_trace"] = dict(t=tm.tolist(), V=Vm.tolist(), q=qm.tolist())
    return out


CASES = [
    # 1 - where and when, on the reference requirement case
    ("ref_250_20ms",      dict(former_mw=250.0, t_shed=10.02)),
    # 2 - is it the shed?
    ("shed_200ms",        dict(former_mw=250.0, t_shed=10.20)),
    ("no_shed",           dict(former_mw=250.0, t_shed=None, retain_mw=0.0)),
    # 3 - the rating dependence C3.0 saw, at the AS-BUILT Qdrp
    ("asbuilt_150",       dict(former_mw=150.0, t_shed=10.02)),
    ("asbuilt_350",       dict(former_mw=350.0, t_shed=10.02)),
    # 4 - the same three ratings at a CONSTANT DEVICE-BASE 4.5 % voltage droop
    ("devbase_150",       dict(former_mw=150.0, t_shed=10.02, qdrp="dev")),
    ("devbase_250",       dict(former_mw=250.0, t_shed=10.02, qdrp="dev")),
    ("devbase_350",       dict(former_mw=350.0, t_shed=10.02, qdrp="dev")),
    # 5 - the C3.0 checkpoint case, which is the one that matters
    ("ckpt_250_58.7",     dict(former_mw=250.0, t_shed=10.02, retain_mw=58.7)),
    ("ckpt_350_58.7",     dict(former_mw=350.0, t_shed=10.02, retain_mw=58.7)),
    ("ckpt_350_dev",      dict(former_mw=350.0, t_shed=10.02, retain_mw=58.7,
                               qdrp="dev")),
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--json", default="c2_3_voltage.json")
    a = ap.parse_args()
    res = {}
    for tag, kw in CASES:
        if a.only and tag not in a.only:
            continue
        kw = dict(kw)
        if kw.get("qdrp") == "dev":
            kw["qdrp"] = qdrp_sys(kw["former_mw"], c1.GFM_QDRP)
        r = run(tag, **kw)
        res[tag] = r
        print(f"{tag:18s} {r}", flush=True)
    json.dump(res, open(a.json, "w"), indent=1)
