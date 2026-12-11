#!/usr/bin/env python3
"""
a22_unit_substation.py — A2.2 unit substation sizing and ANDES impedances.

WHAT A2.2 OWES THE PROJECT
--------------------------
Three of the six items A1 handed A2 land here:

  item 1  electrical-room heat, indoor vs outdoor        (a FAILED A1.6 check)
  item 3  ANDES line impedances are 18x understated      (blocks A2.3)
  item 6  the 25 MW hall as the substation block         (consistency check)

Item 3 is the one that matters most: the same r and x set voltage regulation,
available fault current, breaker AIC, the source impedance behind
UV_TRIP_V_PU = 0.70, and the v12 S8/CCT results.  Producing real values is
A2.2's job; APPLYING them to the model is A2.3's, together with the fault
study.  This script therefore prints the numbers and patches nothing — the
same discipline A4.5 used for the plant-controller gains.

INPUTS AND THEIR CLASS
----------------------
  campus / hall / pod     Derived - A1_LOAD_MODEL Rev 1.0
  MV level 34.5 kV        Decision A2.1-a
  MV feeder impedance     Sourced - Southwire, via a21_mv_voltage.py
  transformer %Z          Industry-standard band for the size class:
                          2500-5000 kVA -> 6.0-7.5 %, 6.5 % typical.
                          ANSI C57.12.00 allows +/-7.5 % tolerance on the
                          nameplate value, so the band is real, not spurious.
                          ** ASSUMPTION until vendor test reports exist. **
  transformer X/R         ASSUMPTION, 6-8 for this size class -> swept.
  transformer losses      ASSUMPTION from the size class -> swept.

Author: Track A / A2.2   Date: 2026-09-08
"""
import math

# ── Campus, from A1 ──────────────────────────────────────────────────────────
N_HALLS = 8
PODS_PER_HALL = 22
POD_MW = 1.136
HALL_IT_MW = 24.99
NETWORK_MW = 16.5            # A1.4 - switches sit IN the halls
COOLING_MW = 21.14
BOP_MW = 0.3
GPU_TIER_MW = 199.9          # campus IT
PEAKING = 1.09               # A1.2
PF = 0.98
BASE_MVA = 500.0             # andes_v13.BASE_MVA
MV_KV = 34.5                 # decision A2.1-a

HALL_BLOCK_MW = HALL_IT_MW + NETWORK_MW / N_HALLS   # 27.05

# ── Transformer candidates ───────────────────────────────────────────────────
# Standard unit-substation ratings.  %Z per the size-class band above.
XFMR = {   # kVA: (%Z typ, %Z low, %Z high, no-load kW, load-loss kW at rated)
    1500: (0.0600, 0.055, 0.070, 1.8, 12.0),
    2000: (0.0600, 0.055, 0.070, 2.2, 14.5),
    2500: (0.0650, 0.060, 0.075, 2.5, 17.5),
    3000: (0.0650, 0.060, 0.075, 2.9, 20.0),
    3750: (0.0650, 0.060, 0.075, 3.4, 24.0),
    5000: (0.0700, 0.060, 0.075, 4.2, 30.0),
}
XR_TYP, XR_LOW, XR_HIGH = 7.0, 6.0, 8.0

# LV switchgear / busway practical ceilings.  Standard LV switchgear tops out
# around 4000-5000 A per section; above that you are into custom bus and the
# economics turn over.  This is what actually limits transformer size at 415 V.
LV_SECTION_MAX_A = 5000.0

LV_OPTIONS = [("415 VAC", 415.0), ("480 VAC", 480.0)]

# ── MV feeder, from a21_mv_voltage.py ───────────────────────────────────────
MV_R_OHM_PER_KFT = 0.019     # 1000 kcmil Cu
MV_X_OHM_PER_KFT = 0.038     # 35 kV class
M_PER_KFT = 304.8
FEEDER_AVG_M = 350.0
HALL_FEEDER_CIRCUITS = 2     # a21 result at 34.5 kV

# ── LV busway ────────────────────────────────────────────────────────────────
BUSWAY_LEN_M = 40.0          # ASSUMPTION - transformer to hall LV board
BUSWAY_R_UOHM_PER_M = 8.0    # ASSUMPTION - typical for 4000 A Cu busway


def mva(mw, pf=PF):
    return mw / pf


def lv_amps(kva, v_ll):
    return kva * 1e3 / (math.sqrt(3) * v_ll)


def select(block_mw, kva, redundancy=1):
    """How many transformers of this rating does one hall need?"""
    need_mva = mva(block_mw) * PEAKING
    n_work = math.ceil(need_mva * 1e3 / kva)
    return n_work, n_work + redundancy


def z_pu_on_base(n_units, kva_each, pct_z, base=BASE_MVA):
    """Parallel transformer bank impedance, per-unit on the SYSTEM base.

    z_pu = %Z * BASE_MVA / (n * kVA_each).  It looks large because a 500 MVA
    base is large relative to a distribution transformer — but the CURRENT
    through it is correspondingly small, so the voltage drop comes out right.
    """
    return pct_z * base / (n_units * kva_each / 1e3)


def mv_feeder_pu(n_parallel_halls, circuits=HALL_FEEDER_CIRCUITS,
                 length_m=FEEDER_AVG_M):
    """MV feeder impedance seen by an aggregated tier, per-unit on BASE_MVA."""
    kft = length_m / M_PER_KFT
    r = MV_R_OHM_PER_KFT * kft / (circuits * n_parallel_halls)
    x = MV_X_OHM_PER_KFT * kft / (circuits * n_parallel_halls)
    z_base = MV_KV ** 2 / BASE_MVA
    return r / z_base, x / z_base


def report():
    W = 98
    print("=" * W)
    print("A2.2  UNIT SUBSTATION SIZING  and  ANDES IMPEDANCES")
    print("=" * W)
    print(f"\n  hall block   {HALL_BLOCK_MW:.2f} MW  = {mva(HALL_BLOCK_MW):.2f} MVA"
          f"  x{PEAKING} peaking = {mva(HALL_BLOCK_MW)*PEAKING:.2f} MVA")
    print(f"  pod          {POD_MW:.3f} MW, {PODS_PER_HALL} pods per hall "
          f"(A1.2 item 6 - the 25 MW hall IS the block)")
    print(f"  MV primary   {MV_KV} kV (decision A2.1-a)")

    # ── 1. transformer rating vs LV ampacity ────────────────────────────────
    print("\n" + "-" * W)
    print("  1. TRANSFORMER RATING IS CAPPED BY LV AMPACITY, NOT BY THE MV SIDE")
    print("-" * W)
    print(f"  {'kVA':>6}" + "".join(f"{n:>16}" for n, _ in LV_OPTIONS)
          + f"{'per hall':>11}{'pods/xfmr':>11}")
    print(f"  {'':>6}" + "".join(f"{'LV amps':>16}" for _ in LV_OPTIONS)
          + f"{'work + N+1':>11}{'':>11}")
    for kva, (z, zl, zh, nl, ll) in XFMR.items():
        row = f"  {kva:>6}"
        ok_any = False
        for _, v in LV_OPTIONS:
            a = lv_amps(kva, v)
            flag = "" if a <= LV_SECTION_MAX_A else " OVER"
            ok_any = ok_any or a <= LV_SECTION_MAX_A
            row += f"{a:>11.0f}{flag:>5}"
        nw, nt = select(HALL_BLOCK_MW, kva)
        row += f"{nw:>7} + 1{PODS_PER_HALL/nw:>11.2f}"
        print(row)
    print(f"\n  LV section ceiling taken as {LV_SECTION_MAX_A:.0f} A.")
    print("  At 415 V a 3750 kVA unit already needs >5000 A of LV bus; at 480 V")
    print("  it fits.  THIS is why 415 V forces more, smaller transformers —")
    print("  and why the industry is moving to 800 VDC at this rack density.")

    # ── 2. the selection ────────────────────────────────────────────────────
    # 3000 kVA is selected over 2500 because it maps EXACTLY to 2 pods
    # (16 racks) per transformer — 22 pods / 11 units — and still fits inside
    # the 5000 A LV section ceiling at 415 V.  2500 kVA gives 1.69 pods per
    # unit, which is not an architecture, it is a rounding artefact.
    KVA = 3000
    nw, nt = select(HALL_BLOCK_MW, KVA)
    z, zl, zh, nl, ll = XFMR[KVA]
    print("\n" + "-" * W)
    print(f"  2. SELECTION — {KVA} kVA, {nw} working + 1 standby per hall")
    print("-" * W)
    print(f"  loading at design    {mva(HALL_BLOCK_MW)*PEAKING*1e3/(nw*KVA)*100:.1f} % of {nw} units")
    print(f"  pods per transformer {PODS_PER_HALL/nw:.2f}  -> 2 pods (16 racks) per unit")
    print(f"  campus total         {nt*N_HALLS} units incl. standby "
          f"({nw*N_HALLS} working)")
    for name, v in LV_OPTIONS:
        print(f"  LV at {name:<9}      {lv_amps(KVA, v):.0f} A per transformer secondary")

    # ── 3. ANDES impedances — the deliverable that unblocks A2.3 ────────────
    print("\n" + "-" * W)
    print("  3. ANDES LINE IMPEDANCES  (per-unit on BASE_MVA = 500)")
    print("     >>> THE A2.3 DELIVERABLE.  Produced here, APPLIED by A2.3. <<<")
    print("-" * W)
    # Tier -> (MW, how many 2500 kVA units serve it, parallel hall feeders)
    tiers = [
        ("L_GPU",  "4->8", GPU_TIER_MW + NETWORK_MW, nw * N_HALLS, N_HALLS, KVA),
        ("L_Cool", "4->6", COOLING_MW,
         math.ceil(mva(COOLING_MW) * PEAKING * 1e3 / KVA), 1, KVA),
        ("L_BOP",  "4->9", BOP_MW, 1, 1, 500),   # 500 kVA - sized to the load
    ]
    print(f"  {'line':<8}{'bus':<7}{'MW':>8}{'units':>7}{'MVA':>8}"
          f"{'r_pu':>9}{'x_pu':>9}   {'current model':>22}")
    OLD = {"L_GPU": (0.001, 0.006), "L_Cool": (0.002, 0.010),
           "L_Net": (0.003, 0.012), "L_BOP": (0.004, 0.015)}
    for name, bus, mw, n_units, n_par, kva_u in tiers:
        zt = z_pu_on_base(n_units, kva_u, z)
        xt = zt * XR_TYP / math.sqrt(1 + XR_TYP ** 2)
        rt = xt / XR_TYP
        rf, xf = mv_feeder_pu(n_par)
        r_tot, x_tot = rt + rf, xt + xf
        o = OLD[name]
        print(f"  {name:<8}{bus:<7}{mw:>8.1f}{n_units:>7}{n_units*kva_u/1e3:>8.1f}"
              f"{r_tot:>9.4f}{x_tot:>9.4f}   was r={o[0]:.3f} x={o[1]:.3f}"
              f"  x{x_tot/o[1]:.0f}")
    print("\n  ** L_BOP's per-unit impedance is in the TENS because a 0.3 MW load")
    print("  on a 500 MVA base is tiny.  Physically correct, numerically awkward —")
    print("  it can ill-condition the power flow.  A2.3 should consider folding")
    print("  BOP into another bus rather than carrying a 12+ pu branch.")
    print("\n  L_Net: A1.4 places the network switches INSIDE the halls, so the")
    print("  9-bus model's separate network bus (7) is a MODELLING ARTEFACT —")
    print("  its load is already behind the hall transformers in L_GPU above.")
    print("  A2.3 should either merge bus 7 into bus 8 or split the hall")
    print("  transformer bank between them.  Flagged, not silently resolved.")

    # sensitivity on the two assumed inputs
    print(f"\n  sensitivity of L_GPU x_pu to the assumed %Z and X/R:")
    print(f"  {'%Z':>6}" + "".join(f"{f'X/R {k}':>12}" for k in (XR_LOW, XR_TYP, XR_HIGH)))
    for pz in (zl, z, zh):
        row = f"  {pz*100:>5.1f}%"
        for xr in (XR_LOW, XR_TYP, XR_HIGH):
            zt = z_pu_on_base(nw * N_HALLS, KVA, pz)
            xt = zt * xr / math.sqrt(1 + xr ** 2)
            row += f"{xt + mv_feeder_pu(N_HALLS)[1]:>12.4f}"
        print(row)

    # ── 4. losses, checked against A1's 3.6 MW ──────────────────────────────
    print("\n" + "-" * W)
    print("  4. DISTRIBUTION LOSSES  — re-derived, vs A1's 3.6 MW estimate")
    print("-" * W)
    load_frac = mva(HALL_BLOCK_MW) * PEAKING * 1e3 / (nw * KVA)
    n_gpu_units = nw * N_HALLS
    n_cool = math.ceil(mva(COOLING_MW) * PEAKING * 1e3 / KVA)
    xf_loss = (n_gpu_units + n_cool) * (nl + ll * load_frac ** 2) / 1e3
    bw_a = lv_amps(KVA, 415.0) * load_frac
    bw_loss = (n_gpu_units + n_cool) * 3 * bw_a ** 2 * \
        (BUSWAY_R_UOHM_PER_M * 1e-6 * BUSWAY_LEN_M) / 1e6
    mv_loss = 0.0765     # a21_mv_voltage.py, 34.5 kV
    tot = xf_loss + bw_loss + mv_loss
    print(f"  transformers  {n_gpu_units + n_cool} units at {load_frac*100:.0f} % load"
          f"   no-load {nl} kW + load {ll} kW rated   -> {xf_loss:>6.2f} MW")
    print(f"  LV busway     {BUSWAY_LEN_M:.0f} m at {BUSWAY_R_UOHM_PER_M} uohm/m,"
          f" {bw_a:.0f} A                -> {bw_loss:>6.2f} MW")
    print(f"  MV cable      from A2.1, 34.5 kV                          "
          f"     -> {mv_loss:>6.2f} MW")
    print(f"  {'':<62}{'TOTAL':>10} {tot:>6.2f} MW")
    print(f"\n  A1 derived 3.60 MW (1.51 % of load) as a planning figure.")
    print(f"  A2.2 re-derives {tot:.2f} MW from the actual equipment list "
          f"({tot/241.9*100:.2f} % of campus).")
    print(f"  {'CONSISTENT' if abs(tot-3.6) < 1.2 else 'DIVERGENT'} — "
          f"difference {tot-3.6:+.2f} MW.  Rack-level PDU and tap losses are")
    print("  NOT in this figure and sit inside the 142 kW rack number (A1.1).")

    # ── 5. indoor vs outdoor ────────────────────────────────────────────────
    print("\n" + "-" * W)
    print("  5. INDOOR vs OUTDOOR  — inherited item 1, a FAILED A1.6 check")
    print("-" * W)
    print(f"  If INDOORS, {tot:.2f} MW of loss becomes electrical-room cooling load.")
    print(f"  That air path costs roughly 3x the kW/MW of the liquid path, so it")
    print(f"  lands on the EXPENSIVE side of the cooling plant:")
    for ratio, label in ((0.10, "liquid path (A1.3 COOLING_RATIO_BASE)"),
                         (0.30, "residual-air path, ~3x")):
        print(f"    at {ratio:.2f} kW/kW  ->  {tot*ratio:.2f} MW of extra cooling"
              f"   ({label})")
    extra = tot * 0.30
    IT_MW = GPU_TIER_MW + NETWORK_MW      # ISO/IEC 30134-2 IT denominator
    print(f"\n  PUE impact: design 1.113 -> ~{1.113 + extra/IT_MW:.3f} if indoors")
    print(f"  (delta = {extra:.2f} MW of extra cooling / {IT_MW:.1f} MW IT."
          f"  A1.6 guessed ~1.13;")
    print("   A2.2 refines that DOWN — the guess treated the whole loss as added")
    print("   facility load, but the loss is already counted; only the cooling")
    print("   POWER to reject it is new.)")
    print(f"  It is ALSO critical load — losing it cooks the switchgear carrying")
    print(f"  the island — so indoors it must enter the A1.5 critical-load curve,")
    print(f"  which currently does not contain it.")
    print("\n  Outdoor also removes the 48-inch arc-resistant exhaust clearance")
    print("  that A2.1 put on electrical-room ceiling height at 38 kV.")
    print("\n  COUNTER-ARGUMENT, and it is real: the site is hot-dry Southwest")
    print("  (A1.3 assumption A12).  IEEE C57.12.00 rates transformers at 30 degC")
    print("  average / 40 degC maximum ambient; a 45 degC design ambient derates")
    print("  an outdoor unit and the standby unit may become working capacity.")
    print("  A2.2 sizes 11+1 per hall, so one unit of derate margin exists — but")
    print("  the derating curve must be confirmed against vendor data.")
    print("\n" + "=" * W)


if __name__ == "__main__":
    report()
