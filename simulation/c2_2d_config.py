#!/usr/bin/env python3
"""
C2.2-d — re-test C1's configuration result at the corrected droop base.

C1 measured: slow-only 150 MW holds; fast-only 75 MW collapses; both together
(225 MW, the largest fleet) collapses -- "the largest grid-forming fleet is the
one that fails".  Every one of those runs used wdrp = 0.02 on the SYSTEM base,
which is a different droop for each device rating (C2.0 §4a): 0.6 % on a
150 MW unit but 0.3 % on a 75 MW one.  **The three arms were not comparable.**

Here every former gets 2 % on its OWN rating, plus C2-a Rev B's rf = 0.06, the
+/-3 Hz limiter, as-built plant gains, and the 20 ms shed from the requirement.
"""
import json
import numpy as np
import andes_base_v13 as v10, andes_v13 as v12, c1_regf1 as c1, c2_freq as c2, c2_1_former as cf

def build(arm, retain_mw=0.0, smr="bwrx300", t_shed=10.02):
    ld = v10.LOAD_S7
    shed = max(0.0, ld["gpu_mw"] - retain_mw)
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=["Sh_GPU"], bess_dynamic=False,
                        tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
    formers = {"slow": [("BESS_S", 5, 10, 150.0)],
               "fast": [("BESS_F", 8, 11, 75.0)],
               "both": [("BESS_S", 5, 10, 150.0), ("BESS_F", 8, 11, 75.0)],
               "slow250": [("BESS_S", 5, 10, 250.0)]}[arm]
    made = set()
    for tag, hb, pb, mw in formers:
        c1.add_gfm_plant(ss, tag, host_bus=hb, plant_bus=pb, rated_mw=mw)
        g = ss.REGF1; i = g.idx.v.index(f"REGF_{tag}")
        g.wdrp.v[i] = cf.wdrp_sys(mw, cf.DROOP_DEV)      # 2 % on THIS device
        g.dwmax.v[i] = 2*np.pi*cf.DW_LIM_HZ; g.dwmin.v[i] = -2*np.pi*cf.DW_LIM_HZ
        g.Pmax.v[i] = 1.0; g.Pmin.v[i] = -1.0
        g.rf.v[i] = 0.06                                  # C2-a Rev B
        made.add(tag)
    # whatever is not a former stays grid-following, as C1 had it
    if "BESS_S" not in made:
        v12._add_storage_plant(ss, "BESS_S", 5, 10, 150.0, v12.SLOW_BESS_DROOP, imax=v12.BESS_IMAX_SLOW)
    if "BESS_F" not in made:
        v12._add_storage_plant(ss, "BESS_F", 8, 11, 75.0, v12.FAST_BESS_DROOP, imax=v12.BESS_IMAX_FAST)
    v10._apply_island(ss, t_island=5.0)
    ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU", dev="GENROU_SMR", t=10.0))
    if shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=t_shed, tag="C22d", shunt_dev="Sh_GPU",
                             pq_dev="PQ_GPU", pq_base_mw=ld["gpu_mw"])
    return ss

def run(arm, retain_mw=0.0, tf=40.0, h=1/240.):
    try:
        ss = build(arm, retain_mw); c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
        if not ss.PFlow.converged: return dict(arm=arm, collapsed="power flow")
        ss.TDS.config.tf=tf; ss.TDS.config.h=h; ss.TDS.config.fixt=True; ss.TDS.init()
        v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
        cf.install_former_controls(ss, h=h)
        if not ss.TDS.run(): return dict(arm=arm, retain=retain_mw, collapsed="TDS")
        t=np.array(ss.dae.ts.t); bf=ss.BusFreq
        f=np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
        g=ss.REGF1; pe=np.asarray(ss.dae.ts.get_data([g.Pe]))*v12.BASE_MVA
        pe=pe.reshape(len(t),-1); sn=np.array([float(x) for x in g.Sn.v])
        m=t>=10.0; peaks=(np.max(np.abs(pe[m]),axis=0)/sn)
        nadir=float(np.min(f[m]))
        return dict(arm=arm, retain=retain_mw, formers=list(g.idx.v),
                    total_gfm_mw=float(sn.sum()), nadir=round(nadir,4),
                    settle=round(float(f[-1]),4),
                    peak_pu=[round(float(p),3) for p in peaks],
                    held=bool(max(peaks)<=cf.ILIM_PU and nadir>59.3))
    except Exception as e:
        return dict(arm=arm, retain=retain_mw, error=str(e)[:110])

if __name__ == "__main__":
    out=[]
    for arm in ("slow","fast","both","slow250"):
        r=run(arm); out.append(r); print(json.dumps(r), flush=True)
    json.dump(out, open("c2_2d_config.json","w"), indent=1)
