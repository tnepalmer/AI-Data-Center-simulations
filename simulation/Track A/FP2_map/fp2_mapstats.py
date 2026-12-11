#!/usr/bin/env python3
"""fp6_mapstats.py -- every figure the project map's Conclusions / Findings / 8-scenarios tabs
quote, computed from the compact G5 rows. Run with OLD=1 to compute the same figures on the
pre-FP rows (Track G/pre_FP_20261017/) and check the method reproduces the published map.
    python fp6_mapstats.py [old]   -> prints, and writes Track A/fp6_mapstats_{new,old}.json"""
import json, os, sys, statistics as st, collections, itertools

HERE = os.path.dirname(os.path.abspath(__file__))
WHICH = sys.argv[1] if len(sys.argv) > 1 else "new"
D = os.path.join(HERE, "Track G", "pre_FP2") if WHICH == "old" else os.path.join(HERE, "Track G")
ROWS = json.load(open(os.path.join(D, "g5_rows_device.json"))) + json.load(open(os.path.join(D, "g5_rows_cloud.json")))
RX = {"NuScale": "NuScale", "BWRX": "BWRX-300", "Natrium": "Natrium"}
FASTN = {"Skeleton SkelGrid supercapacitor 24 MW": "Supercap", "Active Power CleanSource flywheel 42.5 MW": "Flywheel",
         "Supercapacitor + flywheel 66.5 MW": "Both", "No fast layer": "None"}
out = {}


def rx(r):
    return next(v for k, v in RX.items() if r["smr"].startswith(k))


def sc(r):
    return r["scenario"].split(":")[0]


def fast(r):
    return FASTN.get(r["fast"], r["fast"])


def P(k, v):
    out[k] = v
    print(f"{k}: {v}")


def configs(rows):
    """config key -> dict(scen -> row)"""
    c = collections.defaultdict(dict)
    for r in rows:
        c[(r["store"], r["combo_id"])][sc(r)] = r
    return c


def cscore(sc_rows):
    w = sum(r["scenario_weight"] for r in sc_rows.values())
    return sum(r["weighted_score"] * r["scenario_weight"] for r in sc_rows.values()) / w


def mean(x):
    x = list(x)
    return round(sum(x) / len(x), 2) if x else None


rec = [r for r in ROWS if r["store"] == "runs"]          # 8 halls, A
recB = [r for r in ROWS if r["store"] == "runs_B"]
cfgA, cfgB = configs(rec), configs(recB)
# ── 8-hall record (A) ──
v = collections.Counter(r["verdict"] for r in rec)
P("rec_verdicts", [v["PASS"], v["DEGRADED"], v["FAIL"]])
P("rec_collapses", sum(bool(r.get("andes_collapsed")) for r in rec))
P("rec_fail_protection", sum(1 for r in rec if r["verdict"] == "FAIL" and not r.get("andes_collapsed")))
cs = {k: cscore(v_) for k, v_ in cfgA.items()}
lab = {k: next(iter(v_.values())) for k, v_ in cfgA.items()}
top = sorted(cs.items(), key=lambda kv: -kv[1])[:5]
P("rec_top5", [(round(s, 2), lab[k]["combo_label"]) for k, s in top])
bymean = lambda key: {g: round(mean(s for k, s in cs.items() if key(lab[k]) == g), 2) for g in sorted({key(lab[k]) for k in cs})}
rm, fm, sm = bymean(rx), bymean(fast), bymean(lambda r: r["ess"])
P("rec_reactor_means", rm); P("rec_fast_means", fm)
P("rec_spreads", [round(max(rm.values()) - min(rm.values()), 1), round(max(fm.values()) - min(fm.values()), 1),
                  round(max(sm.values()) - min(sm.values()), 1)])
P("rec_best_per_reactor", {g: round(max(s for k, s in cs.items() if rx(lab[k]) == g), 2) for g in rm})
for arch, rows_ in (("A", rec), ("B", recB)):
    t = {}
    for s_ in ["S1", "S2", "S3", "S4", "S5", "S6", "S7a", "S7b"]:
        rr = [r for r in rows_ if sc(r) == s_]
        if not rr:
            continue
        d = {}
        for g in ("NuScale", "Natrium", "BWRX-300"):
            q = [r for r in rr if rx(r) == g]
            vc = collections.Counter(r["verdict"] for r in q)
            fmins = [r.get("m_f_min_hz") for r in q if r.get("m_f_min_hz") is not None and not r.get("andes_collapsed")]
            d[g] = dict(mean=mean(r["weighted_score"] for r in q), P=vc["PASS"], D=vc["DEGRADED"], F=vc["FAIL"],
                        lo=min(r["weighted_score"] for r in q), hi=max(r["weighted_score"] for r in q),
                        fmin=[round(min(fmins), 3), round(max(fmins), 3)] if fmins else None,
                        st1=sum(1 for r in q if any("S1" in str(x) for x in (r.get("stages") or []))),
                        st2=sum(1 for r in q if any("S2" in str(x) for x in (r.get("stages") or []))),
                        coll=sum(bool(r.get("andes_collapsed")) for r in q))
        d["all"] = dict(lo=min(r["weighted_score"] for r in rr), hi=max(r["weighted_score"] for r in rr),
                        P=sum(r["verdict"] == "PASS" for r in rr), F=sum(r["verdict"] == "FAIL" for r in rr))
        t[s_] = d
    P(f"scn_{arch}", t)
# islanding cost on the 7 common scenarios
common = ["S1", "S3", "S4", "S5", "S6", "S7a", "S7b"]
def c7(cfg):
    return {k: sum(v_[s]["weighted_score"] * v_[s]["scenario_weight"] for s in common) / sum(v_[s]["scenario_weight"] for s in common) for k, v_ in cfg.items()}
a7, b7 = c7(cfgA), c7(cfgB)
P("islanding_cost_7", round(mean(a7.values()) - mean(b7.values()), 2))
P("rec_vmin_8h", min(r.get("m_v_min_pu") for r in rec + recB if r.get("m_v_min_pu") is not None))
P("all_vmin", min(r.get("m_v_min_pu") for r in ROWS if r.get("m_v_min_pu") is not None))

# ── catalogue means by size (A) ──
cat = [r for r in ROWS if not r["gfm"]]
cfg_all = configs(ROWS)
cs_all = {k: cscore(v_) for k, v_ in cfg_all.items()}
lab_all = {k: next(iter(v_.values())) for k, v_ in cfg_all.items()}
P("cat_means_A", {g: [mean(s for k, s in cs_all.items() if not lab_all[k]["gfm"] and lab_all[k]["architecture"] == "A"
                          and lab_all[k]["campus_halls"] == h and rx(lab_all[k]) == g) for h in range(6, 12)]
                  for g in ("NuScale", "Natrium", "BWRX-300")})
# S4 fail rates
for kind in (False, True):
    P(f"S4_fail_{'gfm' if kind else 'cat'}", {g: round(mean(1.0 * (r["verdict"] == "FAIL") for r in ROWS if sc(r) == "S4" and bool(r["gfm"]) == kind and rx(r) == g), 3)
                                              for g in ("NuScale", "Natrium", "BWRX-300")})
P("S7a_fail_bwrx", {k: round(mean(1.0 * (r["verdict"] == "FAIL") for r in ROWS if sc(r) == "S7a" and rx(r) == "BWRX-300" and bool(r["gfm"]) == k), 3) for k in (False, True)})
bg = [r for r in ROWS if r["gfm"] and rx(r) == "BWRX-300"]
P("bwrx_gfm_S1_S4_verdicts", {s_: dict(collections.Counter((r["campus_halls"], r["verdict"]) for r in bg if sc(r) == s_)) for s_ in ("S1", "S4")})
um = [r.get("unmet_mwh") for r in bg if sc(r) == "S7a" and r.get("unmet_mwh") is not None and not r.get("andes_collapsed")]
P("bwrx_gfm_S7a_unmet_mwh", [round(min(um), 1), round(max(um), 1)] if um else None)
# gfm S7a at the minimum: fast-layer counts; nadir margins with no fast layer
g7 = [r for r in ROWS if r["gfm"] and sc(r) == "S7a"]
P("gfm_S7a_notfail_by_fast", {f: sum(1 for r in g7 if fast(r) == f and r["verdict"] != "FAIL") for f in ("None", "Supercap", "Flywheel", "Both")})
P("gfm_S7a_n_by_fast", {f: sum(1 for r in g7 if fast(r) == f) for f in ("None", "Supercap", "Flywheel", "Both")})
zf = {k for k, v_ in cfg_all.items() if all(x["verdict"] != "FAIL" for x in v_.values())}
P("zero_fail_gfm_by_fast", dict(collections.Counter(fast(lab_all[k]) for k in zf if lab_all[k]["gfm"])))
P("zero_fail_list_gt6", sorted((lab_all[k]["architecture"], lab_all[k]["campus_halls"], rx(lab_all[k]), fast(lab_all[k]), bool(lab_all[k]["gfm"]), round(cs_all[k], 2))
                              for k in zf if lab_all[k]["campus_halls"] > 6))
P("zero_fail_by", dict(collections.Counter((lab_all[k]["architecture"], lab_all[k]["campus_halls"], rx(lab_all[k])) for k in zf)))
nf = [r for r in g7 if fast(r) == "None" and r.get("m_f_min_hz") is not None and not r.get("andes_collapsed")]
P("gfm_nofast_S7a_margin_mHz", sorted({(rx(r), r["campus_halls"], round((r.get("m_f_min_hz") - 59.3) * 1000, 1), r["verdict"]) for r in nf if r["architecture"] == "A"}))
P("natrium8_gfm_S7a_by_fast", {fast(r): r["weighted_score"] for r in g7 if rx(r) == "Natrium" and r["campus_halls"] == 8 and r["architecture"] == "A"})

# ── fast-layer study, catalogue 972 configs -> 324 triples ──
trip = collections.defaultdict(dict)
for k, v_ in cfg_all.items():
    l = lab_all[k]
    if l["gfm"]:
        continue
    trip[(l["store"], rx(l), l["ess"])][fast(l)] = (cs_all[k], v_)
trip = {k: v_ for k, v_ in trip.items() if len(v_) == 3}
best = collections.Counter(max(v_, key=lambda f: v_[f][0]) for v_ in trip.values())
gaps = [max(x[0] for x in v_.values()) - min(x[0] for x in v_.values()) for v_ in trip.values()]
P("fast_triples", len(trip)); P("fast_best_counts", dict(best))
P("fast_gap", [round(st.median(gaps), 2), round(st.mean(gaps), 2), round(max(gaps), 2)])
P("fast_avg", {f: mean(v_[f][0] for v_ in trip.values()) for f in ("Supercap", "Flywheel", "Both")})
def per_f(scen, fn):
    return {f: round(st.mean([fn(v_[f][1][scen]) for v_ in trip.values() if scen in v_[f][1] and fn(v_[f][1][scen]) is not None]), 3)
            for f in ("Supercap", "Flywheel", "Both")}
okf = lambda r: None if r.get("andes_collapsed") or r.get("m_f_min_hz") is None else r.get("m_f_min_hz")
P("fast_S1_nadir", per_f("S1", okf)); P("fast_S4_nadir", per_f("S4", okf)); P("fast_S7a_nadir", per_f("S7a", okf))
P("fast_S6_peakdev", per_f("S6", lambda r: None if r.get("m_f_max_hz") is None else r.get("m_f_max_hz") - 60))
P("fast_S1_score", per_f("S1", lambda r: r["weighted_score"])); P("fast_S6_score", per_f("S6", lambda r: r["weighted_score"]))
def held(scen, a, b, react=None):     # fails with a, holds with b
    n = 0
    for (store, g, e), v_ in trip.items():
        if react and g != react:
            continue
        ra, rb = v_[a][1].get(scen), v_[b][1].get(scen)
        if ra and rb and ra["verdict"] == "FAIL" and rb["verdict"] != "FAIL":
            n += 1
    return n
P("S1_sc_fail_fly_hold", held("S1", "Supercap", "Flywheel")); P("S1_sc_fail_both_hold", held("S1", "Supercap", "Both"))
P("S1_fly_fail_sc_hold", held("S1", "Flywheel", "Supercap"))
P("S4_nus_sc_fail_fly_hold", held("S4", "Supercap", "Flywheel", "NuScale")); P("S4_nus_sc_fail_both_hold", held("S4", "Supercap", "Both", "NuScale"))
P("any_fly_fail_sc_hold", sum(held(s_, "Flywheel", "Supercap") for s_ in ["S1", "S2", "S3", "S4", "S5", "S6", "S7a", "S7b"]))
P("S7a_verdict_changes_by_fast", held("S7a", "Supercap", "Flywheel") + held("S7a", "Flywheel", "Supercap") + held("S7a", "Supercap", "Both") + held("S7a", "Both", "Supercap"))

# ── catalogue variance header: reactor share range at 6-10 ──
cv = json.load(open(os.path.join(HERE, "Conclusions", "conclusions_stats.json" if WHICH == "new" else "conclusions_stats_pre_FP2.json")))["catalogue_variance"]
P("reactor_share_6_10", [min(v_["reactor_share"] for k, v_ in cv.items() if int(k.split("|")[1]) <= 10),
                         max(v_["reactor_share"] for k, v_ in cv.items() if int(k.split("|")[1]) <= 10)])
P("share_11", {k: v_ for k, v_ in cv.items() if k.endswith("|11")})

def _k(o):
    if isinstance(o, dict):
        return {(k if isinstance(k, (str, int, float, bool)) or k is None else str(k)): _k(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_k(v) for v in o]
    return o
json.dump(_k(out), open(os.path.join(HERE, "Track A", f"fp2_mapstats_{WHICH}.json"), "w"), indent=1, default=str)
