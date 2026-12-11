#!/usr/bin/env python3
"""
a21_mv_voltage.py — A2.1 distribution voltage trade study.

QUESTION
--------
What voltage should the campus medium-voltage distribution run at, between the
main substation and the per-hall unit substations?

Candidates are the two real North American campus options, 13.8 kV and 34.5 kV,
with 4.16 kV and 24.94 kV carried as bounding cases.

WHAT THIS MODEL IS FOR
----------------------
The A4.5 lesson applies here: a number nobody can reproduce is not an
engineering result.  Every figure in `A2_1_distribution_voltage.md` comes out of
this file, so the trade study can be re-run when an input changes — and the
inputs WILL change, because A2.2 supplies real transformer impedances and A2.4
may adopt 800 VDC, which moves the LV plane entirely.

SOURCES FOR THE CONSTANTS  (full provenance in the .md)
------------------------------------------------------
  cable R, X, OD    Southwire SPEC 46302 (15 kV) / 46702 (35 kV), 1/C Cu
                    NL-EPR 133% IL, MV-105.  Same manufacturer, same conductor,
                    same compound — the only difference is the voltage class.
  cable ampacity    NEC Table 310.60(C)(77), 2017 ed., three 1/C in duct.
                    NOTE: the table bands 5001-35,000 V as ONE column, so there
                    is NO ampacity penalty for 35 kV over 15 kV class.
  switchgear        Eaton VacClad-W design guides DG022001EN (5-15 kV) and
                    CA022017EN (38 kV), stated conformant to IEEE C37.20.2.
  machine data      andes_v13.SMR_PARAMS + GENROU_DEFAULTS (xd2 = 0.23 pu).
  campus            A1_LOAD_MODEL Rev 1.0.

Author: Track A / A2.1   Date: 2026-09-08
"""
import math

# ── Campus, from A1_LOAD_MODEL Rev 1.0 ───────────────────────────────────────
CAMPUS_NAMEPLATE_MW = 250.0     # design-intent facility (A1.8 / decision A4-b)
CAMPUS_DERIVED_MW = 241.9       # A1.2 corrected closure; used for loss maths
N_HALLS = 8
HALL_IT_MW = 24.99              # 176 racks x 142 kW
NETWORK_MW = 16.5               # A1.4 - switches sit IN the halls
COOLING_MW = 21.14              # CDU galleries + dry-cooler fields, central
BOP_MW = 0.3
PEAKING_FACTOR = 1.09           # A1.2 - AI peaks ABOVE nameplate, not below
PF = 0.98                       # assumed campus power factor at the MV bus

HALL_BLOCK_MW = HALL_IT_MW + NETWORK_MW / N_HALLS      # 27.05 MW per unit sub

# ── Geometry — ENGINEERING ASSUMPTION, dominates voltage drop and losses ─────
# A1.3 already assumed dry-cooler fields ~200 m from the CDU galleries.  A
# 250 MW campus of 8 halls plus cooling yard plus switchyard is taken as a
# ~600 x 400 m site; the longest MV feeder run is set at 600 m and the
# load-weighted average at 350 m.  THIS IS THE LARGEST UNCERTAINTY in the
# study and is swept in the sensitivity section.
FEEDER_LEN_MAX_M = 600.0
FEEDER_LEN_AVG_M = 350.0

# ── Cable — Southwire, 1/C Cu, NL-EPR 133% IL, ohms per 1000 ft ──────────────
M_PER_KFT = 304.8
CABLE = {   # size: (R90 O/kft, X_15kV O/kft, X_35kV O/kft, amp_detail2_A, OD_in)
    "500 kcmil":  (0.030, 0.037, 0.043, 370, 1.50),
    "750 kcmil":  (0.023, 0.035, 0.040, 440, 1.72),
    "1000 kcmil": (0.019, 0.034, 0.038, 495, 1.91),
}
# Detail 2 = three circuits, three 1/c per duct.  NEC 310.60(C)(77), 90 degC,
# 5001-35,000 V column.  Multi-circuit derating is INSIDE the table.

# ── Switchgear, Eaton VacClad-W / IEEE C37.20.2 ──────────────────────────────
SWGR = {  # class: (max kV, breaker cont A, main bus A, sc kA tiers, BIL kV, ft2/cubicle)
    "5 kV":  (4.76, 4000, 4000, (25, 40, 50, 63), 60, 24.1),
    "15 kV": (15.0, 4000, 4000, (25, 40, 50, 63), 95, 24.1),
    "38 kV": (38.0, 2500, 3000, (16, 21, 25, 31.5, 40), 150, 36.3),
}
IEEE_1584_MAX_KV = 15.0   # IEEE 1584-2018 validated range is 208 V - 15 kV

CANDIDATES = [  # nominal kV, switchgear class, cable X column
    (4.16,  "5 kV",  "X15"),
    (13.8,  "15 kV", "X15"),
    (24.94, "38 kV", "X35"),
    (34.5,  "38 kV", "X35"),
]

# ── Source impedance for fault duty ─────────────────────────────────────────
# Natrium is the largest machine and therefore the bounding case.
SMR_SN_MVA = 383.3        # andes_v13.machine_sn(natrium)
SMR_XD2_PU = 0.23         # GENROU_DEFAULTS xd2, subtransient, machine base
GSU_MVA, GSU_Z_PU = 400.0, 0.08          # generator step-up, ASSUMPTION
UTILITY_SC_MVA = 500.0    # utility contribution at the PCC, ASSUMPTION.
                          # The base case is grid-PARALLEL (decision A4-a), so
                          # the utility contributes to campus fault duty
                          # whenever the tie is closed - which is normal
                          # operation, not an edge case.
BESS_CONTRIB_MVA = 250.0 * 1.2   # inverters are current-limited to ~1.2 pu;
                                 # small in MVA terms but not zero.
SBASE = 100.0


def sc_mva_at_mv_bus(include_utility=True, include_bess=True,
                     gsu_z=None, utility_mva=None):
    """Three-phase symmetrical short-circuit MVA at the campus MV bus.

    Simple series-impedance model on a 100 MVA base: machine subtransient +
    GSU, in parallel with the utility and the inverter fleet.  Deliberately
    NOT a full sequence-network study — that is A2.3's job, and it needs the
    real feeder impedances A2.2 has yet to supply.  This is a sizing screen.
    """
    gsu_z = GSU_Z_PU if gsu_z is None else gsu_z
    utility_mva = UTILITY_SC_MVA if utility_mva is None else utility_mva
    z_mach = SMR_XD2_PU * SBASE / SMR_SN_MVA
    z_gsu = gsu_z * SBASE / GSU_MVA
    y = 1.0 / (z_mach + z_gsu)
    if include_utility and utility_mva > 0:
        y += 1.0 / (SBASE / utility_mva)
    if include_bess:
        y += 1.0 / (SBASE / BESS_CONTRIB_MVA)
    return SBASE * y


def amps(mw, kv, pf=PF):
    return mw * 1e6 / (math.sqrt(3) * kv * 1e3 * pf)


def circuits_needed(current_a, size="1000 kcmil"):
    return math.ceil(current_a / CABLE[size][3])


def feeder(mw, kv, length_m, size="1000 kcmil", xcol="X15", n_par=None):
    """Return per-feeder current, circuits, loss kW and voltage drop %."""
    R, X15, X35, amp, od = CABLE[size]
    X = X15 if xcol == "X15" else X35
    i_tot = amps(mw, kv) * PEAKING_FACTOR
    n = n_par or circuits_needed(i_tot, size)
    kft = length_m / M_PER_KFT
    i_per = i_tot / n
    loss_kw = 3 * i_per ** 2 * R * kft * n / 1000.0
    theta = math.acos(PF)
    vd = math.sqrt(3) * i_tot * ((R * PF + X * math.sin(theta)) / n) * kft
    return dict(i_tot=i_tot, i_per=i_per, n=n, loss_kw=loss_kw,
                vd_v=vd, vd_pct=vd / (kv * 1e3) * 100.0, od_in=od)


def report():
    W = 100
    print("=" * W)
    print("A2.1  CAMPUS MV DISTRIBUTION VOLTAGE  --  trade study")
    print("=" * W)
    print(f"\n  campus        {CAMPUS_NAMEPLATE_MW:.1f} MW nameplate "
          f"({CAMPUS_DERIVED_MW:.1f} MW derived), {N_HALLS} halls")
    print(f"  hall block    {HALL_BLOCK_MW:.2f} MW  "
          f"(IT {HALL_IT_MW:.2f} + network {NETWORK_MW/N_HALLS:.2f})")
    print(f"  cooling plant {COOLING_MW:.2f} MW central, BOP {BOP_MW:.1f} MW")
    print(f"  peaking       x{PEAKING_FACTOR} (A1.2 - AI peaks ABOVE nameplate)")
    print(f"  feeder run    {FEEDER_LEN_MAX_M:.0f} m longest, "
          f"{FEEDER_LEN_AVG_M:.0f} m average   <- ASSUMPTION, swept below")

    sc_tied = sc_mva_at_mv_bus(True, True)
    sc_isl = sc_mva_at_mv_bus(False, True)
    print(f"\n  fault duty    {sc_tied:.0f} MVA grid-parallel, "
          f"{sc_isl:.0f} MVA islanded")
    print(f"                (natrium {SMR_SN_MVA:.0f} MVA at xd\"={SMR_XD2_PU}, "
          f"GSU {GSU_Z_PU*100:.0f}% on {GSU_MVA:.0f} MVA,")
    print(f"                 utility {UTILITY_SC_MVA:.0f} MVA, "
          f"inverters {BESS_CONTRIB_MVA:.0f} MVA - all ASSUMPTIONS -> A2.3)")

    # ── per-hall feeder ──────────────────────────────────────────────────────
    print("\n" + "-" * W)
    print(f"  PER-HALL FEEDER  ({HALL_BLOCK_MW:.2f} MW unit substation, "
          f"1000 kcmil Cu, {FEEDER_LEN_MAX_M:.0f} m)")
    print("-" * W)
    print(f"  {'kV':>7}{'feeder A':>11}{'circuits':>10}{'A/ckt':>9}"
          f"{'loss kW':>10}{'Vdrop %':>10}{'swgr class':>13}")
    for kv, cls, xcol in CANDIDATES:
        f = feeder(HALL_BLOCK_MW, kv, FEEDER_LEN_MAX_M, xcol=xcol)
        print(f"  {kv:>7.2f}{f['i_tot']:>11.0f}{f['n']:>10}{f['i_per']:>9.0f}"
              f"{f['loss_kw']:>10.1f}{f['vd_pct']:>10.3f}{cls:>13}")

    # ── campus main bus ──────────────────────────────────────────────────────
    print("\n" + "-" * W)
    print("  CAMPUS MAIN BUS  -- does a standard switchgear rating exist?")
    print("-" * W)
    print(f"  {'kV':>7}{'bus A':>10}{'bus limit':>11}{'buses':>7}"
          f"{'Isc kA':>9}{'kA tier':>10}{'  verdict'}")
    for kv, cls, xcol in CANDIDATES:
        maxkv, br_a, bus_a, tiers, bil, area = SWGR[cls]
        i_bus = amps(CAMPUS_NAMEPLATE_MW, kv) * PEAKING_FACTOR
        n_bus = math.ceil(i_bus / bus_a)
        isc = sc_tied * 1e6 / (math.sqrt(3) * kv * 1e3) / 1000.0
        fit = [t for t in tiers if t >= isc]
        tier = f"{fit[0]:.1f}" if fit else "NONE"
        if not fit:
            verdict = "INFEASIBLE - exceeds max standard rating"
        elif n_bus > 2:
            verdict = f"needs {n_bus} parallel main buses"
        else:
            verdict = "OK"
        print(f"  {kv:>7.2f}{i_bus:>10.0f}{bus_a:>11}{n_bus:>7}"
              f"{isc:>9.1f}{tier:>10}  {verdict}")

    # ── campus-wide losses ───────────────────────────────────────────────────
    print("\n" + "-" * W)
    print(f"  CAMPUS MV FEEDER LOSSES  (8 hall feeders + cooling, "
          f"{FEEDER_LEN_AVG_M:.0f} m average)")
    print("-" * W)
    print(f"  {'kV':>7}{'MV loss kW':>13}{'% of campus':>13}"
          f"{'MWh/yr':>11}{'$/yr at $50':>13}{'circuits':>10}")
    base = None
    for kv, cls, xcol in CANDIDATES:
        fh = feeder(HALL_BLOCK_MW, kv, FEEDER_LEN_AVG_M, xcol=xcol)
        fc = feeder(COOLING_MW, kv, FEEDER_LEN_AVG_M, xcol=xcol)
        tot = fh["loss_kw"] * N_HALLS + fc["loss_kw"]
        ckt = fh["n"] * N_HALLS + fc["n"]
        mwh = tot * 8760 / 1000.0
        if base is None:
            base = tot
        print(f"  {kv:>7.2f}{tot:>13.1f}{tot/1000/CAMPUS_DERIVED_MW*100:>13.3f}"
              f"{mwh:>11.0f}{mwh*50:>13,.0f}{ckt:>10}")

    # ── arc flash ────────────────────────────────────────────────────────────
    print("\n" + "-" * W)
    print("  ARC FLASH ANALYSABILITY  -- IEEE 1584-2018 validated range is "
          "208 V to 15 kV")
    print("-" * W)
    for kv, cls, xcol in CANDIDATES:
        inside = kv <= IEEE_1584_MAX_KV
        print(f"  {kv:>7.2f}  " + ("INSIDE  - validated empirical model, and "
                                   "NFPA 70E PPE table method available"
                                   if inside else
                                   "OUTSIDE - no validated model; Lee method "
                                   "only, and no PPE table method"))

    # ── fault duty sensitivity — this is what actually decides the study ────
    print("\n" + "-" * W)
    print("  FAULT-DUTY SENSITIVITY  -- available Isc (kA) vs the assumptions")
    print("  Standard maxima: 15 kV metal-clad 63 kA | 38 kV metal-clad 40 kA")
    print("-" * W)
    print(f"  {'GSU %Z':>8}{'utility MVA':>13}{'SC MVA':>9}"
          f"{'13.8 kV kA':>12}{'  vs 63':>9}{'34.5 kV kA':>12}{'  vs 40':>9}")
    for z in (0.06, 0.08, 0.12, 0.20):
        for u in (0.0, 500.0, 1500.0):
            sc = sc_mva_at_mv_bus(u > 0, True, gsu_z=z, utility_mva=u)
            k138 = sc * 1e6 / (math.sqrt(3) * 13.8e3) / 1000.0
            k345 = sc * 1e6 / (math.sqrt(3) * 34.5e3) / 1000.0
            print(f"  {z*100:>8.0f}{u:>13.0f}{sc:>9.0f}{k138:>12.1f}"
                  f"{('OK' if k138 <= 63 else 'OVER'):>9}"
                  f"{k345:>12.1f}{('OK' if k345 <= 40 else 'OVER'):>9}")
    print("\n  13.8 kV clears 63 kA only if SC MVA <= "
          f"{63e3*math.sqrt(3)*13.8e3/1e6:.0f} MVA.")
    print("  34.5 kV clears 40 kA only if SC MVA <= "
          f"{40e3*math.sqrt(3)*34.5e3/1e6:.0f} MVA.")

    # ── sensitivity on the geometry assumption ───────────────────────────────
    print("\n" + "-" * W)
    print("  SENSITIVITY - feeder length is the dominant assumption")
    print("-" * W)
    print(f"  {'length m':>10}" + "".join(f"{kv:>12.2f} kV"
                                          for kv, _, _ in CANDIDATES))
    print(f"  {'':>10}" + "".join(f"{'Vdrop %':>15}" for _ in CANDIDATES))
    for L in (200, 400, 600, 900, 1500):
        row = f"  {L:>10}"
        for kv, cls, xcol in CANDIDATES:
            f = feeder(HALL_BLOCK_MW, kv, L, xcol=xcol)
            row += f"{f['vd_pct']:>15.3f}"
        print(row)

    print("\n" + "=" * W)


if __name__ == "__main__":
    report()
