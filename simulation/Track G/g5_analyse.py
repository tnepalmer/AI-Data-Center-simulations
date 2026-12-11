#!/usr/bin/env python3
"""
g5_analyse.py -- Track G, G5: the full run, ranked.

    python "Track G/g5_analyse.py"      ->  Track G/g5_results.json  (+ printed tables)

Inputs (compact rows from g5_extract.py -- stored results only, nothing simulated):
    Track G/g5_rows_device.json   6, 8, 10 halls catalogue (the 8-hall record and G3)
    Track G/g5_rows_cloud.json    7, 9, 11 halls catalogue + grid-forming 6-11

Combination score = the O-7 weighted mean over the architecture's scenarios
(smr_bess_sim_v13.weighted_avg_score; S7a/S7b weighted 0.75), the same
statistic every dashboard ranks by.
"""
import json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from smr_bess_sim_v13 import weighted_avg_score

SHORT = {"NuScale 4x77 MWe": "NuScale", "BWRX-300 300 MWe": "BWRX-300", "Natrium 345+155 MWe": "Natrium"}
FAST = {"Skeleton SkelGrid supercapacitor 24 MW": "Supercap 24", "Active Power CleanSource flywheel 42.5 MW": "Flywheel 42.5",
        "Supercapacitor + flywheel 66.5 MW": "Both 66.5", "No fast layer": "None"}


def tag(s):
    return s.split(":")[0]


def load():
    R = []
    for f in ("g5_rows_device.json", "g5_rows_cloud.json"):
        R += json.load(open(os.path.join(HERE, f)))
    return R


def combos(R):
    g = collections.defaultdict(list)
    for r in R:
        g[(r["architecture"], r["campus_halls"], r["combo_label"])].append(r)
    out = []
    for (a, h, lab), rs in g.items():
        r0 = rs[0]
        sc = {tag(r["scenario"]): r["weighted_score"] for r in rs}
        vd = {tag(r["scenario"]): r["verdict"] for r in rs}
        hard = {tag(r["scenario"]): r["hard"] for r in rs if r["hard"]}
        out.append(dict(arch=a, halls=h, label=lab, reactor=SHORT[r0["smr"]], fast=FAST[r0["fast"]],
                        ess=" ".join(r0["ess"].split()), gfm=r0["gfm"], gfm_mw=r0.get("gfm_mw"),
                        score=round(weighted_avg_score([r["scenario"] for r in rs],
                                                       [r["weighted_score"] for r in rs]), 2),
                        n=len(rs), fails=sum(v == "FAIL" for v in vd.values()),
                        fail_scen=sorted(k for k, v in vd.items() if v == "FAIL"),
                        scen=sc, hard=hard,
                        gfm_peak=max((r.get("gfm_peak_pu") or 0) for r in rs) if r0["gfm"] else None))
    return out


def main():
    R = load()
    C = combos(R)
    res = dict(n_runs=len(R), n_combos=len(C), sizes={}, reactor_rank={}, fail_matrix={})
    for a in ("A", "B"):
        for h in range(6, 12):
            cs = sorted([c for c in C if c["arch"] == a and c["halls"] == h], key=lambda c: -c["score"])
            best = {}
            for rx in ("NuScale", "BWRX-300", "Natrium"):
                cat = [c for c in cs if c["reactor"] == rx and not c["gfm"]]
                gf = [c for c in cs if c["reactor"] == rx and c["gfm"]]
                best[rx] = dict(catalogue=cat[0], gfm=gf[0], gfm_all=gf,
                                cat_mean=round(sum(c["score"] for c in cat) / len(cat), 2),
                                cat_min=min(c["score"] for c in cat))
            res["sizes"][f"{a}|{h}"] = dict(top10=cs[:10], best=best, n=len(cs))
            # which scenarios FAIL, per reactor, catalogue-wide (count of 27 combos) and grid-forming (of 4)
            fm = {}
            for rx in ("NuScale", "BWRX-300", "Natrium"):
                cnt = collections.Counter(); cntg = collections.Counter()
                for c in cs:
                    if c["reactor"] != rx:
                        continue
                    for s in c["fail_scen"]:
                        (cntg if c["gfm"] else cnt)[s] += 1
                fm[rx] = dict(catalogue=dict(cnt), gfm=dict(cntg))
            res["fail_matrix"][f"{a}|{h}"] = fm
    json.dump(res, open(os.path.join(HERE, "g5_results.json"), "w"), indent=1)

    # ---- printed summary
    for a in ("A", "B"):
        print(f"\n=== Architecture {a}: best combination per reactor (catalogue | grid-forming) ===")
        print("halls | " + " | ".join(f"{rx:^34s}" for rx in ("NuScale", "BWRX-300", "Natrium")) + " | overall #1")
        for h in range(6, 12):
            s = res["sizes"][f"{a}|{h}"]
            cells = []
            for rx in ("NuScale", "BWRX-300", "Natrium"):
                b = s["best"][rx]
                cells.append(f"{b['catalogue']['score']:5.1f}({b['catalogue']['fails']}F) | G{b['gfm']['score']:5.1f}({b['gfm']['fails']}F,{b['gfm']['fast'][:4]})")
            t = s["top10"][0]
            print(f"{h:5d} | " + " | ".join(cells) + f" | {t['reactor']} {'GFM ' if t['gfm'] else ''}{t['fast']} {t['ess'][:22]} {t['score']}")
    return res


if __name__ == "__main__":
    main()
