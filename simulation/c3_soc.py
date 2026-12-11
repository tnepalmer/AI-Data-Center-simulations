#!/usr/bin/env python3
"""
C3.0 — state of charge, and a horizon in minutes.

THE PREREQUISITE, AND WHY IT IS TWO PIECES NOT ONE

v12 has no SOC.  That was defensible over a 70 s window (<1 % of rated MWh) and
it is not once the fleet carries the island for minutes.  But the obvious fix --
"run the TDS for 26 minutes" -- is not one: at h = 1/240 that is ~374,000 steps
per case, which cannot be swept.  And it would be answering an energy question
with a dynamics tool.

So C3 is split at the physics:

  1. THE ANDES WINDOW (0-60 s) -- where frequency, current limits and protection
     decide whether the island exists at all.  SOC is integrated here from each
     device's own Pe, on the MEASURED callback period (C2.2-a), so the energy
     drawn during the transient is exact rather than assumed.

  2. THE ENDURANCE LAYER (minutes) -- where the island is quasi-steady and the
     only question is energy against Track A's critical-load staircase
     (240 s checkpoint / 120 s GPU shutdown / 1200 s thermal decay, A1.5).
     Frequency is not the binding variable there; MWh is.

The two must agree where they overlap.  That overlap check is the deliverable of
this step -- without it the split is an assumption, not a method.
"""
import json
import numpy as np
import andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

# ── Track A's staircase, taken from A1_5_tiers_and_critical_load.md, not rebuilt ──
# Rebuilding it from the nine constants double-counts: the 18.4 MW hold rate IS
# network + cooling-tail + BOP, and cooling DECLINES through the phases
# (14.0 -> 3.7 -> 1.8 MW) rather than sitting at COOLING_CRITICAL_MW.
# Phase: (name, seconds, IT MW, cooling MW, network MW held, network MW shed)
# A1.5's Total column runs 0.6-1.6 MW above the sum of its own IT+cooling+network
# columns (BOP and distribution, presumably).  Use its PUBLISHED totals so this
# layer reproduces Track A exactly instead of paraphrasing it; the residual is
# recorded as an open question rather than silently absorbed.
A15_STAIRCASE = [   # name, seconds, total MW held, total MW shed
    ("checkpoint",    240.0, 90.8, 90.8),
    ("gpu shutdown",  120.0, 21.1, 21.1),
    ("thermal decay",1200.0, 19.2,  4.5),
]
A15_TOTAL_HELD_MWH = 13.2      # published
A15_TOTAL_SHED_MWH = 8.3       # published
HOLD_FABRIC_MW = 18.4
SHED_FABRIC_MW = 3.7
GPU_AT_CHECKPOINT_MW = 58.7    # the emergency-checkpoint IT floor


def attach_soc(ss, e_rated_mwh, h=1/240.):
    """Integrate each grid-forming and grid-following storage device's own Pe.

    Sign convention: positive Pe = discharging = SOC falling.
    """
    st = {"t_prev": None, "dt": None, "e_mwh": {}, "p_last": {}, "peak_mw": {}}
    prev = ss.TDS.callpert
    gfm = list(ss.REGF1.idx.v) if ss.REGF1.n else []
    gfl = list(ss.REGCA1.idx.v) if ss.REGCA1.n else []
    for k in gfm + gfl:
        st["e_mwh"][k] = 0.0; st["peak_mw"][k] = 0.0

    def pert(t, system):
        if prev is not None:
            prev(t, system)
        tnow = float(t)
        if st["t_prev"] is not None:
            d = tnow - st["t_prev"]
            if d > 0:
                st["dt"] = d
                for mdl, keys in ((system.REGF1, gfm), (system.REGCA1, gfl)):
                    if not keys:
                        continue
                    pe = np.asarray(mdl.Pe.v) * v12.BASE_MVA
                    for j, k in enumerate(keys):
                        p = float(pe[j])
                        st["e_mwh"][k] += p * d / 3600.0      # MW * s -> MWh
                        st["p_last"][k] = p
                        st["peak_mw"][k] = max(st["peak_mw"][k], abs(p))
        st["t_prev"] = tnow

    ss.TDS.callpert = pert
    st["e_rated_mwh"] = e_rated_mwh
    return st


def window_energy(former_mw=250.0, e_rated_mwh=200.0, retain_mw=0.0,
                  t_shed_ms=20.0, tf=60.0, h=1/240.):
    """Run the ANDES window with SOC attached and report the energy it costs."""
    ss = cs.build(retain_mw, t_shed=10.0 + t_shed_ms/1000.0,
                  former_mw=former_mw, fast_retune=None)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, cf.DROOP_DEV)
    g.dwmax.v[i] = 2*np.pi*cf.DW_LIM_HZ; g.dwmin.v[i] = -2*np.pi*cf.DW_LIM_HZ
    g.rf.v[i] = 0.06                                    # C2-a Rev B
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf = tf; ss.TDS.config.h = h; ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    soc = attach_soc(ss, e_rated_mwh, h=h)
    ok = ss.TDS.run()
    t = np.array(ss.dae.ts.t)
    # independent cross-check: integrate the stored trace by trapezoid
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * v12.BASE_MVA
    m = t >= 10.0
    e_trace = float(np.trapezoid(pe[m], t[m]) / 3600.0)
    e_cb = soc["e_mwh"].get("REGF_BESS_S", 0.0)
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    return dict(ok=bool(ok), tf=tf, former_mw=former_mw,
                e_former_mwh_callback=round(e_cb, 5),
                e_former_mwh_trace=round(e_trace, 5),
                agreement_pct=round(100*abs(e_cb - e_trace)/max(abs(e_trace), 1e-9), 2),
                pct_of_fleet=round(100*e_cb/e_rated_mwh, 4),
                peak_mw=round(soc["peak_mw"].get("REGF_BESS_S", 0.0), 1),
                nadir=round(float(np.min(f[m])), 4),
                cb_period_ms=round(1000*(soc["dt"] or 0), 2))


def staircase(hold_fabric=True):
    """A1.5's published staircase.  Reproducing its totals is the check that this
    layer is reading Track A rather than paraphrasing it."""
    rows=[]
    for name, dur, mw_h, mw_s in A15_STAIRCASE:
        mw = mw_h if hold_fabric else mw_s
        rows.append(dict(phase=name, seconds=dur, mw=mw, mwh=round(mw*dur/3600.0,3)))
    total = round(sum(r["mwh"] for r in rows), 2)
    ref = A15_TOTAL_HELD_MWH if hold_fabric else A15_TOTAL_SHED_MWH
    return rows, total, round(total-ref, 2)


def hold_curve(fleet_mwh=(100.,150.,200.,300.,400.), to_safe_mwh=None, hold_mw=None):
    """Hours of site-alive time after the shutdown energy is spent."""
    out=[]
    for e in fleet_mwh:
        usable = e - to_safe_mwh
        out.append(dict(fleet_mwh=e, after_shutdown_mwh=round(usable,2),
                        hours=round(usable/hold_mw, 2) if usable > 0 else 0.0))
    return out


if __name__ == "__main__":
    out={}
    print("— A1.5 staircase, reproduced —")
    for hold in (True, False):
        rows, tot, delta = staircase(hold)
        out[f"staircase_hold={hold}"]=dict(rows=rows, total_mwh=tot, delta_vs_A15=delta)
        print(f"  fabric {'held':4s} {tot} MWh (A1.5: {A15_TOTAL_HELD_MWH if hold else A15_TOTAL_SHED_MWH}, delta {delta})"
              if hold else
              f"  fabric shed  {tot} MWh (A1.5: {A15_TOTAL_SHED_MWH}, delta {delta})")
    for hold, tot, mw in ((True, 13.2, HOLD_FABRIC_MW), (False, 8.3, SHED_FABRIC_MW)):
        c = hold_curve(to_safe_mwh=tot, hold_mw=mw)
        out[f"hold_curve_hold={hold}"]=c
        print(f"  hold curve, fabric {'held' if hold else 'shed'} ({mw} MW): " +
              ", ".join(f"{r['fleet_mwh']:.0f} MWh -> {r['hours']} h" for r in c))
    json.dump(out, open("c3_staircase.json","w"), indent=1)
