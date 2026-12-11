"""Which loop is hunting?  Same island, controllers switched off one at a time."""
import json, numpy as np, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def run(former_ctrl=True, v12_sec=True, fast_deadband=True, tf=35.0, h=1/240.):
    ss = cs.build(0.0, t_shed=10.02, former_mw=250.0)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(250.0, 0.02)
    if not fast_deadband:
        r = ss.REPCA1
        for j in range(r.n): r.fdbd1.v[j] = 0.0; r.fdbd2.v[j] = 0.0
    ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=25.0/v12.BASE_MVA, q0=0.0, u=0))
    ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=25.0))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True; ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    if v12_sec: v12._attach_secondary_control(ss)
    if former_ctrl: cf.install_former_controls(ss, h=h)
    ok = ss.TDS.run()
    t=np.array(ss.dae.ts.t); bf=ss.BusFreq
    f=np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    quiet=(t>28.0)&(t<34.0); m=t>=10.0
    return dict(ok=bool(ok), ring_pp_hz=round(float(np.ptp(f[quiet])),4),
                nadir=round(float(np.min(f[m])),4), settle=round(float(f[-1]),4))

if __name__=="__main__":
    out={}
    for tag,kw in [("all on",{}), ("no former ctrl",dict(former_ctrl=False)),
                   ("no v12 secondary",dict(v12_sec=False)),
                   ("no fast deadband",dict(fast_deadband=False)),
                   ("former ctrl only",dict(v12_sec=False,fast_deadband=False))]:
        out[tag]=run(**kw); print(f"{tag:20s} {json.dumps(out[tag])}", flush=True)
    json.dump(out, open("c2_2_ringsource.json","w"), indent=1)
