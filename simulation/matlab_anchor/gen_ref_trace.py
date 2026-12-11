#!/usr/bin/env python3
"""Dump the full ANDES frequency trajectory for the SFR +50 MW step case.

Same case as validate_sfr.py (islanded, storage in service, +50 MW step at
t = 10 s) but saves the whole trace, not just ROCOF/settle scalars, so the
MATLAB anchor can be overlaid on it -- including the NADIR, which the
closed-form anchor cannot predict.
"""
import os, sys, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))   # Current V13/ (was a sandbox path)
import numpy as np
import andes_v13 as v12          # renamed 2026-09-23; aliases kept
import andes_base_v13 as v10

# ── A6.0-c (2026-09-11) ──────────────────────────────────────────────────────
# The MATLAB anchor is a PRIMARY-response model: swing equation, governor,
# storage droop.  It has no secondary loop.  Decision D1 added secondary
# restoration to andes_v12 (SEC_ENABLED), which pulls the island back toward
# nominal and takes the measured settle from -0.147 Hz to -0.029 Hz.
#
# run_v12_regression.check_sfr_anchor was updated for this and disables the
# loop for its duration.  THIS FILE WAS NOT, so every reference trace written
# since D1 has carried secondary restoration the MATLAB side cannot represent,
# and the settle comparison has been measuring the controller rather than the
# model.  Disable it here too, for the same reason and in the same way.
v12.SEC_ENABLED = False

STEP_MW = 50.0
OUT = os.path.join(_HERE, "andes_ref")   # where run_sfr_validation.m reads (REF_DIR)
os.makedirs(OUT, exist_ok=True)

for smr in ("natrium", "nuscale", "bwrx300"):
    p = v12.SMR_PARAMS[smr]
    ld = v10.LOAD_S7
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_Step"], bess_dynamic=True,
                        tes_dynamic=True)
    v10._apply_island(ss, t_island=1.0)
    ss.add("Alter", dict(idx="STEP", model="Shunt", dev="Sh_Step", src="g",
                         method="=", amount=round(STEP_MW / v12.BASE_MVA, 5),
                         t=10.0))
    t, f, vb = v12.run_tds(ss, tf=40.0, h=1 / 240.0)
    np.savetxt(os.path.join(OUT, f"andes_{smr}_sfr50.csv"),
               np.column_stack([t, f]), delimiter=",",
               header="t_s,f_hz", comments="")
    m = (t >= 10.0) & (t <= 40.0)
    nadir = float(np.min(f[m])); t_nadir = float(t[m][np.argmin(f[m])])
    print(f"{smr}: nadir {nadir:.4f} Hz at t={t_nadir:.3f}s "
          f"(t-t_step={t_nadir-10:.3f}s), settle {f[np.searchsorted(t,38.0)]:.4f}",
          flush=True)
print("saved traces to", OUT)
