#!/usr/bin/env python3
"""
Validation anchor 2: closed-form frequency-response cross-check.

For each SMR, the islanded microgrid is hit with a pure +50 MW load step
(no SCRAM, no relays) and the simulation is compared against textbook
closed forms that depend ONLY on the model parameters:

  Initial ROCOF (inertial response, before any control acts):
      df/dt = -dP/(2H) * f0,  dP in pu on the machine MVA base
  (storage contributes no inertia; inverter response lags ~Tg+PI)

  Settling frequency (droop equilibrium of all responsive sources):
      df_settle = -dP_MW / K_tot
      K_tot [MW/Hz] = Sn_m/(R*60)            (governor droop)
                    + D*Sn_m/60 + Dt*Sn_m/60 (machine + turbine damping)
                    + sum(ddn_i * Sn_i)/60   (storage plant droop)

If the simulation matches both, the inertia constants / MVA bases (FIX 3)
and the storage droop implementation (FIX 2) agree with first-principles
theory — the same arithmetic that exposed v11's self-rescuing SCRAM.
"""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, time, csv, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
sys.path.insert(0, _HERE_)
import numpy as np
import andes_v13 as v12
import andes_base_v13 as v10

# A6.0-c (7 Oct 2026): the closed forms below are PRIMARY (droop) response only.
# Decision D1's secondary restoration (SEC_ENABLED) pulls the island back toward
# nominal; run bare, this script reported a 102.9 % settle error that is the
# controller working, not the model breaking.  run_v13_regression.check_sfr_anchor
# and matlab_anchor/gen_ref_trace.py already disable it -- this file now does too,
# so all three anchors run under the same switches.
v12.SEC_ENABLED = False

STEP_MW = 50.0
rows = []
for smr in ("natrium", "nuscale", "bwrx300"):
    p = v12.SMR_PARAMS[smr]
    sn_m = v12.machine_sn(p)
    H = p["M"] / 2.0
    ld = v10.LOAD_S7
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_Step"], bess_dynamic=True,
                        tes_dynamic=True)
    v10._apply_island(ss, t_island=1.0)
    ss.add("Alter", dict(idx="STEP", model="Shunt", dev="Sh_Step", src="g",
                         method="=", amount=round(STEP_MW/v12.BASE_MVA, 5),
                         t=10.0))
    t, f, vb = v12.run_tds(ss, tf=40.0, h=1/240.0)

    # measured initial ROCOF: slope over the first 100 ms post-step
    m = (t >= 10.005) & (t <= 10.105)
    rocof_meas = float(np.polyfit(t[m], f[m], 1)[0])
    # measured settle
    settle_meas = float(f[np.searchsorted(t, 38.0)]) - 60.0

    # predictions
    dP_pu_machine = STEP_MW / sn_m
    rocof_pred = -dP_pu_machine / (2*H) * 60.0
    K = sn_m/(p["R"]*60.0) + 2.0*sn_m/60.0 + 0.02*sn_m/60.0
    K += v12.SLOW_BESS_DROOP*v12.SLOW_BESS_RATED_MW/60.0
    K += v12.FAST_BESS_DROOP*v12.FAST_BESS_RATED_MW/60.0
    if p.get("has_tes"):
        K += v12.TES_DROOP*v12.TES_RATED_MW/60.0
    settle_pred = -STEP_MW / K
    # deadband-corrected: storage responds to (|df| - 0.036 Hz), so the
    # equilibrium requires slightly more deviation than the ideal-droop form
    K_sto = (v12.SLOW_BESS_DROOP*v12.SLOW_BESS_RATED_MW
             + v12.FAST_BESS_DROOP*v12.FAST_BESS_RATED_MW
             + (v12.TES_DROOP*v12.TES_RATED_MW if p.get("has_tes") else 0.0))/60.0
    settle_pred_db = -(STEP_MW + K_sto*0.036) / K

    rows.append(dict(smr=smr, H_s=H, Sn_MVA=round(sn_m,1),
        rocof_pred_hz_s=round(rocof_pred,4), rocof_meas_hz_s=round(rocof_meas,4),
        rocof_err_pct=round(100*(rocof_meas-rocof_pred)/abs(rocof_pred),1),
        settle_pred_hz=round(settle_pred,4),
        settle_pred_db_hz=round(settle_pred_db,4),
        settle_meas_hz=round(settle_meas,4),
        settle_err_pct=round(100*(settle_meas-settle_pred)/abs(settle_pred),1),
        settle_db_err_pct=round(100*(settle_meas-settle_pred_db)/abs(settle_pred_db),1)))
    r = rows[-1]
    print(f"{smr}: ROCOF pred {r['rocof_pred_hz_s']} vs meas {r['rocof_meas_hz_s']} Hz/s "
          f"({r['rocof_err_pct']}%) | settle pred {r['settle_pred_hz']} vs meas "
          f"{r['settle_meas_hz']} Hz (ideal {r['settle_err_pct']}% | deadband-corr {r['settle_db_err_pct']}%)", flush=True)

with open(_os_.path.join(_HERE_, "validation_sfr.csv"), "w", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(rows[0].keys())); w.writeheader()
    for r in rows: w.writerow(r)
print("saved validation_sfr.csv")
