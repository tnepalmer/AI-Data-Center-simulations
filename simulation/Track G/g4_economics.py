#!/usr/bin/env python3
"""
g4_economics.py -- Track G, sub-step G4 (6 Oct 2026): economics at every campus size.

Re-runs the Track D economics model (trackd_model.py, UNMODIFIED -- imported, and
its CAMPUS dict set per point) with:
  * the campus scaled in whole halls (G-3): facility, IT, racks, GPUs and the
    shed scale with K = halls / 8; land does not (set by the 300 m EPZ, A9.1);
  * the storage G2 measured as the MINIMUM for that point -- grid-forming inverter
    MW from the ladder, battery MWh from the commodity 0.5 C floor (2 h x inverter,
    which governed every point), and NO flywheel (G2 finding 1);
  * the reactor load-following (G-8), exporting nothing (D-5).

Two corrections to how trackd_model treats a non-250 MW campus, both stated:
  1. NuScale's staggered-refuelling shortfall (231 MWe left, 641 h/yr) is charged in
     WHOLE HALLS shed = ceil(short / hall MW). trackd_model charges one hall, which
     is right at 8 halls (19 MW short) and wrong above it.
  2. Above the reactor rating the reactor's energy is capped at its MWe; the excess
     is imported in A and (islanded) counted as unserved GPU time in B.

Outputs: g4_results.json, a table per reactor x size x architecture of
  CAPEX (P10-P90), $/MW IT, $/GPU, storage CAPEX, all-in $/MWh of demand
  (energy cost + lost GPU time, Track D's D2 definition), and the lowest-cost size.
"""
import json, math, os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "Track D"))   # trackd_model lives in Track D/
import trackd_model as tm

BASE = copy.deepcopy(tm.CAMPUS)
HALL_FAC = BASE["facility_mw"] / 8          # 29.66 MW facility per hall (A1.9; was 31.25)
HALL_IT = BASE["it_mw"] / 8

# G2 minimum grid-forming inverter (MW), Track G/G2_size_ladders.md section 2
G2_INV = {
    # A1.9 re-run, 15 Oct 2026 (was 200/250/275/300/300, then 225/250/275/325/325 at the
    # withdrawn 62.1 MW checkpoint; Natrium was 225/200/200/175/175)
    "BWRX-300": {6: 200, 7: 250, 8: 275, 9: 300, 10: 350},
    "Natrium":  {7: 225, 8: 225, 9: 200, 10: 200, 11: 175},
    "NuScale":  {6: 50, 7: 50, 8: 50, 9: 50, 10: 50},
}

# FP (17 Oct 2026): the minima of record live in g5_minima.json (written by
# fp_ladders.py); it overrides the table above wherever it has a point, exactly
# as g5_gfm.G2_MIN does, so the economics, the sweep and the dashboard agree.
_FP_NAMES = {"make_bwrx300": "BWRX-300", "make_natrium": "Natrium", "make_nuscale_set1": "NuScale"}
_g5m = os.path.join(HERE, "g5_minima.json")
if os.path.isfile(_g5m):
    for _k, _v in json.load(open(_g5m)).items():
        _r, _h = _k.split("|")
        if _r in _FP_NAMES and int(_h) in G2_INV[_FP_NAMES[_r]] and _v is not None:
            G2_INV[_FP_NAMES[_r]][int(_h)] = _v
C_RATE_H = 2.0          # 0.5 C commodity floor (C3) -- governed every G2 point
REGIONS_A = ("ERCOT", "PJM")


def set_campus(halls, inverter_mw, flywheel_mw):
    K = halls / 8.0
    tm.CAMPUS.update(BASE)
    tm.CAMPUS.update(
        facility_mw=BASE["facility_mw"] * K, it_mw=BASE["it_mw"] * K,
        racks=BASE["racks"] * K, gpus=BASE["gpus"] * K, halls=halls,
        pcs_mw=float(inverter_mw), flywheel_mw=float(flywheel_mw),
        shed_mw=BASE["shed_mw"] * K)
    return K


def with_storage(x, K, bess_mwh):
    x = dict(x)
    x["bess_mwh"] = bess_mwh
    x["sscb_count"] = x["sscb_count"] * K       # devices scale with the MW shed
    return x


def annual_capped(x, d, arch, region):
    """trackd_model.annual, plus correction 2 (reactor energy capped at MWe)."""
    A, mwh_r, mwh_c = tm.annual(x, d, arch if arch == "A" else "island", region)
    rx = tm.REACTORS[d]
    load = tm.CAMPUS["facility_mw"] * x["load_factor"]
    over = max(0.0, load - rx["mwe"])
    if over > 0:
        fuel = x["fuel_HALEU"] if rx["fuel"] == "HALEU" else x["fuel_LEU"]
        cut = over * (8760 - rx["islanded_dark_h"])
        A["reactor_vom_fuel"] -= cut * (x["vom_reactor"] + fuel)
        if arch == "A":
            A["import_energy"] = A.get("import_energy", 0.0) + cut * x[f"energy_{region}"]
    return A, mwh_c, over


def lost_gpu_g(x, d, arch, region):
    """trackd_model.lost_gpu, plus correction 1 (whole halls) and the above-rating
    unserved energy in B."""
    lg = tm.lost_gpu(x, d, "A" if arch == "A" else "island", region, include_partial=False)
    rx = tm.REACTORS[d]
    load = tm.CAMPUS["facility_mw"] * x["load_factor"]
    per_hall_gpu = tm.CAMPUS["gpus"] / tm.CAMPUS["halls"]
    extra = 0.0
    if arch == "B":
        short = tm.partial_short(rx, load)
        if short > 0:
            halls_shed = math.ceil(short / HALL_FAC - 1e-9)
            extra += rx["partial_h"] * halls_shed * per_hall_gpu * x["gpu_hour"]
        over = max(0.0, load - rx["mwe"])
        if over > 0:   # islanded: nothing carries the excess, shed whole halls all year
            extra += (8760 - rx["islanded_dark_h"]) * math.ceil(over / HALL_FAC - 1e-9) \
                     * per_hall_gpu * x["gpu_hour"]
    return lg["total"] + extra


def evaluate(d, halls, inverter, bess_mwh, flywheel=0.0):
    K = set_campus(halls, inverter, flywheel)
    out = dict(reactor=d, halls=halls, campus_mw=round(tm.CAMPUS["facility_mw"], 2),
               fraction=round(tm.CAMPUS["facility_mw"] / tm.REACTORS[d]["mwe"], 3),
               inverter_mw=inverter, bess_mwh=bess_mwh, flywheel_mw=flywheel)

    def cap_total(x, region):
        return sum(tm.capex(with_storage(x, K, bess_mwh), d, "A", region).values())

    def cap_storage(x):
        L = tm.capex(with_storage(x, K, bess_mwh), d, "A", "ERCOT")
        return L["bess_pcs"] + L["bess_energy"] + L["flywheel"] + L["fast_shed"]

    def cap_B(x):
        L = tm.capex(with_storage(x, K, bess_mwh), d, "A", "ERCOT")
        return sum(v for k, v in L.items() if k != "grid_tie")

    def allin(x, arch, region):
        xx = with_storage(x, K, bess_mwh)
        A, mwh_c, _ = annual_capped(xx, d, arch, region)
        return (sum(A.values()) + lost_gpu_g(xx, d, arch, region)) / mwh_c

    def energy_only(x, arch, region):
        xx = with_storage(x, K, bess_mwh)
        A, mwh_c, _ = annual_capped(xx, d, arch, region)
        return sum(A.values()) / mwh_c

    out["capex_A_ERCOT"] = tm.ranged(lambda x: cap_total(x, "ERCOT"))
    out["capex_B"] = tm.ranged(cap_B)
    out["capex_storage"] = tm.ranged(cap_storage)
    out["capex_per_mw_it_A_ERCOT_mid"] = out["capex_A_ERCOT"]["mid"] / tm.CAMPUS["it_mw"]
    out["capex_per_gpu_A_ERCOT_mid"] = out["capex_A_ERCOT"]["mid"] / tm.CAMPUS["gpus"]
    for arch, region in (("A", "ERCOT"), ("A", "PJM"), ("B", "ERCOT")):
        tag = f"{arch}_{region}" if arch == "A" else "B"
        out[f"allin_{tag}"] = tm.ranged(lambda x, a=arch, r=region: allin(x, a, r))
        out[f"energy_{tag}"] = tm.ranged(lambda x, a=arch, r=region: energy_only(x, a, r))
    tm.CAMPUS.update(BASE)
    return out


def main():
    res = dict(note=__doc__, points=[], anchor={})
    # ANCHOR: the record configuration at 8 halls must reproduce Track D's D2 all-in
    # (NuScale, A, ERCOT, energy only, mid 265 $/MWh; 275 MW + 42.5 MW flywheel,
    # bess_mwh over its 200-750 range). Run through trackd_model directly.
    tm.CAMPUS.update(BASE)
    def rec(x):
        A, _, mwh = tm.annual(x, "NuScale", "A", "ERCOT")
        return sum(A.values()) / mwh
    res["anchor"]["trackd_record_energy_NuScale_A_ERCOT"] = tm.ranged(rec)
    # and the same configuration through THIS wrapper (must agree exactly)
    mid = tm.point("mid")
    set_campus(8, 275, 42.5)
    xx = dict(mid)       # keep bess_mwh at its range mid
    A, mwh_c, _ = annual_capped(xx, "NuScale", "A", "ERCOT")
    res["anchor"]["wrapper_record_energy_mid"] = sum(A.values()) / mwh_c
    tm.CAMPUS.update(BASE)

    for d, ladder in G2_INV.items():
        for halls, inv in ladder.items():
            res["points"].append(evaluate(d, halls, inv, C_RATE_H * inv))
            print(d, halls, "done", flush=True)
    # the record storage at 8 halls, for the saving G2 makes possible
    res["record_storage_8h"] = {d: evaluate(d, 8, 275, 475.0, 42.5) for d in G2_INV}
    json.dump(res, open(os.path.join(HERE, "g4_results.json"), "w"), indent=1, default=float)
    return res


if __name__ == "__main__":
    main()
