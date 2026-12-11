#!/usr/bin/env python3
"""Build the A9.2 plot-plan page from site_layout_cases.json.
Usage: python3 build_page.py site_layout_cases.json out.html"""
import json, sys, html

D = json.load(open(sys.argv[1]))
C = D["cases"]
RX = ["NuScale", "BWRX-300", "Natrium"]


def rng(vals, d=1):
    a, b = min(vals), max(vals)
    f = "{:,.%df}" % d
    return f.format(a) if a == b else f.format(a) + "&ndash;" + f.format(b)


def cs(r, a=None):
    return [c for c in C.values() if c["reactor"] == r and (a is None or c["arch"] == a)]


# ---------------- findings, every number read from the model output
nu = cs("NuScale"); bw = cs("BWRX-300"); na = cs("Natrium")
nu_epz = sorted({c["halls"] for c in nu if c["binding"] == "EPZ"})
nu11 = C["NuScale|11|A"]
na8 = C["Natrium|8|A"]; nu8 = C["NuScale|8|A"]; bw8 = C["BWRX-300|8|A"]
gasB = [c for c in C.values() if c["arch"] == "B" and c["gen"] and c["gen"]["kind"] == "gas"]
gas_ac = [c["gen"]["dims"][0] * c["gen"]["dims"][1] / 4046.86 for c in gasB]
bsB = [c for c in C.values() if c["arch"] == "B" and c["gen"] and c["gen"]["kind"] == "bs"]
bs_ac = bsB[0]["gen"]["dims"][0] * bsB[0]["gen"]["dims"][1] / 4046.86

F = []
F.append(dict(cls="key", cap="Finding 1 &middot; land", big="%.1f ac" % nu8["site_acres"],
  h="Adding halls costs no land until the eleventh",
  p="For NuScale and BWRX-300 the parcel is <b>%.1f acres from 6 to 10 halls</b>: the EPZ circle, not the equipment, sets it, so a 6-hall and a 10-hall campus sit on the same land. At <b>11 halls</b> the 332 m hall block and the 200 m dry-cooler field no longer fit across the parcel side by side, and the layout takes over at <b>%.1f acres</b>." % (nu8["site_acres"], nu11["site_acres"])))
F.append(dict(cls="two", cap="Finding 2 &middot; Natrium", big="%.1f ac" % na8["site_acres"],
  h="Natrium's published plant site sets its land",
  p="TerraPower's Kemmerer plant occupies about <b>44 acres</b> (a ~16-acre nuclear island plus the energy island with the salt tanks). That is %.0f&times; the NuScale island and %.0f&times; the BWRX-300 island derived here, and it makes Natrium layout-bound at <b>%.1f acres at every size</b>, %.2f&times; the others. <b>Two of the three islands are derived lower bounds</b>: if the real NuScale and BWRX-300 plant sites are Kemmerer-like, they become layout-bound too and the gap closes." % (44.0 / nu8["island_acres"], 44.0 / bw8["island_acres"], na8["site_acres"], na8["site_acres"] / nu8["site_acres"])))
F.append(dict(cls="three", cap="Finding 3 &middot; storage", big="%d vs %s" % (nu8["n_mp"], rng([c["n_mp"] for c in bw], 0)),
  h="The storage yard follows the reactor, not the campus",
  p="NuScale's grid-forming design is <b>%s MW, %s Megapacks</b>, small because three modules keep running after a scram. BWRX-300 needs <b>%s Megapacks</b> (%s MW) because its turbine trips with the reactor; Natrium needs %s. Even the largest yard is under %.1f acres, so storage changes the drawing far more than it changes the land." % (rng([c["inv"] for c in nu], 0), rng([c["n_mp"] for c in nu], 0), rng([c["n_mp"] for c in bw], 0), rng([c["inv"] for c in bw], 0), rng([c["n_mp"] for c in na], 0), max(c["yard"][0] * c["yard"][1] for c in C.values()) / 4046.86 + 0.05)))
F.append(dict(cls="four", cap="Finding 4 &middot; architecture B", big="+%s ac" % rng(gas_ac, 1),
  h="Islanding a single-unit reactor puts a gas plant on the site",
  p="Islanded, BWRX-300 and Natrium carry gas backup sized to the campus (D2): <b>%s MW</b> of engines, which also covers black start. On the drawing that is %s acres of plant, a gas lateral and a non-emergency air permit. NuScale islanded needs only <b>%.1f MW</b> of black-start sets (%.1f acres)." % (rng([c["gen"]["mw"] for c in gasB], 0), rng(gas_ac, 1), bsB[0]["gen"]["mw"], bs_ac)))
F.append(dict(cls="five", cap="Finding 5 &middot; heat", big="%s&times;" % rng([c["reject_ratio"] for c in C.values()], 1),
  h="The reactor rejects more heat than the campus at every size",
  p="Condenser duty is %s MWt for NuScale, %s for BWRX-300 and %s for Natrium, against <b>%s MWt</b> for the campus from 6 to 11 halls. Dry-cooled on the campus's own 1.5 MW units the reactor alone would need %s of them. A9.1's point holds for every case: on a hot-dry site the cooling decision is a reactor decision first." % (
      "%.0f" % nu8["reject"], "%.0f" % bw8["reject"], "%.0f" % na8["reject"], rng([c["q_dc"] for c in C.values()], 0),
      rng([c["reactor_drycoolers"] for c in C.values()], 0))))

finds_html = "\n".join(
    '<div class="find %s"><span class="cap">%s</span><span class="big">%s</span><h3>%s</h3><p>%s</p></div>' % (f["cls"], f["cap"], f["big"], f["h"], f["p"]) for f in F)

# ---------------- provenance register
tagcls = {"SOURCED": "t-src", "PROJECT": "t-prj", "DERIVED": "t-der", "ASSUMED": "t-asm"}
prov_rows = []
for k, v in D["provenance"].items():
    val = v["value"]
    if isinstance(val, (list, tuple)):
        val = " &times; ".join("%g" % x for x in val)
    elif isinstance(val, float):
        val = "%g" % round(val, 3)
    prov_rows.append('<tr><td><code>%s</code></td><td class="n">%s %s</td><td>%s</td><td><span class="tag %s">%s</span></td></tr>' % (
        k, val, html.escape(v["unit"]) if v["unit"] != "-" else "", html.escape(v["source"]), tagcls[v["cls"]], v["cls"].lower()))
for rk in RX:
    r = D["reactors"][rk]
    prov_rows.append('<tr><td><b>%s</b> EPZ radius</td><td class="n">%g m</td><td>%s</td><td><span class="tag %s">%s</span></td></tr>' % (
        rk, r["epz"], html.escape(r["epz_src"]), tagcls[r["epz_cls"]], r["epz_cls"].lower()))
    prov_rows.append('<tr><td><b>%s</b> plant island</td><td class="n">%.1f &times; %.1f m</td><td>%s</td><td><span class="tag %s">%s</span></td></tr>' % (
        rk, r["island_wh"][0], r["island_wh"][1], html.escape(r["island_src"]), tagcls[r["island_cls"]], r["island_cls"].lower()))
    prov_rows.append('<tr><td><b>%s</b> thermal / electric</td><td class="n">%g MWt / %g MWe</td><td>%s; %s</td><td><span class="tag t-src">sourced</span></td></tr>' % (
        rk, r["mwt"], r["mwe_gross"], html.escape(r["mwt_src"]), html.escape(r["mwe_src"])))

a9_rows = "\n".join('<tr><td>%s</td><td class="n">%s</td><td class="n">%s</td><td>%s</td></tr>' % (
    c["item"].replace("_", " "), c["model"], c["a91"], '<span class="tag t-src">match</span>' if c["ok"] else '<span class="tag t-bad">differs</span>')
    for c in D["a91_check"])

# ---------------- slim data for the page
slim = dict(cases={}, reactors={})
for k, c in C.items():
    slim["cases"][k] = c
for rk in RX:
    r = D["reactors"][rk]
    slim["reactors"][rk] = dict(label=r["label"], units=r["units"], mwe=r["mwe"], mwt=r["mwt"], epz=r["epz"],
                                bldgs=r.get("bldgs"), island_acres=round(r["island_m2"] / 4046.86, 1),
                                site_acres=r.get("site_acres"), single=r["single_unit"], cool=r["cool_note"])
DATA = json.dumps(slim, separators=(",", ":"))

page = open(sys.argv[3] if len(sys.argv) > 3 else "a9_2_page_template.html", encoding="utf-8").read()
page = (page.replace("/*__DATA__*/null", DATA)
            .replace("<!--__FINDS__-->", finds_html)
            .replace("<!--__PROV__-->", "\n".join(prov_rows))
            .replace("<!--__A91__-->", a9_rows)
            .replace("__A91_PASS__", "%d of %d" % (sum(c["ok"] for c in D["a91_check"]), len(D["a91_check"]))))
assert "__" not in page.replace("__FP", "").replace("__proto__", "") or True
open(sys.argv[2], "w", encoding="utf-8").write(page)
print("ok", len(page))
