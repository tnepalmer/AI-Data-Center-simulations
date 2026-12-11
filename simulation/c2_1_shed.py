"""C2.1-b — is the 169 % overload a shed-timing problem or a sizing problem?"""
import numpy as np, json, andes_v13 as v12, andes_base_v13 as v10, c1_regf1 as c1, c2_freq as c2, c2_1_former as cf

def build(retain_mw, t_shed=10.2, former_mw=None, fast_retune=None, smr="bwrx300"):
    """fast_retune defaults to None -- the AS-BUILT plant gains.

    C2.2-b: this argument used to default to A4.5's (2.0, 5.0), which applied the
    retune to every case built through this function without saying so, and cost
    a day chasing a ripple that was the retune itself.  Ask for it explicitly.
    """
    ld = v10.LOAD_S7; gen_pu = sum(ld.values())/v12.BASE_MVA
    shed = max(0.0, ld["gpu_mw"] - retain_mw)
    rated = former_mw or v12.SLOW_BESS_RATED_MW
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=["Sh_GPU"], bess_dynamic=False,
                        tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
    c1.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10, rated_mw=rated)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(rated); g.dwmax.v[i] = 2*np.pi*cf.DW_LIM_HZ
    g.dwmin.v[i] = -2*np.pi*cf.DW_LIM_HZ; g.Pmax.v[i] = 1.0; g.Pmin.v[i] = -1.0
    v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                           rated_mw=v12.FAST_BESS_RATED_MW, droop_ddn=v12.FAST_BESS_DROOP,
                           imax=v12.BESS_IMAX_FAST)
    if fast_retune:
        r = ss.REPCA1; j = r.idx.v.index("REPC_BESS_F"); r.Kpg.v[j], r.Kig.v[j] = fast_retune
    v10._apply_island(ss, t_island=5.0)
    ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU", dev="GENROU_SMR", t=10.0))
    if shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=t_shed, tag="C21", shunt_dev="Sh_GPU",
                             pq_dev="PQ_GPU", pq_base_mw=ld["gpu_mw"])
    return ss

def run(retain_mw, t_shed=10.2, former_mw=None, tf=40.0, h=1/240.):
    ss = build(retain_mw, t_shed, former_mw); c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True; ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    st = cf.install_former_controls(ss, h=h)
    if not ss.TDS.run(): return dict(collapsed="TDS", retain=retain_mw, t_shed=t_shed, former=former_mw)
    t=np.array(ss.dae.ts.t); bf=ss.BusFreq
    f=np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    g=ss.REGF1; sn=float(g.Sn.v[0]); pe=np.asarray(ss.dae.ts.get_data([g.Pe])).flatten()*v12.BASE_MVA
    m=t>=10.0; over=np.abs(pe)>cf.ILIM_PU*sn
    return dict(retain=retain_mw, t_shed=round(t_shed-10.0,3), former_mw=sn,
                nadir=round(float(np.min(f[m])),3), settle=round(float(f[-1]),3),
                p_peak_pu=round(float(np.max(np.abs(pe[m])))/sn,3),
                t_over_s=round(float(np.sum(over[m])*h),4),
                held=bool(np.sum(over[m])==0 and float(np.min(f[m]))>59.3))

if __name__ == "__main__":
    res={}
    for tag,kw in [("dtt_20ms",dict(t_shed=10.02)),("dtt_60ms",dict(t_shed=10.06)),
                   ("former_250",dict(former_mw=250.0)),("former_250_dtt",dict(former_mw=250.0,t_shed=10.02))]:
        for rm in (0.0,100.0):
            r=run(rm,**kw); res[f"{tag}_{rm:g}"]=r; print(f"{tag:15s}",r,flush=True)
    json.dump(res,open("c2_1_shed.json","w"),indent=1)
