#!/usr/bin/env python3
"""Null tests proving the v11 review findings, run on v11 AS-IS."""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import sys, os, logging, warnings, io
sys.path.insert(0, _HERE_)
import numpy as np

# Capture ANDES warnings instead of suppressing (to catch 'unused data kw')
logging.disable(logging.NOTSET)
buf = io.StringIO()
h = logging.StreamHandler(buf)
h.setLevel(logging.WARNING)
logging.getLogger("andes").addHandler(h)
warnings.filterwarnings("ignore")

import andes_v11_reference as v11
from andes_v11_reference import _get_state_data

def s7(ddn):
    v11.SLOW_BESS_DROOP_DDN = ddn
    v11.FAST_BESS_DROOP_DDN = ddn
    v11.TES_DROOP_DDN = ddn
    # rebuild manually to keep the System object for device extraction
    ld = dict(gpu_mw=160.0, cool_mw=61.0, net_mw=23.0, bop_mw=6.0)
    ss = v11.build_9bus("natrium", **{k.replace("_mw","")+"_mw" if False else k: v for k,v in {}.items()},
                        load_gpu_mw=160.0, load_cool_mw=61.0, load_net_mw=23.0, load_bop_mw=6.0,
                        design="improved", extra_shunts=["Sh_GPU"],
                        avr_enabled=True, bess_dynamic=True, tes_dynamic=True)
    import andes_base_v13 as v10
    v10._apply_island(ss, t_island=5.0)
    gen_pu = sum(ld.values()) / v11.BASE_MVA
    v11._apply_scram_v11(ss, "natrium", gen_pu, "improved", t0=10.0,
                          bess_dynamic=True, tes_dynamic=True)
    v10._apply_reconnect(ss, t_recon=50.0)
    t, f, vb = v11.run_tds(ss, tf=70.0)
    # ESD1 active power output (Ipout * v) in system-base pu
    try:
        ip = _get_state_data(ss, ss.ESD1.Ipout_y)
        vv = _get_state_data(ss, ss.ESD1.v)
        p_esd = ip * vv  # (N, n_esd1)
    except Exception as e:
        p_esd = None
        print("ESD1 extraction failed:", e)
    return t, f, p_esd

print("=== Run A: v11 as shipped (ddn=50) ===")
tA, fA, pA = s7(50.0)
print(f"nadir={fA.min():.4f} Hz  peak={fA.max():.4f} Hz")
if pA is not None:
    print(f"ESD1 devices: {pA.shape[1]}  max|P| over run = {np.abs(pA).max()*500:.3f} MW (system base 500)")
    print(f"per-device max MW: {[round(float(np.abs(pA[:,i]).max())*500,3) for i in range(pA.shape[1])]}")

print("\n=== Run B: droop disabled (ddn=0) ===")
tB, fB, pB = s7(0.0)
print(f"nadir={fB.min():.4f} Hz  peak={fB.max():.4f} Hz")
print(f"\nmax |f_A - f_B| on common grid: {np.abs(np.interp(tB, tA, fA)-fB).max():.6f} Hz")

w = buf.getvalue()
lines = [l for l in w.splitlines() if "unused" in l.lower() or "kw" in l.lower()]
print("\n=== Captured ANDES warnings mentioning unused/kw ===")
print("\n".join(sorted(set(lines))[:10]) if lines else "(none)")
