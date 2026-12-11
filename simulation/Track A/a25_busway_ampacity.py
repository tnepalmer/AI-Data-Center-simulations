#!/usr/bin/env python3
"""
a25_busway_ampacity.py — A2.5 busway and feeder ampacity.

Sizes every current-carrying element from the 34.5 kV unit-substation primary
down to the rack whip, on the plane A2.4-a settled (480 VAC, 3000 kVA units,
96 campus-wide, 2 pods per transformer).

The question A2.5 has to answer is not "what size" — that falls out of NEC once
the currents are known.  It is:

  1. does the 2-pods-per-transformer architecture actually produce buildable
     busway ratings, or does it force a 5000 A section nobody wants to install?
  2. is A2.2's claim that "the LV busway is 40 % of the loss" true once the
     runs are sized properly?
  3. does 480 V actually buy the 14 % copper A2.4 promised, in ratings rather
     than in amps?

Author: Track A / A2.5   Date: 2026-09-09
"""
import math

# ── Plane and architecture, from A2.4-a / A2.2 / A1 ─────────────────────────
V_LL = 480.0
V_ALT = 415.0
MV_KV = 34.5                # A2.1 decision
XFMR_KVA = 3000.0
HALL_MVA = 30.09            # A2.2 hall block, with peaking
UNITS_WORKING = 11          # per hall
UNITS_STANDBY = 1
N_HALLS = 8
PODS_PER_HALL = 22
RACKS_PER_POD = 8
RACK_KW = 142.0
RACK_PEAK_KW = 155.0

# ── NEC ─────────────────────────────────────────────────────────────────────
NEC_CONT = 1.25             # 210.19(A)(1) / 215.2(A)(1) continuous-load factor
VD_BRANCH = 0.03            # 210.19(A) FPN recommended branch drop
VD_TOTAL = 0.05             # 215.2(A)(4) FPN recommended feeder + branch

# ── Busway ──────────────────────────────────────────────────────────────────
# Standard indoor low-voltage feeder busway ratings, ANSI/NEMA BU 1.
BUSWAY_RATINGS = [800, 1000, 1200, 1350, 1600, 2000, 2500, 3000, 4000, 5000]
# A2.2 used 8 uohm/m at 3805 A.  That is a plausible figure for a large
# copper feeder busway but it is NOT sourced to a manufacturer document.
# Treated here as an ASSUMPTION and swept.
R_BUSWAY_UOHM_M = 8.0
R_BUSWAY_BAND = (6.0, 12.0)
LEN_BUSWAY_M = 40.0         # A2.2

# NEC 310.16, 75 C copper, three current-carrying conductors in raceway.
NEC_310_16_CU75 = [("2/0", 175), ("3/0", 200), ("4/0", 230), ("250 kcmil", 255),
                   ("300 kcmil", 285), ("350 kcmil", 310), ("400 kcmil", 335),
                   ("500 kcmil", 380), ("600 kcmil", 420)]

ENERGY_USD_MWH = 60.0
PUE_IT_MW = 216.4


def h1(t):
    print("\n" + "=" * 92); print(f"  {t}"); print("=" * 92)


def h2(t):
    print("\n" + "-" * 92); print(f"  {t}"); print("-" * 92)


def amps(kw, v, pf=1.0):
    return kw * 1e3 / (math.sqrt(3) * v * pf)


def pick(rating_a):
    for r in BUSWAY_RATINGS:
        if r >= rating_a:
            return r
    return None


def main():
    print("=" * 92)
    print("A2.5  BUSWAY AND FEEDER AMPACITY")
    print("=" * 92)
    print(f"  Plane: {V_LL:.0f} VAC (A2.4-a) · {XFMR_KVA:.0f} kVA unit "
          f"substations · {MV_KV:.1f} kV primary (A2.1)")
    print(f"  Architecture: {UNITS_WORKING}+{UNITS_STANDBY} units per hall, "
          f"2 pods ({2*RACKS_PER_POD} racks) per transformer")

    # ── 1. the current ladder ───────────────────────────────────────────────
    h1("1 - THE CURRENT LADDER, rack to substation primary")
    mva_per_unit = HALL_MVA / UNITS_WORKING
    rows = [
        ("rack whip, nominal", RACK_KW, 1),
        ("rack whip, peak", RACK_PEAK_KW, 1),
        ("pod busway, nominal", RACK_KW * RACKS_PER_POD, RACKS_PER_POD),
        ("pod busway, peak", RACK_PEAK_KW * RACKS_PER_POD, RACKS_PER_POD),
        ("transformer secondary (2 pods, IT only)",
         RACK_KW * RACKS_PER_POD * 2, 2 * RACKS_PER_POD),
        ("transformer secondary (A2.2 block, all load)",
         mva_per_unit * 1e3, None),
    ]
    print(f"  {'element':<44}{'kW/kVA':>10}{'A @480':>10}{'A @415':>10}"
          f"{'x1.25':>10}{'busway':>9}")
    for lab, kw, _n in rows:
        a480 = amps(kw, V_LL)
        a415 = amps(kw, V_ALT)
        cont = a480 * NEC_CONT
        bw = pick(cont)
        print(f"  {lab:<44}{kw:>10.0f}{a480:>10.0f}{a415:>10.0f}{cont:>10.0f}"
              f"{(str(bw) if bw else 'OVER'):>9}")
    print()
    print(f"  Transformer FLA at {XFMR_KVA:.0f} kVA, {V_LL:.0f} V = "
          f"{amps(XFMR_KVA, V_LL):.0f} A")
    print(f"  Loading at the A2.2 block: {mva_per_unit*1e3/XFMR_KVA*100:.1f} % "
          f"({mva_per_unit*1e3:.0f} of {XFMR_KVA:.0f} kVA)")

    # ── 2. does the architecture produce buildable ratings? ─────────────────
    h1("2 - THE ACTUAL QUESTION: does 2-pods-per-transformer build?")
    sec_a = amps(mva_per_unit * 1e3, V_LL)
    sec_cont = sec_a * NEC_CONT
    print(f"  ONE busway off the secondary: {sec_a:.0f} A continuous, "
          f"x1.25 = {sec_cont:.0f} A -> {pick(sec_cont)} A section")
    print(f"     A {pick(sec_cont)} A busway is a special-order item, needs")
    print(f"     bolted joints on a maintenance schedule, and is awkward to")
    print(f"     route above a rack row.  It also puts 2 pods behind one")
    print(f"     protective device -- 16 racks, {2*RACKS_PER_POD*RACK_KW/1000:.2f} MW, on a single fault.")
    print()
    pod_a = amps(RACK_PEAK_KW * RACKS_PER_POD, V_LL)
    pod_cont = pod_a * NEC_CONT
    print(f"  TWO busways, one per pod, sized on the {RACK_PEAK_KW:.0f} kW rack peak:")
    print(f"     {pod_a:.0f} A continuous, x1.25 = {pod_cont:.0f} A -> "
          f"{pick(pod_cont)} A section, standard catalogue item")
    print(f"     and one pod ({RACKS_PER_POD} racks, "
          f"{RACKS_PER_POD*RACK_KW/1000:.3f} MW) per protective device")
    print()
    print("  ** FINDING A2.5-1 — the 2-pods-per-transformer mapping A2.2 chose")
    print("  for its clean arithmetic ALSO produces the buildable answer, but")
    print(f"  only if the secondary splits into TWO {pick(pod_cont)} A runs rather than one")
    print(f"  {pick(sec_cont)} A run.  Two runs halve the fault-exposed block and stay on")
    print("  catalogue parts.  This has to be stated explicitly — it is not")
    print("  implied by 'one transformer per 2 pods'. **")

    # ── 3. voltage drop ─────────────────────────────────────────────────────
    h1("3 - VOLTAGE DROP along the busway")
    print(f"  Busway resistance {R_BUSWAY_UOHM_M:.1f} uohm/m over "
          f"{LEN_BUSWAY_M:.0f} m (A2.2 assumption, band "
          f"{R_BUSWAY_BAND[0]:.0f}-{R_BUSWAY_BAND[1]:.0f}).")
    print(f"  ** NOT sourced to a manufacturer document.  Swept below. **")
    print()
    print(f"  {'r uohm/m':>10}{'run':>8}{'I (A)':>9}{'Vdrop (V)':>11}"
          f"{'% of 480':>10}{'vs 3 % NEC':>13}")
    for r_u in (R_BUSWAY_BAND[0], R_BUSWAY_UOHM_M, R_BUSWAY_BAND[1]):
        for lab, i_a in (("pod", pod_a), ("2-pod", sec_a)):
            r = r_u * 1e-6 * LEN_BUSWAY_M
            vd = math.sqrt(3) * i_a * r
            print(f"  {r_u:>10.1f}{lab:>8}{i_a:>9.0f}{vd:>11.3f}"
                  f"{vd/V_LL*100:>10.3f}"
                  f"{('OK' if vd/V_LL < VD_BRANCH else 'OVER'):>13}")
    print()
    print("  ** FINDING A2.5-2 — busway voltage drop is NOT a design constraint")
    print("  here.  Even at the top of the resistance band and the larger run,")
    print("  the drop is a fraction of a percent against NEC's 3 % branch")
    print("  recommendation.  The 40 m run is short and the plane is 480 V.")
    print("  The binding constraint on this feeder is AMPACITY and FAULT")
    print("  WITHSTAND, not regulation. **")

    # ── 4. losses, and A2.2's 40 % claim ────────────────────────────────────
    h1("4 - LOSSES, and testing A2.2's '40 % of the loss is busway' claim")
    n_units = (UNITS_WORKING + UNITS_STANDBY) * N_HALLS
    n_work = UNITS_WORKING * N_HALLS
    print(f"  Campus: {n_units} units installed, {n_work} working "
          f"({UNITS_STANDBY} standby per hall carries no current).")
    print()
    print(f"  {'r uohm/m':>10}{'config':>10}{'runs':>7}{'I/run':>9}"
          f"{'loss/run kW':>13}{'campus MW':>12}{'$M/yr':>9}")
    for r_u in (R_BUSWAY_BAND[0], R_BUSWAY_UOHM_M, R_BUSWAY_BAND[1]):
        r = r_u * 1e-6 * LEN_BUSWAY_M
        for lab, i_a, per_unit in (("2 x pod", pod_a, 2), ("1 x 2-pod", sec_a, 1)):
            runs = n_work * per_unit
            loss_run = 3.0 * i_a ** 2 * r / 1000.0        # kW
            camp = loss_run * runs / 1000.0               # MW
            print(f"  {r_u:>10.1f}{lab:>10}{runs:>7d}{i_a:>9.0f}"
                  f"{loss_run:>13.3f}{camp:>12.3f}"
                  f"{camp*8760*ENERGY_USD_MWH/1e6:>9.2f}")
    print()
    r = R_BUSWAY_UOHM_M * 1e-6 * LEN_BUSWAY_M
    busway_mw = 3.0 * pod_a ** 2 * r / 1e6 * n_work * 2
    print(f"  A2.2 reported busway loss 1.33 MW of a 3.29 MW electrical total")
    print(f"  (40 %), computed at 3,805 A on ONE run per transformer at 415 V.")
    print(f"  Recomputed on the A2.4-a plane with two pod runs: "
          f"{busway_mw:.3f} MW.")
    ratio = busway_mw / 1.33
    print(f"  That is {ratio*100:.0f} % of A2.2's figure.")
    print()
    i415 = amps(mva_per_unit * 1e3, V_ALT)
    a22_repro = 3.0 * i415 ** 2 * r / 1e6 * n_work
    print(f"  RECONCILIATION -- A2.2's own case, reproduced: one run per")
    print(f"  transformer at {V_ALT:.0f} V carries {i415:.0f} A, dissipating")
    print(f"  {a22_repro:.3f} MW campus-wide against A2.2's reported 1.33 MW.")
    print(f"  Agreement is {a22_repro/1.33*100:.0f} %, so A2.2's ARITHMETIC was")
    print(f"  right.  What changed is the PLANE, not the calculation.")
    print()
    print("  ** FINDING A2.5-3 — the claim does not survive the plane change. **")
    print("  Loss goes as I^2, so splitting one run into two HALVES it: each")
    print("  run carries half the current, so each dissipates a quarter, and")
    print("  two of them dissipate half.  Moving 415 -> 480 V cuts current a")
    print(f"  further {(1-V_ALT/V_LL)*100:.0f} %, which is another "
          f"{(1-(V_ALT/V_LL)**2)*100:.0f} % off the loss.")
    print("  Both effects are free -- they are consequences of decisions")
    print("  already taken for other reasons (A2.2's pod mapping, A2.4-a's")
    print("  voltage), not new spend.")

    # ── 5. the 415 vs 480 copper claim, in ratings not amps ─────────────────
    h1("5 - Testing A2.4's '14 % less copper' claim in RATINGS")
    def pick_cu(a):
        for nm, amp in NEC_310_16_CU75:
            if amp >= a:
                return nm, NEC_310_16_CU75.index((nm, amp))
        return "over 600 kcmil", len(NEC_310_16_CU75)

    print(f"  {'element':<30}{'A @415':>9}{'part':>12}{'A @480':>9}{'part':>12}"
          f"{'step saved':>14}")
    saved = 0
    # The rack whip is CABLE, not busway -- size it on NEC 310.16, not on a
    # busway catalogue.  Getting this wrong hides the one place 480 V does buy
    # a smaller part.
    a4 = amps(RACK_PEAK_KW, V_ALT) * NEC_CONT
    a8 = amps(RACK_PEAK_KW, V_LL) * NEC_CONT
    n4, i4 = pick_cu(a4); n8, i8 = pick_cu(a8)
    saved += i4 - i8
    print(f"  {'rack whip (peak), cable':<30}{a4:>9.0f}{n4:>12}"
          f"{a8:>9.0f}{n8:>12}"
          f"{(str(i4-i8) + ' size(s)' if i4 != i8 else 'same'):>14}")
    for lab, kw in (("pod busway (peak)", RACK_PEAK_KW * RACKS_PER_POD),
                    ("2-pod secondary", mva_per_unit * 1e3)):
        a4 = amps(kw, V_ALT) * NEC_CONT
        a8 = amps(kw, V_LL) * NEC_CONT
        s4, s8 = pick(a4), pick(a8)
        step = (BUSWAY_RATINGS.index(s4) - BUSWAY_RATINGS.index(s8)
                if s4 in BUSWAY_RATINGS and s8 in BUSWAY_RATINGS else 0)
        saved += step
        print(f"  {lab:<30}{a4:>9.0f}{(str(s4) + ' A'):>12}"
              f"{a8:>9.0f}{(str(s8) + ' A'):>12}"
              f"{(str(step) + ' step(s)' if step else 'same'):>14}")
    print()
    print(f"  ** FINDING A2.5-4 — the 14 % current reduction is real but it")
    print(f"  only converts into a smaller PART where it happens to cross a")
    print(f"  catalogue boundary.  Total size steps saved across the ladder: {saved}. **")
    print(f"  It lands on the whip -- {N_HALLS*PODS_PER_HALL*RACKS_PER_POD} of them campus-wide, so one")
    print(f"  conductor size IS worth having -- and on the pod busway.")
    print("  Amps are continuous; sections are quantised.  The honest way to")
    print("  claim the 480 V benefit is as HEADROOM inside the same section")
    print("  plus the I^2R saving above -- not as a smaller bill of materials.")

    # ── 6. MV side ──────────────────────────────────────────────────────────
    h1("6 - MV SIDE: the 34.5 kV feeder to each unit substation")
    i_mv = amps(mva_per_unit * 1e3, MV_KV * 1000)
    print(f"  {mva_per_unit*1e3:.0f} kVA at {MV_KV:.1f} kV = {i_mv:.1f} A per unit")
    print(f"  x{NEC_CONT:.2f} continuous = {i_mv*NEC_CONT:.1f} A")
    print(f"  A 1/0 AWG 35 kV shielded cable is rated ~185 A in duct "
          f"(NEC 310.60(C)(77)) -- {i_mv*NEC_CONT/185*100:.0f} % utilised.")
    print()
    print("  ** FINDING A2.5-5 — the MV feeder is not ampacity-limited at all;")
    print("  it is limited by minimum bending radius, shield-grounding practice")
    print("  and fault-withstand.  The conductor will be chosen for SHORT-")
    print("  CIRCUIT withstand against A2.3's duty, not for load current. **")
    print(f"  A whole HALL at {HALL_MVA:.2f} MVA is only "
          f"{amps(HALL_MVA*1e3, MV_KV*1000):.0f} A at {MV_KV:.1f} kV -- which is")
    print("  the quantitative reason A2.1's 34.5 kV decision makes the MV")
    print("  distribution trivial and pushes all the difficulty to the LV plane.")

    # ── 7. what is still owed ───────────────────────────────────────────────
    h1("7 - WHAT A2.5 DOES NOT CLOSE")
    print("  1. Busway resistance is an ASSUMPTION (8 uohm/m).  Every loss")
    print("     number above scales linearly with it.  Needs a manufacturer")
    print("     document before the final package.")
    print("  2. L_ESS (bus 4 -> 5) is STILL A PLACEHOLDER at r=0.001, x=0.004 pu.")
    print("     A2.2 derived the four LOAD feeders only.  Surfaced by the A2.6")
    print("     feeder_sync guard.  Owed to Track C.")
    print("  3. Busway fault withstand against A2.3's LV duty (58.7 kA worst")
    print("     case at 480 V / 3000 kVA) is a SEPARATE rating from ampacity")
    print("     and has not been checked here.")
    print("  4. Ambient derate.  A2.2-b put the unit substations OUTDOORS at a")
    print("     hot-dry site; busway inside the hall is conditioned, but the")
    print("     secondary run between them is not.")

    print("\n" + "=" * 92)


if __name__ == "__main__":
    main()
