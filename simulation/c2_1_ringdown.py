"""C2.1-d — damping measured in the time domain, since EIG could not see the gains.
25 MW (one hall) step into a machine-out grid-formed island; log-decrement on the
frequency ringdown."""
import numpy as np, json, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def ringdown(former_mw=250.0, droop_dev=0.02, t_step=25.0, step_mw=25.0, tf=40.0, h=1/240.):
    ss = cs.build(0.0, t_shed=10.02, former_mw=former_mw)
    g=ss.REGF1; i=g.idx.v.index("REGF_BESS_S"); g.wdrp.v[i]=cf.wdrp_sys(former_mw,droop_dev)
    ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=step_mw/v12.BASE_MVA, q0=0.0, u=0))
    ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=t_step))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True; ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    if not ss.TDS.run(): return {"collapsed":True,"former":former_mw,"droop":droop_dev}
    t=np.array(ss.dae.ts.t); bf=ss.BusFreq
    f=np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    m=(t>=t_step)&(t<=t_step+8.0); tt,ff=t[m],f[m]
    base=float(np.mean(f[(t>t_step-2)&(t<t_step)])); y=ff-base
    # peak picking on |y|
    pk=[j for j in range(1,len(y)-1) if abs(y[j])>=abs(y[j-1]) and abs(y[j])>abs(y[j+1]) and abs(y[j])>1e-3]
    amps=[abs(y[j]) for j in pk][:4]; times=[float(tt[j]) for j in pk][:4]
    zeta=None; per=None
    if len(amps)>=2 and amps[1]>0:
        d=np.log(amps[0]/amps[1]); zeta=float(d/np.sqrt(4*np.pi**2+d**2))
        if len(times)>=2: per=float(times[1]-times[0])
    return dict(former_mw=former_mw, droop_pct=droop_dev*100, step_mw=step_mw,
                dip_hz=round(float(np.min(ff)-base),4), settle_hz=round(float(ff[-1]),4),
                peak_amps=[round(a,4) for a in amps], half_period_s=per,
                zeta_logdec=round(zeta,4) if zeta else None)

if __name__=="__main__":
    out={}
    for name,kw in [("250MW_2pct",{}),("250MW_5pct",dict(droop_dev=0.05)),
                    ("150MW_2pct",dict(former_mw=150.0)),("250MW_0.5pct",dict(droop_dev=0.005))]:
        out[name]=ringdown(**kw); print(f"{name:12s}",out[name],flush=True)
    json.dump(out,open("c2_1_ringdown.json","w"),indent=1)
