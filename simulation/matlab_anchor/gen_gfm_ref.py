#!/usr/bin/env python3
"""gen_gfm_ref.py -- ANDES reference for the MATLAB grid-forming anchor (14 Oct 2026).

Re-runs Track G's G2 ladder case (g2_ladder.build / run, unmodified) for
BWRX-300 at 8 halls and dumps the trajectories the MATLAB model is compared
against: island frequency (BF_ISL8, the signal G2 scores), former P,
fast-BESS P, and the former's PIplim integrator.
"""
import os, sys, json, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); os.chdir(ROOT)
import numpy as np
import campus_scale as cs
import g2_ladder as g2
import andes_v13 as v12
import c2_freq as c2
import c2_1_former as cf

OUT = os.path.join(HERE, "gfm_ref")
os.makedirs(OUT, exist_ok=True)
cs.set_halls(8)
ratings = [float(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["250"])]
for mw in ratings:
    ss, meta = g2.build("bwrx300", mw)
    c2.add_island_meters(ss)
    ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf = g2.TF; ss.TDS.config.tstep = g2.TSTEP; ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=g2.TSTEP)
    ss.TDS.run()
    t = np.array(ss.dae.ts.t)
    get = lambda v: np.asarray(ss.dae.ts.get_data([v]))
    bf = ss.BusFreq
    f = get(bf.f)[:, list(bf.idx.v).index("BF_ISL8")] * v12.FN
    g = ss.REGF1
    pg = get(g.Pe)[:, 0] * v12.BASE_MVA
    xi = get(g.PIplim_xi)[:, 0]
    # fast BESS: REGCA1 output P at its plant bus
    rg = ss.REGCA1
    k = [i for i, x in enumerate(rg.idx.v) if "BESS_F" in str(x)]
    pf = get(rg.Pe)[:, k[0]] * v12.BASE_MVA if k else np.zeros_like(t)
    V = get(ss.Bus.v)[:, :9]
    np.savetxt(os.path.join(OUT, f"andes_bwrx300_h8_gfm{mw:.0f}.csv"),
               np.column_stack([t, f, pg, pf, xi, V.min(axis=1)]), delimiter=",",
               header="t_s,f_hz,p_former_mw,p_fast_mw,plim_xi,vmin_pu", comments="")
    m = t >= 10
    print(mw, meta, "nadir", f[m].min(), "t_nadir", t[m][np.argmin(f[m])] - 10,
          "peak", np.abs(pg[m]).max(), flush=True)
