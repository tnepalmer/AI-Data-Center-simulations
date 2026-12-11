"""C2.2-b — linearise AFTER the step, which is where the ripple lives.

C2.2-a ruled the ~4.5 Hz post-step ripple out against the integrator, both
callbacks, the deadband and every limiter, and found the PRE-step island holds
no mode that could sustain it (least damped zeta = 0.257 at 3.51 Hz).  So the
mode, if it is a mode at all, belongs to the state the island is in AFTER a load
step.  This runs the island to a settled post-step point and linearises there.
"""
import json, numpy as np, andes_v13 as v12, c2_freq as c2, c2_1_former as cf, c2_1_shed as cs

def modes(ss, top=6):
    ss.EIG.run()
    rows = []
    for z in np.array(ss.EIG.mu):
        s, w = float(z.real), float(z.imag); f = w/(2*np.pi); mag = abs(z)
        if f > 1e-3:
            rows.append((round(f, 3), round(s, 3), round(float(-s/mag), 4)))
    rows.sort(key=lambda r: r[2])
    return dict(n_osc=len(rows), n_unstable=sum(1 for r in rows if r[1] > 1e-6),
                least_damped=rows[:top], highest_f=sorted(rows, key=lambda r: -r[0])[:3])

def run(step_mw=25.0, t_step=20.0, t_end=27.0, h=1/240., **par):
    ss = cs.build(0.0, t_shed=10.02, former_mw=250.0)
    g = ss.REGF1; i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(250.0, 0.02)
    for k, v in par.items(): getattr(g, k).v[i] = v
    if step_mw:
        ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=step_mw/v12.BASE_MVA, q0=0.0, u=0))
        ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=t_step))
    c2.add_island_meters(ss); ss.setup(); ss.PFlow.run()
    ss.TDS.config.tf = t_end; ss.TDS.config.h = h; ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss); v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=h)
    ok = ss.TDS.run()
    t = np.array(ss.dae.ts.t); bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")]*60
    q = (t > t_end-4) & (t <= t_end)
    out = dict(tds_ok=bool(ok), t_lin=float(t[-1]),
               ripple_pp_hz=round(float(np.ptp(f[q])), 4),
               f_at_lin=round(float(f[-1]), 4))
    out.update(modes(ss))
    return out

if __name__ == "__main__":
    res = {}
    for tag, kw in [("pre-step (no step)", dict(step_mw=0.0)),
                    ("post-step", {}),
                    ("post-step, Tr 0.05", dict(Tr=0.05))]:
        try: res[tag] = run(**kw)
        except Exception as e: res[tag] = {"error": str(e)[:140]}
        print(f"{tag:22s} {json.dumps(res[tag])}", flush=True)
    json.dump(res, open("c2_2b_poststep_eig.json", "w"), indent=1)
