#!/usr/bin/env python3
"""fp15_gsu.py -- FP-15: GSU impedance sensitivity (8 %Z published, 14 %Z the top of
the band).  Patches both layers in-process, re-runs stored cases, writes no store.
usage: python3 fp15_gsu.py VK OUT.json combo,S ...   (run_v13_full / full/runs)"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import arch_v13
arch_v13.published_config_guard = lambda *a, **k: {"harness": True}
import andes_v13 as A
import smr_bess_sim_v13 as sim
vk = float(sys.argv[1]); out = sys.argv[2]
A.GSU_VK = vk
_orig = sim.build_network_v6
def build(*a, **k):
    pf = _orig(*a, **k)
    pf["net"].trafo.at[0, "vk_percent"] = vk     # T1, the SMR step-up
    return pf
sim.build_network_v6 = build
import run_v13_full as D
D.dash.build_network_v6 = build
res = []
for c in sys.argv[3:]:
    cid, tag = c.split(",")
    i = next(i for i, fn in enumerate(D.dash.ALL_SCENARIOS) if fn()["short_name"].split(":")[0] == tag)
    t0 = time.time()
    _c, name, rd, err = D.work((int(cid), i))
    res.append(dict(combo=int(cid), scen=tag, vk=vk, score=(rd or {}).get("weighted_score"),
                    verdict=(rd or {}).get("verdict"), err=err,
                    f_min=(rd or {}).get("metrics", {}).get("f_min_hz"),
                    v_min=(rd or {}).get("metrics", {}).get("v_min_pu")))
    json.dump(res, open(out, "w"), indent=1)
    print(f"vk={vk} {cid} {tag}: {res[-1]['score']} {res[-1]['verdict']} fmin={res[-1]['f_min']} vmin={res[-1]['v_min']} {err or ''}", flush=True)
