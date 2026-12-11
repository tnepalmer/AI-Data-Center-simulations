#!/usr/bin/env python3
"""
Validation anchor 1: Anderson & Fouad WSCC 3-machine 9-bus benchmark.

Reproduces the textbook transient stability example (Anderson & Fouad,
"Power System Control and Stability", Example 2.7 / Ch. 2): 3-phase fault
at bus 7, cleared after 5 cycles (0.0833 s) by opening line 5-7.
Classical machine data (100 MVA base): H = 23.64 / 6.4 / 3.01 s,
x'd = 0.0608 / 0.1198 / 0.1813.  Published result: system STABLE, gen-2
relative rotor angle first swing ~85 deg.

Uses the same TDS settings and stability logic as the v12 S8/CCT study —
validating the METHODOLOGY, not just the tool.
"""
import os, sys, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np
import andes

P = os.path.dirname(andes.__file__)
CASE = os.path.join(P, "cases", "wscc9", "wscc9.xlsx")
GENS = [  # (static gen idx, bus, M=2H, xd1)
    (1, 1, 47.28, 0.0608),   # Slack / gen 1 (hydro)
    (2, 2, 12.80, 0.1198),   # gen 2
    (3, 3,  6.02, 0.1813),   # gen 3
]

def build(t_clear_s):
    ss = andes.load(CASE, setup=False, no_output=True)
    for gidx, bus, M, xd1 in GENS:
        vn = float(ss.Bus.Vn.v[ss.Bus.idx.v.index(bus)])
        ss.add("GENCLS", dict(idx=f"G{gidx}", bus=bus, gen=gidx, Sn=100.0,
                              Vn=vn, fn=60.0, M=M, D=0.0, ra=0.0, xd1=xd1))
    ss.add("Fault", dict(idx="F7", bus=7, tf=1.0, tc=1.0 + t_clear_s,
                         xf=1e-4, rf=0.0))
    ss.add("Toggle", dict(idx="T57", model="Line", dev="Line_2",
                          t=1.0 + t_clear_s))   # Line_2 = bus 7 - bus 5
    return ss

def run(t_clear_s, tf=3.0):
    ss = build(t_clear_s)
    ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf = tf; ss.TDS.config.h = 1/240.0; ss.TDS.config.fixt = True
    ss.TDS.init()
    ok = ss.TDS.run()
    if not ok:
        return None, None, False
    t = np.array(ss.dae.ts.t)
    d = np.asarray(ss.dae.ts.get_data([ss.GENCLS.delta]))   # rad, (N,3)
    rel21 = np.degrees(d[:, 1] - d[:, 0])
    rel31 = np.degrees(d[:, 2] - d[:, 0])
    # stability: relative angles bounded (no pole slip)
    stable = bool(np.max(np.abs(rel21)) < 180 and np.max(np.abs(rel31)) < 180)
    return t, (rel21, rel31), stable

if __name__ == "__main__":
    # 1. Textbook case: 5-cycle clearing
    t, (r21, r31), stable = run(5/60.0)
    i_sw = np.argmax(r21)
    print(f"Textbook case (fault bus 7, clear 0.0833s + trip line 5-7):")
    print(f"  stable = {stable}  (published: STABLE)")
    print(f"  gen-2 rel. angle first swing = {r21.max():.1f} deg at t={t[i_sw]-1.0:.2f}s post-fault"
          f"  (published: ~85 deg)")
    print(f"  gen-3 rel. angle first swing = {r31.max():.1f} deg")
    # 2. CCT sweep with the same logic as the v12 S8 study
    rows = []
    for cyc in (5, 6, 8, 10, 12, 14, 16, 18, 20):
        _, _, st = run(cyc/60.0)
        rows.append((cyc, st))
        print(f"  clearing {cyc:>2} cycles ({cyc/60:.4f}s): {'STABLE' if st else 'UNSTABLE'}")
        if not st:
            break
    stab = [c for c, s in rows if s]; unst = [c for c, s in rows if not s]
    print(f"CCT bracket: {max(stab)}-{min(unst) if unst else '>20'} cycles "
          f"({max(stab)/60:.3f}-{(min(unst)/60 if unst else 99):.3f} s)")
