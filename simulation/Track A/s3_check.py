#!/usr/bin/env python3
"""
A4.0 - Does S3 (cooling failure) still test anything?

Checked before A4.2 because if S3 no longer creates a meaningful disturbance,
"re-parameterise S3" is the wrong task - the right one is "replace it".

Three questions:
  1. Is S3's cooling profile derived from the constants, or frozen?
  2. How big is its disturbance under the corrected load model?
  3. Is its FAILURE MODE - CRAC/CRAH compressor cycling - even physical in a
     direct-to-chip liquid-cooled plant?

Author: Track A / A4.0   Date: 2026-09-03
"""

# ---------------------------------------------------------------------------
# S3 as written (smr_bess_sim_v13.scenario_3_cooling_failure)
# ---------------------------------------------------------------------------
S3_GPU_MW        = 140.0     # "GPU stays constant"
S3_COOL_BASE     = 55.0      # hardcoded literal
S3_OSC_AMPS      = (20.0, 10.0, 5.0)   # three sine terms, MW
S3_CLIP          = (15.0, 100.0)

OLD_RATIO, NEW_RATIO = 0.38, 0.10
OLD_NET_B, NEW_NET_B = 18.0, 16.5
OLD_NET_F, NEW_NET_F = 0.03, 0.003
OLD_BOP,   NEW_BOP   = 6.0, 0.3
OLD_RECT,  NEW_RECT  = 0.97, 1.0

# From A1: campus and thermal
IT_CAMPUS_MW     = 199.9
HALL_MW          = 24.99
POD_MW           = 1.136
RACKS            = 1408
GPUS             = 101376
GPU_TDP_W        = 1400.0

# Cold-plate thermal mass, per GPU.  ASSUMPTION, but bounded:
CU_MASS_KG       = 0.50      # copper cold plate
CU_CP            = 400.0     # J/kg.K
COOLANT_MASS_KG  = 0.10      # trapped coolant in the plate
COOLANT_CP       = 3850.0    # 25% PG/water
T_SUPPLY_C       = 45.0      # ASHRAE W45
T_THROTTLE_C     = 90.0      # GPU thermal throttle
T_SHUTDOWN_C     = 105.0     # hard shutdown


def band(base, amps, clip):
    a = sum(amps)
    return max(clip[0], base - a), min(clip[1], base + a), a


if __name__ == "__main__":
    W = 78
    print("=" * W)
    print("A4.0  IS S3 STILL A SCENARIO?")
    print("=" * W)

    print("\n[1] IS S3's COOLING DERIVED, OR FROZEN?")
    implied = S3_COOL_BASE / S3_GPU_MW
    print(f"  S3 hardcodes cool_base = {S3_COOL_BASE:.0f} MW at GPU = {S3_GPU_MW:.0f} MW")
    print(f"  implied ratio                     {implied:.3f}")
    print(f"  OLD COOLING_RATIO_BASE            {OLD_RATIO:.3f}   -> "
          f"{'MATCHES - derived from the old constant, then frozen' if abs(implied-OLD_RATIO)<0.03 else 'no match'}")
    print(f"  NEW COOLING_RATIO_BASE            {NEW_RATIO:.3f}   -> correct value is "
          f"{S3_GPU_MW*NEW_RATIO:.1f} MW")
    print(f"\n  ** This is a THIRD copy of the load model. **")
    print(f"  smr_bess_sim_v13 constants (patched A1.7) -> andes_base_v13 LOAD_S* dicts")
    print(f"  (patched A1.8) -> and now S3's literal cooling array, still stale.")
    print(f"  A1.8's `load_model_sync` check does NOT cover the scenario builders.")

    print("\n[2] HOW BIG IS THE DISTURBANCE?")
    lo_o, hi_o, amp_o = band(S3_COOL_BASE, S3_OSC_AMPS, S3_CLIP)
    scale = (S3_GPU_MW * NEW_RATIO) / S3_COOL_BASE
    new_base = S3_GPU_MW * NEW_RATIO
    lo_n, hi_n, amp_n = band(new_base, [a * scale for a in S3_OSC_AMPS], S3_CLIP)

    old_tot = S3_GPU_MW / OLD_RECT + S3_COOL_BASE + (OLD_NET_B + S3_GPU_MW * OLD_NET_F) + OLD_BOP
    new_tot = S3_GPU_MW / NEW_RECT + new_base + (NEW_NET_B + S3_GPU_MW * NEW_NET_F) + NEW_BOP

    print(f"  {'':<28}{'as written':>14}{'corrected':>14}")
    print(f"  {'cooling baseline MW':<28}{S3_COOL_BASE:>14.1f}{new_base:>14.1f}")
    print(f"  {'oscillation amplitude MW':<28}{amp_o:>14.1f}{amp_n:>14.1f}")
    print(f"  {'cooling swings between MW':<28}{f'{lo_o:.0f}-{hi_o:.0f}':>14}{f'{lo_n:.1f}-{hi_n:.1f}':>14}")
    print(f"  {'facility total MW':<28}{old_tot:>14.1f}{new_tot:>14.1f}")
    print(f"  {'swing as % of facility':<28}{amp_o/old_tot*100:>13.1f}%{amp_n/new_tot*100:>13.1f}%")
    print(f"\n  Disturbance shrinks {amp_o/amp_n:.1f}x.  For comparison:")
    print(f"    S1 training surge   80 -> 200 MW      = 120 MW step")
    print(f"    S2 islanding        +/-30% of 100 MW  =  30 MW swing")
    print(f"    S3 corrected                          = {amp_n:5.1f} MW swing")
    print(f"  -> S3 becomes the WEAKEST scenario in the set by a wide margin.")

    print("\n[3] IS THE FAILURE MODE EVEN PHYSICAL?")
    print("  S3's docstring: 'CRAC/CRAH compressor cycling causes cooling bus")
    print("  oscillations.'  That is an AIR-COOLED failure mode.")
    print("  This facility (A1.3) is direct-to-chip liquid with adiabatic dry")
    print("  coolers and a trim chiller.  There are no CRAC/CRAH units cycling.")
    print("  Its real cooling failure modes are:")
    print("    - CDU pump trip           -> one pod loses flow  ({:.1f} MW)".format(POD_MW))
    print("    - hall cooling loss       -> one hall            ({:.1f} MW)".format(HALL_MW))
    print("    - primary loop / FWS loss -> whole campus        ({:.1f} MW)".format(IT_CAMPUS_MW))
    print("  None of these oscillate.  They are step losses of FLOW, and the")
    print("  electrical consequence is small while the THERMAL one is immediate.")

    print("\n[4] HOW LONG UNTIL FLOW LOSS FORCES A SHED?")
    C = CU_MASS_KG * CU_CP + COOLANT_MASS_KG * COOLANT_CP
    dTdt = GPU_TDP_W / C
    t_throttle = (T_THROTTLE_C - T_SUPPLY_C) / dTdt
    t_shutdown = (T_SHUTDOWN_C - T_SUPPLY_C) / dTdt
    print(f"  cold-plate heat capacity  {CU_MASS_KG} kg Cu x {CU_CP} + "
          f"{COOLANT_MASS_KG} kg x {COOLANT_CP} = {C:.0f} J/K")
    print(f"  temperature rise at {GPU_TDP_W:.0f} W with no flow   {dTdt:.2f} K/s")
    print(f"  {T_SUPPLY_C:.0f} C -> {T_THROTTLE_C:.0f} C throttle        "
          f"{t_throttle:.0f} s")
    print(f"  {T_SUPPLY_C:.0f} C -> {T_SHUTDOWN_C:.0f} C shutdown       "
          f"{t_shutdown:.0f} s")
    print(f"  -> A1.3/A1.5's 'seconds of thermal margin' is ~{t_throttle:.0f} s. Quantified.")

    print("\n[5] WHAT S3 SHOULD BE")
    print(f"  A liquid-plant cooling failure is not an electrical oscillation.")
    print(f"  It is a FORCED LOAD REJECTION on a thermal deadline:")
    print(f"    t=0    hall loses cooling flow  (electrical change: -{HALL_MW*NEW_RATIO:.1f} MW, trivial)")
    print(f"    t~{t_throttle:.0f} s  {HALL_MW:.0f} MW of GPU must trip or the hardware is damaged")
    print(f"    -> a {HALL_MW:.0f} MW load rejection, driving frequency UP")
    print(f"  That is the SAME direction as the checkpoint case we just parked")
    print(f"  outside the sweep - and S3 can carry it INSIDE the sweep at no")
    print(f"  extra run cost, because S3 already exists in all 81 combos.")
    print(f"\n  Bounding variant: primary-loop loss -> {IT_CAMPUS_MW:.0f} MW on the same clock.")
    print("=" * W)
