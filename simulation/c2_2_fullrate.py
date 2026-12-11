"""Record the island at the SOLVER step rate, not the 30 Hz output cadence.
ss.TDS.config.tstep decimates the stored trace to 30 Hz, so anything above
15 Hz aliases -- which is why C2.1's ringdown reported 3.8 Hz.  The TDS
perturbation callback runs every step, so it can sample the true signal."""
import json, numpy as np, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def run(tf=30.0, h=1/240., **par):
    ss = cs.build(0.0, t_shed=10.02, former_mw=250.0)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(250.0, 0.02)
    for k,v in par.items(): getattr(g,k).v[i] = v
    ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=25.0/v12.BASE_MVA, q0=0.0, u=0))
    ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=20.0))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True; ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    prev = ss.TDS.callpert
    rec = {"t": [], "f": [], "p": []}
    col = list(ss.BusFreq.idx.v).index("BF_ISL8")
    def pert(t, system):
        if prev: prev(t, system)
        rec["t"].append(t)
        rec["f"].append(float(system.BusFreq.f.v[col])*60.0)
        rec["p"].append(float(system.REGF1.Pe.v[0])*v12.BASE_MVA)
    ss.TDS.callpert = pert
    ok = ss.TDS.run()
    return ok, np.array(rec["t"]), np.array(rec["f"]), np.array(rec["p"])

def spectrum(t, y, t0, t1, label):
    m=(t>=t0)&(t<=t1); tt=t[m]; yy=y[m]-np.mean(y[m])
    dt=float(np.median(np.diff(tt)))
    Y=np.abs(np.fft.rfft(yy*np.hanning(len(yy)))); fr=np.fft.rfftfreq(len(yy), dt)
    k=np.argsort(Y[1:])[-3:][::-1]+1
    return dict(label=label, fs_hz=round(1/dt,1), n=len(yy), pp=round(float(np.ptp(yy)),4),
                top=[(round(float(fr[j]),2), round(float(Y[j]),3)) for j in k])

if __name__=="__main__":
    out={}
    for tag,par in [("as built",{}), ("Tr 0.05",dict(Tr=0.05)), ("rf 0.06",dict(rf=0.06))]:
        ok,t,f,p = run(**par)
        out[tag]={"ok":bool(ok),
                  "freq":spectrum(t,f,24.0,29.5,"BusFreq"),
                  "former_P":spectrum(t,p,24.0,29.5,"REGF1 Pe")}
        print(tag, json.dumps(out[tag]), flush=True)
    json.dump(out, open("c2_2_fullrate.json","w"), indent=1)
