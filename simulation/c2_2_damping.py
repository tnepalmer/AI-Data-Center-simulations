#!/usr/bin/env python3
"""
C2.2 step 1 — damp the island mode, because a configuration sweep over an
undamped plant measures the damping and not the configuration.

C2.1 left zeta = 0.001-0.007 at 3.8-7.5 Hz against the >=0.03 normally required
of an oscillatory mode.  The suspects are the former's ANDES-default inner
loops.  Two of them are the physically obvious candidates:

  rf = 0.0   -- there is NO virtual resistance in the default REGF1.  Virtual
                resistance is the standard damping term for a droop-based
                grid-forming unit: it dissipates the power-angle swing instead
                of letting it ring between the filter reactance and the droop
                loop.
  Tr = 0.005 -- the power transducer filter.  A droop former with an
                effectively instantaneous power measurement is a marginally
                damped second-order system by construction; filtering the power
                fed to the droop law is what turns it into a damped one.

Everything else (xf, Tpm, the voltage and current loops) is swept after these
two, because changing a loop gain to fix a mode that a missing damping term
created would be treating the symptom.

Method: 25 MW (one hall) step into the machine-out grid-formed island at
t = 25 s; log decrement over one full period of the frequency ringdown.
"""
import sys, json, argparse
import numpy as np
import andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

STEP_MW, T_STEP = 25.0, 25.0


def run(former_mw=250.0, droop_dev=0.02, tf=35.0, h=1/240., **par):
    ss = cs.build(0.0, t_shed=10.02, former_mw=former_mw)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, droop_dev)
    for k, v in par.items():
        getattr(g, k).v[i] = v
    ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=STEP_MW/v12.BASE_MVA, q0=0.0, u=0))
    ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=T_STEP))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    if not ss.PFlow.converged:
        return dict(par=par, fail="power flow")
    ss.TDS.config.tf = tf; ss.TDS.config.h = h; ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    if not ss.TDS.run():
        return dict(par=par, fail="TDS")
    t = np.array(ss.dae.ts.t); bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * 60
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * v12.BASE_MVA
    sn = float(g.Sn.v[0])
    base = float(np.mean(f[(t > T_STEP-2) & (t < T_STEP)]))
    m = (t >= T_STEP) & (t <= T_STEP + 8.0)
    y = f[m] - base; tt = t[m]
    pk = [j for j in range(1, len(y)-1)
          if abs(y[j]) >= abs(y[j-1]) and abs(y[j]) > abs(y[j+1]) and abs(y[j]) > 5e-4]
    amps = [abs(y[j]) for j in pk][:6]; times = [float(tt[j]) for j in pk][:6]
    zeta = f_osc = None
    if len(amps) >= 4 and amps[3] > 0:
        dec = np.log(amps[1]/amps[3])                 # one full period
        zeta = float(dec/np.sqrt(4*np.pi**2 + dec**2))
        if len(times) >= 4:
            f_osc = 1.0/(times[3]-times[1])
    elif len(amps) >= 2 and amps[1] > 0:
        dec = np.log(amps[0]/amps[1])
        zeta = float(dec/np.sqrt(4*np.pi**2 + dec**2))
    scram = t >= 10.0
    return dict(par={k: round(float(v), 4) for k, v in par.items()},
                zeta=round(zeta, 4) if zeta is not None else None,
                f_osc_hz=round(f_osc, 2) if f_osc else None,
                dip_hz=round(float(np.min(y)), 4),
                settle=round(float(f[-1]), 3),
                scram_nadir=round(float(np.min(f[scram])), 3),
                p_peak_pu=round(float(np.max(np.abs(pe[scram])))/sn, 3))


SWEEPS = {
    "rf":  [dict(rf=x) for x in (0.0, 0.01, 0.03, 0.06)],
    "Tr":  [dict(Tr=x) for x in (0.005, 0.02, 0.05, 0.10)],
    "xf":  [dict(xf=x) for x in (0.10, 0.20, 0.40)],
    "vloop": [dict(KPv=x) for x in (1.0, 3.0, 8.0)],
    "best": [],       # filled from the CLI
}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep")
    ap.add_argument("--extra", default=None, help='json dict merged into every case')
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    extra = json.loads(a.extra) if a.extra else {}
    cases = SWEEPS[a.sweep] if a.sweep in SWEEPS else [{}]
    if a.sweep == "best":
        cases = [extra]; extra = {}
    res = []
    for c in cases:
        p = dict(c); p.update(extra)
        r = run(**p); res.append(r)
        print(f"{str(p):46s} -> zeta={r.get('zeta')} f={r.get('f_osc_hz')} "
              f"dip={r.get('dip_hz')} nadir={r.get('scram_nadir')} peak={r.get('p_peak_pu')}", flush=True)
    json.dump(res, open(a.out or f"c2_2_{a.sweep}.json", "w"), indent=1)
