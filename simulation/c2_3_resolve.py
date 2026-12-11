#!/usr/bin/env python3
"""
C2.3 step 2 - is the sag resolved, and is it numerical?

Step 1 found the minimum sits at bus 6 (cooling) between t+0.0001 and t+0.02 s,
i.e. in the first one or two STORED samples after the machine toggle, and that
every reported duration is 1-9 samples of a 30 Hz trace (C2.2-a).  Before any
of it is attributed, two things have to be established:

  (a) SHAPE.  Print the samples either side of the minimum.  A one-sample notch
      that recovers immediately is a switching instant; a rounded trough over
      several samples is an operating point.

  (b) STEP INDEPENDENCE.  The same test C2.2-a used to prove the 4.5 Hz ripple
      real: halve and quarter the solver step.  A depth that moves with h is the
      integrator, not the plant.  (Note `tstep` -- the OUTPUT decimation -- cannot
      be lowered without destabilising this solve, C2.2-a; h can.)
"""
import os, sys, warnings, logging, json
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import c2_freq as c2
import c2_1_former as cf
import c2_3_voltage as vq

BASE = v12.BASE_MVA


def trace(former_mw, retain_mw=0.0, t_shed=10.02, h=1 / 240.0, tf=14.0):
    ss = vq.build(retain_mw, t_shed, former_mw)
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    ss.TDS.config.tf, ss.TDS.config.h, ss.TDS.config.fixt = tf, h, True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    if not ss.TDS.run():
        return None
    t = np.array(ss.dae.ts.t)
    V = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[:, :9]
    g = ss.REGF1
    q = np.asarray(ss.dae.ts.get_data([g.Qe])).flatten() * BASE
    p = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * BASE
    return t, V, q, p


if __name__ == "__main__":
    out = {}
    for sn in (250.0, 350.0):
        # (a) shape at the default step
        t, V, q, p = trace(sn)
        m = t >= 10.0
        tm, Vm = t[m], V[m]
        k = int(np.argmin(Vm[:, 5]))                 # bus 6
        lo, hi = max(0, k - 3), min(len(tm), k + 6)
        rows = [[round(float(tm[j] - 10.0), 4),
                 round(float(Vm[j, 5]), 4),          # bus 6 cooling
                 round(float(Vm[j, 7]), 4),          # bus 8 GPU
                 round(float(Vm[j, 0]), 4),          # bus 1 SMR
                 round(float(Vm[j, 4]), 4)]          # bus 5 ESS
                for j in range(lo, hi)]
        print(f"\n--- {sn:.0f} MW former, samples around the bus-6 minimum ---")
        print("   t+s     V6      V8      V1      V5")
        for r in rows:
            print(f"  {r[0]:7.4f} {r[1]:7.4f} {r[2]:7.4f} {r[3]:7.4f} {r[4]:7.4f}")
        out[f"shape_{sn:.0f}"] = rows

        # (b) step independence
        hs = {}
        for h in (1 / 240.0, 1 / 480.0, 1 / 960.0):
            r = trace(sn, h=h)
            if r is None:
                hs[f"h_{1/h:.0f}"] = "TDS failed"
                continue
            t2, V2, _, _ = r
            m2 = t2 >= 10.0
            hs[f"h_{1/h:.0f}"] = dict(
                vmin=round(float(np.min(V2[m2])), 4),
                vmin6=round(float(np.min(V2[m2][:, 5])), 4),
                t_vmin=round(float(t2[m2][np.argmin(V2[m2][:, 5])] - 10.0), 4),
                n_samples=int(m2.sum()))
            print(f"  h = 1/{1/h:.0f}: {hs[f'h_{1/h:.0f}']}", flush=True)
        out[f"step_{sn:.0f}"] = hs
    json.dump(out, open("c2_3_resolve.json", "w"), indent=1)
