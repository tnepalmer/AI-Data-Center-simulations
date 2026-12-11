#!/usr/bin/env python3
"""
A1.5 - Tier collapse and the critical-load curve.

Two outputs:

  (1) TIER COLLAPSE. A1.1-A1.4 produce a component-level load model. ANDES
      consumes tiers. This collapses one into the other and states the
      dynamic character of each tier.

  (2) CRITICAL-LOAD CURVE. The number Track C3 is blocked on. Not a scalar:
      critical load is a decreasing staircase through checkpoint, GPU
      shutdown, thermal decay and idle hold. The deliverable is the ENERGY
      INTEGRAL to reach a safe state, in MWh - not "hours at a constant MW".

Author: Track A / A1.5   Date: 2026-09-02
"""

# ===========================================================================
# INPUTS FROM A1.1 - A1.4
# ===========================================================================
RACKS              = 1408
GPUS               = 101376
IT_MW              = 199.9      # rack PDU plane, full training
NETWORK_MW         = 16.5       # out-of-rack fabric + storage
BOP_MW             = 0.3
COOLING_RATIO      = 0.10
COOLING_TAU_S      = 130.0
COOLING_FLOOR_MW   = 1.0
DIST_LOSS_FRAC     = 0.0151
STORED_HEAT_MWH_TH = 10.9       # A1.3: secondary + primary loop inventory

# Per-rack point-of-load line items from A1.1, in kW
POL_KW = {
    "GPU":      100.80,
    "CPU":        9.00,
    "NVLink":     8.70,
    "NIC":        3.24,
    "DPU":        1.98,
    "Storage":    1.01,
    "OOB":        0.20,
}
FAN_KW_RACK        = 2.70
ETA_VR             = 0.93
ETA_PSU            = 0.965

# ===========================================================================
# PHASE ASSUMPTIONS  (all flagged in the doc)
# ===========================================================================
# Checkpoint: 14 bytes per parameter; a published 800B-parameter production run
# shows a MEDIAN CHECKPOINT DURATION of 3.6 minutes. Emergency checkpoint is
# taken as the same, conservatively - a flash/local checkpoint is faster but
# is not durable off-node, which a site shutdown requires.
T_CHECKPOINT_S     = 240.0
# During a sustained checkpoint the GPUs are in an I/O-wait phase; published
# measurement is that communication-phase GPU power is "close to idle power".
GPU_IDLE_FRAC      = 0.15       # conservative: HBM refresh, not suspended
NVLINK_IDLE_FRAC   = 0.50       # no collectives, fabric still up

T_GPU_SHUTDOWN_S   = 120.0      # orderly power-down after checkpoint lands
T_THERMAL_DECAY_S  = 1200.0     # pump the loops down

# Idle hold: what must run to keep the site restartable and the data safe
HOLD_MGMT_MW       = 2.0        # storage arrays, management plane, OOB


def pdu_from_pol(pol_kw_rack, fan_frac=1.0):
    """Convert a per-rack point-of-load figure to campus MW at the rack PDU."""
    dc = pol_kw_rack / ETA_VR + FAN_KW_RACK * fan_frac
    return dc / ETA_PSU * RACKS / 1000.0


def it_full():
    return pdu_from_pol(sum(POL_KW.values()))


def it_checkpoint():
    """IT load while the cluster is writing a checkpoint."""
    p = dict(POL_KW)
    p["GPU"] *= GPU_IDLE_FRAC
    p["NVLink"] *= NVLINK_IDLE_FRAC
    # CPU, NIC, DPU, in-rack storage and OOB stay at full - they are what is
    # doing the work during a checkpoint.
    return pdu_from_pol(sum(p.values()))


def it_racks_off():
    """After orderly shutdown: management plane only, racks de-energised."""
    return pdu_from_pol(POL_KW["OOB"], fan_frac=0.0)


# ===========================================================================
# TIER COLLAPSE
# ===========================================================================
def tiers():
    it = IT_MW
    cool = (it + NETWORK_MW) * COOLING_RATIO       # cooling sees IT + network
    sub = it + cool + NETWORK_MW + BOP_MW
    loss = sub * DIST_LOSS_FRAC
    return [
        ("T1  IT at the rack PDU", it, "FAST",
         "slews at the collective rate, 0.5-1.5 Hz, +/-30 %"),
        ("T2  Cooling", cool, f"SLOW tau={COOLING_TAU_S:.0f} s",
         "first-order lag; floor 1.0 MW; 7.9 MW non-sheddable"),
        ("T3  Network + storage", NETWORK_MW, "FLAT",
         "optics traffic-independent; only ~0.5 MW of ASIC swing"),
        ("T4  Facility BOP", BOP_MW, "FLAT",
         "lighting, security, admin HVAC, exterior"),
        ("T5  Distribution losses", loss, "FAST (instantaneous)",
         "I2R follows load with no lag - CHECK ANDES DOUBLE-COUNT"),
    ], sub + loss


# ===========================================================================
# CRITICAL-LOAD CURVE
# ===========================================================================
def cooling_at(t_s, heat_frac_now):
    """Cooling electrical MW at time t after the IT step, first-order lag from
    the pre-event value toward the new steady value."""
    import math
    pre = (IT_MW + NETWORK_MW) * COOLING_RATIO
    target = max(COOLING_FLOOR_MW,
                 (IT_MW * heat_frac_now + NETWORK_MW) * COOLING_RATIO)
    return target + (pre - target) * math.exp(-t_s / COOLING_TAU_S)


def critical_curve(hold_fabric=True):
    """Piecewise phases. Returns rows and the energy integral in MWh."""
    import math
    rows = []
    t0 = 0.0

    # --- Phase 0: checkpoint -------------------------------------------------
    it_ck = it_checkpoint()
    hf = it_ck / IT_MW
    # average cooling across the phase
    n = 60
    cool_avg = sum(cooling_at(T_CHECKPOINT_S * i / n, hf)
                   for i in range(n + 1)) / (n + 1)
    p0 = it_ck + cool_avg + NETWORK_MW + BOP_MW
    p0 += p0 * DIST_LOSS_FRAC
    rows.append(("0  Checkpoint", T_CHECKPOINT_S, it_ck, cool_avg,
                 NETWORK_MW, p0))

    # --- Phase 1: orderly GPU shutdown --------------------------------------
    it_off = it_racks_off()
    cool_start = cooling_at(T_CHECKPOINT_S, hf)
    cool_avg1 = sum(cooling_at(T_CHECKPOINT_S + T_GPU_SHUTDOWN_S * i / n, 0.0)
                    for i in range(n + 1)) / (n + 1)
    cool_avg1 = max(cool_avg1, COOLING_FLOOR_MW)
    p1 = it_off + cool_avg1 + NETWORK_MW + BOP_MW
    p1 += p1 * DIST_LOSS_FRAC
    rows.append(("1  GPU shutdown", T_GPU_SHUTDOWN_S, it_off, cool_avg1,
                 NETWORK_MW, p1))

    # --- Phase 2: thermal decay ---------------------------------------------
    t_base = T_CHECKPOINT_S + T_GPU_SHUTDOWN_S
    cool_avg2 = sum(max(COOLING_FLOOR_MW,
                        cooling_at(t_base + T_THERMAL_DECAY_S * i / n, 0.0))
                    for i in range(n + 1)) / (n + 1)
    net2 = NETWORK_MW if hold_fabric else HOLD_MGMT_MW
    p2 = it_off + cool_avg2 + net2 + BOP_MW
    p2 += p2 * DIST_LOSS_FRAC
    rows.append(("2  Thermal decay", T_THERMAL_DECAY_S, it_off, cool_avg2,
                 net2, p2))

    energy = sum(p * (dt / 3600.0) for _, dt, _, _, _, p in rows)

    # --- Phase 3: indefinite hold (rate, not energy) -------------------------
    hold = COOLING_FLOOR_MW + (NETWORK_MW if hold_fabric else HOLD_MGMT_MW) \
        + BOP_MW + it_off
    hold += hold * DIST_LOSS_FRAC
    return rows, energy, hold


if __name__ == "__main__":
    W = 78
    print("=" * W)
    print("A1.5  TIER COLLAPSE AND CRITICAL-LOAD CURVE")
    print("=" * W)

    print(f"\n[IT LOAD STATES]  campus, at the rack PDU")
    print(f"  Full training                   {it_full():>8.1f} MW")
    print(f"  Writing a checkpoint            {it_checkpoint():>8.1f} MW"
          f"   ({it_checkpoint()/it_full()*100:.0f} % of full)")
    print(f"  Racks de-energised              {it_racks_off():>8.2f} MW")

    t, total = tiers()
    print(f"\n[TIER COLLAPSE]  what ANDES consumes")
    print(f"  {'Tier':<28s}{'MW':>8s}  {'Character':<22s}")
    print(f"  {'':-<28s}{'':->8s}  {'':-<22s}")
    for name, mw, char, note in t:
        print(f"  {name:<28s}{mw:>8.1f}  {char:<22s}")
        print(f"  {'':<28s}{'':>8s}  {note}")
    print(f"  {'':-<28s}{'':->8s}")
    print(f"  {'FACILITY TOTAL':<28s}{total:>8.1f} MW")
    fast = t[0][1] + t[4][1]
    print(f"\n  Fast-slewing (T1 + T5)          {fast:>8.1f} MW"
          f"   {fast/total*100:.1f} % of facility")
    print(f"  Lagged (T2)                     {t[1][1]:>8.1f} MW")
    print(f"  Flat (T3 + T4)                  {t[2][1]+t[3][1]:>8.1f} MW")

    print(f"\n[THE STEP THE RIDE-THROUGH ITSELF CREATES]")
    drop = it_full() - it_checkpoint()
    print(f"  Starting a checkpoint drops IT by {drop:.1f} MW in seconds.")
    print(f"  That is {drop/total*100:.0f} % of facility load, and it is the LARGEST")
    print(f"  single step anywhere in the S1-S7 set - larger than any modelled")
    print(f"  disturbance. It is a LOAD REJECTION, so it drives frequency UP,")
    print(f"  on an island already carrying latched UFLS shed from the trip.")

    for hold_fabric in (True, False):
        rows, energy, hold = critical_curve(hold_fabric)
        lab = "FABRIC HELD UP" if hold_fabric else "FABRIC SHED AFTER CHECKPOINT"
        print(f"\n[CRITICAL-LOAD CURVE  --  {lab}]")
        print(f"  {'Phase':<18s}{'dur s':>7s}{'IT':>8s}{'Cool':>8s}"
              f"{'Net':>7s}{'TOTAL':>9s}{'MWh':>8s}")
        for name, dt, it_, cl, nt, p in rows:
            print(f"  {name:<18s}{dt:>7.0f}{it_:>8.1f}{cl:>8.1f}"
                  f"{nt:>7.1f}{p:>9.1f}{p*dt/3600:>8.2f}")
        print(f"  {'':-<65s}")
        print(f"  ENERGY TO REACH A SAFE STATE{energy:>37.1f} MWh")
        print(f"  Indefinite hold rate after that{hold:>34.1f} MW")

    print(f"\n[WHY THIS REFRAMES C3]")
    _, e_held, h_held = critical_curve(True)
    _, e_shed, h_shed = critical_curve(False)
    print(f"  The Rev C framing was 'usable MWh / critical MW = hours'.")
    print(f"  With a 200 MWh fleet that gave ~5.3 h against a flat 37.9 MW.")
    print(f"  The real requirement to get the GPUs down safely is")
    print(f"  {e_shed:.0f}-{e_held:.0f} MWh - roughly {e_held/200*100:.0f} % of that fleet.")
    print(f"  ENERGY IS NOT THE BINDING CONSTRAINT. Two things are:")
    print(f"    1. POWER in the first seconds, before the checkpoint drop lands.")
    print(f"    2. The HOLD DECISION - {h_shed:.1f} MW vs {h_held:.1f} MW indefinitely,")
    print(f"       which is a restart-time trade, not a physics limit.")
    print(f"  At {h_held:.1f} MW the 200 MWh fleet holds "
          f"{200/h_held:.0f} h; at {h_shed:.1f} MW, {200/h_shed:.0f} h.")
    print("=" * W)
