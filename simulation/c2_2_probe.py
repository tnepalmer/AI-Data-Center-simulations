"""Which device is ringing, and is 'zeta' even measuring that mode?
Least-squares envelope fit + FFT on frequency, former power and fast-BESS power."""
import json, numpy as np, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def trace(former_mw=250.0, droop_dev=0.02, tf=35.0, h=1/240., **par):
    ss = cs.build(0.0, t_shed=10.02, former_mw=former_mw)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, droop_dev)
    for k,v in par.items(): getattr(g,k).v[i] = v
    ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=25.0/v12.BASE_MVA, q0=0.0, u=0))
    ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=25.0))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True
    ss.TDS.config.tstep=h            # store EVERY step: the 30 Hz default aliases
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    ok = ss.TDS.run()
    t=np.array(ss.dae.ts.t); bf=ss.BusFreq
    print("   stored samples:", len(t), "dt_ms", round(1000*float(np.median(np.diff(t))),3), flush=True)
    f=np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    pe=np.asarray(ss.dae.ts.get_data([g.Pe])).flatten()*v12.BASE_MVA
    # fast BESS output via the REGCA1 on plant bus 11
    try:
        pf=np.asarray(ss.dae.ts.get_data([ss.REGCA1.Pe])).flatten()*v12.BASE_MVA
    except Exception:
        pf=np.zeros_like(pe)
    return t, f, pe, pf, ok

def analyse(t, y, t0=25.0, t1=33.0, label=""):
    m=(t>=t0)&(t<=t1); tt=t[m]; yy=y[m]-np.mean(y[m][-40:])
    dt=float(np.median(np.diff(tt)))
    Y=np.abs(np.fft.rfft(yy*np.hanning(len(yy)))); fr=np.fft.rfftfreq(len(yy), dt)
    k=np.argmax(Y[1:])+1; fpk=float(fr[k])
    # envelope: peak magnitudes, LSQ on log amplitude
    pk=[j for j in range(1,len(yy)-1) if abs(yy[j])>=abs(yy[j-1]) and abs(yy[j])>abs(yy[j+1]) and abs(yy[j])>1e-4]
    zeta=sigma=None
    if len(pk)>=4:
        ta=tt[pk]; aa=np.abs(yy[pk])
        A=np.vstack([ta, np.ones_like(ta)]).T
        sol,_,_,_=np.linalg.lstsq(A, np.log(aa), rcond=None)
        sigma=float(-sol[0]); w=2*np.pi*fpk
        zeta=float(sigma/np.sqrt(sigma**2+w**2)) if w>0 else None
    return dict(label=label, n=len(yy), dt_ms=round(dt*1000,2), f_fft_hz=round(fpk,3),
                peaks=len(pk), sigma=round(sigma,4) if sigma is not None else None,
                zeta_fit=round(zeta,4) if zeta is not None else None,
                amp0=round(float(np.max(np.abs(yy))),4))

if __name__ == "__main__":
    out={}
    for tag,par in [("default",{}), ("Tr0.05",dict(Tr=0.05))]:
        t,f,pe,pf,ok = trace(**par)
        out[tag]={"ok":bool(ok),
                  "freq":analyse(t,f,label="BusFreq"),
                  "former_P":analyse(t,pe,label="REGF1 Pe"),
                  "fast_P":analyse(t,pf,label="REGCA1 Pe")}
        print(tag, json.dumps(out[tag], indent=1), flush=True)
    json.dump(out, open("c2_2_probe_full.json","w"), indent=1)
