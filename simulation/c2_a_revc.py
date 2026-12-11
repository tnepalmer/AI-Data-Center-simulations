#!/usr/bin/env python3
"""
C2-a Rev C — Qdrp on the correct per-unit base, and whether it matters.

THE DEFECT, STATED PRECISELY

ANDES REGF1 computes its voltage reference as

    vref2 = (PIqlim_y - Qsen_y) * Qdrp + vref                (regf1.py)

`Qsen_y` is a filtered `Qe`, which is in SYSTEM-base pu (500 MVA here), and
`Qdrp` carries no base flag, so it is never converted device -> system at
setup().  The EFFECTIVE device-base voltage droop is therefore

    droop_dev = Qdrp * Sn / BASE

With the ANDES default 0.045 that is 1.35 % on a 150 MW unit, 2.25 % at 250,
2.70 % at 300 and 3.15 % at 350.  **The effective reactive droop of the former
changes every time its rating changes** -- which is exactly the defect C2.0
found in `wdrp`, in the other half of the same model.  It is the last parameter
in the former still carrying it.

WHAT THE CORRECT VALUE IS -- AND THIS IS NOT THE SAME QUESTION AS wdrp's

`wdrp` had a like-for-like target: the REPCA1 fleet runs 2 % droop on its own
device base, so C2.1 matched it.  **Qdrp has no such counterpart.**  The fleet's
plant controller is configured `VCFlag=0, RefFlag=0, Fflag=1, PLflag=1`
(andes_v13.py:182) -- frequency and power control only, with no plant-level
reactive droop to match.  The fleet's reactive behaviour is REECA1's local
voltage control, which is not a droop.

So the device-base value has to be CHOSEN with a basis rather than matched.
The choice made here is to keep the number and fix the base:

    0.045 = 4.5 % voltage droop referred to the DEVICE's own reactive rating

which sits inside the conventional 3-5 % band for synchronous-machine AVR
reactive droop and for droop-controlled inverters.  **ANDES's default is a
perfectly ordinary device-base value; it is only the base that is wrong.**
That framing matters, because it means this is a units correction and not a
retuning -- nothing about the intended design behaviour changes.

    Qdrp_sys = 0.045 * BASE / Sn          (same transform as wdrp_sys)

THE PREDICTION, MADE BEFORE THE RUNS

Correcting the base roughly DOUBLES the effective reactive droop at 250 MW
(0.045 -> 0.090 system-base), so the former becomes a softer voltage source.
But the former's reactive output was measured at only 0.09-0.18 pu of rating
(C2.3), so the reactive error the droop acts on is small:

    at 250 MW, Q ~ 0.15 pu dev = 37.5 MVAr = 0.075 system pu
    voltage-reference shift = Qdrp * Q  ->  0.0034 pu default, 0.0068 corrected

  PREDICTION: bus voltages move by SINGLE-DIGIT milli-pu, frequency moves by
  less than each row's own ripple, no verdict changes, and V min stays far
  above the 0.70 pu undervoltage element.  C2-a goes to Rev C as a units
  correction with no result attached.

  FALSIFIABLE: if the nadir moves by more than its ripple, then P and Q are
  coupled strongly enough in this island to matter, and C2-a reopens on more
  than the base -- every Track C frequency result would then carry a reactive
  tuning dependency nobody has swept.
"""
import os, sys, json, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

TSTEP    = 1 / 240.0
T_EVENT  = 10.0
CKPT_MW  = 58.7
QDRP_DEV = 0.045          # 4.5 % voltage droop on the DEVICE's reactive rating
CKPT     = "/root/c2/c2_a_revc.json"


def qdrp_sys(sn_mw, droop_dev=QDRP_DEV):
    """Same transform as cf.wdrp_sys -- device-base intent on a system-base knob."""
    return droop_dev * v12.BASE_MVA / sn_mw


def run_case(former_mw, corrected, retain_mw=CKPT_MW, t_shed_ms=20.0,
             tf=40.0, tstep=TSTEP):
    ss = cs.build(retain_mw, t_shed=T_EVENT + t_shed_ms / 1000.0,
                  former_mw=former_mw, fast_retune=None)
    g = ss.REGF1
    i = list(g.idx.v).index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, cf.DROOP_DEV)
    g.dwmax.v[i] = 2 * np.pi * cf.DW_LIM_HZ
    g.dwmin.v[i] = -2 * np.pi * cf.DW_LIM_HZ
    g.rf.v[i] = 0.06                                   # C2-a Rev B, device base
    qd = qdrp_sys(former_mw) if corrected else 0.045   # the one variable
    g.Qdrp.v[i] = qd
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    # Qdrp carries no base flag, so setup() must NOT have touched it.
    assert abs(float(ss.REGF1.Qdrp.v[i]) - qd) < 1e-12, "Qdrp was converted"

    ss.TDS.config.tf = tf
    ss.TDS.config.tstep = tstep
    ss.TDS.config.fixt = True
    ss.TDS.init()
    eff = float(ss.TDS.h)
    assert abs(eff - tstep) < 1e-12, f"EFFECTIVE step {eff} != {tstep}"
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=tstep)
    ok = bool(ss.TDS.run())

    t = np.array(ss.dae.ts.t)
    sn = float(g.Sn.v[0])
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * v12.BASE_MVA
    qe = np.asarray(ss.dae.ts.get_data([g.Qe])).flatten() * v12.BASE_MVA
    vb = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * 60.0
    m = t >= T_EVENT
    # each row quoted against its OWN ripple, measured on the settled tail
    tail = t >= (tf - 5.0)
    ripple = float(np.max(f[tail]) - np.min(f[tail])) if tail.sum() > 2 else float("nan")
    vmin_i = int(np.argmin(vb[m].min(axis=1)))
    return dict(
        ok=ok, former_mw=sn, corrected=bool(corrected), qdrp=round(qd, 6),
        effective_droop_dev_pct=round(100 * qd * sn / v12.BASE_MVA, 3),
        nadir_hz=round(float(np.min(f[m])), 4),
        final_hz=round(float(f[-1]), 4),
        ripple_hz=round(ripple, 4),
        peak_pu=round(float(np.max(np.abs(pe[m]))) / sn, 4),
        v_min_pu=round(float(np.min(vb[m])), 4),
        v_max_pu=round(float(np.max(vb[m])), 4),
        v_min_bus=int(np.argmin(vb[m].min(axis=0)) + 1),
        q_max_mvar=round(float(np.max(np.abs(qe[m]))), 2),
        q_max_pu_of_rating=round(float(np.max(np.abs(qe[m]))) / sn, 4),
        effective_step_s=eff,
    )


if __name__ == "__main__":
    D = json.load(open(CKPT)) if os.path.exists(CKPT) else {}
    for mw in (250.0, 300.0, 350.0):
        for corrected in (False, True):
            k = f"{mw:g}_{'corr' if corrected else 'dflt'}"
            if k in D:
                print("skip", k); continue
            r = run_case(mw, corrected)
            D[k] = r
            json.dump(D, open(CKPT, "w"), indent=1)
            print(f"{k:12s} Qdrp={r['qdrp']:.4f} "
                  f"({r['effective_droop_dev_pct']:.2f} % dev) "
                  f"nadir={r['nadir_hz']:.4f} +/-{r['ripple_hz']:.4f} "
                  f"peak={r['peak_pu']:.4f} pu "
                  f"Vmin={r['v_min_pu']:.4f} (bus {r['v_min_bus']}) "
                  f"Vmax={r['v_max_pu']:.4f} "
                  f"Qmax={r['q_max_mvar']:.1f} MVAr = {r['q_max_pu_of_rating']:.3f} pu",
                  flush=True)

    print("\n=== DELTAS, each against its own ripple ===")
    for mw in (250.0, 300.0, 350.0):
        a, b = D.get(f"{mw:g}_dflt"), D.get(f"{mw:g}_corr")
        if not (a and b):
            continue
        dn = (b["nadir_hz"] - a["nadir_hz"]) * 1000.0
        rip = max(a["ripple_hz"], b["ripple_hz"]) * 1000.0
        print(f"{mw:5.0f} MW  dNadir {dn:+7.2f} mHz vs ripple +/-{rip/2:5.2f} "
              f"-> {'INSIDE the ripple' if abs(dn) < rip/2 else '*** OUTSIDE ***'}"
              f" | dVmin {(b['v_min_pu']-a['v_min_pu'])*1000:+6.2f} mpu"
              f" | dVmax {(b['v_max_pu']-a['v_max_pu'])*1000:+6.2f} mpu"
              f" | dPeak {(b['peak_pu']-a['peak_pu'])*1000:+6.2f} mpu")
