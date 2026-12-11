#!/usr/bin/env python3
"""
C3 — state of charge ENFORCED, and the three numbers C3 owes.

WHAT CHANGED SINCE C3.0, AND WHY THIS IS NOT A RERUN

1. C-P1 was answered on 14 Sep: the product is SHUT DOWN SAFELY.  So the
   operating point is no longer "retain 0 MW and see whether the island
   lives".  It is "hold Track A's 58.7 MW emergency-checkpoint IT floor
   through a 240 s checkpoint".  C3.0's headline energy figure was measured
   at retain = 0, which is not the product.

2. C2.3 found that `TDS.config.h` is not an ANDES key.  `c3_soc.py` line 99
   sets exactly that, so EVERY C3.0 energy figure ran at tstep = 1/30 s
   (33.3 ms), not the 1/240 s it asked for.  Re-measured here at the step
   that is actually applied, with an assert on the EFFECTIVE value.

3. SOC was measured, not enforced.  This file enforces it -- and the
   enforcement is the interesting part, for a reason stated as a prediction
   below rather than discovered afterwards.

THE PREDICTION, MADE BEFORE THE RUNS

REGF1's `Pmax` is not a hard power limit.  It is the set point of the
power-limit PI whose output biases the DROOP REFERENCE:
    dw = w0 * wdrp * (PIplim_y - Psen_y)
So clamping Pmax lowers the frequency the former is trying to hold.  A2.10
made every load in this island CONSTANT POWER.  Lowering frequency therefore
sheds nothing, and the former's real-power output cannot fall.

  PREDICTION: clamping Pmax to zero at the moment of depletion will NOT
  reduce the former's output.  It will drive frequency down until UFLS picks
  up, and output falls only when load is actually shed.  I.e. an energy
  limit, like the current limit before it (C2.1), cannot be a control in this
  model -- it can only be a VERDICT, or be realised physically as shedding.

If that is right, SOC enforcement is a third instance of the same structural
fact about REGF1, and C3 must report the energy limit the way C2 reports the
current limit: as an exit criterion, not as a behaviour.

FALSIFIABLE EITHER WAY.  If clamping Pmax DOES pull the output down, the
prediction is wrong, the mechanism is a control, and this file says so.
"""
import os, sys, json, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12, andes_base_v13 as v10
import c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

TSTEP   = 1 / 240.0
T_EVENT = 10.0          # scram
T_ISL   = 5.0           # island forms
CKPT_MW = 58.7          # A1.5 emergency-checkpoint IT floor
CKPT_S  = 240.0         # A1.5 phase-0 duration
CKPT    = "/root/c2/c3_enforce.json"

# ── A1.5, read from A1_5_model_output.txt (the model's own printout) ─────────
# Phase, duration s, IT MW, cooling MW, network MW, PUBLISHED total MW
A15 = [
    ("checkpoint",     240.0, 58.7, 14.0, 16.5, 90.8),
    ("gpu shutdown",   120.0,  0.3,  3.7, 16.5, 21.1),
    ("thermal decay", 1200.0,  0.3,  1.8, 16.5, 19.2),
]
A15_SHED_PHASE2_NET = 2.0      # fabric shed after the checkpoint
A15_SHED_PHASE2_TOT = 4.5
A15_TIERS = dict(T1_it=199.9, T2_cool=21.6, T3_net=16.5, T4_bop=0.3, T5_loss=3.6)
COOL_TAU_S = 130.0             # A1: COOLING_LAG_TAU_S


def _load(path=CKPT):
    if os.path.exists(path):
        return json.load(open(path))
    return {}


def _save(d, path=CKPT):
    json.dump(d, open(path, "w"), indent=1)


# ═══════════════════════════════════════════════════════════════════════════
#  SOC — integrated, and optionally ENFORCED
# ═══════════════════════════════════════════════════════════════════════════
def attach_soc(ss, e_usable_mwh, enforce=False, t_event=T_EVENT):
    """Integrate each storage device's own Pe; optionally clamp on depletion.

    Sign convention: positive Pe = discharging = SOC falling.  Energy is
    accumulated from `t_event` so the reported figure is the cost of the
    EVENT, not of the pre-event dispatch.

    enforce=True clamps Pmax/Pmin to ~0 at depletion.  Whether that actually
    reduces output is the question this file was written to answer.
    """
    st = {"t_prev": None, "dt": None, "e_mwh": 0.0, "e_former_mwh": 0.0,
          "peak_mw": 0.0, "t_depleted": None, "clamped": False,
          "e_usable": e_usable_mwh}
    prev = ss.TDS.callpert
    g = ss.REGF1
    i = list(g.idx.v).index("REGF_BESS_S")
    n_gfl = ss.REGCA1.n

    def pert(t, system):
        if prev is not None:
            prev(t, system)
        tnow = float(t)                       # C2.2-a: t is a live object
        if st["t_prev"] is not None:
            d = tnow - st["t_prev"]
            if d > 0:
                st["dt"] = d
                if tnow >= t_event:
                    # FLEET energy: with the machine tripped, storage is the
                    # island's only source, so the sum of REGF1 + REGCA1 output
                    # IS the load being served.  Tracking only the former (as
                    # C3.0 did) understates the drain by the fast BESS's share.
                    p_f = float(system.REGF1.Pe.v[i]) * v12.BASE_MVA
                    p_g = (float(np.sum(system.REGCA1.Pe.v)) * v12.BASE_MVA
                           if n_gfl else 0.0)
                    p = p_f + p_g
                    st["e_mwh"] += p * d / 3600.0
                    st["e_former_mwh"] += p_f * d / 3600.0
                    st["peak_mw"] = max(st["peak_mw"], abs(p_f))
                    if st["e_mwh"] >= st["e_usable"] and st["t_depleted"] is None:
                        st["t_depleted"] = tnow
                    if enforce and st["t_depleted"] is not None and not st["clamped"]:
                        gg = system.REGF1
                        gg.Pmax.v[i] = 1e-6
                        gg.Pmin.v[i] = -1e-6
                        st["clamped"] = True
                        st["p_at_clamp"] = p
        st["t_prev"] = tnow

    ss.TDS.callpert = pert
    return st


def build_case(retain_mw, former_mw, t_shed_ms=20.0):
    ss = cs.build(retain_mw, t_shed=T_EVENT + t_shed_ms / 1000.0,
                  former_mw=former_mw, fast_retune=None)
    g = ss.REGF1
    i = list(g.idx.v).index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, cf.DROOP_DEV)
    g.dwmax.v[i] = 2 * np.pi * cf.DW_LIM_HZ
    g.dwmin.v[i] = -2 * np.pi * cf.DW_LIM_HZ
    g.rf.v[i] = 0.06                                   # C2-a Rev B, device base
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    return ss


def run_case(retain_mw=CKPT_MW, former_mw=300.0, e_usable_mwh=1e9,
             enforce=False, tf=60.0, tstep=TSTEP, t_shed_ms=20.0):
    """One ANDES window with SOC attached.

    THE STEP IS SET ON `config.tstep`, WHICH IS THE KEY ANDES READS (C2.3-a),
    and the EFFECTIVE value is asserted after init() -- never the requested
    one.  That assert is the only reliable countermeasure to this defect
    family; it is the eighth instance and the first in the solver.
    """
    ss = build_case(retain_mw, former_mw, t_shed_ms)
    ss.TDS.config.tf = tf
    ss.TDS.config.tstep = tstep
    ss.TDS.config.fixt = True
    ss.TDS.init()
    eff = float(ss.TDS.h)
    assert abs(eff - tstep) < 1e-12, f"EFFECTIVE step {eff} != requested {tstep}"

    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=tstep)
    soc = attach_soc(ss, e_usable_mwh, enforce=enforce)
    ok = bool(ss.TDS.run())

    t = np.array(ss.dae.ts.t)
    g = ss.REGF1
    sn = float(g.Sn.v[0])
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * v12.BASE_MVA
    pg = (np.asarray(ss.dae.ts.get_data([ss.REGCA1.Pe])).reshape(len(t), -1).sum(axis=1)
          * v12.BASE_MVA if ss.REGCA1.n else np.zeros(len(t)))
    pfleet = pe + pg
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * 60.0
    m = t >= T_EVENT
    # independent cross-check of the callback integral, on the FLEET
    e_trace = float(np.trapezoid(pfleet[m], t[m]) / 3600.0)
    e_cb = soc["e_mwh"]
    # quasi-steady output, well after the transient: the cross-layer handoff
    w = (t >= T_EVENT + 20.0) & (t <= T_EVENT + 50.0)
    def _first_below(thr):
        b = m & (f < thr)
        return round(float(t[np.argmax(b)] - T_EVENT), 4) if b.any() else None
    return dict(
        ok=ok, effective_step_s=eff, former_mw=sn, retain_mw=retain_mw,
        enforce=enforce, e_usable_mwh=e_usable_mwh,
        e_event_mwh_callback=round(e_cb, 5),
        e_event_mwh_trace=round(e_trace, 5),
        agreement_pct=round(100 * abs(e_cb - e_trace) / max(abs(e_trace), 1e-9), 3),
        e_former_only_mwh=round(soc["e_former_mwh"], 5),
        peak_mw=round(soc["peak_mw"], 2),
        peak_pu=round(soc["peak_mw"] / sn, 4),
        nadir_hz=round(float(np.min(f[m])), 4),
        final_hz=round(float(f[-1]), 4),
        settled_former_mw=round(float(np.mean(pe[w])), 3) if w.sum() else None,
        settled_fleet_mw=round(float(np.mean(pfleet[w])), 3) if w.sum() else None,
        settled_sd_mw=round(float(np.std(pfleet[w])), 3) if w.sum() else None,
        t_cross_59_3=_first_below(59.3), t_cross_58_5=_first_below(58.5),
        t_depleted=(round(soc["t_depleted"] - T_EVENT, 4)
                    if soc["t_depleted"] is not None else None),
        clamped=soc["clamped"],
        p_at_clamp_mw=round(soc.get("p_at_clamp", float("nan")), 2),
        p_after_clamp_mw=(round(float(np.mean(pfleet[t >= (soc["t_depleted"] + 1.0)])), 2)
                          if soc["t_depleted"] is not None
                          and (t >= soc["t_depleted"] + 1.0).sum() else None),
        cb_period_ms=round(1000 * (soc["dt"] or 0), 2),
    )


# ═══════════════════════════════════════════════════════════════════════════
#  The endurance layer — analytic, and reconciled against A1.5 line by line
# ═══════════════════════════════════════════════════════════════════════════
def q12_reconcile():
    """Q12: A1.5's Total column runs 0.6-1.6 MW above IT + cooling + network.

    A1.5's own tier table names five tiers; the staircase prints three
    columns.  The residual should therefore be T4 (facility BOP, flat) plus
    T5 (distribution losses, which A1.5 marks 'FAST -- follows load').  If
    the losses scale LINEARLY with served load this closes exactly.
    """
    full_served = (A15_TIERS["T1_it"] + A15_TIERS["T2_cool"]
                   + A15_TIERS["T3_net"] + A15_TIERS["T4_bop"])
    loss_frac = A15_TIERS["T5_loss"] / full_served
    rows = []
    for name, dur, it, cool, net, total in A15:
        cols = it + cool + net
        resid = total - cols
        served = cols + A15_TIERS["T4_bop"]
        pred = A15_TIERS["T4_bop"] + served * loss_frac
        rows.append(dict(phase=name, columns_mw=round(cols, 2),
                         published_total_mw=total,
                         residual_mw=round(resid, 2),
                         predicted_bop_plus_loss_mw=round(pred, 3),
                         error_mw=round(pred - resid, 3)))
    return dict(loss_fraction_of_served=round(loss_frac, 5),
                full_served_mw=round(full_served, 2), rows=rows,
                max_abs_error_mw=round(max(abs(r["error_mw"]) for r in rows), 3))


def cooling_lag_check():
    """Is A1.5's phase-0 cooling figure (14.0 MW) consistent with its own
    tau = 130 s lag, or does the staircase quietly ignore the lag?

    Cooling at the instant of the checkpoint step is the full 21.6 MW (T2).
    If it decays first-order toward the 7.9 MW non-sheddable floor, the MEAN
    over a 240 s checkpoint is
        mean = target + (start - target) * (tau/T) * (1 - exp(-T/tau))
    """
    start, target, tau = A15_TIERS["T2_cool"], 7.9, COOL_TAU_S
    def mean_over(T):
        return target + (start - target) * (tau / T) * (1 - np.exp(-T / tau))
    m240 = float(mean_over(240.0))
    m60 = float(mean_over(60.0))
    return dict(start_mw=start, floor_mw=target, tau_s=tau,
                mean_over_240s_mw=round(m240, 3),
                a15_phase0_cooling_mw=14.0,
                error_mw=round(m240 - 14.0, 3),
                mean_over_60s_mw=round(m60, 3),
                instantaneous_at_t0_mw=start,
                note="the ANDES window and the staircase are the same curve "
                     "sampled over different intervals")


def staircase():
    rows, tot_h, tot_s = [], 0.0, 0.0
    for name, dur, it, cool, net, total in A15:
        mwh_h = total * dur / 3600.0
        tot_mw_s = (A15_SHED_PHASE2_TOT if name == "thermal decay" else total)
        mwh_s = tot_mw_s * dur / 3600.0
        tot_h += mwh_h
        tot_s += mwh_s
        rows.append(dict(phase=name, seconds=dur, mw_held=total,
                         mw_shed=tot_mw_s, mwh_held=round(mwh_h, 3),
                         mwh_shed=round(mwh_s, 3)))
    return dict(rows=rows, total_held_mwh=round(tot_h, 3),
                total_shed_mwh=round(tot_s, 3),
                a15_published_held=13.2, a15_published_shed=8.3,
                delta_held=round(tot_h - 13.2, 3),
                delta_shed=round(tot_s - 8.3, 3))


def cross_layer(settled_fleet_mw):
    """THE CHECK THAT MAKES THE TWO-LAYER SPLIT A METHOD RATHER THAN AN ASSUMPTION.

    C3.0 checked the callback integral against a trapezoidal integral of the
    same trace.  That is self-consistency, not validation -- it cannot detect
    the two layers modelling different systems.  This one can:

      ANDES window, t+20..50 s   -> measured fleet output
      A1.5 staircase, phase 0    -> published 90.8 MW

    They should NOT be equal.  A1.5's phase-0 figure is the 240 s MEAN of a
    cooling load decaying with tau = 130 s, while the window is sampled in the
    first minute, when almost none of that decay has happened.  If the gap is
    exactly the cooling difference, the two layers are the same system.
    """
    it, cool, net, bop = CKPT_MW, 19.99, 17.10, 0.30       # v10.LOAD_S7 at ckpt (A1.9; was 21.14, 17.13)
    static = it + cool + net + bop
    a15_total = A15[0][5]
    a15_cool = A15[0][3]
    gap = settled_fleet_mw - a15_total
    explained = cool - a15_cool
    return dict(
        window_measured_fleet_mw=round(settled_fleet_mw, 3),
        window_static_load_mw=round(static, 3),
        window_losses_mw=round(settled_fleet_mw - static, 3),
        a15_phase0_total_mw=a15_total,
        gap_mw=round(gap, 3),
        cooling_difference_mw=round(explained, 3),
        unexplained_mw=round(gap - explained, 3),
        verdict=("the two layers reconcile to "
                 f"{abs(gap - explained):.2f} MW once the cooling lag is "
                 "accounted for"))


def crate_analysis(power_mw=300.0, sustained_mw=97.8, energy_need_mwh=13.16,
                   catalogue_mwh=(468.0, 749.0)):
    """The commercial finding, and it INVERTS what C3.0 and the gate say.

    C3.0 concluded the catalogue fleets are "oversized on energy by ~35-55x"
    against a 13.2 MWh requirement, and the gate repeats it.  That treats
    energy and power as independently purchasable.  They are not: a battery's
    deliverable power is its energy times its C-rate, and commodity grid
    storage ships at 0.125-0.5 C (2- to 8-hour durations).

    Sources for the C-rate band (manufacturer/reference data, Sep 2026):
      Tesla Megapack 2 XL   3.916 MWh / 1.927 MW = 0.49 C
      Tesla Megapack 2      3.854 MWh / 1.284 MW = 0.33 C
      Sungrow PowerTitan 3.0  "2- to 8-hour designs" = 0.125-0.5 C
    2 hours is the SHORTEST standard duration in either product line.
    """
    out = {"power_requirement_mw": power_mw, "sustained_mw": sustained_mw,
           "energy_requirement_mwh": energy_need_mwh, "rows": []}
    for c, label in ((0.5, "0.5 C - shortest standard (2 h)"),
                     (0.33, "0.33 C - Megapack 2 (3 h)"),
                     (0.25, "0.25 C - 4 h, the volume product"),
                     (2.0, "2 C - high-power, outside the grid catalogue"),
                     (8.0, "8 C - would fit the duty; no grid product")):
        mwh = power_mw / c
        out["rows"].append(dict(
            c_rate=c, label=label, cells_mwh_for_power=round(mwh, 1),
            ratio_to_energy_need=round(mwh / energy_need_mwh, 1),
            covers_catalogue=bool(catalogue_mwh[0] <= mwh <= catalogue_mwh[1])))
    at_half_c = power_mw / 0.5
    out["finding"] = (
        f"{power_mw:.0f} MW at the shortest standard commodity duration needs "
        f"{at_half_c:.0f} MWh of cells, which lands inside the catalogue's "
        f"{catalogue_mwh[0]:.0f}-{catalogue_mwh[1]:.0f} MWh. The fleets are not "
        "oversized by a procurement error -- that energy is what buying this "
        "much POWER from commodity cells costs.")
    out["energy_actually_used_pct"] = round(100 * energy_need_mwh / at_half_c, 2)
    return out


def min_fleet(e_window_mwh, reserve_frac=0.10, dod=0.90):
    """Smallest fleet that completes the shut-down, with the window's real
    cost carried rather than assumed.

    The ANDES window is the FIRST ~60 s of phase 0, so its energy is already
    inside the staircase -- it is not added.  What it does is replace the
    staircase's quasi-steady rate over that interval with a measured one, so
    any excess is a genuine addition.
    """
    sc = staircase()
    out = {}
    for tag, need in (("shut_down_fabric_held", sc["total_held_mwh"]),
                      ("shut_down_fabric_shed", sc["total_shed_mwh"])):
        usable = need * (1 + reserve_frac)
        out[tag] = dict(energy_to_safe_state_mwh=round(need, 2),
                        with_reserve_mwh=round(usable, 2),
                        rated_fleet_mwh=round(usable / dod, 2))
    out["assumptions"] = dict(reserve_frac=reserve_frac, depth_of_discharge=dod,
                              window_measured_mwh=e_window_mwh)
    # WHICH CONSTRAINT ACTUALLY BINDS.  The energy figure above is the answer to
    # "how many MWh does the shut-down consume".  It is NOT the fleet size,
    # because the fleet must also DELIVER 275-300 MW, and commodity cells do
    # that only at 0.125-0.5 C.  Reporting the energy number alone would
    # understate the fleet by more than an order of magnitude.
    e_from_energy = out["shut_down_fabric_held"]["rated_fleet_mwh"]
    e_from_power = 300.0 / 0.5
    out["binding"] = dict(
        from_energy_mwh=e_from_energy, from_power_at_0p5C_mwh=e_from_power,
        binds="power", ratio=round(e_from_power / e_from_energy, 1),
        note="the C-rate of commodity cells sets the fleet, not the shut-down "
             "energy; sizing on energy alone understates it ~37x")
    return out


def hold_curve(fleet_mwh=(50., 100., 150., 200., 300., 400.)):
    sc = staircase()
    out = []
    for e in fleet_mwh:
        rem_h = e - sc["total_held_mwh"]
        rem_s = e - sc["total_shed_mwh"]
        out.append(dict(fleet_mwh=e,
                        after_shutdown_held_mwh=round(rem_h, 2),
                        hours_at_18_4mw=round(rem_h / 18.4, 2) if rem_h > 0 else 0.0,
                        after_shutdown_shed_mwh=round(rem_s, 2),
                        hours_at_3_7mw=round(rem_s / 3.7, 2) if rem_s > 0 else 0.0))
    return out


# ═══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    D = _load()

    # ── Block C: analytic layer, no ANDES, runs in milliseconds ────────────
    if which in ("all", "C"):
        D["q12"] = q12_reconcile()
        D["cooling_lag"] = cooling_lag_check()
        D["staircase"] = staircase()
        D["hold_curve"] = hold_curve()
        _save(D)
        print("Q12 reconciliation, max |error| =",
              D["q12"]["max_abs_error_mw"], "MW")
        for r in D["q12"]["rows"]:
            print(f"   {r['phase']:15s} residual {r['residual_mw']:5.2f}  "
                  f"predicted {r['predicted_bop_plus_loss_mw']:6.3f}  "
                  f"err {r['error_mw']:+.3f}")
        cl = D["cooling_lag"]
        print(f"cooling lag: mean over 240 s = {cl['mean_over_240s_mw']} MW "
              f"vs A1.5 phase-0 {cl['a15_phase0_cooling_mw']} "
              f"(err {cl['error_mw']:+.3f})")
        sc = D["staircase"]
        print(f"staircase: {sc['total_held_mwh']} / {sc['total_shed_mwh']} MWh "
              f"(A1.5 13.2 / 8.3, delta {sc['delta_held']:+.3f} / "
              f"{sc['delta_shed']:+.3f})")

    # ── Block A: the step correction, and does Pmax do anything? ───────────
    if which in ("all", "A"):
        cases = {
            # C3.0's own case, at the step it asked for and the step it got
            "A1_c30_retain0_step30":   dict(retain_mw=0.0, former_mw=250.0,
                                            tstep=1/30., tf=60.0),
            "A2_c30_retain0_step240":  dict(retain_mw=0.0, former_mw=250.0,
                                            tstep=1/240., tf=60.0),
            # the product operating point, unenforced baseline
            "A3_ckpt_300_unenforced":  dict(retain_mw=CKPT_MW, former_mw=300.0,
                                            tf=60.0),
            # same, with an energy limit that MUST bind mid-window
            "A4_ckpt_300_enforced":    dict(retain_mw=CKPT_MW, former_mw=300.0,
                                            e_usable_mwh=0.05, enforce=True,
                                            tf=60.0),
        }
        for k, kw in cases.items():
            if k in D:
                print("skip", k)
                continue
            r = run_case(**kw)
            D[k] = r
            _save(D)
            print(f"{k:26s} step={r['effective_step_s']:.6f} "
                  f"Efleet={r['e_event_mwh_callback']:.4f} MWh "
                  f"(former {r['e_former_only_mwh']:.4f}, "
                  f"trace {r['agreement_pct']:.3f} %) "
                  f"nadir={r['nadir_hz']:.4f} peak={r['peak_pu']:.4f} pu "
                  f"fleet={r['settled_fleet_mw']} MW "
                  f"x59.3@{r['t_cross_59_3']} x58.5@{r['t_cross_58_5']} "
                  f"depleted@{r['t_depleted']} p_after={r['p_after_clamp_mw']}",
                  flush=True)

    # ── Block B: the ladder at the product's operating point ───────────────
    if which in ("all", "B"):
        for mw in (250.0, 275.0, 300.0):
            k = f"B_ckpt_{mw:g}"
            if k in D:
                print("skip", k)
                continue
            r = run_case(retain_mw=CKPT_MW, former_mw=mw, tf=60.0)
            D[k] = r
            _save(D)
            print(f"{k:26s} Efleet={r['e_event_mwh_callback']:.4f} MWh "
                  f"(former {r['e_former_only_mwh']:.4f}) "
                  f"nadir={r['nadir_hz']:.4f} peak={r['peak_pu']:.4f} pu "
                  f"fleet={r['settled_fleet_mw']}±{r['settled_sd_mw']} MW "
                  f"former={r['settled_former_mw']} MW", flush=True)

    if which in ("all", "C", "D"):
        a3 = D.get("A3_ckpt_300_unenforced", {})
        e = a3.get("e_event_mwh_callback", 0.0)
        fleet_mw = a3.get("settled_fleet_mw")
        D["min_fleet"] = min_fleet(e)
        if fleet_mw:
            D["cross_layer"] = cross_layer(fleet_mw)
            cl = D["cross_layer"]
            print("\ncross-layer handoff:")
            print(f"   window fleet   {cl['window_measured_fleet_mw']} MW "
                  f"(static load {cl['window_static_load_mw']}, "
                  f"losses {cl['window_losses_mw']})")
            print(f"   A1.5 phase 0   {cl['a15_phase0_total_mw']} MW")
            print(f"   gap            {cl['gap_mw']} MW; cooling difference "
                  f"{cl['cooling_difference_mw']} MW; "
                  f"UNEXPLAINED {cl['unexplained_mw']} MW")
        D["crate"] = crate_analysis(energy_need_mwh=D["staircase"]["total_held_mwh"])
        _save(D)
        print("\nC-rate:")
        for r in D["crate"]["rows"]:
            print(f"   {r['label']:38s} {r['cells_mwh_for_power']:7.1f} MWh "
                  f"= {r['ratio_to_energy_need']:5.1f}x the energy need"
                  f"{'   <-- inside the catalogue' if r['covers_catalogue'] else ''}")
        print("  ", D["crate"]["finding"])
        print(f"   energy actually used: {D['crate']['energy_actually_used_pct']} %")
