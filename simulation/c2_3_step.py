#!/usr/bin/env python3
"""
C2.3 step 3 - the solver step was never being set.

Found while chasing Q5.  `andes_v13.run_tds` (line 507) and every Track C script
set `ss.TDS.config.h`.  **ANDES has no `h` config key.**  The TDS config is
{method, tol, t0, tf, fixt, shrinkt, honest, TSTEP, max_iter, ...} and the
runtime step is taken from `tstep`:

    self.deltat = config.tstep ;  self.h = self.deltat
    logger: "Fixed step size: h={1000 * self.config.tstep} ms"

Assigning `config.h` just creates an unused attribute on the config object, so
every TDS in this project - six sweeps, every Track A study, all of Track C -
has run at ANDES's default **tstep = 1/30 s = 33.3 ms**, which is TWO CYCLES of
60 Hz.  That also explains C2.2-a's "30 Hz trace": the trace is at 30 Hz because
the SOLVER is at 30 Hz.  There was never a 240 Hz solution being decimated.

This re-measures at a step that is actually applied.  Two questions, kept apart:

  Q-a  Does the voltage excursion survive?  (It is Q5's subject, and it lives
       entirely inside one 33.3 ms window.)
  Q-b  Do the C2.1/C2.2-c requirement verdicts survive?  They are the track's
       deliverable and they were all taken at 33.3 ms.
"""
import os, sys, warnings, logging, json, argparse
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import c2_freq as c2
import c2_1_former as cf
import c2_3_voltage as vq

BASE, FN = v12.BASE_MVA, v12.FN
ILIM = cf.ILIM_PU


def run(tstep, former_mw=250.0, retain_mw=0.0, t_shed=10.02, tf=40.0):
    ss = vq.build(retain_mw, t_shed, former_mw)
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    if not ss.PFlow.converged:
        return dict(fail="power flow")
    ss.TDS.config.tf = tf
    ss.TDS.config.tstep = tstep          # the one that is actually read
    ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=tstep)
    if not ss.TDS.run():
        return dict(fail="TDS")
    t = np.array(ss.dae.ts.t)
    if t[-1] < 0.95 * tf:
        return dict(fail=f"stopped at {t[-1]:.2f}s")
    V = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[:, :9]
    g = ss.REGF1
    sn = float(g.Sn.v[0])
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * BASE
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * FN
    m = t >= 10.0
    tm, Vm, pm, fm = t[m], V[m], pe[m], f[m]
    dt = float(np.median(np.diff(tm)))
    over = np.abs(pm) > ILIM * sn
    # ripple, the C2.2-c statistic: peak-to-peak over the settled window
    s = tm >= tm[-1] - 5.0
    return dict(step_ms=round(tstep * 1000, 3), n=int(m.sum()),
                vmin=round(float(np.min(Vm)), 4),
                vmin_bus=int(np.unravel_index(np.argmin(Vm), Vm.shape)[1]) + 1,
                vmax=round(float(np.max(Vm)), 4),
                vmax_bus=int(np.unravel_index(np.argmax(Vm), Vm.shape)[1]) + 1,
                t_below_090=round(float((Vm < 0.90).sum(axis=0).max() * dt), 4),
                t_below_080=round(float((Vm < 0.80).sum(axis=0).max() * dt), 4),
                t_below_070=round(float((Vm < 0.70).sum(axis=0).max() * dt), 4),
                t_above_110=round(float((Vm > 1.10).sum(axis=0).max() * dt), 4),
                nadir=round(float(np.min(fm)), 4),
                settle=round(float(fm[-1]), 4),
                ripple=round(float(np.ptp(fm[s])), 4),
                p_peak_pu=round(float(np.max(np.abs(pm))) / sn, 4),
                t_over_ilim_s=round(float(over.sum() * dt), 4),
                held=bool(over.sum() == 0 and float(np.min(fm)) > 59.3))


CASES = [
    ("150MW_20ms_r0",    dict(former_mw=150.0, retain_mw=0.0,  t_shed=10.02)),
    ("250MW_20ms_r0",    dict(former_mw=250.0, retain_mw=0.0,  t_shed=10.02)),
    ("250MW_200ms_r0",   dict(former_mw=250.0, retain_mw=0.0,  t_shed=10.20)),
    ("250MW_20ms_r100",  dict(former_mw=250.0, retain_mw=100.0, t_shed=10.02)),
    ("250MW_20ms_ckpt",  dict(former_mw=250.0, retain_mw=58.7, t_shed=10.02)),
    ("350MW_20ms_ckpt",  dict(former_mw=350.0, retain_mw=58.7, t_shed=10.02)),
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=float, nargs="*", default=[1/30., 1/240.])
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--json", default="c2_3_step.json")
    a = ap.parse_args()
    res = {}
    for tag, kw in CASES:
        if a.only and tag not in a.only:
            continue
        for ts in a.steps:
            r = run(ts, **kw)
            key = f"{tag}@{1/ts:.0f}Hz"
            res[key] = r
            print(f"{key:26s} {r}", flush=True)
    json.dump(res, open(a.json, "w"), indent=1)
