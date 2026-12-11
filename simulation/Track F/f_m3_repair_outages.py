#!/usr/bin/env python3
"""
f_m3_repair_outages.py -- F-m3 (7 Oct 2026): what repair-limited outages cost.

F0-a found the post-scram restart timeline is TRIMODAL and that mode 3 --
repair-limited, days to weeks -- is in no layer of the model.  The economics
(trackd_model, F1) carry scram outages as 105 h/yr per unit: 0.40 scram-like
outages per unit-year x ~11 days to full power.  This prices the gap.

Evidence for the true forced-outage burden of a US LWR unit (per unit-year):
  measured  F0-a NRC Power Reactor Status Reports 2021-25, zero-power runs < 15 d:
            43 x 1 d + 123 x 2-3 d + 107 x 4-7 d + 50 x 8-14 d over 495 unit-years
            -> ~72 h/yr, a LOWER bound (forced outages >= 15 d were excluded with refuelling)
  sourced   NukeWorker fleet statistics (aggregator over NRC data, Oct 2026):
            forced outage 50 days per unit over 5 years -> 240 h/yr
  derived   fleet capacity factor 91.4 % (same source) minus refuelling (30.4 d every
            18-24 months = 365-487 h/yr) -> 266-388 h/yr unplanned
So the carried 105 h/yr understates the forced-outage burden by 135-285 h/yr
(central 200).  Mode 4-14 d events are 49 % of outages and 76 % of outage hours
in the measured histogram -- mode 3 dominates, as F0-a said.

How each reactor sees it (reactor MWe unchanged):
  BWRX-300, Natrium: single unit -> every added hour is campus-dark (islanded) or
                     imported (grid-parallel).
  NuScale VOYGR-4:   a module-local repair leaves 231 MWe; only the common-cause
                     share (F5: 4.2-8 %) goes dark.  Added partial hours = 4 modules x
                     delta x (1 - f); short only when the campus draws > 231 MW.

Priced with trackd_model unmodified (via g4_economics.evaluate, which applies the
G4 corrections) at 8 halls with the record storage, and at the two G5 zero-fail
designs.  Writes Track F/f_m3_results.json.
"""
import os, sys, json, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Track G"))
import g4_economics as g4
tm = g4.tm

DELTA_H = {"low": 135.0, "mid": 200.0, "high": 285.0}
F_CC = (0.042, 0.080)                  # F5 site-wide common-cause share (project)
BASE_RX = copy.deepcopy(tm.REACTORS)


def apply(design, delta):
    tm.REACTORS.clear(); tm.REACTORS.update(copy.deepcopy(BASE_RX))
    rx = tm.REACTORS[design]
    if design == "NuScale":
        f = sum(F_CC) / 2
        rx["islanded_dark_h"] += delta * f
        rx["partial_h"] += 4 * delta * (1 - f)
    else:
        rx["islanded_dark_h"] += delta


def point(design, halls, inv, mwh, fly):
    out = {}
    for tag, d in [("carried", 0.0)] + list(DELTA_H.items()):
        apply(design, d)
        e = g4.evaluate(design, halls, inv, mwh, fly)
        out[tag] = dict(A_ERCOT=[round(e["allin_A_ERCOT"][k], 1) for k in ("p10", "mid", "p90")],
                        B=[round(e["allin_B"][k], 1) for k in ("p10", "mid", "p90")],
                        dark_h=tm.REACTORS[design]["islanded_dark_h"],
                        partial_h=tm.REACTORS[design]["partial_h"])
    tm.REACTORS.clear(); tm.REACTORS.update(copy.deepcopy(BASE_RX))
    return out


def main():
    cases = {
        "NuScale 8 halls, record storage": ("NuScale", 8, 275, 475.0, 42.5),
        "BWRX-300 8 halls, record storage": ("BWRX-300", 8, 275, 475.0, 42.5),
        "Natrium 8 halls, record storage": ("Natrium", 8, 275, 475.0, 42.5),
        "NuScale 7 halls, G5 zero-fail": ("NuScale", 7, 50, 100.0, 42.5),
        "Natrium 9 halls, G5 zero-fail": ("Natrium", 9, 200, 400.0, 66.5),
    }
    res = dict(delta_h=DELTA_H, f_cc=F_CC, cases={})
    for name, args in cases.items():
        res["cases"][name] = point(*args)
        c = res["cases"][name]
        print(f"{name:36s} A mid {c['carried']['A_ERCOT'][1]:6.1f} -> {c['mid']['A_ERCOT'][1]:6.1f} "
              f"({c['low']['A_ERCOT'][1]:.1f}-{c['high']['A_ERCOT'][1]:.1f})   "
              f"B mid {c['carried']['B'][1]:6.1f} -> {c['mid']['B'][1]:6.1f} ({c['low']['B'][1]:.1f}-{c['high']['B'][1]:.1f})")
    json.dump(res, open(os.path.join(HERE, "f_m3_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
