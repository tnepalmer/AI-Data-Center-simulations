#!/usr/bin/env python3
"""Validation figure: v11 (broken) vs v12 (fixed) — Natrium S7, 150/75."""
# NOTE (2026-08-30): repointed from batch_v12_results.csv (the pre-relay 54-case
# sweep, archived) to batch_v13_relay_results.csv, which is the same study with
# UFLS/UV relays in the loop. The relay file is a column superset, so every field
# this script reads still resolves.
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import sys, warnings, logging
sys.path.insert(0, _HERE_)
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

import andes_v11_reference as v11
import andes_v13 as v12
import andes_base_v13 as v10

# --- v11 run (as shipped), keep system for device extraction ---
ld = v10.LOAD_S7
ss11 = v11.build_9bus("natrium", 160.,61.,23.,6., design="improved",
                      extra_shunts=["Sh_GPU"], avr_enabled=True,
                      bess_dynamic=True, tes_dynamic=True)
v10._apply_island(ss11, t_island=5.0)
v11._apply_scram_v11(ss11, "natrium", 0.5, "improved", t0=10.0,
                     bess_dynamic=True, tes_dynamic=True)
v10._apply_reconnect(ss11, t_recon=50.0)
t11, f11, vb11 = v11.run_tds(ss11, tf=70.0)
pout11 = v11._get_state_data(ss11, ss11.TGOV1.pout).flatten()*500
ip11 = v11._get_state_data(ss11, ss11.ESD1.Ipout_y)
vv11 = v11._get_state_data(ss11, ss11.ESD1.v)
p11 = (ip11*vv11)*500   # MW per device

# --- v12 run ---
(t12, f12, vb12), ss12, info = v12.run_s7_scram("natrium", return_system=True)
pout12 = v12._get_state_data(ss12, ss12.TGOV1.pout).flatten()*500
dev12 = v12.device_outputs_mw(ss12)

fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), facecolor="white")
ax = axes[0,0]
ax.plot(t11, f11, color="#888", lw=1.6, label="v11 (governor self-rescue)")
ax.plot(t12, f12, color="#c0392b", lw=1.8, label="v12 (SCRAM physically capped)")
ax.axhline(59.3, color="#e67e22", ls=":", lw=1, label="UFLS S1 (59.3)")
ax.axhline(58.5, color="#c0392b", ls=":", lw=1, label="UFLS S2 (58.5)")
ax.set_title("Frequency — Natrium S7, 150/75 MW BESS (grid-parallel)"); ax.set_ylabel("Hz")
ax.legend(fontsize=8); ax.grid(alpha=0.3)

ax = axes[0,1]
ax.plot(t11, pout11, color="#888", lw=1.6, label="v11 mech power")
ax.plot(t12, pout12, color="#c0392b", lw=1.8, label="v12 mech power")
ax.axhline(0.3*pout12[0], color="k", ls="--", lw=1, label="30% stored-steam cap")
ax.set_title("SMR mechanical power — the v11 self-rescue exposed")
ax.set_ylabel("MW"); ax.legend(fontsize=8); ax.grid(alpha=0.3)

ax = axes[1,0]
for i, idx in enumerate(ss11.ESD1.idx.v):
    ax.plot(t11, p11[:,i], ls="--", lw=1.2, label=f"v11 {idx}")
colors = {"REGC_BESS_S":"#2980b9","REGC_BESS_F":"#27ae60","REGC_TES":"#8e44ad"}
for tag,(tt,p) in dev12.items():
    ax.plot(tt, p, lw=1.8, color=colors.get(tag), label=f"v12 {tag}")
ax.set_title("Storage active power — ESD1 (inert) vs REGC/REEC/REPC (real droop)")
ax.set_ylabel("MW"); ax.set_xlabel("s"); ax.legend(fontsize=7); ax.grid(alpha=0.3)

ax = axes[1,1]
import csv
try:
    rows = [r for r in csv.DictReader(open(_os_.path.join(_HERE_, "batch_v13_relay_results.csv")))
            if r["scenario"]=="s7" and r.get("nadir_hz")]
    for smr, c in (("natrium","#c0392b"),("nuscale","#2980b9"),("bwrx300","#27ae60")):
        pts = sorted((int(r["slow_mw"])+int(r["fast_mw"]), float(r["nadir_hz"]))
                     for r in rows if r["smr"]==smr)
        if pts:
            ax.plot([p[0] for p in pts],[p[1] for p in pts],"o-",color=c,label=smr, lw=1.4, ms=4)
    ax.axhline(59.3, color="#e67e22", ls=":", lw=1)
    ax.axhline(58.5, color="#c0392b", ls=":", lw=1)
except Exception as e:
    ax.text(0.1,0.5,f"batch pending: {e}", fontsize=8)
ax.set_title("v13 grid-parallel: S7 nadir vs total BESS MW — sizing matters again")
ax.set_xlabel("slow+fast BESS (MW)"); ax.set_ylabel("nadir (Hz)")
ax.legend(fontsize=8); ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig(_os_.path.join(_HERE_, "V13_validation_natrium_s7.png"), dpi=130)
print("saved plot")
print(f"v11: nadir={f11.min():.3f} settle@45={f11[np.searchsorted(t11,45)]:.3f} mech@45={pout11[np.searchsorted(t11,45)]:.0f} MW maxESD1={np.abs(p11).max():.1f} MW")
print(f"v12: nadir={f12.min():.3f} settle@45={f12[np.searchsorted(t12,45)]:.3f} mech@45={pout12[np.searchsorted(t12,45)]:.0f} MW")
