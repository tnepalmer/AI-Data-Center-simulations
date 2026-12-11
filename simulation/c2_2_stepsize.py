"""Is the ringing physical, or the fixed-step integrator?
Same case, three step sizes.  A physical mode is step-independent; a numerical
one shrinks as h does.  Also reports what the ringing does to the NADIR, which
is the number every Track C result is quoted from."""
import json, numpy as np, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def run(h, former_mw=250.0, tf=35.0, step=True):
    ss = cs.build(0.0, t_shed=10.02, former_mw=former_mw)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, 0.02)
    if step:
        ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=25.0/v12.BASE_MVA, q0=0.0, u=0))
        ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=25.0))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True; ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    ok = ss.TDS.run()
    t=np.array(ss.dae.ts.t); bf=ss.BusFreq
    f=np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    pe=np.asarray(ss.dae.ts.get_data([g.Pe])).flatten()*v12.BASE_MVA
    sn=float(g.Sn.v[0])
    quiet=(t>28.0)&(t<34.0)                      # long after the step: should be flat
    ring=float(np.ptp(f[quiet]))
    m=t>=10.0
    return dict(h_ms=round(1000*h,3), ok=bool(ok), n=len(t),
                ring_pp_hz=round(ring,4),
                nadir=round(float(np.min(f[m])),4),
                settle=round(float(f[-1]),4),
                p_peak_pu=round(float(np.max(np.abs(pe[m])))/sn,4))

if __name__=="__main__":
    out=[]
    for h in (1/240., 1/480., 1/960.):
        r=run(h); out.append(r); print(json.dumps(r), flush=True)
    json.dump(out, open("c2_2_stepsize.json","w"), indent=1)
