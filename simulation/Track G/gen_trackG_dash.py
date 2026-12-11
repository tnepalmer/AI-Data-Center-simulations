#!/usr/bin/env python3
"""
gen_trackG_dash.py -- Track G sizing dashboard (Nathan, 6 Oct 2026: "a page of its own").

    python "Track G/gen_trackG_dash.py"   ->  dashboard_v13_trackG_sizing.html  (folder root)

Reads ONLY stored results -- nothing is re-simulated:
    Track G/g2_ladder.json   grid-forming inverter ladder, S7a scram, 225 rungs
    Track G/g2_fast.json     fast-layer ladder, S1 / S6, 52 runs
    Track G/g2_energy.json   battery energy duties and the 0.5 C floor
    Track G/g4_results.json  economics at every point (trackd_model, unmodified)
    Track G/g5_ladder_*.json, g5_fast_*.json   G5 ladders (NuScale/BWRX-300 at 11, Natrium at 6)
    Track G/g5_econ.json     G5 economics: the three new points + the G5 design at every point
    Track G/g5_results.json  the full sweep (8,370 runs) ranked -- the scenario-of-record check

Self-contained: inline SVG + vanilla JS, no CDN, ~150 kB.  Works offline.
Links to the per-size catalogue dashboards (6 / 8 / 10 halls) sit beside it.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
J = lambda f: json.load(open(os.path.join(HERE, f), encoding="utf-8"))

KEYS = {"nuscale": "NuScale", "bwrx300": "BWRX-300", "natrium": "Natrium"}
RATING = {"NuScale": 308, "BWRX-300": 300, "Natrium": 345}
# overall minimum (G2 section 2) and what sets it
G2_MIN = {
    "NuScale":  {h: 50 for h in (6, 7, 8, 9, 10, 11)},
    # A1.9 re-run, 15 Oct 2026 (GPU 199.9 MW; 8 halls = 237.29 MW; checkpoint 58.7 MW).
    # Was BWRX-300 200/250/275/300/300/300 (5-7 Oct), then 225/250/275/325/325/300 at the
    # withdrawn 62.1 MW checkpoint; Natrium was 250/225/200/200/175/175.
    "BWRX-300": {6: 200, 7: 250, 8: 275, 9: 300, 10: 350, 11: 300},
    "Natrium":  {6: 250, 7: 225, 8: 225, 9: 200, 10: 200, 11: 175},
}

# FP (17 Oct 2026): g5_minima.json (written by fp_ladders.py) overrides the table
# above wherever it has a point, as in g5_gfm.G2_MIN and g4_economics.G2_INV.
_FP_NAMES = {"make_bwrx300": "BWRX-300", "make_natrium": "Natrium", "make_nuscale_set1": "NuScale"}
_g5m = os.path.join(HERE, "g5_minima.json")
if os.path.isfile(_g5m):
    for _k, _v in json.load(open(_g5m)).items():
        _r, _h = _k.split("|")
        if _r in _FP_NAMES and _v is not None:
            G2_MIN[_FP_NAMES[_r]][int(_h)] = _v
GOVERNS = {   # FP-6, 20 Oct 2026: from the Final-processes ladders (Track G/fp_ladders, REGF1L current limit in the loop)
    "NuScale": {6: "the scram: with no inverter it fails (&minus;30 mHz); 25 MW passes. Without a fast layer the training-to-inference drop (S6) collapses the island",
                7: "the scram: with no inverter it fails (&minus;148 mHz); 25 MW passes. Without a fast layer S6 collapses the island",
                8: "the scram: with no inverter it fails (6 MW shed); 25 MW passes. The training surge (S1) needs the 25 MW fast layer, and S6 collapses without one",
                9: "the scram passes with no inverter (36 MW shed), but 25 MW collapses the island; 50 MW passes. S6 collapses without a fast layer",
                10: "the scram passes with no inverter (66 MW shed), but 25 MW collapses the island; 50 MW passes. S6 collapses without a fast layer",
                11: "the scram above rating: 25 MW collapses; 50 MW passes, carrying 18 MW before the trip. S6 collapses without a fast layer"},
    "BWRX-300": {**{h: "the scram &mdash; no machine survives, the inverter carries the whole transfer"
                    for h in (6, 7, 8, 9)},
                 10: "the scram &mdash; no machine survives; 325 MW collapses, 350 MW passes. In the scenarios of record (heavier load at the scram minute) 350 MW collapses on both scram scenarios",
                 11: "the scram &mdash; 375 MW collapses, 400 MW passes, carrying 26 MW before the trip. In the scenarios of record 400 MW collapses on both scram scenarios"},
    "Natrium": {6: "the scram: 225 MW is uncallable &mdash; a smaller campus sheds less, so the inverter carries more",
                7: "the scram, with a 28 MW shed; TES ramps in", 8: "the scram, with a 58 MW shed",
                9: "the scram, with an 88 MW shed", 10: "the scram, with a 117 MW shed",
                11: "the scram, with a 147 MW shed"},
}
CATALOGUE = {h: f"dashboard_v13_combined_h{h}_STANDALONE.html" for h in range(6, 12)}


def fp_ladders():
    import glob
    fl, ff = {}, {}
    for p in sorted(glob.glob(os.path.join(HERE, "fp_ladders", "ladder_*.json"))):
        fl.update(json.load(open(p, encoding="utf-8")))
    for p in sorted(glob.glob(os.path.join(HERE, "fp_ladders", "fast_*.json"))):
        ff.update(json.load(open(p, encoding="utf-8")))
    return fl, ff


def build_data():
    lad, fast, en, g4 = J("g2_ladder.json"), J("g2_fast.json"), J("g2_energy.json"), J("g4_results.json")
    for f in ("g5_ladder_a.json", "g5_ladder_b.json"):
        lad.update(J(f))
    for f in ("g5_fast_a.json", "g5_fast_b.json"):
        fast.update(J(f))
    # FP-6 (20 Oct 2026): the Final-processes ladders (fp_ladders.py, the REGF1L current
    # limit inside the simulation) replace the G2/G5 rungs at every point they cover.
    fl, ff = fp_ladders()
    if fl:
        cov = {(v["smr"], v["halls"]) for v in fl.values()}
        lad = {k: v for k, v in lad.items() if (v["smr"], v["halls"]) not in cov}
        lad.update(fl)
    if ff:
        cov = {(v["smr"], v["halls"]) for v in ff.values()}
        fast = {k: v for k, v in fast.items() if (v["smr"], v["halls"]) not in cov}
        fast.update(ff)
    g5e = J("g5_econ.json")
    pts = {}
    for p in g4["points"] + g5e["new_points"]:
        r, h = p["reactor"], p["halls"]
        pts[f"{r}|{h}"] = dict(
            reactor=r, halls=h, campus_mw=p["campus_mw"], frac=p["fraction"],
            inv=G2_MIN[r][h], mwh=p["bess_mwh"], governs="",
            capex=[p["capex_A_ERCOT"][k] for k in ("p10", "mid", "p90")],
            capex_B=[p["capex_B"][k] for k in ("p10", "mid", "p90")],
            storage=p["capex_storage"]["mid"], per_mw_it=p["capex_per_mw_it_A_ERCOT_mid"],
            A=[p["allin_A_ERCOT"][k] for k in ("p10", "mid", "p90")],
            PJM=[p["allin_A_PJM"][k] for k in ("p10", "mid", "p90")],
            B=[p["allin_B"][k] for k in ("p10", "mid", "p90")],
            ladder=[], fast=[], energy=None, catalogue=CATALOGUE.get(h))
    for k, v in lad.items():
        r = KEYS[v["smr"]]; key = f"{r}|{v['halls']}"
        if key in pts:
            pts[key]["ladder"].append(dict(mw=v["mw"], out=v["outcome"], m=v.get("margin_mhz"),
                                           rip=v.get("ripple_half_mhz"), pu=v.get("peak_pu"),
                                           nadir=v.get("nadir"), on=v.get("fails_on") or ""))
    for k, v in fast.items():
        r = KEYS[v["smr"]]; key = f"{r}|{v['halls']}"
        if key in pts:
            pts[key]["fast"].append(dict(scen=v["scen"], gfm=v["gfm_mw"], fast=v["fast_mw"],
                                         out=v["outcome"], m=v.get("margin_mhz"),
                                         of=v.get("of_margin_hz"), relays=v.get("relay_events") or []))
    for e in en:
        r = KEYS[e["smr"]]; key = f"{r}|{e['halls']}"
        if key in pts:
            pts[key]["energy"] = dict(B=e["B_duty_mwh"], Bbasis=e["B_basis"],
                                      A25=e["A_duty_mwh_25"], A50=e["A_duty_mwh_50"])
    for p in pts.values():
        p["ladder"].sort(key=lambda x: x["mw"])
        p["fast"].sort(key=lambda x: (x["scen"], x["gfm"], x["fast"]))
        p["governs"] = governs_text(p)
    rec = {r: dict(storage=v["capex_storage"]["mid"], A=[v["allin_A_ERCOT"][k] for k in ("p10", "mid", "p90")],
                   B=[v["allin_B"][k] for k in ("p10", "mid", "p90")])
           for r, v in g4["record_storage_8h"].items()}
    g5 = [dict(r=d["reactor"], h=d["halls"], a=d["arch"], inv=d["inverter_mw"], fast=d["fast"],
               fast_mw=d["fast_mw"], score=d["score"], fails=d["fails"], nf_score=d["nofast_score"],
               nf_fails=d["nofast_fails"], cat=d["catalogue"], allin=d["allin"],
               storage=d["capex_storage_mid"]) for d in g5e["g5_design"]]
    # R-11 (26 Oct 2026): the operator view -- interruptions a year, from r_rescore.py
    op = None
    _rr = os.path.join(ROOT, "Track R", "r_rescore.json")
    if os.path.isfile(_rr):
        _r = json.load(open(_rr, encoding="utf-8"))
        op = dict(inputs=_r["inputs"], av=_r["availability"])
    return dict(points=pts, rating=RATING, record=rec, g5=g5, op=op,
                anchor=g4["anchor"]["trackd_record_energy_NuScale_A_ERCOT"]["mid"])


def _mhz(m):
    return "" if m is None else f" ({'+' if m > 0 else '&minus;' if m < 0 else ''}{abs(m):.0f} mHz)"


_OUT = {"pass": "passes", "fail": "fails", "collapse": "collapses the island",
        "uncallable": "is uncallable (inside the ripple)", "error": "did not run", "infeasible": "is infeasible"}


def governs_text(p):
    """Presentation audit (23 Oct 2026): what sets the minimum, written from the stored
    ladders rather than by hand, so it cannot go stale when the ladders are re-run
    (the hand-written lines said 'S6 collapses without a fast layer' after batch 2
    had made it pass)."""
    inv = p["inv"]
    lad = [x for x in p["ladder"] if x["mw"] <= inv]
    below = [x for x in lad if x["mw"] < inv]
    at = [x for x in lad if x["mw"] == inv]
    if not lad:
        s = "S7a scram: no ladder stored at this point"
    elif below and all(x["out"] != "pass" for x in below):
        s = (f"S7a scram: no rating below {inv} MW passes; {inv} MW passes"
             + (_mhz(at[0]["m"]) if at else ""))
    else:
        s = "S7a scram: " + ", ".join(f"{x['mw']:.0f} MW {_OUT.get(x['out'], x['out'])}"
                                       + (_mhz(x["m"]) if x["out"] in ("pass", "fail") else "")
                                       for x in lad)
    parts = []
    for scen in ("S1", "S6"):
        fs = [f for f in p["fast"] if f["scen"] == scen and f["gfm"] == inv]
        if not fs:
            continue
        ok = [f for f in fs if f["out"] == "pass"]
        if ok and min(f["fast"] for f in ok) == 0:
            parts.append(f"{scen} passes with no fast layer")
        elif ok:
            need = min(f["fast"] for f in ok)
            bad = [f for f in fs if f["fast"] < need]
            why = ""
            if bad:
                b0 = bad[0]
                why = (" (without it: " + (", ".join(r.replace("UFLS_S", "UFLS stage ") for r in b0["relays"]) if b0["relays"] else _OUT.get(b0["out"], b0["out"]))
                       + _mhz(b0["m"]) + ")")
            parts.append(f"{scen} needs a {need:.0f} MW fast layer{why}")
        else:
            parts.append(f"{scen} does not pass at {inv} MW with any fast layer run")
    if parts == ["S1 passes with no fast layer", "S6 passes with no fast layer"]:
        parts = ["S1 and S6 pass with no fast layer"]
    return s + (". At this rating " + "; ".join(parts) if parts else "") + "."


PAGE = open(os.path.join(HERE, "trackG_dash_template.html"), encoding="utf-8").read()


def main():
    data = build_data()
    html = PAGE.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
    fl, ff = fp_ladders()
    old = "G2 and G5 ladders (328 dynamic runs)"
    if fl and html.count(old) == 1:
        html = html.replace(old, f"the Final-processes ladders ({len(fl) + len(ff)} dynamic runs, current limit in the loop)")
    out = os.path.join(ROOT, "dashboard_v13_trackG_sizing.html")
    open(out, "w", encoding="utf-8").write(html)
    print("wrote", out, round(os.path.getsize(out) / 1e3, 1), "kB")


if __name__ == "__main__":
    main()
