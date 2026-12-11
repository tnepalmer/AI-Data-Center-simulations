#!/usr/bin/env python3
"""
C2.1 — a physically defensible grid-forming unit, and what it costs.

C2.0 showed that every C1 number came from the model rather than the plant:
an integrator that remembered its worst instant, a +/-11.94 Hz software
limiter, a droop on the wrong per-unit base, and 169 % of rated output from a
device with no current limit.  C2.1 replaces all four and re-measures.

WHAT IS BUILT HERE, AND WHY EACH PIECE

1. DROOP ON THE DEVICE BASE.  ANDES REGF1 multiplies `wdrp` by a SYSTEM-base
   power error, while the REPCA1 fleet it replaces is scaled to the device
   base (andes_v13.py:180).  `wdrp_sys = droop_dev * BASE_MVA / Sn` makes a
   requested 2 % actually mean 2 % of the unit's own rating.

2. A REAL FREQUENCY BAND.  `dwmin/dwmax` default to +/-75 rad/s = +/-11.94 Hz.
   No inverter and no protection scheme tolerates that: IEEE 1547 Cat III
   trips outside roughly 57.0-61.2 Hz and the UFLS scheme here acts at 59.3.
   Set to +/-3 Hz, which contains the protection envelope and makes a limiter
   hit visible instead of silent.

3. ANTI-WINDUP / RESET.  REGF1's power-limit PI only integrates while `Psig`
   is clamped, so after an overload its state is a permanent frequency offset
   (C2.0 §2).  Here the integrator is tracked back to its droop reference with
   a time constant whenever the limiter is inactive.  This is standard
   integrator tracking, not a modelling trick -- the state is only allowed to
   persist while the condition that created it persists.

4. SECONDARY RESTORATION FOR THE FORMER.  v12's D1 loop acts on TGOV1N and
   reads GENROU.omega, so in a machine-out island it is inert and would read
   the wrong signal if it were not.  The former gets its own slow loop on the
   MEASURED island frequency (BusFreq, bus 8), with the fleet's +/-36 mHz
   deadband, biasing the same handle.  Physically this is the isochronous
   speed-reference bias v12's own docstring cites (SEL, isochronous load
   sharing); electrically it is what makes an island settle at 60.00 Hz
   instead of at a droop offset.

5. A CURRENT LIMIT -- AS A CRITERION, NOT A CONTROL.  No model in the ANDES
   REGF family limits current: REGF1, REGF2 and REGF3 share `REGFInnerPIModel`
   and none of them bounds Id/Iq.  Rather than invent post-limit behaviour, the
   limit is enforced as a VERDICT: a case whose former exceeds `ILIM_PU` of its
   rating is reported as NOT HELD, because a real unit would have current-
   limited and stopped behaving as a voltage source at that instant.
   This is deliberately conservative and it is stated as a limitation.

   Note the physics it exposes: A2.10 made the loads constant power, so
   lowering frequency does not shed load.  A current-limited former in a
   constant-power island therefore has no way to reduce its own output -- only
   load shedding can.  That is why shed timing, not former sizing, is what the
   numbers below come down to.
"""
import os, sys, warnings, logging, argparse, json
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import c1_regf1 as c1
import c2_freq as c2

FN = v12.FN
BASE = v12.BASE_MVA

# ── the C2.1 parameter set (decision C2-a) ──────────────────────────────────
DROOP_DEV   = 0.02      # 2 % on the DEVICE base, matching the REPCA1 fleet
DW_LIM_HZ   = 3.0       # frequency-deviation limiter, was +/-11.94 Hz
PMAX_DEV    = 1.0       # power-limiter set point, device base
ILIM_PU     = 1.20      # current/apparent-power limit used as the verdict
T_TRACK_S   = 2.0       # anti-windup tracking time constant
SEC_KI      = 0.02      # secondary restoration gain, pu-xi per Hz per second
SEC_DB_HZ   = 0.036     # same deadband as the fleet (IEEE 1547 Cat III)
SEC_T_START = 1.0       # s after the event before restoration acts
SEC_CLAMP   = 1.0       # bound on the restoration bias


def wdrp_sys(sn_mw, droop_dev=DROOP_DEV):
    return droop_dev * BASE / sn_mw


def build(retain_mw, smr="bwrx300", physical=True, droop_dev=DROOP_DEV,
          dw_lim_hz=DW_LIM_HZ, fast_retune=None):
    """C1's retained-load case, with the former's parameters on the device base."""
    orig = c1.add_gfm_plant

    def patched(ss, tag, host_bus, plant_bus, rated_mw, wdrp=c1.GFM_WDRP,
                qdrp=c1.GFM_QDRP):
        pv = orig(ss, tag, host_bus, plant_bus, rated_mw, wdrp, qdrp)
        g = v12.former_model(ss)
        i = g.idx.v.index(f"REGF_{tag}")
        if physical:
            g.wdrp.v[i] = wdrp_sys(rated_mw, droop_dev)
            g.dwmax.v[i] = 2 * np.pi * dw_lim_hz
            g.dwmin.v[i] = -2 * np.pi * dw_lim_hz
            g.Pmax.v[i] = PMAX_DEV
            g.Pmin.v[i] = -PMAX_DEV
        return pv

    c1.add_gfm_plant = patched
    try:
        ss = c1.build_retained(smr, retain_mw, gfm=True)
    finally:
        c1.add_gfm_plant = orig
    if fast_retune:                      # A4.5's plant-controller retune, fast layer
        r = ss.REPCA1
        i = r.idx.v.index("REPC_BESS_F")
        r.Kpg.v[i], r.Kig.v[i] = fast_retune
    return ss


def install_former_controls(ss, t_event=10.0, h=1 / 240.0, restore=True):
    """Anti-windup tracking + secondary restoration on the former's own loop.

    The only external handle REGF1 exposes is its power-limit integrator state
    (`Paux` is forced to zero by its own equation).  That state sets the droop
    reference, so both controls act through it -- which is also why they cannot
    be separated in this model and are reported together.
    """
    g = v12.former_model(ss)
    if g is None:
        return None
    bf = ss.BusFreq
    col = list(bf.idx.v).index("BF_ISL8")
    pmax_sys = float(g.Pmax.v[0])            # already converted to system base
    state = {"xi0": None, "bias": 0.0, "n_lim": 0, "t_lim": 0.0,
             "t_prev": None, "dt": None}
    prev = ss.TDS.callpert

    def pert(t, system):
        if prev is not None:
            prev(t, system)
        gg = v12.former_model(system)
        # C2.2-a: this callback fires at TDS.config.tstep (~30 Hz), not at the
        # solver step h.  Advancing by h made every time constant 8x too slow.
        tnow = float(t)
        if state["t_prev"] is not None:
            d = tnow - state["t_prev"]
            if d > 0:
                state["dt"] = d
        state["t_prev"] = tnow
        dt = state["dt"] or h
        if state["xi0"] is None:
            state["xi0"] = float(gg.PIplim_xi.v[0])
        p = float(gg.Psen_y.v[0])
        limiting = abs(p) > pmax_sys
        if limiting:
            state["n_lim"] += 1
            state["t_lim"] += dt
            return                            # the limiter has authority
        if restore and t > t_event + SEC_T_START:
            f = float(bf.f.v[col]) * FN
            err = 60.0 - f
            if abs(err) > SEC_DB_HZ:
                state["bias"] += SEC_KI * err * dt
                state["bias"] = max(-SEC_CLAMP, min(SEC_CLAMP, state["bias"]))
        target = state["xi0"] + state["bias"]
        xi = float(gg.PIplim_xi.v[0])
        gg.PIplim_xi.v[0] = xi + (target - xi) * min(1.0, dt / T_TRACK_S)

    ss.TDS.callpert = pert
    return state   # state["dt"] reports the measured callback period


def run_case(retain_mw, physical=True, restore=True, tf=60.0, h=1 / 240.0,
             smr="bwrx300", droop_dev=DROOP_DEV, sec_ki=None, fast_retune=None):
    global SEC_KI
    if sec_ki is not None:
        SEC_KI = sec_ki
    ss = build(retain_mw, smr=smr, physical=physical, droop_dev=droop_dev,
               fast_retune=fast_retune)
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    if not ss.PFlow.converged:
        return dict(retain=retain_mw, collapsed="power flow")
    ss.TDS.config.tf = tf
    ss.TDS.config.h = h
    ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    st = install_former_controls(ss, h=h, restore=restore) if physical else None
    if not ss.TDS.run():
        return dict(retain=retain_mw, collapsed="TDS")
    t = np.array(ss.dae.ts.t)
    if t[-1] < 0.95 * tf:
        return dict(retain=retain_mw, collapsed=f"stopped at {t[-1]:.1f}s")
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * FN
    g = v12.former_model(ss)
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * BASE
    sn = float(g.Sn.v[0])
    m = t >= 10.0
    over = np.abs(pe) > ILIM_PU * sn
    vmin = float(np.min(np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[m][:, :9]))
    out = dict(retain=retain_mw,
               nadir=float(np.min(f[m])), settle=float(f[-1]),
               p_peak_pu=float(np.max(np.abs(pe[m])) / sn),
               p_end_mw=float(pe[-1]),
               t_over_ilim_s=float(np.sum(over[m]) * h),
               vmin=vmin,
               ufls_s1=bool(np.min(f[m]) < 59.3),
               ufls_s2=bool(np.min(f[m]) < 58.5))
    out["held"] = (out["t_over_ilim_s"] == 0.0 and out["settle"] > 59.3)
    if st:
        out["t_pmax_limited_s"] = round(st["t_lim"], 3)
        out["sec_bias"] = round(st["bias"], 4)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--retain", type=float, nargs="*",
                    default=[0.0, 50.0, 100.0, 150.0, 190.0])
    ap.add_argument("--tf", type=float, default=60.0)
    ap.add_argument("--arms", nargs="*", default=["physical"])
    ap.add_argument("--json", default="c2_1.json")
    a = ap.parse_args()
    res = {}
    for arm in a.arms:
        for rm in a.retain:
            kw = dict(physical=arm != "c1", restore=arm != "norestore")
            if arm == "seck": kw["sec_ki"] = 0.1
            if arm == "fastretune": kw.update(sec_ki=0.1, fast_retune=(2.0, 5.0))
            r = run_case(rm, tf=a.tf, **kw)
            res[f"{arm}_{rm:g}"] = r
            print(f"{arm:10s} retain {rm:5.0f} -> {r}", flush=True)
    json.dump(res, open(a.json, "w"), indent=1)
