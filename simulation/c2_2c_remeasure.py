#!/usr/bin/env python3
"""
C2.2-c — re-measure C2.1's requirement table on a QUIET configuration.

Every row of the C2.1 table was built through `c2_1_shed.build`, which carried
A4.5's Kpg = 2.0 as a default argument (C2.2-b), so every nadir in it sat on a
0.28 Hz ripple.  Two things are fixed since: the default is gone, and the former's
control callback now advances by its MEASURED period rather than by h, which had
made its time constants 8x too slow (C2.2-a §6).

Two arms, and the provenance of both is recorded in every row:
  Q  - quiet: as-built plant gains, former exactly as C2.1 specified it
  R  - C2-a Rev B candidate: quiet gains PLUS the former's power filter
       Tr = 0.05 and virtual resistance rf = 0.06
"""
import json, argparse
import numpy as np
import andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

ILIM = cf.ILIM_PU
UFLS1, UFLS2 = 59.3, 58.5

def run(former_mw, t_shed_ms, retain_mw, arm, tf=40.0, h=1/240.):
    par = dict(Tr=0.05, rf=0.06) if arm == "R" else {}
    ss = cs.build(retain_mw, t_shed=10.0 + t_shed_ms/1000.0,
                  former_mw=former_mw, fast_retune=None)     # explicit: as-built gains
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, cf.DROOP_DEV)
    g.dwmax.v[i] = 2*np.pi*cf.DW_LIM_HZ; g.dwmin.v[i] = -2*np.pi*cf.DW_LIM_HZ
    for k, v in par.items(): getattr(g, k).v[i] = v
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    if not ss.PFlow.converged: return dict(fail="power flow")
    ss.TDS.config.tf = tf; ss.TDS.config.h = h; ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    st = cf.install_former_controls(ss, h=h)
    if not ss.TDS.run(): return dict(fail="TDS")
    t = np.array(ss.dae.ts.t); bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten()*v12.BASE_MVA
    sn = float(g.Sn.v[0]); m = t >= 10.0
    quiet = (t > tf-6) & (t <= tf)
    r = ss.REPCA1; j = r.idx.v.index("REPC_BESS_F")
    nadir = float(np.min(f[m])); peak = float(np.max(np.abs(pe[m])))/sn
    ripple = float(np.ptp(f[quiet]))
    return dict(arm=arm, former_mw=former_mw, shed_ms=t_shed_ms, retain_mw=retain_mw,
                nadir=round(nadir,4), settle=round(float(f[-1]),4),
                peak_pu=round(peak,4), ripple_pp_hz=round(ripple,4),
                t_over_ilim_s=round(float(np.sum(np.abs(pe[m]) > ILIM*sn))*h,4),
                held=bool(peak <= ILIM and nadir > UFLS1),
                fail_mode=None if (peak <= ILIM and nadir > UFLS1)
                          else ("current" if peak > ILIM else "frequency"),
                fast_Kpg=float(r.Kpg.v[j]), fast_Kig=float(r.Kig.v[j]),
                former_Tr=float(g.Tr.v[i]), former_rf=float(g.rf.v[i]),
                cb_period_ms=round(1000*(st["dt"] or 0), 2))

ROWS = [(150,200,0),(150,60,0),(150,20,0),(250,200,0),(250,20,0),(250,20,100)]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("arm", choices=["Q","R"])
    ap.add_argument("--rows", type=int, default=None)
    a = ap.parse_args()
    out=[]
    for fm, sh, rt in (ROWS[:a.rows] if a.rows else ROWS):
        r = run(fm, sh, rt, a.arm); out.append(r)
        print(f"{fm:4d} MW · {sh:3d} ms · retain {rt:3d} -> nadir {r.get('nadir')} "
              f"peak {r.get('peak_pu')} ripple {r.get('ripple_pp_hz')} "
              f"held={r.get('held')} ({r.get('fail_mode')}) cb={r.get('cb_period_ms')}ms", flush=True)
    json.dump(out, open(f"c2_2c_arm{a.arm}.json","w"), indent=1)
