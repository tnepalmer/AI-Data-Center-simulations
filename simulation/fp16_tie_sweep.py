#!/usr/bin/env python3
"""FP-16: how much does the grid-tie credit c decide?  Re-scores every stored
architecture-A S7b record at a range of c (S7b's score is a pure function of the
record, proven in F-11) and recomputes each configuration's weighted score and
zero-fail status with the other seven scenarios as stored.

usage: python fp16_tie_sweep.py  -> Track F/fp16_tie_sweep.json + printed table
"""
import os, sys, json, glob, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["S7B_TIE_REGION"] = "ERCOT"
import smr_bess_sim_v13 as sim

CS = tuple(float(x) for x in os.environ["CS"].split(",")) if os.environ.get("CS") else (0.0, 0.5, 0.8, 0.9, 0.95, 0.98, 0.99, 0.9956, 1.0)
stores = ["runs"] + [f"runs_A_h{h}" for h in (6, 7, 9, 10, 11)] + [f"runs_A_h{h}_gfm" for h in range(6, 12)]
halls = lambda s: 8 if s == "runs" else int(re.search(r"h(\d+)", s).group(1))
RX = lambda lab: "NuScale" if lab.startswith("NuScale") else "Natrium" if lab.startswith("Natrium") else "BWRX-300"

cfg = collections.defaultdict(dict)       # (store, combo) -> scen -> (score, weight, verdict, rec-if-S7b)
for st in stores:
    for p in glob.glob(os.path.join(HERE, "full", st, "*.json")):
        r = json.load(open(p, encoding="utf-8"))
        tag = r["scenario"].split(":")[0]
        cfg[(st, r["combo_id"])][tag] = dict(score=r["weighted_score"], w=r["scenario_weight"], verdict=r["verdict"],
                                             label=r["combo_label"], rec=r if tag == "S7b" else None)

def s7b_at(rec, c):
    sim.S7B_TIE_CREDIT["FP16"] = c; sim.S7B_TIE_REGION = "FP16"
    res = {"s7b_adequacy": rec["s7b_adequacy"], "andes_collapsed": rec.get("andes_collapsed", False),
           "cb_tripped": rec.get("cb_tripped", False), "load": rec["load"]}
    s = sim.score_s7b_adequacy(res, {"architecture": "A"})
    return s["weighted_score"], s["verdict"]

# guard: c = 0.9956 must reproduce every stored S7b record
bad = 0
for k, v in cfg.items():
    if "S7b" in v:
        sc, vd = s7b_at(v["S7b"]["rec"], 0.9956)
        bad += (abs(sc - v["S7b"]["score"]) > 1e-9) or (vd != v["S7b"]["verdict"])
print("reproduction at c=0.9956: mismatches =", bad, "of", sum("S7b" in v for v in cfg.values()))

out = {}
for c in CS:
    rows = []
    for (st, cid), v in cfg.items():
        if "S7b" not in v:
            continue
        s7, vd7 = s7b_at(v["S7b"]["rec"], c)
        tot = sum(x["w"] * (s7 if t == "S7b" else x["score"]) for t, x in v.items())
        wt = sum(x["w"] for x in v.values())
        zf = all((vd7 if t == "S7b" else x["verdict"]) != "FAIL" for t, x in v.items())
        rows.append(dict(store=st, halls=halls(st), gfm=st.endswith("gfm"), combo=cid,
                         rx=RX(v["S7b"]["label"]), score=tot / wt, zf=zf, s7b=s7))
    d = {}
    for h in range(6, 12):
        best = {rx: max((r["score"] for r in rows if r["halls"] == h and r["rx"] == rx), default=None)
                for rx in ("NuScale", "Natrium", "BWRX-300")}
        d[h] = dict(best={k: round(x, 2) for k, x in best.items()},
                    leader=max(best, key=best.get),
                    zero_fail=dict(collections.Counter(r["rx"] for r in rows if r["halls"] == h and r["zf"])))
    out[str(c)] = d
    print(f"c={c:<6} " + " | ".join(f"{h}h {d[h]['leader'][:3]} {d[h]['best']['NuScale']:.1f}/{d[h]['best']['Natrium']:.1f} "
                                       f"zf {sum(d[h]['zero_fail'].values())}" for h in range(6, 12)))
os.makedirs(os.path.join(HERE, "Track F"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "Track F", "fp16_tie_sweep.json"), "w"), indent=1)
