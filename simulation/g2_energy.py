#!/usr/bin/env python3
"""
g2_energy.py -- Track G, sub-step G2 (2026-10-05): battery ENERGY per point.

Energy is not a transient question (C3: the whole 50 s transient costs
0.543 MWh at 8 halls), so it is computed, not simulated.  Four duties, each
derived from a decided input; the battery must cover the largest:

  E_shutdown  (architecture B, single-unit reactors)   the A1.5 safe-shutdown
              staircase, 13.16 MWh held at 8 halls (C3, measured), x K.
              C-P1: the product is "shut down safely".
  E_bridge_B  (architecture B, NuScale)                 bridging the surviving
              modules' ramp to rated after a single-module trip (A4-c-3's
              basis: siblings ramp at 5 %/min of rated).  Load-follow (G-8)
              puts each module at L/4 pre-trip, so survivors start at 0.75 L.
  E_bridge_A  (architecture A, every reactor)           bridging to grid import
              at the D-5 addendum ramp, 25-50 MW/min, from zero after a trip.
              Reported at both ends of the band.
  E_peak      (both architectures, above-rating points) the campus load above
              the reactor rating, integrated over every published scenario's
              dispatch profile.  In B the battery is the only source for it;
              in A the tie can carry it, so it is reported, not required.

Then the C-RATE FLOOR (C3's commodity finding): standard 2-8 h products ship at
0.125-0.5 C, so a grid-forming inverter of P MW brings at least 2 h x P MWh of
cells whether the duty needs them or not.  The governing energy is the larger
of the duty and the floor, and the report says which governed.

Natrium is shown with its TES: in B the 155 MW tap carries the post-scram
deficit for 5.5 h (A-W5-g), so its BATTERY energy duty is the transient only.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import campus_scale as cs
import andes_v13 as v12
import smr_bess_sim_v13 as S

E_SHUTDOWN_8H = 13.16          # MWh, C3 held-fabric staircase (measured)
E_TRANSIENT_8H = 0.543         # MWh, C3 whole transient
SIBLING_RAMP = 0.05            # per minute of rated (A4-c-3 basis)
IMPORT_RAMP = (25.0, 50.0)     # MW/min, D-5 addendum
C_RATE_FLOOR_H = 2.0           # 0.5 C, the shortest standard product (C3)
SCEN_FNS = [getattr(S, k) for k in sorted(dir(S)) if k.startswith("scenario_") and k[9:10].isdigit()]


def _bridge(deficit_mw, ramp_mw_per_min):
    """Energy to cover a deficit that a source ramps up to meet: triangle."""
    if deficit_mw <= 0:
        return 0.0
    t_min = deficit_mw / ramp_mw_per_min
    return 0.5 * deficit_mw * t_min / 60.0


def point(smr, halls, gfm_mw):
    cs.set_halls(halls)
    p = v12.SMR_PARAMS[smr]
    rated = float(p["rated_mw"])
    L = sum(v12.v10.LOAD_S7.values()) * cs.K
    out = dict(smr=smr, halls=halls, load_mw=round(L, 2), gfm_mw=gfm_mw)
    single = not p.get("turbine_survives_scram", True) or p.get("post_scram_frac", 0) < 0.5
    # architecture B
    if smr == "nuscale":
        start = 0.75 * min(L, rated)
        target = min(L, 0.75 * rated)               # A4-c-3 sheds anything above 231
        eB = _bridge(target - start, SIBLING_RAMP * rated)
        basis_B = "module-ramp bridge"
    elif p.get("has_tes"):
        eB = E_TRANSIENT_8H * cs.K
        basis_B = "transient only (TES carries the deficit 5.5 h)"
    else:
        eB = E_SHUTDOWN_8H * cs.K
        basis_B = "safe-shutdown staircase (C-P1)"
    # architecture A: bridge the lost generation to import
    lost = min(L, rated) - (0.75 * min(L, rated) if smr == "nuscale" else 0.0)
    if p.get("has_tes"):
        lost = max(0.0, lost - v12.TES_RATED_MW)
    eA = [_bridge(lost, r) for r in IMPORT_RAMP]
    # above-rating energy, worst published scenario
    e_peak = 0.0; worst = None
    for fn in SCEN_FNS:
        sc = cs.scale_scenario(fn())
        load = np.asarray(sc["load"], float)
        dt_h = float(np.median(np.diff(sc["t"]))) / 3600.0
        e = float(np.sum(np.clip(load - rated, 0, None)) * dt_h)
        if e > e_peak:
            e_peak, worst = e, sc["short_name"]
    floor = C_RATE_FLOOR_H * gfm_mw
    dutyB = max(eB, e_peak); dutyA = max(eA)
    out.update(
        B_duty_mwh=round(dutyB, 2), B_basis=(basis_B if eB >= e_peak else f"above-rating peak ({worst})"),
        A_duty_mwh_25=round(eA[0], 2), A_duty_mwh_50=round(eA[1], 2),
        above_rating_mwh=round(e_peak, 2), above_rating_scenario=worst,
        c_rate_floor_mwh=round(floor, 1),
        B_governing_mwh=round(max(dutyB, floor), 1),
        B_governed_by=("C-rate floor" if floor >= dutyB else "duty"),
        A_governing_mwh=round(max(dutyA, floor), 1),
        A_governed_by=("C-rate floor" if floor >= dutyA else "duty"))
    cs.set_halls(8)
    return out


if __name__ == "__main__":
    mins = json.loads(sys.argv[1])          # {"bwrx300|8": 275, ...}
    rows = [point(k.split("|")[0], int(k.split("|")[1]), float(v)) for k, v in mins.items()]
    json.dump(rows, open(os.path.join(HERE, "Track G", "g2_energy.json"), "w"), indent=1)
    for r in rows:
        print(r)
