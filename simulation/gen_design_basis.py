#!/usr/bin/env python3
"""
gen_design_basis.py -- the campus design basis, as a page of its own (26-28 Oct 2026).

    python gen_design_basis.py      ->  dashboard_v13_design_basis.html  (folder root)

What any design built from this study must meet: every decided item, every requirement
the results place on the design, and the stated assumptions it rests on, each with the
decision or study it comes from.  The grid-forming inverter minima are read from the
Track G data (gen_trackG_dash.build_data), so the table cannot drift from the sizing tab.

Embedded as the "Design basis" tab of both final dashboards by build_final_dashboard.py
and build_shareable_dashboard.py.  Self-contained, no scripts from the web.
"""
import html, json, os, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dashboard_v13_design_basis.html")
PHYSICS = "aee83053b6"

# status: dec = decided by the team; req = a result places it on the design;
#         asm = a stated assumption the results rest on; open = waiting on a vendor
SECTIONS = [
  ("Site, scale and architecture", [
    ("Site and market", "Texas, ERCOT interconnection; ERCOT protection rules and grid-tie credit (c = 0.9956)", "R-13, F-11", "dec"),
    ("Campus size", "6&ndash;11 halls of 29.66&nbsp;MW facility peak (24.99&nbsp;MW IT). Reference: 8 halls = 237.29&nbsp;MW, 199.9&nbsp;MW of GPUs, 1,408 racks, 101,376 GPUs. All sizes are kept; none is chosen", "A1.9, G-q4", "dec"),
    ("Architectures", "<b>A</b> grid-parallel behind the meter, import-only tie (no export); <b>B</b> permanently islanded; <b>C</b> island-first until the tie arrives (costed only)", "D-5, Track F", "dec"),
    ("Reactor options", "NuScale VOYGR 4 &times; 77&nbsp;MWe (gross) &middot; GE-Hitachi BWRX-300, 300&nbsp;MWe &middot; TerraPower Natrium 345&nbsp;MWe with a salt tank feeding one 500&nbsp;MWe turbine. Not chosen: results are given for each", "Conclusions 3, 4, 10", "dec"),
  ]),
  ("IT and facility load", [
    ("Rack and pod", "142&nbsp;kW nominal / 155&nbsp;kW peak rack (GB300-class, 72 GPUs); 8-rack pod on a 1.3&nbsp;MW in-row CDU; 176 racks per hall", "A1.1&ndash;A1.2, A1.9", "dec"),
    ("Density limit", "Reopen the pod and CDU arrangement if the rack platform exceeds ~162&nbsp;kW peak: the CDU binds at 95&nbsp;% today, with the busway, rack whip and unit substation within 5&nbsp;% of it", "A3.1, A3.2", "req"),
    ("Network optics", "Standard DSP optics (no linear-drive optics credit)", "A1.4-b", "dec"),
    ("Checkpoint", "Durable off-node checkpoint, 240&nbsp;s; the post-trip emergency checkpoint drops IT from 199.9 to 58.7&nbsp;MW", "A1.5-b, A1.5", "dec"),
    ("UPS", "No UPS and no rack battery in training halls: the GPU power supplies ride through 20&nbsp;ms below 0.50&nbsp;pu or 0.5&nbsp;s below 0.70&nbsp;pu, then the whole GPU load drops out. Priced alternative: rack batteries, $22&ndash;54&nbsp;M at 8 halls", "A2.4-b, R-5, R-14", "dec"),
    ("Load model", "Rectifier (constant-power) GPU load; reactive power Q/P: GPU 0.10, cooling 0.484, network 0.143, balance of plant 0.292, the same in both simulation layers", "FP-12, R-12", "dec"),
  ]),
  ("Electrical system", [
    ("Main substation", "138&nbsp;kV; 2 &times; 200&nbsp;MVA main transformers at 15&nbsp;%Z with on-load tap changers; a step-up transformer per reactor", "A2.3-d, FP-1, FP-14", "dec"),
    ("MV bus", "34.5&nbsp;kV, normally-open split with an interlocked tie: 32.8&nbsp;kA worst-case fault in 40&nbsp;kA gear. Carries no N-1 transformer capacity", "A2.1-a, A2.3-d", "dec"),
    ("Unit substations", "3000&nbsp;kVA, one per two pods, 11 + 1 standby per hall (96 at 8 halls), outdoor pads; halves wound Dyn1 / Dyn11", "A2.2, A8", "dec"),
    ("Low voltage", "480&nbsp;VAC; 2 &times; 2000&nbsp;A busway per unit substation; 250&nbsp;kcmil rack whips; 58.7&nbsp;kA LV fault duty with 4&nbsp;% interrupting margin", "A2.3, A2.4-a, A2.5", "dec"),
  ]),
  ("Protection and control", [
    ("Under-frequency load shedding", "Stage 1: 59.3&nbsp;Hz, 6 cycles, sheds 10&nbsp;% of load. Stage 2: 58.5&nbsp;Hz, sheds a further 15&nbsp;%. Shed in whole-hall blocks", "D0-b, A4-e, A1.2", "dec"),
    ("Post-scram load shed", "Transfer trip off the reactor trip signal, landing in &le;&nbsp;20&nbsp;ms (GOOSE to solid-state row breakers). Each 20&nbsp;ms of delay costs ~140&nbsp;MW of inverter. The device is not yet confirmed by a vendor", "C2.4, D-2-b", "open"),
    ("Fault clearing", "Primary protection at the 34.5&nbsp;kV bus clears in &le;&nbsp;9 cycles; slower clearing operates UFLS when islanded", "FP-7", "req"),
    ("Post-fault overvoltage", "Coordinate generator field forcing and its limiter, an overvoltage element (ANSI&nbsp;59) and the GPU power supplies&rsquo; tolerance: on the rectifier load the GPU bus overshoots 1.06&ndash;1.12&nbsp;pu after 6&ndash;15-cycle faults", "FP-25", "req"),
    ("Frequency restoration", "Secondary frequency restoration on the reactor&rsquo;s speed reference", "A2.9-a", "dec"),
    ("Planned islanding", "Open the tie only at ~0&nbsp;MW and ~0&nbsp;Mvar: the generator supplies the campus&rsquo;s own reactive power first", "R-16a", "req"),
    ("Job launches", "A launch ramp limit (staged job start or rack power smoothing), or storage sized to the step: a +154&nbsp;MW full-campus launch sheds load on every reactor with 150&nbsp;MW of slow storage", "R-3, R-4", "req"),
    ("Restart after an outage", "Staged power-on in blocks of &le;&nbsp;~50&nbsp;MW; passes to 8 halls for every reactor, smaller blocks above", "R-12b, Conclusion 5", "req"),
  ]),
  ("Generation and storage", [
    ("Grid-forming inverter", "At or above the minimum for the reactor and campus size (table below), with a battery of 2&nbsp;h &times; its rating (0.5&nbsp;C), a fast layer and a black-start control mode. It is a single point of failure: one unit out collapses a BWRX-300 island", "Track G, FP-7, FP-23/24", "req"),
    ("Inverter fault ride-through", "A 34.5&nbsp;kV three-phase fault cleared in 6 cycles, islanded, shown by an EMT study on the vendor&rsquo;s converter model; the generic model cannot represent it", "FP-7", "req"),
    ("Fast layer", "Supercapacitor + flywheel together (66.5&nbsp;MW) scored best in 90&nbsp;% of like-for-like comparisons; a supercapacitor alone is the weakest choice", "Conclusion 9, R-9", "req"),
    ("Black start", "Black-start control mode and voltage-ramp energisation on the grid-forming inverter; ~16&ndash;20&nbsp;MW of dedicated black-start generation in architecture B (~$18&ndash;50&nbsp;M for NuScale and Natrium; already counted for BWRX-300)", "F-bs", "req"),
    ("Energy cover for one-machine plants", "BWRX-300, and Natrium&rsquo;s turbine, need backup generation, the tie or accepted curtailment when islanded: a 2&nbsp;h battery cannot carry the island. NuScale above 7 halls needs an N-1 tie or firm service of ~30&ndash;50&nbsp;MW at 8 halls, more above", "Conclusion 4, R-6", "req"),
    ("Reactor generators", "Fast static excitation (with the slow exciter assumed, NuScale&rsquo;s island collapses in voltage after a module trip at 10&ndash;11 halls). Inertia of at least H&nbsp;=&nbsp;6&nbsp;s on the ~85.6&nbsp;MVA module base: NuScale&rsquo;s zero-fail designs rest on it", "R-20, R-17b", "asm"),
  ]),
  ("Power quality", [
    ("Rack power-shelf clause", "Current iTHD &le;&nbsp;5&nbsp;% at &ge;&nbsp;25&nbsp;% load, plus input-capacitance data, in the shelf specification. Compliance with IEEE&nbsp;519 at the point of common coupling turns on this one vendor figure", "A8", "req"),
    ("Harmonic mitigation", "Dyn1 / Dyn11 unit-substation split (halves TDD); grid-forming active damping; a reserved 6&ndash;15&nbsp;MVA MV active-filter position (~$1&ndash;4&nbsp;M); measurement on hall 1. The 480&nbsp;V resonance sits at 1.2&ndash;2.8&nbsp;kHz and is amplified 1.5&ndash;3&times; at the emergency checkpoint", "A8", "req"),
  ]),
  ("Water and siting", [
    ("Campus cooling water", "Adiabatic cooling is the design basis, ~313 acre-ft/yr of firm supply; dry-only is a site option at under 0.5&nbsp;% of the cost of power", "FAIL 2", "dec"),
    ("Reactor condenser", "A wet-cooled condenser uses ~14&times; the campus&rsquo;s water: a siting criterion, not a campus design item", "FAIL 2", "req"),
    ("Land", "The emergency planning zone standoff, not the equipment, sets the site area", "A9", "req"),
  ]),
]

OUTSIDE = [
  "Life safety and nuclear siting: emergency and fire-pump power (NEC&nbsp;700 / 695), the exclusion and protected areas, and hazard separation between the reactor, the battery yard and any gas plant (RG&nbsp;1.91, 1.78) &mdash; for fire-protection and nuclear-siting specialists (R-15).",
  "N-1 of a main transformer or unit substation, and the transfer scheme for the standby unit substation (R-14).",
  "Unplanned islanding: opening the tie with &plusmn;50&ndash;100&nbsp;MW on it, or on a fault (R-16b).",
  "Water rights and a site water balance (Track&nbsp;H).",
  "Short-circuit coordination, arc flash and relay setting sheets (FP-17) and EMT studies on vendor models.",
]

# D-int (28 Oct 2026): Track D's cost basis, with architecture and provenance on every figure.
COST_POLICY = [
    ("Discount rate", "8&nbsp;%, applied as a capital recovery factor per asset life; 6&nbsp;% and 10&nbsp;% run as sensitivities", "D0 decisions"),
    ("Asset lives", "Reactor 60&nbsp;yr (vendor design life, all three) &middot; grid tie 40 &middot; gas backup 30 &middot; flywheel and shed 20 &middot; battery 15", "D0 decisions (7 Oct)"),
    ("No export", "Import-only tie: reactor MW above the campus load earn nothing", "D-5"),
    ("What is priced", "Energy infrastructure and the data-center building; the GPUs and other IT are excluded", "D1"),
    ("Value of lost power", "GPU time lost at the GPU-hour, the low end ($2.25) as the base case", "D-3, D2-d"),
    ("Dollar year", "Mixed 2024&ndash;2026 nominal, not escalated to one year", "D1"),
    ("Ranges", "P10&ndash;P90 of 4,000 Monte Carlo draws, every input independent and uniform across its range", "D2"),
]
COST_INPUTS = [
    ("Reactor, overnight", "NuScale $14,000&ndash;17,000/kWe &middot; BWRX-300 $14,000&ndash;19,000 &middot; Natrium $11,600&ndash;17,400", "assumed / derived", "UAMPS (NRECA 2023); OPG Darlington (POWER 2025); Kemmerer (POWER 2025)"),
    ("Data-center building, excluding IT", "$15&ndash;20&nbsp;M per MW of IT", "sourced (secondary)", "COR Advisors citing Goldman Sachs (2026); Cushman &amp; Wakefield $17.6&nbsp;M inside"),
    ("Grid-forming inverter", "$176&ndash;288/kW PCS + $0&ndash;100/kW grid-forming premium", "sourced / derived", "NREL 2025; PNNL; Modo; Thunder Said Energy"),
    ("Battery DC block", "$175&ndash;241/kWh", "derived", "BNEF via Energy-Storage.news (Dec 2025); NREL 2025"),
    ("Reactor fixed O&amp;M; fuel", "$118&ndash;216/kW-yr; LEU $10.0&ndash;12.1/MWh, HALEU $19&ndash;36/MWh", "sourced / derived", "INL 2024 meta-analysis; Nuclear Innovation Alliance (2023)"),
    ("Firm grid service while the reactor is out", "ERCOT $0&ndash;68.55/kW-yr &middot; PJM $195&ndash;295/kW-yr", "sourced / derived", "PUCT 58484; PJM NITS and capacity auctions"),
    ("Campus load factor", "0.80&ndash;0.95", "assumed", "Track&nbsp;D; the largest single swing on the cost of power"),
]
COMPARATORS = [
    ("ERCOT", "$47&ndash;94", "$88&ndash;144"),
    ("PJM (Dominion)", "$80&ndash;130", "$94&ndash;161"),
]


def cost_rows():
    """Track G's G5 design (minimum inverter + the fast layer that scored best) at every size."""
    d = json.load(open(os.path.join(HERE, "Track G", "g5_econ.json"), encoding="utf-8"))["g5_design"]
    out = {}
    for x in d:
        out[(x["reactor"], x["halls"], x["arch"])] = x
    return out


def cost_card(cr):
    hs = list(range(6, 12))
    def cell(x, key):
        if x is None:
            return "<td>&mdash;</td>"
        lo, mid, hi = x[key]
        z = ' style="background:color-mix(in srgb,var(--good) 16%,transparent)"' if not x["fails"] else ""
        return f'<td class="num"{z}><b>${mid:,.0f}</b><br><span class="small">${lo:,.0f}&ndash;{hi:,.0f}</span></td>'
    body = ""
    for r in ("NuScale", "BWRX-300", "Natrium"):
        for lab, arch, key in (("A &middot; grid-parallel, ERCOT", "A", "allin"), ("A &middot; grid-parallel, PJM", "A", "allin_PJM"),
                               ("B &middot; islanded", "B", "allin")):
            body += f'<tr><td class="item">{r}</td><td class="small">{lab}</td>' + "".join(cell(cr.get((r, h, arch)), key) for h in hs) + "</tr>"
        cap = [cr.get((r, h, "A")) for h in hs]
        body += (f'<tr><td class="item"></td><td class="small">CAPEX, A, ERCOT (mid)</td>'
                 + "".join(f'<td class="num small">${c["capex_mid"]/1e9:,.1f}&nbsp;B</td>' if c else "<td>&mdash;</td>" for c in cap) + "</tr>")
    pol = "".join(f'<tr><td class="item">{a}</td><td>{b}</td><td class="src">{c}</td></tr>' for a, b, c in COST_POLICY)
    inp = "".join(f'<tr><td class="item">{a}</td><td>{b}</td><td class="src">{c}</td><td class="small">{d}</td></tr>' for a, b, c, d in COST_INPUTS)
    cmp_ = "".join(f'<tr><td class="item">{a}</td><td class="num">{b}</td><td class="num">{c}</td></tr>' for a, b, c in COMPARATORS)
    return (
        '<div class="card"><h2>Cost basis (Track&nbsp;D)</h2>'
        '<p class="small" style="margin:0 0 8px">All-in cost of power, $/MWh of campus demand: reactor, storage, grid charges and the value of GPU time lost to outages, with the data-center building in CAPEX but not in the cost of power (Track&nbsp;D&rsquo;s D2 definition). '
        'Each design is the minimum grid-forming inverter for its reactor and size plus the fast layer that scored best for it in the full sweep (Track&nbsp;G, G5). '
        'Bold = mid; below it P10&ndash;P90. <b>Green = the design fails no scenario.</b> Every cell names its architecture and market in its row.</p>'
        '<div class="tablewrap"><table><thead><tr><th>Reactor</th><th>Architecture</th>' + "".join(f"<th>{h} halls</th>" for h in hs) +
        f'</tr></thead><tbody>{body}</tbody></table></div>'
        '<h2 style="margin-top:16px">Against grid supply, $/MWh</h2>'
        '<div class="tablewrap"><table><thead><tr><th>Market</th><th>Grid at market (Case G)</th><th>Grid + firm nuclear PPA (Case N)</th></tr></thead>'
        f'<tbody>{cmp_}</tbody></table></div>'
        '<p class="small" style="margin:6px 0 0">Comparator for a 250&nbsp;MW load at 95&nbsp;% load factor, energy plus capacity, transmission, ancillary and margin (D2-b). No nuclear PPA price has been disclosed: Case N is analyst-estimated from published deals. Outside check: unsubsidised new nuclear $175&ndash;255/MWh (Lazard v19, 2026).</p>'
        '<h2 style="margin-top:16px">Choices that are set, not found</h2>'
        f'<div class="tablewrap"><table><thead><tr><th>Choice</th><th>Value</th><th>From</th></tr></thead><tbody>{pol}</tbody></table></div>'
        '<h2 style="margin-top:16px">The inputs that move the answer</h2>'
        f'<div class="tablewrap"><table><thead><tr><th>Input</th><th>Range</th><th>Class</th><th>Source</th></tr></thead><tbody>{inp}</tbody></table></div>'
        '<p class="small" style="margin:6px 0 0">41 ranged inputs, drawing on 124 unit costs (79 sourced, 41 derived, 4 assumed): <code>Track D/trackd_model.py</code> and the workbook <code>Track D/trackd_model.xlsx</code>; every input with its source on the project map&rsquo;s Track&nbsp;D tab. '
        'Architecture&nbsp;C (island first, tie later) has A&rsquo;s CAPEX; it pays the tie later and no firm service in the interim: for NuScale in PJM it comes out $9&ndash;83&nbsp;M cheaper than A over a 0&ndash;24-month interim (P10&ndash;P90); in ERCOT, between $5&nbsp;M cheaper and $16&nbsp;M dearer (D1-c).</p>'
        '</div>')


STATUS = {"dec": ("decided", "var(--s1)"), "req": ("required by the results", "var(--good)"),
          "asm": ("stated assumption", "var(--warn)"), "open": ("open &mdash; vendor", "var(--serious)")}


def inverter_minima():
    """The grid-forming minima the sizing tab shows, from the same Track G data."""
    p = os.path.join(HERE, "Track G", "gen_trackG_dash.py")
    spec = importlib.util.spec_from_file_location("gen_trackG_dash", p)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    pts = g.build_data()["points"]
    return {r: {h: (pts[f"{r}|{h}"]["inv"], pts[f"{r}|{h}"]["mwh"]) for h in range(6, 12) if f"{r}|{h}" in pts}
            for r in ("NuScale", "BWRX-300", "Natrium")}


CSS = """
:root{color-scheme:light;--page:#f9f9f7;--surface:#fcfcfb;--surface2:#f3f2ee;--ink:#0b0b0b;--ink2:#52514e;--muted:#898781;
  --border:rgba(11,11,11,.10);--s1:#2a78d6;--good:#0ca30c;--warn:#b07a00;--serious:#d03b3b}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;--page:#0d0d0d;--surface:#1a1a19;--surface2:#232321;
  --ink:#fff;--ink2:#c3c2b7;--muted:#898781;--border:rgba(255,255,255,.10);--s1:#3987e5;--good:#2fbf5f;--warn:#e3b341;--serious:#f0705a}}
:root[data-theme="dark"]{color-scheme:dark;--page:#0d0d0d;--surface:#1a1a19;--surface2:#232321;--ink:#fff;--ink2:#c3c2b7;--muted:#898781;
  --border:rgba(255,255,255,.10);--s1:#3987e5;--good:#2fbf5f;--warn:#e3b341;--serious:#f0705a}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
.wrap{max-width:1240px;margin:0 auto;padding:24px 20px 60px}
h1{font-size:22px;margin:0 0 4px;font-weight:650}
h2{font-size:15px;margin:0 0 8px;font-weight:600}
.sub{color:var(--ink2);margin:0 0 14px;max-width:96ch}
.card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:16px 18px;margin:0 0 14px}
.tablewrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--border);vertical-align:top}
th{color:var(--ink2);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.05em}
td.item{font-weight:600;width:200px}
td.src{white-space:nowrap;color:var(--ink2);font-size:12px;width:150px}
td.st{white-space:nowrap;width:150px;font-size:12px;font-weight:600}
td.num{white-space:nowrap}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:1px}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px;color:var(--ink2);margin:0 0 14px}
.num{font-variant-numeric:tabular-nums}
ul{margin:4px 0 0;padding-left:18px;color:var(--ink2)} li{margin:4px 0}
.small{font-size:12.5px;color:var(--ink2)}
@media (max-width:700px){td.item,td.src,td.st{width:auto;white-space:normal}}
"""


def page(minima, cr):
    rows = []
    for title, items in SECTIONS:
        body = "".join(
            f'<tr><td class="item">{a}</td><td>{b}</td><td class="src">{c}</td>'
            f'<td class="st" style="color:{STATUS[s][1]}"><span class="dot" style="background:{STATUS[s][1]}"></span>{STATUS[s][0]}</td></tr>'
            for a, b, c, s in items)
        rows.append(f'<div class="card"><h2>{title}</h2><div class="tablewrap"><table>'
                    f'<thead><tr><th>Item</th><th>Basis</th><th>From</th><th>Status</th></tr></thead><tbody>{body}</tbody></table></div></div>')
    hs = list(range(6, 12))
    inv = "".join(
        f'<tr><td class="item">{r}</td>' + "".join(
            f'<td class="num">{minima[r][h][0]:.0f}&nbsp;MW<br><span class="small">{minima[r][h][1]:.0f}&nbsp;MWh</span></td>' if h in minima[r] else "<td>&mdash;</td>"
            for h in hs) + "</tr>" for r in minima)
    inv_card = (f'<div class="card"><h2>Minimum grid-forming inverter, by reactor and campus size</h2>'
                f'<p class="small" style="margin:0 0 8px">The smallest rating, in 25&nbsp;MW steps, that passes the reactor trip (S7a) and the fast load steps (S1, S6) with no protection operation, '
                f'with the current limit inside the simulation; battery = 2&nbsp;h &times; the rating. The same figures as the campus-size tab (Track&nbsp;G, Final-processes ladders).</p>'
                f'<div class="tablewrap"><table><thead><tr><th>Reactor</th>' + "".join(f"<th>{h} halls</th>" for h in hs) +
                f'</tr></thead><tbody>{inv}</tbody></table></div></div>')
    leg = "".join(f'<span><span class="dot" style="background:{c}"></span><b style="color:var(--ink)">{n}</b></span>' for n, c in STATUS.values())
    out = "".join(f"<li>{x}</li>" for x in OUTSIDE)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Design Basis · v13</title>
<style>{CSS}</style></head>
<body><div class="wrap">
<h1>Design basis &mdash; what a campus built from this study must meet</h1>
<p class="sub">Every item the project has decided, every requirement its results place on the design, and the stated assumptions the results rest on, with the decision or study each comes from (the codes are on the project map). Published results, physics <code>{PHYSICS}</code>.</p>
<div class="legend">{leg}</div>
{rows[0]}{rows[1]}{rows[2]}{rows[3]}{rows[4]}{inv_card}{rows[5]}{rows[6]}{cost_card(cr)}
<div class="card"><h2>Outside this design basis</h2><p class="small" style="margin:0">Not studied in this project; a design taken forward needs them.</p><ul>{out}</ul></div>
</div></body></html>
"""


def main():
    html_ = page(inverter_minima(), cost_rows())
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_)
    print("wrote", OUT, round(os.path.getsize(OUT) / 1e3, 1), "kB")


if __name__ == "__main__":
    main()
