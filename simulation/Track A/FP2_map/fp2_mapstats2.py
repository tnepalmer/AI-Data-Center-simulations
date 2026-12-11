import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "Track G")
ROWS = json.load(open(os.path.join(D, "g5_rows_device.json"))) + json.load(open(os.path.join(D, "g5_rows_cloud.json")))
RX = {"NuScale": "NuScale", "BWRX": "BWRX-300", "Natrium": "Natrium"}
rx = lambda r: next(v for k, v in RX.items() if r["smr"].startswith(k))
sc = lambda r: r["scenario"].split(":")[0]
ok = [r for r in ROWS if not r.get("andes_collapsed") and r.get("m_v_min_pu") is not None]
print("vmin_8h_nocoll", min(r["m_v_min_pu"] for r in ok if r["campus_halls"] == 8 and not r["gfm"]),
      "vmin_8h_rec", min(r["m_v_min_pu"] for r in ok if r["store"] in ("runs", "runs_B")),
      "vmin_all_nocoll", min(r["m_v_min_pu"] for r in ok))
low = sorted(ok, key=lambda r: r["m_v_min_pu"])[:5]
print("lowest", [(r["store"], r["combo_id"], sc(r), r["m_v_min_pu"]) for r in low])
cfg = collections.defaultdict(dict)
for r in ROWS: cfg[(r["store"], r["combo_id"])][sc(r)] = r
def cs(v): w = sum(x["scenario_weight"] for x in v.values()); return sum(x["weighted_score"] * x["scenario_weight"] for x in v.values()) / w
lab = {k: next(iter(v.values())) for k, v in cfg.items()}
S = {k: cs(v) for k, v in cfg.items()}
zf = {k for k, v in cfg.items() if all(x["verdict"] != "FAIL" for x in v.values())}
recB = {k: s for k, s in S.items() if k[0] == "runs_B"}
print("B_means", {g: round(sum(s for k, s in recB.items() if rx(lab[k]) == g) / 27, 2) for g in ("NuScale", "Natrium", "BWRX-300")})
print("B_best", {g: round(max(s for k, s in recB.items() if rx(lab[k]) == g), 2) for g in ("NuScale", "Natrium", "BWRX-300")})
for a in "AB":
    for g in ("NuScale", "Natrium", "BWRX-300"):
        line = []
        for h in range(6, 12):
            ks = [k for k in S if lab[k]["architecture"] == a and lab[k]["campus_halls"] == h and rx(lab[k]) == g]
            bc = max(S[k] for k in ks if not lab[k]["gfm"]); bg = max(S[k] for k in ks if lab[k]["gfm"])
            nz = sum(1 for k in ks if k in zf); bz = max([S[k] for k in ks if k in zf] or [0])
            fails = sorted({s for k in ks if lab[k]["gfm"] for s, x in cfg[k].items() if x["verdict"] == "FAIL"})
            line.append("%d: cat %.2f gfm %.2f (+%.1f) zf %d best_zf %.2f gfmFAILs %s" % (h, bc, bg, bg - bc, nz, bz, ",".join(fails)))
        print(a, g); print("   " + "\n   ".join(line))
r8 = [r for r in ROWS if r["store"] == "runs" and sc(r) == "S1" and r["verdict"] == "FAIL"]
print("S1 FAIL 8h A", [(r["combo_id"], r["combo_label"]) for r in r8])
cv = json.load(open(os.path.join(HERE, "Conclusions", "conclusions_stats.json")))
print("cv", {k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in cv["catalogue_variance"].items()})
print("cv keys", list(cv))
