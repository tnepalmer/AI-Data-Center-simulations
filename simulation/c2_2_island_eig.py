"""Eigenvalues of the POST-SCRAM ISLAND, not the grid-connected start point.
C2.1 linearised the wrong operating point: the machine is in service there and
the island the former actually has to hold does not exist yet.  Here the TDS is
run to a settled post-shed state first, then the system is linearised about it."""
import json, numpy as np, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def island_modes(former_mw=250.0, droop_dev=0.02, t_settle=30.0, h=1/240., top=8, **par):
    ss = cs.build(0.0, t_shed=10.02, former_mw=former_mw)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, droop_dev)
    for k, v in par.items(): getattr(g, k).v[i] = v
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf = t_settle; ss.TDS.config.h = h; ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    ok = ss.TDS.run()
    ss.EIG.run()
    mu = np.array(ss.EIG.mu)
    rows = []
    for z in mu:
        s, w = float(z.real), float(z.imag)
        fhz = w/(2*np.pi); mag = abs(z)
        zeta = float(-s/mag) if mag > 1e-9 else 1.0
        if fhz > 1e-3:                       # keep the oscillatory half-plane
            rows.append((round(fhz,3), round(s,4), round(zeta,4)))
    rows.sort(key=lambda r: r[2])
    return dict(tds_ok=bool(ok), n_osc=len(rows), worst=rows[:top],
                n_unstable=sum(1 for r in rows if r[1] > 1e-6),
                min_zeta=rows[0][2] if rows else None)

if __name__ == "__main__":
    out = {}
    for tag, par in [("C2.1 as built", {}), ("rf 0.06", dict(rf=0.06)),
                     ("Tr 0.05", dict(Tr=0.05)), ("rf 0.06 + Tr 0.05", dict(rf=0.06, Tr=0.05))]:
        try:
            out[tag] = island_modes(**par)
        except Exception as e:
            out[tag] = {"error": str(e)[:120]}
        print(f"{tag:20s} {json.dumps(out[tag])}", flush=True)
    json.dump(out, open("c2_2_island_eig.json", "w"), indent=1)
