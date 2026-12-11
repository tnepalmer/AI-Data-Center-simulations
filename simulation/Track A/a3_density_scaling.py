#!/usr/bin/env python3
"""
A3 — Density scaling.  How the load split and the A2 architecture move with
kW/rack, and where each one breaks.

A3.1 asks which A1 tier ratios are density-invariant and what the electrical
and thermal limits are per rack.  A3.2 asks which parts of the A2 architecture
survive 5x density.

Every input is read from the A1/A2 deliverables, not re-guessed:
  A1.1  GB300 NVL72, 142 kW at the rack PDU, 155 kW peak, 72 GPUs at 1400 W
  A1.2  8 racks/pod, 22 pods/hall, 8 halls; hall = 24.99 MW
  A1.3  cooling ratio 0.0950 design day; f_liq sensitivity span 0.004
  A1.4  fabric = 3,520 switches + 608,256 optics; BOP 0.29 MW; 4.0 m2/rack
  A2.2  3000 kVA unit substation per 2 pods, 91.2 % loaded
  A2.4  LV plane 480 VAC (A2.4-a)
  A2.5  250 kcmil Cu rack whip; 2 x 2000 A busway per substation; NEC 1.25

Run:  python3 a3_density_scaling.py
"""
import math

# ── A1.1 reference rack ──────────────────────────────────────────────────────
RACK_NOMINAL_KW = 142.0
RACK_PEAK_KW    = 155.0
PEAK_FACTOR     = RACK_PEAK_KW / RACK_NOMINAL_KW      # 1.0915
GPUS_PER_RACK   = 72
GPU_TDP_W       = 1400.0
GPU_KW_PER_RACK = GPUS_PER_RACK * GPU_TDP_W / 1000.0  # 100.8
POINT_OF_LOAD_KW = 124.93                             # A1.1 subtotal

# ── A1.2 campus ──────────────────────────────────────────────────────────────
RACKS_PER_POD   = 8
PODS_PER_HALL   = 22
HALLS           = 8
CAMPUS_IT_MW    = 199.9
CAMPUS_RACKS    = 1408
CAMPUS_GPUS     = 101_376

# ── A1.3 / A1.4 tiers ────────────────────────────────────────────────────────
COOLING_RATIO   = 0.0950
COOLING_F_LIQ_SPAN = 0.004      # ratio span over f_liq 0.75 -> 0.95
NETWORK_MW      = 16.49
BOP_MW          = 0.29
M2_PER_RACK     = 4.0

# ── A2 electrical plane ──────────────────────────────────────────────────────
V_LV            = 480.0         # A2.4-a
SQRT3           = math.sqrt(3.0)
V_LV_3PH        = SQRT3 * V_LV  # 831.38 W per amp
V_415_3PH       = SQRT3 * 415.0 # 718.76 — the comparison plane
V_DC            = 800.0         # NVIDIA 800 VDC proposal
NEC_CONT        = 1.25          # NEC 210.19 / 215.2 continuous factor
WHIP_AMPACITY   = 255.0         # 250 kcmil Cu, NEC 310.16, 75 C column
BUSWAY_AMPS     = 2000.0        # A2.5 selection
CDU_KW          = 1300.0        # A1.2 / HPE in-row CDU
XFMR_KVA        = 3000.0        # A2.2
XFMR_LOADING    = 0.912         # A2.2 measured


def hr(c="-", n=78):
    print(c * n)


# ═════════════════════════════════════════════════════════════════════════════
#  1 · Where does the reference rack actually sit?
# ═════════════════════════════════════════════════════════════════════════════
def breakpoints():
    """Max rack kW (PEAK) each A2 element supports, 8-rack pod held fixed."""
    whip_kw   = WHIP_AMPACITY / NEC_CONT * V_LV_3PH / 1000.0
    busway_kw = BUSWAY_AMPS  / NEC_CONT * V_LV_3PH / 1000.0 / RACKS_PER_POD
    cdu_kw    = CDU_KW / RACKS_PER_POD
    xfmr_kw   = (XFMR_KVA * XFMR_LOADING) / (2 * RACKS_PER_POD)
    return dict(whip=whip_kw, busway=busway_kw, cdu=cdu_kw, xfmr=xfmr_kw)


def section_1():
    hr("=")
    print("A3.1 §1 — THE FOUR CONSTRAINTS ON THE 8-RACK POD")
    hr("=")
    b = breakpoints()
    print(f"  Reference rack: {RACK_NOMINAL_KW:.0f} kW nominal, "
          f"{RACK_PEAK_KW:.0f} kW peak (factor {PEAK_FACTOR:.3f})")
    print(f"  LV plane {V_LV:.0f} VAC 3-ph = {V_LV_3PH:.1f} W/A; "
          f"NEC continuous factor {NEC_CONT}\n")
    print(f"  {'Constraint':34s} {'max kW/rack':>12s} {'GB300 peak uses':>16s}")
    hr()
    order = [("Rack whip — 250 kcmil Cu, NEC 310.16", b["whip"]),
             ("Pod busway — 2000 A, 8 racks",         b["busway"]),
             ("In-row CDU — 1.3 MW, 8 racks",         b["cdu"]),
             ("Unit substation — 3000 kVA, 2 pods",   b["xfmr"])]
    for lbl, kw in order:
        print(f"  {lbl:34s} {kw:9.1f} kW {100*RACK_PEAK_KW/kw:14.0f} %")
    binding = min(order, key=lambda x: x[1])
    hr()
    print(f"  BINDING: {binding[0]} at {binding[1]:.1f} kW/rack peak")
    print(f"  Headroom above the GB300 peak: "
          f"{100*(binding[1]/RACK_PEAK_KW - 1):.1f} %")
    spread = (max(x[1] for x in order[:3]) - min(x[1] for x in order[:3]))
    print(f"\n  The three pod-level limits — cable ampacity, busway ampacity and")
    print(f"  CDU thermal capacity — are independent and land within "
          f"{spread:.1f} kW ({100*spread/binding[1]:.1f} %) of each other.")
    return b


# ═════════════════════════════════════════════════════════════════════════════
#  2 · Per-rack current, 480 VAC vs 800 VDC
# ═════════════════════════════════════════════════════════════════════════════
def section_2(densities):
    hr("=")
    print("A3.1 §2 — PER-RACK CURRENT AND THE 800 VDC QUESTION")
    hr("=")
    print(f"  {'kW/rack':>8s} {'480VAC 3ph':>11s} {'x1.25':>8s}"
          f" {'415VAC 3ph':>11s} {'800VDC':>9s} {'x1.25':>8s}  {'connection':>22s}")
    hr()
    for d in densities:
        pk = d * PEAK_FACTOR
        i480 = pk * 1000 / V_LV_3PH
        i415 = pk * 1000 / V_415_3PH
        idc  = pk * 1000 / V_DC
        if i480 * NEC_CONT <= WHIP_AMPACITY:
            conn = "250 kcmil whip"
        elif i480 * NEC_CONT <= 2 * WHIP_AMPACITY:
            conn = "2x parallel whip"
        elif i480 * NEC_CONT <= 4 * WHIP_AMPACITY:
            conn = "4x parallel / busbar"
        else:
            conn = "BOLTED BUSBAR ONLY"
        print(f"  {d:8.0f} {i480:11.0f} {i480*NEC_CONT:8.0f}"
              f" {i415:11.0f} {idc:9.0f} {idc*NEC_CONT:8.0f}  {conn:>22s}")
    hr()
    cu_vs_415 = (V_415_3PH / V_DC) * (2 / 3)
    cu_vs_480 = (V_LV_3PH / V_DC) * (2 / 3)
    print(f"  800 VDC conductor metal vs 415 VAC 3-ph: "
          f"{100*(1-cu_vs_415):.0f} % less  (vendor claim ~45 %)")
    print(f"  800 VDC conductor metal vs 480 VAC 3-ph: "
          f"{100*(1-cu_vs_480):.0f} % less")
    print(f"\n  480 VAC 3-ph moves {V_LV_3PH:.0f} W/A against 800 VDC's {V_DC:.0f} —")
    print(f"  so the AC plane carries MORE power per amp.  The DC benefit is")
    print(f"  conductor COUNT (2 vs 3), not amps.  A2.4-a's 480 V selection has")
    print(f"  already banked {100*(1-V_415_3PH/V_LV_3PH):.0f} % of it.")


# ═════════════════════════════════════════════════════════════════════════════
#  3 · Tier ratios vs density — the two mechanisms
# ═════════════════════════════════════════════════════════════════════════════
def tiers(density_kw, mechanism, it_mw=CAMPUS_IT_MW):
    """Return tier MW for a campus of fixed IT MW at this rack density.

    mechanism "A" — more GPUs per rack, per-GPU TDP unchanged.
    mechanism "B" — same GPUs per rack, per-GPU TDP scaled with density.

    The fabric is sized on GPU COUNT (one leaf per 72 GPUs at radix 144), not
    on rack count, so the two mechanisms move the network tier very differently.
    """
    racks = it_mw * 1000.0 / density_kw
    scale = density_kw / RACK_NOMINAL_KW
    if mechanism == "A":
        gpus_per_rack = GPUS_PER_RACK * scale
    else:
        gpus_per_rack = GPUS_PER_RACK
    gpus = racks * gpus_per_rack
    net_w_per_gpu = NETWORK_MW * 1e6 / CAMPUS_GPUS          # 162.7 W
    network = gpus * net_w_per_gpu / 1e6
    cooling = COOLING_RATIO * it_mw                          # see §4
    bop = BOP_MW * (racks / CAMPUS_RACKS)                    # floor-area driven
    return dict(racks=racks, gpus=gpus, network=network,
                cooling=cooling, bop=bop,
                facility=it_mw + cooling + network + bop)


def section_3(densities):
    hr("=")
    print("A3.1 §3 — TIER RATIOS vs DENSITY, AT A FIXED 199.9 MW IT CAMPUS")
    hr("=")
    for mech, desc in (("A", "more GPUs per rack, per-GPU TDP unchanged"),
                       ("B", "same 72 GPUs per rack, per-GPU TDP scales")):
        print(f"\n  MECHANISM {mech} — {desc}")
        print(f"  {'kW/rack':>8s} {'racks':>7s} {'GPUs':>9s} {'net MW':>8s}"
              f" {'net %IT':>8s} {'cool MW':>8s} {'BOP MW':>7s} {'facility':>9s}")
        hr()
        for d in densities:
            t = tiers(d, mech)
            print(f"  {d:8.0f} {t['racks']:7.0f} {t['gpus']:9.0f}"
                  f" {t['network']:8.2f} {100*t['network']/CAMPUS_IT_MW:7.2f}%"
                  f" {t['cooling']:8.2f} {t['bop']:7.3f} {t['facility']:9.1f}")
    hr()
    print("  Mechanism A leaves the network tier EXACTLY unchanged: packing more")
    print("  GPUs into a rack does not change how many GPUs a 200 MW campus has.")
    print("  Mechanism B halves it when per-GPU power doubles.")
    print("\n  => kW/rack does not drive the network tier.  W/GPU does.")


# ═════════════════════════════════════════════════════════════════════════════
#  4 · Is the cooling ratio density-sensitive?  (A3 predicted yes)
# ═════════════════════════════════════════════════════════════════════════════
def section_4():
    hr("=")
    print("A3.1 §4 — THE COOLING RATIO IS NOT THE DENSITY-SENSITIVE TIER")
    hr("=")
    print("  The A3 scope note predicted 'the cooling ratio drops further as the")
    print("  liquid fraction rises'.  A1.3's own sensitivity table settles it:\n")
    for f, r in ((0.75, 0.0970), (0.80, 0.0960), (0.85, 0.0950),
                 (0.90, 0.0940), (0.95, 0.0930)):
        print(f"     f_liq = {f:.2f}  ->  cooling ratio {r:.4f}")
    print(f"\n  Span over the whole plausible range: {COOLING_F_LIQ_SPAN:.3f}")
    print("  Against CHILLER_FRACTION's span of 0.079 — twenty times larger.")
    print("\n  The ratio is set by how much heat goes through a CHILLER and by")
    print("  pump/fan pressure drops, both of which are per-MW-of-heat terms.")
    print("  Density changes W/m2, not W, and the plant is sized on W.")
    print("\n  => COOLING RATIO IS DENSITY-INVARIANT to within 0.004.")
    print("     The A3 scope note was wrong, and in the direction that would")
    print("     have flattered a high-density design.")


# ═════════════════════════════════════════════════════════════════════════════
#  5 · A3.2 — survives 5x?
# ═════════════════════════════════════════════════════════════════════════════
def section_5():
    hr("=")
    print("A3.2 — DOES THE A2 ARCHITECTURE SURVIVE 5x DENSITY?")
    hr("=")
    d5 = RACK_NOMINAL_KW * 5
    pk5 = d5 * PEAK_FACTOR
    b = breakpoints()
    print(f"  5x the reference rack = {d5:.0f} kW nominal, {pk5:.0f} kW peak\n")
    racks_per_cdu    = CDU_KW / pk5
    racks_per_busway = (BUSWAY_AMPS / NEC_CONT * V_LV_3PH / 1000.0) / pk5
    racks_per_xfmr   = (XFMR_KVA * XFMR_LOADING) / pk5
    i5 = pk5 * 1000 / V_LV_3PH
    print(f"  {'Element':38s} {'today':>12s} {'at 5x':>12s}")
    hr()
    print(f"  {'Racks per in-row CDU':38s} {RACKS_PER_POD:12d} "
          f"{racks_per_cdu:12.1f}")
    print(f"  {'Racks per 2000 A busway run':38s} {RACKS_PER_POD:12d} "
          f"{racks_per_busway:12.1f}")
    print(f"  {'Racks per 3000 kVA substation':38s} {2*RACKS_PER_POD:12d} "
          f"{racks_per_xfmr:12.1f}")
    print(f"  {'Rack whip current (peak, x1.25)':38s} "
          f"{RACK_PEAK_KW*1000/V_LV_3PH*NEC_CONT:10.0f} A "
          f"{i5*NEC_CONT:10.0f} A")
    print(f"  {'Racks per 24.99 MW hall':38s} "
          f"{PODS_PER_HALL*RACKS_PER_POD:12d} "
          f"{24.99e3/d5:12.1f}")
    print(f"  {'Halls per 199.9 MW campus':38s} {HALLS:12d} {HALLS:12d}")
    hr()
    print("  Everything defined in MW is unchanged.  Everything defined in")
    print("  RACKS shrinks by 5x.  The pod stops being 8 racks and becomes ~2.")


# ═════════════════════════════════════════════════════════════════════════════
#  6 · The pod is a ~1.3 MW block at every density
# ═════════════════════════════════════════════════════════════════════════════
def section_6(densities):
    hr("=")
    print("A3.2 §6 — RE-SIZING THE POD: IT IS A 1.3 MW BLOCK, NOT AN 8-RACK BLOCK")
    hr("=")
    busway_kw = BUSWAY_AMPS / NEC_CONT * V_LV_3PH / 1000.0   # 1330 kW
    print(f"  {'kW/rack':>8s} {'racks/pod':>10s} {'pod MW':>8s} {'CDU used':>9s}"
          f" {'racks/xfmr':>11s} {'racks/hall':>11s}  {'limited by':>12s}")
    hr()
    for d in densities:
        pk = d * PEAK_FACTOR
        n_cdu = CDU_KW / pk
        n_bus = busway_kw / pk
        n = max(1, int(min(n_cdu, n_bus)))
        lim = "CDU" if n_cdu <= n_bus else "busway"
        pod_mw = n * d / 1000.0
        racks_xfmr = (XFMR_KVA * XFMR_LOADING) / pk
        racks_hall = 24.99e3 / d
        util = 100.0 * n * pk / CDU_KW
        print(f"  {d:8.0f} {n:10d} {pod_mw:8.3f} {util:8.0f}%"
              f" {racks_xfmr:11.1f} {racks_hall:11.1f}  {lim:>12s}")
    hr()
    print(f"  The busway caps a pod at {busway_kw/1000:.3f} MW and the CDU at "
          f"{CDU_KW/1000:.3f} MW.")
    print("  Those two numbers were chosen independently — A2.5 from NEC ampacity,")
    print("  A1.2 from a vendor CDU catalogue — and they agree to 2 %.")
    print("\n  => The pod is a ~1.3 MW thermal-electrical block.  Density sets how")
    print("     many racks fit inside it.  The BLOCK survives 5x; the 8 does not.")
    print("\n  And note the CDU-used column: racks are LUMPY.  At the reference")
    print("  density the 8-rack pod fills 95 % of a 1.3 MW CDU; above it the")
    print("  quantisation strands capacity, down to 50 % at 600 kW/rack.  Higher")
    print("  density does not automatically mean better plant utilisation.")


# ═════════════════════════════════════════════════════════════════════════════
#  7 · What in A2 is actually density-invariant
# ═════════════════════════════════════════════════════════════════════════════
def section_7():
    hr("=")
    print("A3.2 §7 — A2 DECISION BY DECISION")
    hr("=")
    rows = [
        ("A2.1-a  34.5 kV distribution",       "SURVIVES",
         "fault duty is source-driven; density does not move it"),
        ("A2.2    3000 kVA unit substation",   "SURVIVES",
         "defined in kVA; serves fewer racks, same MW"),
        ("A2.2    1 substation per 2 pods",    "SURVIVES",
         "pod stays ~1.3 MW, so 2 pods stays ~2.6 MW"),
        ("A2.3    LV fault duty 58.7 kA",      "SURVIVES*",
         "*only if the 3000 kVA block is kept; scaling the xfmr raises it"),
        ("A2.4-a  480 VAC LV plane",           "SURVIVES to ~170 kW/rack",
         "then the whip, not the plane, is what fails"),
        ("A2.4-b  no UPS, ride-through only",  "SURVIVES",
         "a topology choice, independent of density"),
        ("A2.5    2 x 2000 A busway per sub",  "SURVIVES as a 1.33 MW cap",
         "racks per run falls 8 -> 2 at 5x"),
        ("A2.5    250 kcmil rack whip",        "BREAKS at 170 kW/rack",
         "at 5x needs ~1165 A: a bolted busbar, not a whip"),
        ("A1.2    8-rack pod / 1.3 MW CDU",    "BREAKS at 162 kW/rack",
         "the binding constraint, and it is thermal not electrical"),
        ("A2.6    device 27 / 49 / 81 settings", "SURVIVES",
         "all per-device or per-cent-of-load; none is per-rack"),
        ("A2.9-a  secondary restoration",      "SURVIVES",
         "a control decision on the SMR speed reference"),
        ("A2.10-a constant-power load model",  "SURVIVES",
         "a load-class property, not a density property"),
        ("A1.2    24.99 MW hall = 1 UFLS block", "SURVIVES",
         "defined in MW; 176 racks becomes 35"),
    ]
    print(f"  {'A2 decision':38s} {'at 5x':>26s}")
    hr()
    for d, v, why in rows:
        print(f"  {d:38s} {v:>26s}")
        print(f"  {'':38s} {why}")
    hr()
    n_break = sum(1 for _, v, _ in rows if v.startswith("BREAK"))
    print(f"  {len(rows)-n_break} of {len(rows)} survive.  Both failures are at or")
    print("  below the rack connection, and the FIRST one is thermal.")


def main():
    densities = [130, 142, 165, 200, 250, 300, 400, 600, 710, 1000]
    section_1()
    print()
    section_2(densities)
    print()
    section_3([142, 200, 300, 600, 710, 1000])
    print()
    section_4()
    print()
    section_5()
    print()
    section_6(densities)
    print()
    section_7()
    hr("=")


if __name__ == "__main__":
    main()
