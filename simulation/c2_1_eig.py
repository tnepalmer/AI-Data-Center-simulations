"""C2.1-c — small-signal check. A4.5's retune has only ever been shown to converge."""
import numpy as np, json, andes, andes_v13 as v12, andes_base_v13 as v10, c1_regf1 as c1, c2_1_former as cf

def damping(ss, n=12):
    ss.EIG.run()
    mu = np.array(ss.EIG.mu)
    part = []
    for z in mu:
        s, w = z.real, z.imag
        mag = abs(z)
        zeta = -s/mag if mag > 1e-9 else 1.0
        part.append((s, w/(2*np.pi), zeta))
    part.sort(key=lambda p: p[2])           # least damped first
    unstable = [p for p in part if p[0] > 1e-6]
    osc = [p for p in part if abs(p[1]) > 1e-3]
    return dict(n_modes=len(part), n_unstable=len(unstable),
                min_zeta_osc=round(min([p[2] for p in osc]), 4) if osc else None,
                worst=[(round(p[0],4), round(p[1],4), round(p[2],4)) for p in part[:n] if abs(p[1])>1e-3][:5],
                max_real=round(max(p[0] for p in part), 5))

def build_fleet(kpg, kig, tag="BESS_S", smr="natrium"):
    ld = v10.LOAD_S7
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=["Sh_GPU"], bess_dynamic=True,
                        tes_dynamic=True)
    r = ss.REPCA1; i = r.idx.v.index(f"REPC_{tag}"); r.Kpg.v[i], r.Kig.v[i] = kpg, kig
    return ss

def build_former(rated=250.0, droop_dev=cf.DROOP_DEV, smr="bwrx300"):
    ld = v10.LOAD_S7
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=["Sh_GPU"], bess_dynamic=False,
                        tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
    c1.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10, rated_mw=rated)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(rated, droop_dev)
    g.dwmax.v[i] = 2*np.pi*cf.DW_LIM_HZ; g.dwmin.v[i] = -2*np.pi*cf.DW_LIM_HZ
    v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                           rated_mw=v12.FAST_BESS_RATED_MW, droop_ddn=v12.FAST_BESS_DROOP,
                           imax=v12.BESS_IMAX_FAST)
    return ss

def go(ss):
    ss.setup(); ss.PFlow.run()
    if not ss.PFlow.converged: return {"pf": "diverged"}
    ss.TDS.init()
    return damping(ss)

if __name__ == "__main__":
    res = {}
    for tag, ss in [("fleet_asbuilt_Kpg0.1_Kig0.5", build_fleet(0.1, 0.5)),
                    ("fleet_A4.5_Kpg2.0_Kig5.0",    build_fleet(2.0, 5.0)),
                    ("fleet_A4.5_Kpg2.0_Kig0.5",    build_fleet(2.0, 0.5)),
                    ("former_C2.1_250MW_2pct",      build_former()),
                    ("former_C1_150MW_0.6pct",      build_former(rated=150.0, droop_dev=0.02*150/500))]:
        try:
            res[tag] = go(ss)
        except Exception as e:
            res[tag] = {"error": str(e)[:120]}
        print(f"{tag:30s} {res[tag]}", flush=True)
    json.dump(res, open("c2_1_eig.json","w"), indent=1)
