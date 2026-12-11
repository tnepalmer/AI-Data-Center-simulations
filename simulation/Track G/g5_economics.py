#!/usr/bin/env python3
"""
g5_economics.py -- Track G, G5 (7 Oct 2026): economics for the G5 points.

Imports g4_economics (and through it trackd_model) UNMODIFIED and evaluates:

  1. the three new minimum-inverter points from the G5 ladders
     (NuScale 11 halls 50 MW, BWRX-300 11 halls 300 MW, Natrium 6 halls 250 MW),
     priced exactly like G4 (battery = 2 h x inverter, no fast layer);
  2. the "G5 design" at every reactor x size 6-11: the minimum inverter PLUS the
     fast layer that scored best for it in the full sweep (G5 finding 2: the
     sweep's S7a needs a fast layer the G2 ladder did not).  Chosen per
     architecture from Track G/g5_results.json.

ASSUMPTION (stated, not sourced): trackd_model prices only a flywheel ($392-600/kW).
The supercapacitor share of a fast layer is priced at that same $/kW.  The fast
layer is <3 % of campus CAPEX at every point, so this moves no conclusion.

Output: g5_econ.json next to this file.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import g4_economics as g4

G5_RESULTS = os.environ.get("G5_RESULTS", os.path.join(HERE, "g5_results.json"))
FAST_MW = {"Supercap 24": 24.0, "Flywheel 42.5": 42.5, "Both 66.5": 66.5, "None": 0.0}
NEW = {("NuScale", 11): 50, ("BWRX-300", 11): 300, ("Natrium", 6): 250}
# FP-6 (20 Oct 2026): the new-point minima come from g5_minima.json (fp_ladders.py, the
# current limit in the loop), as in g4_economics and gen_trackG_dash -- BWRX-300 at 11 halls is
# 400 MW there, not the 300 MW of the G5 ladder.
_FPN = {"make_bwrx300": "BWRX-300", "make_natrium": "Natrium", "make_nuscale_set1": "NuScale"}
_g5m = os.path.join(HERE, "g5_minima.json")
if os.path.isfile(_g5m):
    for _k, _v in json.load(open(_g5m)).items():
        _r, _h = _k.split("|")
        if (_FPN.get(_r), int(_h)) in NEW and _v is not None:
            NEW[(_FPN[_r], int(_h))] = _v


def main():
    res = json.load(open(G5_RESULTS))
    out = dict(note=__doc__, new_points=[], g5_design=[])
    for (d, h), inv in NEW.items():
        out["new_points"].append(g4.evaluate(d, h, inv, g4.C_RATE_H * inv))
        print("new", d, h, flush=True)
    for h in range(6, 12):
        for d in ("NuScale", "BWRX-300", "Natrium"):
            for a in ("A", "B"):
                b = res["sizes"][f"{a}|{h}"]["best"][d]
                g = b["gfm"]
                inv = g["gfm_mw"]
                fast = FAST_MW[g["fast"]]
                e = g4.evaluate(d, h, inv, g4.C_RATE_H * inv, flywheel=fast)
                cat = b["catalogue"]
                nofast = [c for c in b["gfm_all"] if c["fast"] == "None"][0]
                out["g5_design"].append(dict(
                    reactor=d, halls=h, arch=a, inverter_mw=inv, fast=g["fast"], fast_mw=fast,
                    score=g["score"], fails=g["fail_scen"],
                    nofast_score=nofast["score"], nofast_fails=nofast["fail_scen"],
                    catalogue=dict(score=cat["score"], fails=cat["fail_scen"], fast=cat["fast"], ess=cat["ess"]),
                    capex_mid=e["capex_A_ERCOT"]["mid"] if a == "A" else e["capex_B"]["mid"],
                    capex_storage_mid=e["capex_storage"]["mid"],
                    allin=[e["allin_A_ERCOT" if a == "A" else "allin_B"][k] for k in ("p10", "mid", "p90")],
                    allin_PJM=[e["allin_A_PJM"][k] for k in ("p10", "mid", "p90")] if a == "A" else None))
            print("design", d, h, flush=True)
    json.dump(out, open(os.path.join(HERE, "g5_econ.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
