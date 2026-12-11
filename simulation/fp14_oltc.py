#!/usr/bin/env python3
"""fp14_oltc.py -- FP-14: how much rides on the OLTC timing setting?

Re-runs stored cases (no store written) with the main-transformer OLTC allowed
N tap moves per 60 s dispatch step.  N = 3 is the published FP-1 setting;
N = 99 is an ideal (instant) OLTC; N = 1 a slow one; N = 0 a tap held where the
scenario starts (settled, then fixed).

usage: python3 fp14_oltc.py DRIVER STORE OUT.json N[,N...] combo,S ...
"""
import os, sys, json, importlib, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import arch_v13
arch_v13.published_config_guard = lambda *a, **k: {"harness": True}
import smr_bess_sim_v13 as sim

driver, store, out, ns = sys.argv[1], sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4].split(",")]
cases = [c.split(",") for c in sys.argv[5:]]
D = importlib.import_module(driver)
scen = getattr(D, "SCENARIOS", None)

def sc_index(tag):
    if scen is not None:
        for i, (_fn, name) in enumerate(scen):
            if name.split(":")[0] == tag:
                return i
    for i, fn in enumerate(D.dash.ALL_SCENARIOS):
        if fn()["short_name"].split(":")[0] == tag:
            return i
    raise KeyError(tag)

res = json.load(open(out)) if os.path.isfile(out) else []
done = {(r["combo"], r["scen"], r["moves"]) for r in res}
for n in ns:
    sim.OLTC_MAX_MOVES_PER_STEP = n
    for cid, tag in cases:
        if (int(cid), tag, n) in done:
            continue
        t0 = time.time()
        _c, sc_name, rd, err = D.work((int(cid), sc_index(tag)))
        m = (rd or {}).get("metrics", {})
        res.append(dict(combo=int(cid), scen=tag, moves=n, score=(rd or {}).get("weighted_score"),
                        verdict=(rd or {}).get("verdict"), err=err,
                        v_min=m.get("v_min_pu"), v_gpu=m.get("v_gpu_min_pu"), v_band=m.get("v_band_pu"),
                        vq=[m.get(k) for k in ("vq_ac", "vq_gpu", "vq_step", "vq_band")],
                        secs=round(time.time() - t0, 1)))
        json.dump(res, open(out, "w"), indent=1)
        print(f"moves={n} {cid} {tag}: {res[-1]['score']} {res[-1]['verdict']} vmin={res[-1]['v_min']} {err or ''}", flush=True)
