#!/usr/bin/env python3
"""FP-15: bands on the two unsourced inputs, run through the production drivers'
own work() (as fp_harness does -- nothing is written to any store).

  S4 cold-load inrush  (+100 MW step decaying over 30 s, the project's own figure)
     -> step magnitude 25 / 50 / 75 / 100 / 150 MW (decay ratio held at 0.86),
        decay time 15 / 60 s at 100 MW.  The dispatch array's minute 15-17 spike
        is scaled with it.
  BWRX-300 post-scram house load (7 MW; band 5-16 MW since FP-15's 17 Oct note)
     -> 5 / 7 / 10 / 16 MW on S7a and S7b.

Configurations of record, 8 halls, architecture A:
  catalogue  12 NuScale, 75 Natrium, 39 BWRX-300            (run_v13_full)
  inverter   84 NuScale, 92 Natrium, 87 BWRX-300 at G2 min  (g5_gfm, CAMPUS_HALLS=8)

usage: python fp15_bands.py cat|gfm OUT.json
"""
import os, sys, json, time, functools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("CAMPUS_HALLS", "8")
import numpy as np
import arch_v13
arch_v13.published_config_guard = lambda *a, **k: {"harness": "fp15_bands"}
from v13_full_pipeline import sim, dash

P = dict(inrush=100.0, tau=30.0, house=7.0)

# ---- S4: inrush magnitude and decay ----
_s4 = sim.scenario_4_black_start
@functools.wraps(_s4)
def s4_band():
    sc = _s4()
    d, tau = P["inrush"], P["tau"]
    sc["dyn_events"] = [{"kind": "step", "t": 10.0, "delta_mw": d},
                        {"kind": "ramp", "t": 10.0, "dur_s": tau, "delta_mw": -0.86 * d}]
    t_min = np.asarray(sc["t"], float) / 60.0
    m = (t_min >= 15) & (t_min < 18)
    adj = (d - 100.0) * np.exp(-2.0 * (t_min[m] - 15))
    sc["gpu_mw"] = np.asarray(sc["gpu_mw"], float).copy(); sc["gpu_mw"][m] += adj
    sc["load"] = np.asarray(sc["load"], float).copy(); sc["load"][m] += adj
    return sc
for L in {id(x): x for x in (sim.ALL_SCENARIOS, dash.ALL_SCENARIOS)}.values():
    L[:] = [s4_band if f.__name__ == _s4.__name__ else f for f in L]

# ---- BWRX-300 house load ----
for L in {id(x): x for x in (sim.ALL_SMR_FACTORIES, dash.ALL_SMR_FACTORIES)
          if isinstance(x, list)}.values():
    for i, f in enumerate(L):
        if f.__name__ == "make_bwrx300":
            def mk(f=f):
                @functools.wraps(f)
                def g():
                    o = f(); o.house_load_mw = P["house"]; return o
                return g
            L[i] = mk()

which, out = sys.argv[1], sys.argv[2]
if which == "cat":
    import run_v13_full as D
    sc_names = [fn()["short_name"] for fn in dash.ALL_SCENARIOS]
    combos = {"NuScale": 12, "Natrium": 75, "BWRX-300": 39}
else:
    import g5_gfm as D
    sc_names = [n for _f, n in D.SCENARIOS]
    combos = {"NuScale": 84, "Natrium": 92, "BWRX-300": 87}
idx = lambda tag: next(i for i, n in enumerate(sc_names) if n.split(":")[0] == tag)

plan = []
for rx, c in combos.items():
    for d in ((25, 50, 75, 100, 150) if which == "cat" else (50, 100, 150)):
        plan.append((rx, c, "S4", dict(inrush=d, tau=30.0, house=7.0)))
    if which == "cat":
        for tau in (15.0, 60.0):
            plan.append((rx, c, "S4", dict(inrush=100.0, tau=tau, house=7.0)))
if which == "gfm":
    for h in (5.0, 7.0, 10.0, 16.0):
        for tag in ("S7a", "S7b"):
            plan.append(("BWRX-300", 87, tag, dict(inrush=100.0, tau=30.0, house=h)))

res = json.load(open(out)) if os.path.isfile(out) else []
done = {(r["combo"], r["scen"], r["inrush"], r["tau"], r["house"]) for r in res}
for k, (rx, c, tag, p) in enumerate(plan, 1):
    key = (c, tag, p["inrush"], p["tau"], p["house"])
    if key in done:
        continue
    P.update(p); t0 = time.time()
    cid, scn, rd, err = D.work((c, idx(tag)))
    rd = rd or {}
    rel = rd.get("andes_relay") or {}
    r = dict(reactor=rx, combo=c, scen=tag, **p, score=rd.get("weighted_score"), verdict=rd.get("verdict"),
             collapsed=rd.get("andes_collapsed"), f_lo=rd.get("andes_window_f_lo_hz"),
             relays="+".join(e.get("name", "?") for e in (rel.get("events") or [])) or "none",
             unmet_mwh=rd.get("unmet_mwh") or (rd.get("metrics") or {}).get("unmet_mwh"),
             err=err, secs=round(time.time() - t0, 1))
    res.append(r); json.dump(res, open(out, "w"), indent=1, default=str)
    print(f"[{k}/{len(plan)}] {rx:8s} {c} {tag} inrush {p['inrush']:.0f} tau {p['tau']:.0f} house {p['house']:.0f}: "
          f"{r['score']} {r['verdict']} f_lo {r['f_lo']} {r['relays']} {err or ''} ({r['secs']} s)", flush=True)
print("DONE", flush=True)
