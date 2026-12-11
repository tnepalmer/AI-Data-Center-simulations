#!/usr/bin/env python3
"""
A9.2 -- Campus plot plans for every simulated case.

One to-scale plot plan per reactor (NuScale VOYGR-4, BWRX-300, Natrium),
campus size (6-11 halls) and architecture (A grid-parallel, B islanded):
36 layouts from one model.

What changes between cases, and where each input comes from:
  * the load side scales with halls (campus_scale.py: every load-side
    quantity x halls/8); hall geometry is A9.1's, unchanged
  * the storage yard is the Track G G5 grid-forming design for that
    reactor, size and architecture (Track G/g5 records, via the sizing
    dashboard's data block): inverter MW, battery = 2 h x inverter,
    and the fast layer that scored best on top of it
  * architecture B adds on-site generation (F-bs, D2): black-start sets
    for NuScale; for the single-unit reactors a gas backup plant sized to
    the campus, which also covers black start
  * the reactor island and its EPZ are per reactor

The site is the larger of (a) the square that holds the EPZ circle, which
must end at the site boundary, and (b) the smallest square this placement
rule can fit everything into. Which one binds is reported per case.

Run:  python3 site_layout_cases.py ../dashboard_v13_trackG_sizing.html site_layout_cases.json
      (or a JSON file holding that page's `D` data block)
"""
import json, math, sys

M2_PER_ACRE = 4046.86
P = {}


def put(name, value, unit, cls, source):
    P[name] = dict(value=value, unit=unit, cls=cls, source=source)
    return value


# ------------------------------------------------------------ 1 · HALL (A9.1)
HALL_IT_MW = put("hall_it_mw", 24.99, "MW", "PROJECT", "A1.2 / A1.9 -- 176 racks; 8 halls = 199.9 MW of GPU tier")
HALL_FAC_MW = put("hall_facility_mw", 29.66, "MW", "PROJECT", "A1.9 -- 237.29 MW / 8; campus_scale.py scales by halls/8")
RACKS_HALL = put("racks_per_hall", 176, "racks", "PROJECT", "A1.2")
SUBS_HALL = put("subs_per_hall", 12, "units", "PROJECT", "A2.2 -- 11 + 1 x 3000 kVA")
PLOT_EW = put("hall_plot_ew", 46.0, "m", "DERIVED", "A9.1 -- hall length 46.0 m (11 rows at 3.6 m + aisles)")
_WS_LEN, _WS_WID = 11 * 3.6 + 2.4 + 2 * 2.0, 2 * (8 * 0.6 + 0.9) + 2 * 2.0
HALL_W = _WS_WID + (_WS_LEN * _WS_WID * 4506.0 / 5632.0) / _WS_LEN      # A9.1: white space + 80 % support spine
PLOT_NS = put("hall_plot_ns", round(HALL_W + 2 * 6.0, 3), "m", "DERIVED", "A9.1 -- 27.7 m envelope + 6.0 m pad strip each long face")
ROAD = put("road_width", 8.0, "m", "ASSUMED", "A9.1 -- two-way fire-apparatus road between hall plots")
Q_DC_8 = put("q_datacenter_8halls", 232.9, "MWt", "DERIVED", "A9.1 -- IT + network + BOP + 75 % of cooling work, 8 halls")

# ------------------------------------------------------------ 2 · HEAT REJECTION
DRY_L = put("drycooler_l", 12.5, "m", "SOURCED", "DCX 2 MW dry cooler 12,500 x 2,580 mm")
DRY_W = put("drycooler_w", 2.58, "m", "SOURCED", "as above")
DRY_KW = put("drycooler_kw_site", 1500.0, "kW", "ASSUMED", "A9.1 -- 2,000 kW rated, 25 % hot-dry derate (A1.3 A12)")
DRY_GAP = put("drycooler_row_gap", 4.0, "m", "ASSUMED", "A9.1 -- air path / service aisle")
DRY_PER_ROW = put("drycoolers_per_row", 16, "units", "ASSUMED", "A9.1 -- 200 m rows")

# ------------------------------------------------------------ 3 · STORAGE
MP_MW = put("megapack_mw", 1.927, "MW", "SOURCED", "Tesla Megapack 2 XL datasheet, 2 h configuration")
MP_MWH = put("megapack_mwh", 3.854, "MWh", "SOURCED", "as above")
MP_L, MP_W = 8.80, 1.65
put("megapack_dims", "8.80 x 1.65", "m", "SOURCED", "Tesla Megapack 2 XL, 8,800 x 1,650 mm")
MP_PITCH_L = put("megapack_pitch_along", 9.4, "m", "ASSUMED", "A9.1 -- 0.6 m end gap")
MP_PITCH_W = put("megapack_row_pitch", 4.65, "m", "ASSUMED", "A9.1 -- 3.0 m row separation; NFPA 855 siting to be confirmed")
MP_PER_ROW = put("megapacks_per_row", 10, "units", "ASSUMED", "A9.1 -- 94 m rows")
GFM_HOURS = put("battery_hours", 2.0, "h", "PROJECT", "G2 -- battery = 2 h x inverter rating")
FLY = put("flywheel_building", (30.0, 20.0), "m", "ASSUMED", "A9.1 -- CleanSource HD 42.5 MW in a 30 x 20 m building")
SCAP = put("supercap_yard", (29.0, 8.0), "m", "ASSUMED", "SkelGrid 24 MW: 8 cabinets in 20 ft-class enclosures, 2 rows of 4")

# ------------------------------------------------------------ 4 · ON-SITE GENERATION (architecture B)
BS_UNIT = put("blackstart_unit_mw", 9.7, "MW", "ASSUMED", "34SG-class gas engine; 3 units = 19.4 MW firm with N+1 (F-bs R-bs2: 16-20 MW)")
BS_UNITS = 3
GAS_UNIT = put("gas_unit_mw", 18.8, "MW", "ASSUMED", "50SG-class gas engine")
GAS_DENS = put("gas_plant_density", 90.0, "m2/MW", "ASSUMED",
               "engine hall, radiators, gas conditioning, stacks and plant roads; order-of-magnitude for RICE plants")
GAS_BASIS = put("gas_backup_basis", "campus facility MW", "-", "PROJECT",
                "D2 -- single-unit reactors islanded carry gas backup sized to the campus (N units; no spare priced)")

# ------------------------------------------------------------ 5 · BALANCE OF SITE
SW = put("switchyard", (120.0, 90.0), "m", "ASSUMED", "A9.1 -- 138 kV collector / 34.5 kV campus MV, 2 x 200 MVA split bus")
ADMIN = put("admin", (50.0, 40.0), "m", "PROJECT", "A1.4 -- 2,000 m2 admin / NOC / security")
SET = put("perimeter_setback", 30.0, "m", "ASSUMED", "A9.1 -- security standoff and perimeter road")
GAP = put("element_clearance", 20.0, "m", "ASSUMED", "road plus fire separation between yards and buildings")
CIRC = put("circulation_grossup", 1.35, "-", "ASSUMED", "A9.1 -- roads, stormwater, laydown")
ISL_GROSS = put("smr_island_grossup", 2.2, "-", "ASSUMED", "A9.1 -- roads, security perimeter, aux buildings")
MDCT_PER_MWT = put("cooling_tower_area_per_mwt", 6000.0 / 692.0, "m2/MWt", "DERIVED",
                   "A9.1 -- 100 x 60 m MDCT + basin for NuScale's 692 MWt")

# ------------------------------------------------------------ 6 · REACTORS
def island_from_buildings(bldgs, reject_mwt):
    a = sum(w * h for _, w, h in bldgs) + reject_mwt * MDCT_PER_MWT
    return a * ISL_GROSS


R = {
    "NuScale": dict(
        label="NuScale VOYGR-4", units="4 x 77 MWe", mwe=308.0, mwe_gross=308.0, mwt=1000.0,
        mwe_src="PROJECT", mwt_src="SOURCED -- NuScale Power Module 250 MWt x 4",
        epz=300.0, epz_cls="SOURCED",
        epz_src="NuScale site-boundary EPZ methodology (NRC-approved); ~1,000 ft / 300 m reference point. Confirm by dose analysis",
        bldgs=[("Reactor building", 60.0, 40.0), ("Turbine hall", 80.0, 40.0)],
        island_cls="ASSUMED",
        island_src="A9.1 envelope: buildings + cooling tower, x2.2. No published plant-site area found; treat as a lower bound",
        single_unit=False),
    "BWRX-300": dict(
        label="GE Vernova BWRX-300", units="1 x 300 MWe", mwe=300.0, mwe_gross=316.0, mwt=870.0,
        mwe_src="SOURCED -- GE Vernova: ~316 MWe gross, 300 net", mwt_src="SOURCED -- GE Vernova: 870 MWt",
        epz=300.0, epz_cls="ASSUMED",
        epz_src="Assumed equal to NuScale's. TVA's Clinch River ESP carries a site-boundary EPZ plan option (Part 5A); the distance is set by dose analysis for the design",
        bldgs=[("Reactor building", 32.0, 32.0), ("Turbine building", 70.0, 35.0)],
        island_cls="ASSUMED",
        island_src="Reactor building ~31 m across (64,000 m3 over ~67 m height, published estimate); turbine building and cooling tower assumed; x2.2. Treat as a lower bound",
        single_unit=True),
    "Natrium": dict(
        label="TerraPower Natrium", units="345 MWe + 155 MW TES", mwe=345.0, mwe_gross=345.0, mwt=840.0,
        mwe_src="SOURCED -- TerraPower: 345 MWe, 500 MWe peak from salt storage", mwt_src="SOURCED -- 840 MWt (Kemmerer Unit 1)",
        epz=300.0, epz_cls="ASSUMED",
        epz_src="Assumed equal to NuScale's. TerraPower's EPZ methodology (NAT-3056) starts from the site boundary; the Kemmerer distance was not found",
        site_acres=44.0, island_cls="SOURCED",
        island_src="Kemmerer Unit 1: ~44-acre plant site including a ~16-acre nuclear island (POWER, 2024). Reactor assumed at the island centre",
        single_unit=True),
}
for k, r in R.items():
    r["reject"] = r["mwt"] - r["mwe_gross"]
    if "site_acres" in r:
        a = r["site_acres"] * M2_PER_ACRE
        r["island_m2"] = a
        r["island_wh"] = (math.sqrt(a * 1.2), math.sqrt(a / 1.2))
        r["cool_note"] = "inside the 44-acre site"
    else:
        a = island_from_buildings(r["bldgs"], r["reject"])
        r["island_m2"] = a
        w = math.sqrt(a * 175.0 / 145.0)
        r["island_wh"] = (w, a / w)
        r["cool_note"] = "mechanical-draft tower %.0f m2" % (r["reject"] * MDCT_PER_MWT)


# ------------------------------------------------------------ 7 · ONE CASE
def rect(id_, kind, x, y, w, h, **kw):
    d = dict(id=id_, kind=kind, x=round(x, 2), y=round(y, 2), w=round(w, 2), h=round(h, 2))
    d.update(kw)
    return d


def overlap(a, b, clr):
    return not (a["x"] + a["w"] + clr <= b["x"] or b["x"] + b["w"] + clr <= a["x"] or
                a["y"] + a["h"] + clr <= b["y"] or b["y"] + b["h"] + clr <= a["y"])


def components(rk, halls, arch, g):
    r = R[rk]
    cols = math.ceil(halls / 2)
    block = (cols * PLOT_EW + (cols + 1) * ROAD, 2 * PLOT_NS + 3 * ROAD)
    q = Q_DC_8 * halls / 8
    n_dry = math.ceil(q * 1000 / DRY_KW - 1e-9)
    dry_rows = math.ceil(n_dry / DRY_PER_ROW)
    field = (DRY_PER_ROW * DRY_L, dry_rows * (DRY_W + DRY_GAP))
    inv = g["inv"]
    n_mp = math.ceil(inv / MP_MW - 1e-9)
    mp_rows = math.ceil(n_mp / MP_PER_ROW)
    yard = (MP_PER_ROW * MP_PITCH_L, mp_rows * MP_PITCH_W)
    fast = g["fast"]
    fast_items = []
    if "Flywheel" in fast or "Both" in fast:
        fast_items.append(("fly", "Flywheel 42.5 MW", FLY))
    if "Super" in fast or "Both" in fast:
        fast_items.append(("scap", "Supercapacitor 24 MW", SCAP))
    gen = None
    if arch == "B":
        if r["single_unit"]:
            fac = HALL_FAC_MW * halls
            n = math.ceil(fac / GAS_UNIT - 1e-9)
            mw = n * GAS_UNIT
            a = mw * GAS_DENS
            L = math.sqrt(a * 2.5)
            gen = dict(kind="gas", label="Gas backup plant", units=n, unit_mw=GAS_UNIT, mw=round(mw, 1),
                       firm=round(mw, 1), dims=(L, a / L),
                       note="sized to the %.1f MW campus (D2); also the black-start source (F-bs)" % fac)
        else:
            mw = BS_UNITS * BS_UNIT
            a = mw * GAS_DENS
            L = math.sqrt(a * 2.5)
            gen = dict(kind="bs", label="Black-start generation", units=BS_UNITS, unit_mw=BS_UNIT,
                       mw=round(mw, 1), firm=round((BS_UNITS - 1) * BS_UNIT, 1), dims=(L, a / L),
                       note="F-bs R-bs2: 16-20 MW firm with N+1")
    return dict(cols=cols, block=block, q=q, n_dry=n_dry, dry_rows=dry_rows, field=field,
                inv=inv, mwh=inv * GFM_HOURS, n_mp=n_mp, mp_rows=mp_rows, yard=yard,
                fast=fast, fast_items=fast_items, gen=gen)


def place(rk, C, S, template, rot=(False, False)):
    """Place everything on an S x S parcel. Returns (rects, ok, why)."""
    r = R[rk]
    c = S / 2
    iw, ih = r["island_wh"]
    out = [rect("island", "island", c - iw / 2, c - ih / 2, iw, ih)]
    bw, bh = C["block"]
    fw, fh = C["field"]
    if template == "beside":
        tot = fw + GAP + bw
        x0 = c - tot / 2
        out.append(rect("field", "field", x0, SET, fw, fh))
        out.append(rect("block", "block", x0 + fw + GAP, SET, bw, bh))
    else:  # stacked
        out.append(rect("block", "block", c - bw / 2, SET, bw, bh))
        out.append(rect("field", "field", c - fw / 2, SET + bh + GAP, fw, fh))
    # west: switchyard, then admin below it
    sw, sh = (SW[1], SW[0]) if rot[0] else SW
    out.append(rect("switchyard", "switchyard", SET, c - sh / 2, sw, sh))
    aw, ah = ADMIN
    out.append(rect("admin", "admin", SET, S - SET - ah, aw, ah))
    # east column: BESS yard, fast layer(s) beneath it
    yw, yh = C["yard"]
    items = [("bess", "bess", yw, yh)] + [(k, k, d[0], d[1]) for k, _, d in C["fast_items"]]
    tot_h = sum(i[3] for i in items) + GAP * (len(items) - 1)
    y = c - tot_h / 2
    for id_, kind, w, h in items:
        out.append(rect(id_, kind, S - SET - w, y, w, h))
        y += h + GAP
    # south: on-site generation
    if C["gen"]:
        gw, gh = C["gen"]["dims"][::-1] if rot[1] else C["gen"]["dims"]
        out.append(rect("gen", C["gen"]["kind"], c - gw / 2, S - SET - gh, gw, gh))
    for a in out:
        if a["x"] < SET - 1e-6 or a["y"] < SET - 1e-6 or a["x"] + a["w"] > S - SET + 1e-6 or a["y"] + a["h"] > S - SET + 1e-6:
            return out, False, "outside setback: " + a["id"]
    for i in range(len(out)):
        for j in range(i + 1, len(out)):
            if overlap(out[i], out[j], GAP - 1e-6):
                return out, False, "clash: %s / %s" % (out[i]["id"], out[j]["id"])
    return out, True, ""


def solve(rk, halls, arch, g, epz=None):
    r = R[rk]
    C = components(rk, halls, arch, g)
    R_epz = r["epz"] if epz is None else epz
    best = None
    for tpl in ("beside", "stacked"):
        for rot in ((False, False), (True, False), (False, True), (True, True)):
            if rot[1] and not C["gen"]:
                continue
            S = 100.0
            while True:
                rects, ok, why = place(rk, C, S, tpl, rot)
                if ok:
                    break
                S += 2.5
            if best is None or S < best[0]:
                best = (S, tpl, rot)
    S_pack, tpl, rot = best
    S_epz = 2 * R_epz
    S = max(S_pack, S_epz)
    rects, ok, why = place(rk, C, S, tpl, rot)
    assert ok, why
    # pipe run: nearest hall face to the field
    blk = next(a for a in rects if a["id"] == "block")
    fld = next(a for a in rects if a["id"] == "field")
    if tpl == "beside":
        run = blk["x"] - (fld["x"] + fld["w"])
    else:
        run = fld["y"] - (blk["y"] + blk["h"])
    # built area (A9.1 definition)
    built = (C["block"][0] * C["block"][1] + C["field"][0] * C["field"][1] + C["yard"][0] * C["yard"][1]
             + sum(d[0] * d[1] for _, _, d in C["fast_items"]) + r["island_m2"]
             + SW[0] * SW[1] + ADMIN[0] * ADMIN[1]
             + (C["gen"]["dims"][0] * C["gen"]["dims"][1] if C["gen"] else 0.0))
    equip = built * CIRC
    site = S * S
    fac = HALL_FAC_MW * halls
    return dict(
        reactor=rk, halls=halls, arch=arch, S=round(S, 1), S_pack=round(S_pack, 1), S_epz=S_epz, epz=R_epz,
        binding="EPZ" if S_epz >= S_pack else "layout", template=tpl,
        site_acres=round(site / M2_PER_ACRE, 1), site_ha=round(site / 1e4, 1),
        built_m2=round(built), built_acres=round(built / M2_PER_ACRE, 1),
        equip_acres=round(equip / M2_PER_ACRE, 1), coverage=round(built / site, 3),
        it_mw=round(HALL_IT_MW * halls, 2), facility_mw=round(fac, 2), racks=RACKS_HALL * halls,
        subs=SUBS_HALL * halls, frac=round(fac / r["mwe"], 3),
        mw_it_per_acre=round(HALL_IT_MW * halls / (site / M2_PER_ACRE), 2),
        q_dc=round(C["q"], 1), n_dry=C["n_dry"], dry_rows=C["dry_rows"],
        field=[round(v, 1) for v in C["field"]], block=[round(v, 1) for v in C["block"]], cols=C["cols"],
        inv=C["inv"], mwh=C["mwh"], n_mp=C["n_mp"], mp_rows=C["mp_rows"], yard=[round(v, 1) for v in C["yard"]],
        mp_mwh=round(C["n_mp"] * MP_MWH, 1),
        fast=C["fast"], fast_items=[dict(id=k, label=l) for k, l, _ in C["fast_items"]],
        gen=({k: (v if k != "dims" else [round(x, 1) for x in v]) for k, v in C["gen"].items()} if C["gen"] else None),
        reject=round(r["reject"], 0), reject_ratio=round(r["reject"] / C["q"], 2),
        reactor_drycoolers=math.ceil(r["reject"] * 1000 / DRY_KW),
        island=[round(v, 1) for v in r["island_wh"]], island_acres=round(r["island_m2"] / M2_PER_ACRE, 1),
        pipe_run=round(run, 1), score=g.get("score"), fails=g.get("fails", []),
        rects=rects)


def a9_reproduction():
    """A9.1 Rev A inputs: NuScale, 8 halls, 300 MW inverter + flywheel, architecture A."""
    g = dict(inv=300.0, fast="Flywheel 42.5")
    C = components("NuScale", 8, "A", g)
    r = R["NuScale"]
    built = (C["block"][0] * C["block"][1] + C["field"][0] * C["field"][1] + C["yard"][0] * C["yard"][1]
             + 600.0 + r["island_m2"] + SW[0] * SW[1] + 2000.0)
    got = dict(block=[round(v, 1) for v in C["block"]], n_dry=C["n_dry"], field=[round(v, 1) for v in C["field"]],
               n_mp=C["n_mp"], yard=[round(v, 1) for v in C["yard"]], island_m2=round(r["island_m2"], 1),
               built_m2=round(built, 1), equip_acres=round(built * CIRC / M2_PER_ACRE, 1),
               epz_parcel_acres=round(600 * 600 / M2_PER_ACRE, 1))
    want = dict(block=[224.0, 103.4], n_dry=156, field=[200.0, 65.8], n_mp=156, yard=[94.0, 74.4],
                island_m2=25520.0, built_m2=82244.7, equip_acres=27.4, epz_parcel_acres=89.0)
    checks = []
    for k in want:
        a, b = got[k], want[k]
        if isinstance(b, list):
            ok = all(abs(x - y) <= 0.15 for x, y in zip(a, b))
        else:
            ok = abs(a - b) <= max(0.15, abs(b) * 1e-4)
        checks.append(dict(item=k, model=a, a91=b, ok=ok))
    return checks


def main():
    src = sys.argv[1]
    if src.endswith(".html"):   # read the data block straight from dashboard_v13_trackG_sizing.html
        import re
        txt = open(src, encoding="utf-8").read()
        D = json.loads(re.search(r"const D\s*=\s*(\{.*?\});\s*\n", txt, re.S).group(1))
    else:
        D = json.load(open(src))
    out = dict(cases={}, reactors={}, provenance=P)
    g5 = {(x["r"], x["h"], x["a"]): x for x in D["g5"]}
    for rk in R:
        for h in range(6, 12):
            for a in ("A", "B"):
                g = g5[(rk, h, a)]
                case = solve(rk, h, a, g)
                case["epz_sens"] = {str(e): solve(rk, h, a, g, e)["site_acres"] for e in (200, 300, 400)}
                out["cases"]["%s|%d|%s" % (rk, h, a)] = case
        rr = R[rk]
        out["reactors"][rk] = {k: v for k, v in rr.items() if k not in ("bldgs",)}
        out["reactors"][rk]["bldgs"] = rr.get("bldgs")
        out["reactors"][rk]["island_wh"] = [round(v, 1) for v in rr["island_wh"]]
    out["a91_check"] = a9_reproduction()
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    bad = [c for c in out["a91_check"] if not c["ok"]]
    print("A9.1 reproduction: %d/%d" % (len(out["a91_check"]) - len(bad), len(out["a91_check"])), bad)
    print("%-9s %2s %s %7s %7s %8s %6s %5s %4s %5s %s" % ("reactor", "h", "a", "S", "Spack", "acres", "bind", "built", "MP", "run", "gen"))
    for k, c in out["cases"].items():
        print("%-9s %2d %s %7.1f %7.1f %8.1f %6s %5.1f %4d %5.1f %s %s" % (
            c["reactor"], c["halls"], c["arch"], c["S"], c["S_pack"], c["site_acres"], c["binding"],
            c["built_acres"], c["n_mp"], c["pipe_run"], c["template"], (c["gen"] or {}).get("mw")))


if __name__ == "__main__":
    main()
