#!/usr/bin/env python3
"""
============================================================
  AI Data Center SMR / BESS Microgrid Simulation  v10
============================================================
  UPGRADES from v9 (v10):
    1. ESS catalogue rebuilt from manufacturer datasheets — 9 options
       (3 chemistries x 3 fleet sizes) keyed off real unit counts.
    2. Slow-layer dispatch: ramp-lag compensation, peak-shave around
       SMR comfort setpoint, and SOC-recovery branch.
    3. Battery life: Equivalent Full Cycles (EFC) per scenario replaces
       SOC-swing penalty in the ESS endurance category.
    4. ANDES import: now imports from andes_base_v13 (unified engine).

  Inherited from v9:
    1. copy_network deep-copy fix (pandapower internal state preserved)
    2. Portable OUTPUT resolution — no hardcoded Windows paths
    3. 16-metric weighted scoring with frequency clamps

  UPGRADES from v6 (v7, inherited):
    1. Frequency: surplus-gen droop clamped — eliminates 62 Hz
       startup artifact (governor absorbs excess, max +0.3 Hz)
    2. Scoring:   6 new differentiating sub-metrics added:
         - Ramp tracking error (power adequacy)
         - Frequency deviation integral (freq stability)
         - Frequency settle time (freq stability)
         - Voltage regulation band (voltage quality)
         - Average thermal margin (thermal compliance)
         - ESS cycling depth (ESS endurance)
    3. Scoring:   tighter denominators on existing metrics to
       spread scores and break ties between similar configs
    4. Scoring:   over-frequency scoring narrowed to ±0.3 Hz
       (was ±1.0 Hz) to match corrected freq model

  Inherited from v6:
    - NatriumSMR decay-heat scram floor ~24 MW
    - NatriumSMR TES bridge active post-SCRAM
    - NatriumSMR inertia H = 5.2 s
    - TES SOC reserve 20% for freq response
    - Virtual-inertia injection from TES on df<0
    - Physics-based ROCOF (swing eq.)
    - ANDES import from andes_base_v13 (unified engine)

  BUS TOPOLOGY
  ────────────
    b1  SMR Gen Bus         13.8  kV   Natrium output (reactor + TES)
    b2  Main Substation     138   kV   Behind-the-meter metering point
    b3  Grid Tie            138   kV   Utility interconnect
    b4  Data Centre MV      34.5  kV   Internal MV distribution (A2.1-a)
    b5  ESS Bus             34.5  kV   Slow BESS (LFP / Na-ion)
    b6  Cooling Plant       4.16  kV   Chillers, towers, CDU pumps
    b7  IT / Network        0.48  kV   Switches, storage, NVMe
    b8  GPU Rack Bus        0.48  kV   480 VAC — GPU racks + fast ESS (A2.4-a)
    b9  Facility BOP        0.48  kV   Lighting, security, offices

  LOAD BUDGET (typical steady-state)
  ──────────────────────────────────
    GPU compute    150-200 MW   b8   480 VAC  (dynamic — training/inference)
    Cooling         55- 80 MW   b6   4.16 kV  (tracks GPU with 3-5 min lag)
    Network/storage 15- 25 MW   b7   480 VAC  (mostly constant)
    Facility BOP     5- 10 MW   b9   480 VAC  (constant)
    ─────────────────────────────
    Total          225-315 MW

  RECTIFIER
  ─────────
    None modelled (RECTIFIER_EFF = 1.0, decision A1.9-d): P_IT is the rack-PDU
    AC input on the 480 VAC GPU bus.  The 800 VDC plane was rejected (A2.4-a).
    (M-2, code audit 16 Oct 2026: this block and the bus tables described the
    pre-v13 13.8 kV / 800 VDC design.)

  BUS TOPOLOGY
  ────────────
    b1  SMR Gen Bus         13.8  kV   SMR output (reactor + TES for Natrium)
    b2  Main Substation     138   kV   Behind-the-meter metering point
    b3  Grid Tie            138   kV   Utility interconnect
    b4  Data Centre MV      34.5  kV   Internal MV distribution (A2.1-a)
    b5  ESS Bus             34.5  kV   Slow BESS (LFP / Na-ion)
    b6  Cooling Plant       4.16  kV   Chillers, towers, CDU pumps
    b7  IT / Network        0.48  kV   Switches, storage, NVMe
    b8  GPU Rack Bus        0.48  kV   480 VAC — GPU racks + fast ESS (A2.4-a)
    b9  Facility BOP        0.48  kV   Lighting, security, offices

  LOAD BUDGET (typical steady-state)
  ──────────────────────────────────
    GPU compute    150-200 MW   b8   480 VAC  (dynamic — training/inference)
    Cooling         55- 80 MW   b6   4.16 kV  (tracks GPU with 3-5 min lag)
    Network/storage 15- 25 MW   b7   480 VAC  (mostly constant)
    Facility BOP     5- 10 MW   b9   480 VAC  (constant)
    ─────────────────────────────
    Total          225-315 MW
============================================================
"""

import math
import numpy as np
import warnings
import os as _os

warnings.filterwarnings("ignore")

import matplotlib
if _os.path.isdir("/mnt/user-data/outputs"):
    matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    import pandapower as pp
    import logging as _logging
    _logging.getLogger("pandapower").setLevel(_logging.CRITICAL)
    _logging.getLogger("pandapower.powerflow").setLevel(_logging.CRITICAL)
    _PP_AVAILABLE = True
except ImportError:
    _PP_AVAILABLE = False
    print("  WARNING: pandapower not found — power flow disabled.")

try:
    from andes_base_v13 import (andes_frequency_pass, _ANDES_OK as _ANDES_FREQ_OK,
                           enable_parallel as _andes_enable_parallel)
    _ANDES_AVAILABLE = _ANDES_FREQ_OK
except ImportError:
    _ANDES_AVAILABLE = False
    _andes_enable_parallel = None
    print("  WARNING: andes_base_v13 not found — using droop fallback.")

# ── Constants ─────────────────────────────────────────────────────────────────
DT_S    = 60.0        # slow-layer timestep (seconds)
DT_INTG = 1.0         # fast-layer integration step
N_INTG  = int(DT_S / DT_INTG)

FREQ_NOMINAL    = 60.0
GOVERNOR_DROOP  = 0.05   # v10: legacy default; per-reactor R lives on each SMR

# ── C-1 option 1 (code audit, Nathan 15 Oct 2026): what pass 1's frequency is ─
# Pass 1's governor placeholder sat at +0.09 Hz whenever generation exceeded
# load (the v7 surplus clamp x droop), with the tie closed -- where the grid
# holds 60.00 -- and islanded, where ANDES runs secondary restoration and this
# layer had none.  With DISPATCH_FREQ_C1:
#   grid-tied (scenario not islanded AND CB_GRID closed): exactly 60.00 Hz;
#   islanded: the droop target plus a secondary-restoration term with ANDES's
#   own loop constants (andes_v13.SEC_*: Ki 0.005/step at 1/30 s = 0.15 /s,
#   10 mHz deadband, +-0.05 pu = +-3 Hz authority, frozen once the reactor
#   has scrammed), read at call time -- not copied.
# Off = the published placeholder, bit for bit.  Same switch as the pipeline's
# ANDES_WINDOW_AT_EVENT: the two halves of C-1 are one decision.
DISPATCH_FREQ_C1 = _os.environ.get("ANDES_WINDOW_AT_EVENT", "1") != "0"   # default ON from 15 Oct (C1-a)

# ── Decision A-imp (Nathan, 15 Oct 2026): architecture A imports while tied ──
# The dispatch layer had no grid import: a grid-tied shortfall (SMR + storage
# below load) was counted as UNMET load, while the power flow already balanced
# it on the grid slack and C-1 already holds frequency at 60.00 Hz there.  The
# only place import existed was S7b's adequacy layer.  With this switch, while
# grid-tied (scenario not islanded AND CB_GRID closed) the shortfall is
# imported -- recorded as `grid_import_mw` -- and unmet is zero.  No tie rating
# exists anywhere in the model, so the import is the shortfall itself; Track D
# bills firm service on the full facility MW.  Architecture B is never tied,
# so it cannot move.  Off = the published accounting, bit for bit.
DISPATCH_GRID_IMPORT = _os.environ.get("DISPATCH_GRID_IMPORT", "1") != "0"   # default ON from 15 Oct (A-imp)


def _dispatch_sec_params():
    """ANDES's secondary-loop constants, in dispatch units (Hz, per second)."""
    import andes_v13 as _a
    # The per-step Ki is integrated once per fixed TDS step, and the sweep runs
    # at ANDES_TSTEP_SWEEP (1/30 s) -- NOT ANDES_DT (1/60), which run_tds never
    # used (C2-int).  0.005 / (1/30) = 0.15 /s, as andes_v13 documents.
    ki = float(_a.SEC_KI_STEP) / float(_a.ANDES_TSTEP_SWEEP)
    return dict(enabled=bool(_a.SEC_ENABLED), ki_per_s=ki,
                db_hz=float(_a.SEC_DB_HZ), clamp_hz=float(_a.SEC_CLAMP_PU) * FREQ_NOMINAL)
FREQ_NERC_ALERT = 59.5
FREQ_UFLS_S1    = 59.3
FREQ_UFLS_S2    = 58.5
# A4-e reconciliation (7 Oct 2026): cumulative GPU-tier shed fractions the 60-s
# dispatch layer applies at UFLS stage 1 / stage 2.  (0.07, 0.14) is the
# published value every stored run used; the ANDES relay layer sheds 10 % then a
# further 15 % (andes_v13.UFLS_STAGES).  Measured and dispositioned in
# Track A/A4e_ufls_reconciliation.md -- change only with a re-sweep.
# FP-2b (Final processes, 17 Oct 2026): the alignment A4-e scheduled for the
# A4-d re-sweep lands with it -- the dispatch layer now sheds what the ANDES relay
# layer sheds, 10 % then 25 % cumulative.  0 = the published (0.07, 0.14).
UFLS_DISPATCH_ALIGNED = _os.environ.get("UFLS_DISPATCH_ALIGNED", "1") != "0"
UFLS_DISPATCH_SHED = (0.10, 0.25) if UFLS_DISPATCH_ALIGNED else (0.07, 0.14)
# FP-1 (Final processes, 17 Oct 2026): the main transformer is the adopted
# A2.3-d bank with its on-load tap changer.  The SAME numbers live in
# andes_v13 (regression check upstream_z_sync).  0 = the published T2
# (one unit, 6 %Z on max(1.3 x rated, 400) MVA, no tap).
UPSTREAM_Z_DERIVED = _os.environ.get("UPSTREAM_Z_DERIVED", "1") != "0"
MAIN_XFMR_MVA = 400.0
MAIN_XFMR_VK = 15.0
MAIN_XFMR_VKR = 0.5
OLTC_V_TARGET = 1.0
OLTC_STEP = 0.00625
OLTC_STEPS = 16
# FP-1: an OLTC does not reach the ideal tap at once.  Typical settings are a
# first-step time delay of ~30 s and ~10 s per further step, so in one 60 s
# dispatch step it can move at most 3 positions (ASSUMPTION, a setting choice --
# IEEE C57.131 leaves it to the user).  The tap carries over between steps;
# at the start of a scenario it is settled (steady state before the event).
OLTC_MAX_MOVES_PER_STEP = 3
# FP-2 (Final processes, 17 Oct 2026; closes A4-d): fs_settle is continuous.
# The settle time was counted to the first whole dispatch minute inside
# +/-0.05 Hz, so a sample at 0.0501 Hz instead of 0.0499 Hz cost a full minute,
# 0.4 points -- it once flipped 30 verdicts on 0.3 mHz.  The crossing is now
# interpolated between the two samples either side of the threshold, so the
# term moves smoothly with frequency.  0 = the published whole-minute count.
FS_SETTLE_CONTINUOUS = _os.environ.get("FS_SETTLE_CONTINUOUS", "1") != "0"
# FP-4 (17 Oct 2026): f_min / f_max read the ANDES window's own extremes as well
# as the per-step envelope (which keeps one signed value per 60 s step).
FREQ_ENVELOPE_BOTH = _os.environ.get("FREQ_ENVELOPE_BOTH", "1") != "0"

# ── FP-18 (21 Oct 2026): sync-check at the tie ───────────────────────────────
# Reconnection was a breaker close at `reconnect_min` whatever the island was
# doing.  Under the switch the tie breaker carries a sync-check element (25):
# it closes only when the island is inside the closing window, and retries each
# minute until it is.  Window: IEEE 1547-2018 Table 39 for aggregate DER above
# 1,500 kVA -- slip <= 0.1 Hz, voltage difference <= 3 %, angle <= 10 deg.  At a
# 0.1 Hz slip the angle passes through +/-10 deg every 10 s, so on a 60 s step
# the angle condition is met within the step whenever the slip one is; it is
# not modelled separately.  The island is judged on the step before the close.
# S2 never recloses inside its 120-min horizon, so only S7a is affected.
SYNC_CHECK = _os.environ.get("SYNC_CHECK", "1") != "0"   # published from FP2 (22 Oct)
SYNC_DF_HZ = 0.1
SYNC_DV_PU = 0.03

# ── FP-9 (21 Oct 2026): a second transient window ────────────────────────────
# Each scenario ran ONE ANDES window, on its fastest event.  Screened against
# the timescale rule (andes_dyn docstring) for a second event on the 1-120 s
# scale inside the same scenario:
#   S1   YES: the collective oscillation recurs at full training load
#        (~200 MW from ~minute 100), where the reactor has least headroom; the
#        first window sits at minute 30 on an 80 MW base.
#   S4   no: after the inrush, the staggered boot is 1.9 MW/min.
#   S6   no: the minute-80 rebound is inference arriving, 0.5 MW/s initial slope.
#   S5   no: the three training bursts are identical; one window covers them.
#   S2, S3: one event each.
#   S7a  the reclose at minute 155 -- bounded by FP-18's closing window
#        (slip <= 0.1 Hz, dV <= 3 %, angle <= 10 deg) rather than simulated.
# Under the switch S1 carries `dyn_events_2` at `dyn_at_min_2`, and the pipeline
# runs, caches (own key), merges and charges it like the first window.
SECOND_WINDOW = _os.environ.get("SECOND_WINDOW", "1") != "0"   # published from FP2 (22 Oct)
SECOND_WINDOW_S1_MIN = 120.0

# ── FP-10 (21 Oct 2026): the transient's protection outcome fed back ─────────
# The 60 s dispatch decides UFLS from its own droop frequency; ANDES decides it
# from the real transient with the 6-cycle relays.  A2.6/A4-e aligned their
# settings and block sizes, but the two can still disagree on WHETHER a stage
# operated at the event minute (a nadir 20 ms below 59.3 Hz is invisible on a
# 60 s step).  Under the switch, when they disagree the dispatch is re-run with
# ANDES's stages forced at the event minute (its own frequency test is bypassed
# for that one step), and the ANDES window is re-checked: its inputs are the
# PRE-event snapshot, so a second pass must reproduce it exactly -- that is the
# fixed-point check, recorded per run.  SoC drawn inside the window and the
# machine's output are already carried by the dispatch step that contains the
# event (the window lies inside one 60 s step), so only the shed is fed back.
DISPATCH_FEEDBACK = _os.environ.get("DISPATCH_FEEDBACK", "1") != "0"   # published from FP2 (22 Oct)
FREQ_GEN_TRIP   = 57.0
# L-5 (code audit, 16 Oct 2026): the frequency-score bounds were re-typed as
# literals in the scorer.  They are named here; the spans are written as
# literals (not 60.0 - 59.3, which is 0.7000000000000028) so the score
# arithmetic is bit-identical, and asserted against the thresholds instead.
FREQ_SCORE_UNDER_SPAN_HZ = 0.7     # f_min scored from FREQ_UFLS_S1 up to nominal
FREQ_SCORE_OVER_HZ       = 60.3    # f_max scored from here down to nominal
FREQ_SCORE_OVER_SPAN_HZ  = 0.3
assert abs(FREQ_SCORE_UNDER_SPAN_HZ - (FREQ_NOMINAL - FREQ_UFLS_S1)) < 1e-9
assert abs(FREQ_SCORE_OVER_SPAN_HZ - (FREQ_SCORE_OVER_HZ - FREQ_NOMINAL)) < 1e-9
V_HIGH_PU       = 1.05
V_LOW_PU        = 0.95
V_TRIP_PU       = 0.90
SCORE_PASS      = 75.0
SCORE_DEGRADED  = 45.0

# ═══════════════════════════════════════════════════════════════════════════
#  A-W5-g / A-W5-h — THE SOURCED TES BASE (ONE SOURCE OF TRUTH FOR ONE TANK)
# ═══════════════════════════════════════════════════════════════════════════
#  Defined HERE, above the Natrium class, because the class derives its
#  dispatch-layer tank size from these at import time.  The full provenance,
#  the two citations, the lower-bound note and the two caveats are in the
#  A-W5-g block further down, beside `tes_deliverable_mwh`.
#
#    155 MW x 5.5 h = 852.5 MWh   derived from two sourced figures, LOWER BOUND
#
#  Both layers now read this base:
#    adequacy  -> TES_DELIVERABLE_MWH directly (deliverable ENERGY over a horizon)
#    dispatch  -> TES_CAPACITY_MWH, DERIVED from it (an SOC-tracked TANK)
TES_SOURCED_BOOST_MW  = 155.0     # sourced: 500 - 345 MWe boost tap
TES_SOURCED_BOOST_H   = 5.5       # sourced: "more than 5.5 h" -- LOWER BOUND
TES_SOURCED_IS_LOWER_BOUND = True
TES_DELIVERABLE_MWH   = TES_SOURCED_BOOST_MW * TES_SOURCED_BOOST_H   # 852.5

# What the DISPATCH layer assumes about SOC at the moment of the trip, named
# here so the adequacy/dispatch divergence is visible from one place.
TES_DISPATCH_SOC_AT_TRIP_ASSUMED = 0.70
CB_PENALTY      = 30.0    # subtracted from score on CB trip (was: zeroed to 0)

RECTIFIER_EFF   = 1.0    # A1.1: P_IT is defined at the RACK PDU INPUT (AC), so
                         # the in-rack chain (PSU 0.965 x board VR 0.930 = 0.897)
                         # is ALREADY inside the IT figure, exactly as every
                         # vendor quotes it.  was 0.97, which double-counted it.
                         # A2.4-a SELECTED 480 VAC (3000 kVA unit substations,
                         # 96 campus-wide), so RECTIFIER_EFF STAYS 1.0 and
                         # inherited item 4 is CLOSED for the W5 freeze.
                         # 800 VDC was rejected on readiness, not efficiency:
                         # it would have been ~0.985, a 3.25 MW modelled saving
                         # that sits inside the loss model's own uncertainty.
                         # Revisit only if a listed 800 VDC LV protective-device
                         # class and an MV-input rectifier at >=3 MW both exist.
                         # See Track A/A2_4_ups_topology.md.
BASE_MVA        = 500.0  # System base for per-unit (matches ANDES)

# ── MV distribution feeder impedances (A2.6 correction 1) ────────────────────
# pu on BASE_MVA at the 13.8 kV MV level.  SINGLE SOURCE with the ANDES
# branches in andes_v13.py LINES — if one moves, the other must.  Derived in
# A2.2 §3 and applied to ANDES by A2.3; the dispatch layer had no branch for
# them to land in until A2.6.  Cable-only (feeder + busway), so they stack in
# series ahead of each transformer.
MV_FEEDERS = {           # load bus : (r_pu, x_pu) — CABLE ONLY, on BASE_MVA
    # A2.8 CORRECTION.  A2.6 put A2.2's branch impedances in here on the stated
    # basis that they were "cable-only, feeder + busway, NOT feeder-plus-
    # transformer".  THAT WAS WRONG and was never checked against A2.2's own
    # derivation.  a22_unit_substation.z_pu_on_base() returns a TRANSFORMER bank
    # impedance, and it is 99.2-100.0 % of every branch total:
    #
    #     branch    xfmr x    cable x   xfmr share
    #     L_GPU     0.1462    0.00115      99.2 %
    #     L_Cool    1.1699    0.00917      99.2 %
    #     L_BOP    64.3467    0.00917     100.0 %
    #
    # The dispatch layer ALREADY models T4..T7 explicitly, so A2.6 counted every
    # transformer twice.  ANDES is unaffected: its 9-bus model has lines and no
    # transformers, so the transformer-inclusive values are correct THERE, which
    # is why feeder_sync compares against them via MV_FEEDERS_ANDES below.
    "b5": (0.00100, 0.00400),     # L_ESS — still a placeholder, see A2.5
    "b6": (0.004583, 0.009165),   # L_Cool
    "b7": (0.004583, 0.009165),   # L_Net
    "b8": (0.000573, 0.001146),   # L_GPU (8 parallel hall feeders)
    "b9": (0.004583, 0.009165),   # L_BOP
}

# The transformer-inclusive values, which are what andes_v13.LINES carries and
# what feeder_sync must compare against.  Kept here so the two layers stay
# provably related rather than accidentally different.
MV_FEEDERS_ANDES = {
    "b5": (0.00100,  0.00400),
    "b6": (0.19610,  1.34970),
    "b7": (0.22891,  1.59947),
    "b8": (0.01942,  0.13307),
    "b9": (9.19700, 64.35590),
}

# ── Per-breaker protection thresholds (v7, thermal side rebuilt by A2.6-c) ───
# Each breaker sits at a transformer or line and trips on:
#   - downstream bus voltage < v_trip (pu)
#   - a THERMAL REPLICA (IEEE C37.2 device 49) exceeding E_TRIP
# System-wide freq trips (UFLS, gen trip) still apply globally.
# Real protection coordination: downstream breakers trip before upstream.
#
# ── A2.6-c (2026-09-10) — device 49 is a replica, not a comparator ───────────
# WHAT WAS WRONG: every breaker carried `thermal_trip` as a bare percentage
# compared INSTANTANEOUSLY against transformer loading at DT_S = 60 s.  A
# transformer does not trip on one minute of 108.6 % loading; A2.2-c computed
# that excursion as a +0.68 degC hot-spot rise.  A4.9 lost 18 runs to that
# artifact.  An instantaneous element at 60 s resolution can only legitimately
# represent 4-6 pu through-fault current (IEEE C57.109 Cat II), which is a
# FAULT, not a load transient, and belongs to the ANDES layer's 50/51 domain.
#
# WHAT REPLACES IT: two first-order thermal images per transformer,
#     E(k+1) = E(k) + (K^2 - E(k)) * dt/tau        E in pu of rated rise
# with K = loading in pu of nameplate.  E is the squared-current image, so
# E = 1.0 is sustained nameplate and E = K^2 is the steady state at loading K.
# Trip if EITHER image exceeds E_TRIP.  The winding image catches short heavy
# excursions; the oil image catches long moderate ones.
#
# TIME CONSTANTS: IEC 60076-7:2018 Table 4 gives tau_winding ~ 4 min and
# tau_oil ~ 180 min for ONAN/ONAF distribution units.  Rounded here to 5 min
# and 150 min.  Both are DECLARED ASSUMPTIONS, not measurements on these units.
#
# TRIP LEVEL — decision A2.6-c, selected 2026-09-10 against a measurement:
# the replica was run over all 567 stored A4.9 runs.  Campus worst case is
# E = 1.053 on the T6 winding image (equivalent to 102.6 % sustained), and it
# occurs in S7, not in the S6 spike that produced the original 18 FAILs.
# Candidate levels and the margin each leaves over that measured worst case:
#     1.1 pu (E=1.21)  ->  1.15x   too thin to survive a load-input revision
#     1.3 pu (E=1.69)  ->  1.61x   SELECTED
#     1.5 pu (E=2.25)  ->  2.14x
#     1.8 pu (E=3.24)  ->  3.08x
# 1.3 pu sits inside IEC 60076-7 Table 3's 1.5 pu normal cyclic loading and
# well inside C57.91's 1.8 pu long-time emergency, so it is a CONSERVATIVE
# protective setting, not a loading permission.  Behaviour at the setting:
# 1.3 pu sustained asymptotes exactly to threshold and never trips; 1.5 pu
# sustained trips in 4.0 min; the S6 1.086 pu / 60 s spike reaches E = 0.956
# and does not even alarm.  See Track A/A2_6c_thermal_replica.md.
# ── A2.8-c — CAMPUS MV DISTRIBUTION LEVEL ────────────────────────────────────
# Decision A2.1-a selected 34.5 kV, rejecting 13.8 kV on FAULT DUTY: 13.8 kV
# exceeds the maximum standard 15 kV metal-clad rating (86 kA against a 63 kA
# ceiling) in 10 of 12 assumption combinations, including every grid-parallel
# case -- and grid-parallel is the base case per A4-a.
#
# Every A2.x analysis script has used 34.5 kV since (a21, a22, a23, a24, a25).
# The DISPATCH LAYER did not: it carried 13.8 kV hardcoded in nine places --
# buses b4/b5, the intermediate feeder buses, six transformer windings and the
# feeder impedance base.  The two halves of the project have been describing
# different campuses since A2.1 landed.
#
# b1 is DELIBERATELY NOT CHANGED.  A2.1 selected the campus DISTRIBUTION level;
# b1 is the generator terminal.  No synchronous machine of this rating is wound
# for 34.5 kV, and T1 steps 13.8 -> 138 kV either way.
MV_KV = 34.5                 # decision A2.1-a

THERM_TAU_W_S   = 300.0     # winding image time constant, s (IEC 60076-7 T4)
THERM_TAU_O_S   = 9000.0    # oil image time constant, s
THERM_K_TRIP_PU = 1.30      # decision A2.6-c
THERM_E_TRIP    = THERM_K_TRIP_PU ** 2      # 1.69
THERM_E_ALARM   = 1.00                      # sustained nameplate

# NOTE ON THE KEY NAME: the old field was `thermal_trip` in PERCENT.  It is
# deliberately NOT reused.  Anything still reading `thermal_trip` now raises
# KeyError instead of silently interpreting 110.0 as a per-unit trip level.
# Per-transformer levels are gone: the old 105/110/115/120 % spread had no
# stated basis, and C57.91 loading capability is a property of the insulation
# system, not of which tier a unit happens to feed.  A unit that needs its own
# level needs a stated reason, supplied as a `thermal_k_trip` override.
BREAKER_DEFS = {
    "CB_GRID": {"location": "Grid tie line",     "bus": "b3", "trafo": None,  "v_trip": 0.90},
    "CB_T1":   {"location": "T1 SMR step-up",    "bus": "b1", "trafo": "T1",  "v_trip": 0.90},
    "CB_T2":   {"location": "T2 sub step-down",  "bus": "b4", "trafo": "T2",  "v_trip": 0.90},
    "CB_T3":   {"location": "T3 ESS coupling",   "bus": "b5", "trafo": "T3",  "v_trip": 0.88},
    "CB_T4":   {"location": "T4 cooling",        "bus": "b6", "trafo": "T4",  "v_trip": 0.90},
    "CB_T5":   {"location": "T5 IT/network",     "bus": "b7", "trafo": "T5",  "v_trip": 0.88},
    "CB_T6":   {"location": "T6 GPU rectifier",  "bus": "b8", "trafo": "T6",  "v_trip": 0.90},
    "CB_T7":   {"location": "T7 facility BOP",   "bus": "b9", "trafo": "T7",  "v_trip": 0.85},
}

# ── Cooling thermal lag ───────────────────────────────────────────────────────
# Derived in Track A/A1_3_cooling_load_derivation.md.  Direct-to-chip
# liquid-cooled facility, ASHRAE W45 warm-water operation, adiabatic dry coolers
# with a trim chiller at design ambient.  Per A1.5 the ratio is referenced to
# IT + network heat, not GPU alone.
COOLING_RATIO_BASE   = 0.10   # was 0.38 - an AIR-COOLED value sitting in a
                              # liquid-cooled design.  Derived 0.0950 design-day;
                              # band 0.055 chillerless .. 0.188 full mechanical.
COOLING_RATIO_PEAK   = 0.11   # was 0.42.  Design ambient + full heat load
                              # (chiller duty share 0.40).  NOTE: this constant
                              # is not referenced anywhere in the codebase.
COOLING_LAG_TAU_S    = 130.0  # was 240.0 (undocumented "~4 min").  Power-
                              # weighted: 39 s secondary-loop transport + 80 s
                              # primary one-way + control lags.  Band 100-180 s.
COOLING_MIN_MW       = 1.0    # was 12.0 - an air-cooled plant that cannot turn
                              # down.  VFD turndown floor at IT = 0.
COOLING_CRITICAL_MW  = 7.9    # NEW (A1.3 / A1.5).  Cooling that CANNOT be shed
                              # with the GPUs: 10.9 MWh-thermal is parked in the
                              # loops and cold plates have seconds of thermal
                              # margin, so TCS + FWS pumps are critical load.
                              # NOT the same quantity as COOLING_MIN_MW.
                              # Feeds the Track C3 ride-through denominator.

# ── Facility BOP (constant) ───────────────────────────────────────────────────
FACILITY_BOP_MW      = 0.3    # was 6.0 - ~21x too large for "lighting, security,
                              # fire suppression, offices".  Derived 0.29 MW over
                              # 130,648 ft2 (A1.4).  Fire pumps and emergency
                              # lighting are STANDBY and are deliberately
                              # excluded from a steady-state tier.
                              # The old 6.0 was standing in for ELECTRICAL
                              # DISTRIBUTION LOSSES (~3.6 MW), which are load-
                              # proportional and belong in the ANDES line
                              # impedances, NOT in a flat load constant.  Those
                              # impedances are 18x understated - see
                              # Track A/A2_INHERITED_FROM_TRACK_A1.md item 3.

# ── Network / storage ─────────────────────────────────────────────────────────
# Derived in Track A/A1_4_network_and_bop.md.  OUT-OF-RACK scale-out fabric
# only: 3,520 switch chassis + 608,256 optical transceivers + front-end +
# storage.  In-rack NVLink trays, ConnectX-8 mezzanines and BlueField DPUs are
# already inside the 142 kW rack PDU figure - do not add them here.
NETWORK_BASE_MW      = 16.5   # was 18.0.  Optics are 55 % of this tier, at 90 W
                              # per GPU; LPO optics would save 4.87 MW.
                              # Decision A1.4-b CLOSED 2026-09-10: DSP optics
                              # are the design basis and 16.5 stands.  LPO is
                              # recorded as a 4.87 MW UPSIDE to be earned, not
                              # a capacity assumption - reach bites on the
                              # inter-hall runs, the LPO-MSA is a vendor MSA
                              # and not a procurement basis for a decade-lived
                              # facility, and the error is asymmetric: design
                              # high and get LPO = 4.87 MW of headroom; design
                              # low and miss = banks and busway 4.87 MW short,
                              # with A2.2 already at 95.3 % on the S6 peak.
                              # Test LRO (<20 W, IEEE 802.3 compliant) on the
                              # spine first - the standards-compliant route to
                              # most of the saving.
                              # See Track A/A1_4b_A1_5b_freeze_decisions.md
NETWORK_GPU_FRAC     = 0.003  # was 0.03 - ~11x too large.  Optics draw the same
                              # power regardless of traffic; only switch ASICs
                              # vary, by ~10 %, which is 0.5 MW not 6.0 MW.

# ── Campus block structure (A1.2) ─────────────────────────────────────────────
# From Track A/A1_LOAD_MODEL.md Rev 1.0:
#     pod  = 8 racks (one 1.3 MW in-row CDU)      1.136 MW
#     hall = 22 pods = 176 racks                 24.99 MW  <- ONE ELECTRICAL BLOCK
#     campus = 8 halls = 1,408 racks            199.9  MW IT
# The hall is the unit of everything that fails or is picked up as a lump: one
# transformer, one UFLS block, one cooling loop, one cold-load-pickup step.
N_HALLS              = 8
HALL_GPU_NAMEPLATE_MW = 24.99
# Track G (G1, 2026-10-05): campus size is applied at the boundary by
# campus_scale -- N_HALLS above stays the 8-hall BASIS every scenario builder
# and regression guard is written against.  Read campus_scale.K at call time.
import campus_scale as _cs
import andes_dyn as _dyn   # FP-11: the two-lag cooling constants live with the ANDES follower
# Track R switches that the dispatch layer must honour in step with ANDES
# (AGENTS rule 1: one decision, every layer).  Read from the fingerprinted
# module, never re-read from the environment here.
from andes_base_v13 import R_NATRIUM_TANK_FED as _R_NATRIUM_TANK_FED
import andes_v13 as _A13     # R-12: LOAD_QP, the one reactive-power table

# R-7 (Track R): a power flow that was not solved in AC is never scored as a
# perfect AC voltage.  S5 (24 h) ran a DC power flow at every step, which has
# no voltages, so every bus read 1.00 pu and every configuration took the full
# 20 voltage points; and an AC step that failed fell back to DC and was stored
# as a perfect 1.00 pu step.  Under R-7: S5 solves AC every R_S5_AC_EVERY
# minutes and its voltage terms come from those steps only; the mode of every
# step is stored (`pf_mode`); an AC solve that fails is a VOLTAGE VIOLATION
# (the collapse signal), never a 1.00 pu step.
R_PF_HONEST = _os.environ.get("R_PF_HONEST", "1") != "0"
R_S5_AC_EVERY = 10

# R-9 (Track R): the supercapacitor cabinet holds 578 Wh usable (771 Wh total),
# not 578 kWh -- the code's own comment, entered 1,000x too large.  [SOURCED:
# Skeleton SkelGrid 2.0 datasheet, 3 MW / 578 Wh usable per cabinet]
R_SUPERCAP_WH = _os.environ.get("R_SUPERCAP_WH", "1") != "0"

# R-12b (Track R): S4 is scored as the STAGED black-start procedure.  Restoration
# practice picks up 5-10 % of online capacity per step; FP-15 found S4 fails for any
# single block above about 64-83 MW at 8 halls.  The same 100 MW of re-energisation
# inrush is applied as two 50 MW blocks 30 s apart (each decaying with the same
# tau-30 s shape).  The single 100 MW block stays a reported stress test (FP-15).
R_S4_STAGED = _os.environ.get("R_S4_STAGED", "1") != "0"
S4_BLOCK_MW = 50.0
S4_BLOCK_GAP_S = 30.0

# ── A4.0c dyn_events — what happens on the 40-90 s ANDES timescale ────────────
# THE TIMESCALE RULE.  A scenario's load array is a 3-24 h DISPATCH profile; the
# ANDES window is 40-90 s.  Before A4.0c the two were never connected and five
# of seven scenarios ran their transient pass completely flat (A4.0b: 405 of 567
# runs at ~7 mHz, the numerical settling floor).
#
# The question each scenario answers here is NOT "what is my load profile" but
# "what is the FASTEST REAL EVENT inside me?"  S1's 80->200 MW over 70 min is
# 0.05 MW/s: 2 MW across a 40 s window, i.e. nothing.  Its fast event is the job
# launch, not the ramp.
#
# `dyn_at_min` says WHEN in scenario-time the event happens, so the pipeline
# snapshots the operating point there instead of at the scenario midpoint.  A
# black-start inrush evaluated against the midpoint's normal-ops load would be
# a different event from the one the scenario describes.
#
# ── A4.1/A4.2 SOURCED PARAMETERS (2026-09-03) ────────────────────────────────
# Provenance table: Track A/A4_3_provenance.md.  Class of every number is
# marked [SOURCED] / [DERIVED] / [ASSUMPTION - NO SOURCE EXISTS].
#
# Patel, Choukse, Zhang, Goiri, Warrier, Mahalingam, Bianchini (Microsoft
# Azure), "Characterizing Power Management Opportunities for LLMs in the Cloud",
# ASPLOS '24, April 2024.  Production A100-class traces; the training numbers
# are from at-scale jobs, the inference numbers from a six-week production
# serving-cluster trace (21 Jun - 2 Aug 2023).
AI_TRAIN_SWING_FRAC_2S = 0.375  # [SOURCED] Table 4: cluster training power
                                # changes by up to 37.5 % of PROVISIONED
                                # capacity within 2 s.
AI_INFER_SWING_FRAC_2S = 0.09   # [SOURCED] Table 4: same metric, inference.
                                # Inference is ~4x smoother than training —
                                # request arrival times are uncorrelated, so
                                # per-node power peaks do not align (Insight 9).
AI_GPU_IDLE_FRAC       = 0.20   # [SOURCED] Sec 4.1 Insight 2: power falls "all
                                # the way to 20 %, which corresponds to the idle
                                # power of the GPUs".
AI_TRAIN_PEAK_UTIL     = 0.97   # [SOURCED] Table 4: training peak power
                                # utilisation, 97 % of provisioned.

# Choukse et al. (Microsoft + OpenAI + NVIDIA, ~50 authors), "Power
# Stabilization for AI Training Datacenters", arXiv:2508.14318, 20 Aug 2025.
# MEASURED FFT of DGX-H100 at-scale training traces.
AI_OSC_BAND_HZ   = (0.2, 3.0)   # [SOURCED] Sec III-A / Fig. 3: oscillation
                                # energy is concentrated in 0.2-3 Hz.  The
                                # utility band of concern is 0.1-20 Hz.
AI_OSC_WORST_HZ  = 0.2          # [DERIVED] The project measured deviation
                                # FALLING as oscillation frequency rises
                                # (410 / 182 / 126 mHz at 0.5 / 1.0 / 1.5 Hz for
                                # the same amplitude), so the LOW end of the
                                # measured band is the damaging one.
AI_OSC_AMP_FRAC  = 0.30         # [SIMULATION INPUT, not a measurement]
                                # Ko & Zhu, "Wide-Area Power System Oscillations
                                # from Large-Scale AI Workloads",
                                # arXiv:2508.16457, Table I: phase power
                                # differential mu_delta = 0.3.
                                # BOUNDING CASE, deferred to a targeted study:
                                # Choukse et al. Sec II-C describes the compute
                                # phase as "close to the TDP" and the
                                # communication phase "close to the idle power",
                                # i.e. a swing approaching 1 - AI_GPU_IDLE_FRAC
                                # = 0.80, not 0.30.
#
# ⚠ CORRECTION TO A1.  This project has been citing a "published 0.5-1.5 Hz AI
# collective band".  That range is REAL but it is Ko & Zhu's SAMPLED SIMULATION
# INPUT, not a measurement — the authors state "real measurement data for
# next-generation datacenters are not yet publicly available".  The measured
# band is Choukse et al.'s 0.2-3 Hz.  Every A1/A4 document that says "published
# 0.5-1.5 Hz band" must be re-worded.

CAMPUS_IT_NAMEPLATE_MW = 199.9  # A1.2: 8 halls x 176 racks x 142 kW.  This is
                                # the "provisioned capacity" the ASPLOS
                                # fractions above are referenced to.

# A1.9 (2026-10-14, Nathan): the GPU tier IS the rack count.  No scenario may
# draw more GPU power than CAMPUS_IT_NAMEPLATE_MW -- the racks cannot -- so every
# builder clips its GPU array there (a power cap on the seeded noise, CHOSEN
# POLICY, not a model output).  The full-campus facility load is DERIVED from
# the load-model constants, not the 250 MW nameplate: 237.29 MW.  It replaced
# 211.4 MW GPU / 250.0 MW facility, which filled the nameplate rather than the
# racks.  One definition; everything that means "full campus" reads this.
CAMPUS_FACILITY_FULL_MW = (CAMPUS_IT_NAMEPLATE_MW / RECTIFIER_EFF
                           + min(max(CAMPUS_IT_NAMEPLATE_MW * COOLING_RATIO_BASE,
                                     COOLING_MIN_MW), 100.0)
                           + NETWORK_BASE_MW
                           + CAMPUS_IT_NAMEPLATE_MW * NETWORK_GPU_FRAC
                           + FACILITY_BOP_MW)                  # 237.2897 MW

# ASHRAE 1972-TRP, "Data Center Direct-to-Chip Liquid Cooling Resiliency",
# TC 9.9 RFP (proposals due 15 Dec 2025; project start 1 Apr 2026).
DTC_TIME_TO_THROTTLE_S = 19.0   # [DERIVED] The project's own cold-plate
                                # calculation: 0.5 kg Cu + 0.1 kg coolant =
                                # 585 J/K; 1400 W / 585 J/K = 2.39 K/s; 45 -> 90
                                # degC is 45 K, so 18.8 s.
                                # UPPER BOUND [SOURCED]: ASHRAE 1972-TRP states
                                # "empirical measurements of time-to-throttle
                                # for hybrid/liquid-cooled servers upon loss of
                                # liquid flow are on the order of 30 SECONDS at
                                # 100 % CPU utilisation" — but for CPU-class
                                # parts up to 160 W TDP.  The existence of
                                # 1972-TRP is ASHRAE conceding the number needs
                                # redoing for 1000 W+ chips, where it must be
                                # SHORTER.  19 s < 30 s is consistent.
                                # (Air-cooled comparison, same RFP: 5-10 min.)

# ── Campus block structure (A1.2) ─── see the block above for pod/hall/campus ──

# ── Plot style ────────────────────────────────────────────────────────────────
BG_DARK = "#06060f"; BG_AX = "#0a0a18"; TEXT_CLR = "#e0e0ff"
plt.rcParams.update({
    "figure.facecolor": BG_DARK, "axes.facecolor": BG_AX,
    "savefig.facecolor": BG_DARK, "text.color": TEXT_CLR,
    "axes.labelcolor": TEXT_CLR, "xtick.color": TEXT_CLR,
    "ytick.color": TEXT_CLR, "axes.edgecolor": "#2a2a50",
    "grid.color": "#1c1c35", "grid.alpha": 0.55,
    "font.family": "DejaVu Sans", "font.size": 8.5,
    "axes.titlesize": 9.5, "legend.fontsize": 7.5,
    "legend.framealpha": 0.45, "legend.facecolor": "#101028",
    "legend.edgecolor": "#2a2a50",
})


# ═══════════════════════════════════════════════════════════════════════════════
#  SMR classes  (NatriumSMR updated in v6; NuScale and BWRX unchanged)
# ═══════════════════════════════════════════════════════════════════════════════

class SMR:
    """
    Base SMR turbo-generator with per-reactor governor parameters.

    v10 (post-review): each reactor carries its own droop coefficient,
    optional asymmetry between under- and over-frequency response, and a
    governor dead-band.  Subclasses (e.g. NatriumSMR) can override
    `governor_freq_target` for richer behavior.

    Convention:
      droop_under   per-unit droop (R) on falling frequency  (4–6%)
      droop_over    per-unit droop (R) on rising frequency
      dead_band_hz  ±band around 60 Hz inside which the governor stays idle
                    (NERC BAL-001 reference deadband ≈ ±0.036 Hz / ±36 mHz)
    """
    def __init__(self, name, rated_mw, min_frac, ramp_pct_min,
                 inertia_s, color, scram_floor_mw=0.0,
                 droop_under=0.05, droop_over=0.05, dead_band_hz=0.036,
                 turbine_survives_scram=True, house_load_mw=0.0):
        self.name = name; self.rated_mw = rated_mw
        self.min_mw = rated_mw * min_frac
        self.ramp_mw_min = rated_mw * ramp_pct_min / 100.0
        self.inertia = inertia_s; self.color = color
        self.scram_floor_mw = scram_floor_mw
        # ── A5.2 (2026-09-10) — what a scram actually does ──────────────────
        # turbine_survives_scram: does a SYNCHRONOUS MACHINE remain online
        #   after this plant's reactor trips?  In essentially every commercial
        #   plant reactor trip and turbine trip are INTERLOCKED, so the answer
        #   for a single-unit plant is NO.  It is YES only where some other
        #   steam source keeps a turbine fed: NuScale's other three modules
        #   have their own steam supplies and their own turbine-generators,
        #   and Natrium's molten-salt loop keeps feeding the steam generator
        #   from the hot tank, which is the entire point of that design.
        #
        # house_load_mw: once the machine is off the bus the plant becomes a
        #   NET CONSUMER — feedwater, condensate, service water, instrument
        #   air, I&C, HVAC, lighting — fed from the island through the GSU.
        #   Applied only where the whole plant trips; a partially-tripped
        #   plant covers its own auxiliaries out of the units still running.
        self.turbine_survives_scram = bool(turbine_survives_scram)
        self.house_load_mw = float(house_load_mw)
        self.current_mw = rated_mw * 0.95; self.scrammed = False
        # v10: per-reactor governor characteristic
        self.droop_under  = float(droop_under)
        self.droop_over   = float(droop_over)
        self.dead_band_hz = float(dead_band_hz)

    @property
    def droop(self):
        """Symmetric-equivalent droop (mean of under/over) for legacy callers."""
        return 0.5 * (self.droop_under + self.droop_over)

    def governor_freq_target(self, p_deficit_pu, f_nominal=60.0):
        """
        Steady-state frequency target produced by this reactor's governor
        for a given normalized power deficit.

          p_deficit_pu > 0  →  load > gen  →  freq falls  (use droop_under)
          p_deficit_pu < 0  →  gen > load  →  freq rises  (use droop_over)

        Governor dead-band: if the algebraic droop response would land
        inside ±dead_band_hz of nominal, the governor is treated as
        not engaging and frequency stays at nominal — matching how
        IEEE 1547 / NERC BAL-001 deadband filters operate.
        """
        if p_deficit_pu >= 0.0:
            df = -self.droop_under * f_nominal * p_deficit_pu
        else:
            df = -self.droop_over  * f_nominal * p_deficit_pu
        if abs(df) < self.dead_band_hz:
            return f_nominal
        return f_nominal + df

    def step(self, target_mw, dt_min):
        if self.scrammed:
            if not self.turbine_survives_scram:
                # A5.2: reactor trip -> turbine trip -> generator breaker
                # opens, in SECONDS.  At DT_S = 60 s the honest representation
                # is one step to zero, not a ramp.  Decay heat then goes to
                # the heat sink, NOT through the machine -- for BWRX-300 that
                # sink is the Isolation Condenser System, ~33 MW per IC,
                # passive natural circulation, sustained 7 days without
                # operator action (GE Vernova BWRX-300 General Description
                # section 3.3).  There is no electrical path from it.
                # The plant is then a LOAD, so the value returned is NET and
                # is negative.
                self.current_mw = 0.0
                return -self.house_load_mw
            self.current_mw = max(self.scram_floor_mw,
                self.current_mw - self.rated_mw * 0.15 * dt_min)
            return self.current_mw
        target = float(np.clip(target_mw, self.min_mw, self.rated_mw))
        delta = float(np.clip(target - self.current_mw,
            -self.ramp_mw_min * dt_min, self.ramp_mw_min * dt_min))
        self.current_mw += delta; return self.current_mw

    def scram(self, event="reactor"):
        # event: "unit" (the largest generating unit trips -- S7a) or "reactor"
        # (the heat source is lost -- S7b).  The same thing for every plant
        # whose reactor and turbine trip together; only Natrium separates them.
        self.scrammed = True
        self.trip_event = event

    def reset(self, initial_frac=0.95):
        self.current_mw = self.rated_mw * initial_frac; self.scrammed = False

    def short_name(self): return self.name.replace("\n", " ")


class NatriumSMR(SMR):
    """
    TerraPower Natrium v6 — physically correct SCRAM + TES dispatch model.

    The sodium coolant heats molten salt in the heat exchanger.  Salt either
    flows directly to the steam turbine or is stored in TES tanks (1,100 MWh)
    for later dispatch.  Both paths share the same 13.8 kV gen bus (b1).

    v6 fixes vs v5
    ──────────────
    Fix 1  scram_floor_mw = 7% rated (~24 MW) — ANS-5.1 decay heat floor.
           v5 incorrectly decayed to zero; SFRs maintain decay-heat output
           for hours post-SCRAM.

    Fix 2  TES dispatches post-SCRAM.  TES is a passive thermal store; it
           does NOT require the reactor to be online.  Post-SCRAM the salt
           continues driving the turbine, providing a 10-15 min bridge while
           BESS and grid take over.  v5 returned only reactor decay heat.

    Fix 3  Inertia H = 5.2 s (was 4.0 s).  Bare SFR rotor is ~4 s; the
           Natrium conventional steam turbine-generator adds ~1 s, and the
           large molten-salt pump motors contribute ~0.2 s equivalent.
           Still lower than NuScale (6.0 s) — Natrium is not advantaged.

    Fix 4  TES SOC reserve = 20% (220 MWh) kept for frequency response.
           v5 discharged TES greedily to zero; once empty there was no
           frequency headroom.  Mirrors the min_soc guard on all BESS units.

    v10 governor — asymmetric droop
    ────────────────────────────────
    The salt-side TGOV1 governor is faster on falling frequency (turbine
    bypass valve closes quickly to push more steam) and slower on rising
    frequency (bypass opens, but salt thermal mass damps the response).
    Modelled as droop_under = 4.5%, droop_over = 6.0% with the standard
    ±0.036 Hz dead-band.  Real synthetic-inertia kicker (kw=0.3) on falling
    frequency is layered on by `_natrium_virtual_inertia_mw` outside of
    droop and remains unchanged.
    """
    # ── A-W5-h (O-15): ONE TANK, ONE SOURCE OF TRUTH ─────────────────────
    # These four constants used to be independent assumptions.  After A-W5-g
    # the ADEQUACY layer read a SOURCED 852.5 MWh while THIS integrator still
    # read an assumed 1100 MWh -- one physical tank with two representations,
    # the frozen-copy class this project has paid for six times (and nearly a
    # seventh in `shed_effective`).
    #
    # They are now DERIVED from the single sourced base `TES_DELIVERABLE_MWH`
    # (155 MW x 5.5 h, A-W5-g).  The two layers need DIFFERENT QUANTITIES and
    # that is legitimate -- what was not legitimate was deriving them from
    # different numbers:
    #
    #   ADEQUACY needs DELIVERABLE ELECTRICAL ENERGY over a horizon.  It takes
    #     `TES_DELIVERABLE_MWH` directly: 852.5 MWh, the published window.
    #   DISPATCH needs an INSTANTANEOUS SOC-TRACKED TANK, because it integrates
    #     charge and discharge minute by minute and must respect a reserve and
    #     a round-trip efficiency.  Its tank size is therefore the SIZE THAT
    #     YIELDS the sourced deliverable energy across the usable SOC band:
    #
    #         CAP = E_deliverable / ((1 - reserve) x RTE)
    #             = 852.5 / (0.80 x 0.93) = 1145.83 MWh
    #
    # `TES_SOC_RESERVE` and `TES_RTE` remain `assumed` -- no source was found
    # for either -- but they are now assumptions about the SHAPE of the tank,
    # not about its SIZE.  The size is sourced.  Round-tripping the algebra
    # returns 852.5 MWh exactly, which `shed_effective` asserts.
    TES_MAX_MW       = TES_SOURCED_BOOST_MW    # 155.0, sourced
    TES_RTE          = 0.93          # assumed -- no source found
    TES_SOC_RESERVE  = 0.20          # assumed -- Fix 4: keep >=20% for freq events
    TES_CAPACITY_MWH = TES_DELIVERABLE_MWH / ((1.0 - 0.20) * 0.93)   # 1145.83
    DECAY_HEAT_FRAC  = 0.07          # Fix 1: ANS-5.1 ~7% rated post-SCRAM
                                     # NOTE (A-W5-i): this is the INSTANTANEOUS
                                     # post-trip fraction and it is correct for
                                     # the TRANSIENT layer.  It is NOT a
                                     # sustained figure -- see the decay-heat
                                     # block below `tes_firm_equivalent_mw`.

    def __init__(self):
        # Fix 1: scram_floor_mw set to decay-heat level, not 0
        # Fix 3: inertia_s = 5.2 (was 4.0)
        # v10:    asymmetric droop on the SFR steam path (4.5% under, 6.0% over)
        super().__init__("TerraPower Natrium\n345+155 MWe  [SFR+TES]",
            345.0, 0.30, 10.0, 5.2, "#ff4488",
            # A5.2: Natrium's turbine SURVIVES a reactor scram, and this is
            # the one case where that is genuinely true rather than assumed.
            # The sodium loop heats molten salt; salt from the HOT TANK keeps
            # feeding the steam generator whether or not the reactor is
            # critical.  Decoupling the nuclear island from the power block is
            # the design intent, so the TG stays on the bus and the TES term
            # in step() carries the output.  The 7 % floor below is the
            # reactor's own decay contribution into the salt loop.
            turbine_survives_scram=True,
            scram_floor_mw=345.0 * 0.07,           # ≈ 24.2 MW
            droop_under=0.045, droop_over=0.060, dead_band_hz=0.036)
        self.tes_energy = 0.70 * self.TES_CAPACITY_MWH
        self.tes_soc    = 0.70

    # ── TES limit helpers ─────────────────────────────────────────────────
    def _tes_max_discharge_mw(self, dt_s):
        """Fix 4: discharge limited so SOC does not drop below TES_SOC_RESERVE."""
        reserve_mwh  = self.TES_SOC_RESERVE * self.TES_CAPACITY_MWH
        available    = max(0.0, self.tes_energy - reserve_mwh)
        max_from_soc = available * self.TES_RTE / (dt_s / 3_600.0)
        return min(self.TES_MAX_MW, max_from_soc)

    def _tes_max_charge_mw(self, dt_s):
        cap_room = self.TES_CAPACITY_MWH - self.tes_energy
        return min(self.TES_MAX_MW, cap_room / self.TES_RTE / (dt_s / 3_600.0))

    def step(self, target_mw, dt_min):
        dt_s = dt_min * 60.0

        if (self.scrammed and _R_NATRIUM_TANK_FED
                and getattr(self, "trip_event", "reactor") == "unit"):
            # ── R-1, S7a: the TURBINE-GENERATOR trips (Natrium's largest unit).
            # The reactor keeps heating the salt, but nothing reaches the bus
            # until the turbine is back.  Published: it is not back within this
            # horizon -- the same treatment as the BWRX-300 machine trip.  The
            # plant's auxiliaries (sodium and salt pumps) then load the island.
            # R-1b (sensitivity, OFF by default): NATRIUM_TURBINE_RESTART_MIN
            # brings the turbine back that many minutes after the trip (a hot
            # restart: the reactor never shut down and the salt is hot), then
            # it loads at the plant's ramp rate.
            self._min_since_trip = getattr(self, "_min_since_trip", 0.0) + dt_min
            if (NATRIUM_TURBINE_RESTART_MIN is not None
                    and self._min_since_trip >= NATRIUM_TURBINE_RESTART_MIN):
                self.scrammed = False            # back on the bus at 0 MW
                self.current_mw = 0.0
                self._restarted = True
            else:
                self.current_mw = 0.0
                return -NATRIUM_TURBINE_TRIP_HOUSE_MW
        if getattr(self, "_restarted", False) and not self.scrammed:
            # loading after the hot restart: the plant's own ramp, from 0 MW
            tgt = float(np.clip(target_mw, 0.0, NATRIUM_TURBINE_MWE))
            self.current_mw += float(np.clip(tgt - self.current_mw,
                                             -self.ramp_mw_min * dt_min, self.ramp_mw_min * dt_min))
            return self.current_mw

        if self.scrammed and _R_NATRIUM_TANK_FED:
            # ── R-1 (Track R): the turbine runs on the hot tank ────────────
            # A reactor scram stops the heat INTO the salt, not the steam to
            # the turbine.  The one turbine-generator (500 MWe) keeps serving
            # the load out of the tank, at the tank's usable energy (the same
            # reserve-and-RTE band A-W5-h derives the 852.5 MWh deliverable
            # from), with the reactor's decay heat still going into the salt
            # (Way-Wigner, decay_heat_frac).  When the usable energy is gone,
            # what is left is decay heat alone.
            self._h_since_scram = getattr(self, "_h_since_scram", 0.0) + dt_min / 60.0
            p_decay = (decay_heat_frac(self._h_since_scram) * NATRIUM_THERMAL_MWT
                       * THERMAL_EFFICIENCY)
            self.current_mw = p_decay                 # the reactor's own share
            need = max(0.0, float(target_mw) - p_decay)
            reserve_mwh = self.TES_SOC_RESERVE * self.TES_CAPACITY_MWH
            avail = max(0.0, self.tes_energy - reserve_mwh)
            max_from_soc = avail * self.TES_RTE / (dt_s / 3_600.0)
            tes_out = min(need, max_from_soc, NATRIUM_TURBINE_MWE - p_decay)
            self.tes_energy = max(0.0, self.tes_energy - tes_out * (dt_s / 3_600.0) / self.TES_RTE)
            self.tes_soc = self.tes_energy / self.TES_CAPACITY_MWH
            return p_decay + tes_out

        if self.scrammed:
            # Fix 1: decay toward ~24 MW floor (not zero)
            self.current_mw = max(
                self.scram_floor_mw,
                self.current_mw - self.rated_mw * 0.15 * dt_min
            )
            # Fix 2: TES continues to dispatch post-SCRAM
            tes_out = 0.0
            tes_need = max(0.0, target_mw - self.current_mw)
            if tes_need > 0.5 and self.tes_energy > 0.0:
                max_d   = self._tes_max_discharge_mw(dt_s)
                tes_out = min(max_d, tes_need)
                self.tes_energy -= tes_out * (dt_s / 3_600.0) / self.TES_RTE
                self.tes_energy  = max(0.0, self.tes_energy)
            self.tes_soc = self.tes_energy / self.TES_CAPACITY_MWH
            return self.current_mw + tes_out      # Fix 2: include TES

        # ── Normal (non-SCRAM) path ───────────────────────────────────────
        reactor_target = float(np.clip(target_mw, self.min_mw, self.rated_mw))
        delta          = float(np.clip(
            reactor_target - self.current_mw,
            -self.ramp_mw_min * dt_min,
             self.ramp_mw_min * dt_min
        ))
        self.current_mw += delta

        remaining_need = target_mw - self.current_mw
        tes_out = 0.0

        if remaining_need > 0.5:
            # Fix 4: SOC-reserved limit instead of raw energy check
            max_d   = min(self._tes_max_discharge_mw(dt_s), remaining_need)
            tes_out = max(0.0, max_d)
            self.tes_energy -= tes_out * (dt_s / 3_600.0) / self.TES_RTE
        elif remaining_need < -2.0:
            surplus  = min(-remaining_need, self._tes_max_charge_mw(dt_s))
            self.tes_energy += surplus * self.TES_RTE * (dt_s / 3_600.0)
            tes_out  = -surplus

        self.tes_energy = float(np.clip(self.tes_energy, 0.0, self.TES_CAPACITY_MWH))
        self.tes_soc    = self.tes_energy / self.TES_CAPACITY_MWH
        return self.current_mw + max(0.0, tes_out)

    def reset(self, initial_frac=0.95):
        super().reset(initial_frac)
        self.tes_energy = 0.70 * self.TES_CAPACITY_MWH
        self.tes_soc    = 0.70
        self._h_since_scram = 0.0
        self._min_since_trip = 0.0      # R-1b
        self._restarted = False


def make_nuscale_set1():
    """NuScale VOYGR 4×77 MWe [PWR] — NRC Standard Design Approval for the 77 MWe
    US460 module, May 2025.  (R-17: the January 2023 design certification was the
    earlier 50 MWe US600 module, not the 77 MWe one modelled here.)

    Ramp 5%/min, Min 20%, H = 6.0 s.
    Governor: R_under = 4%, R_over = 5% (steam-bypass valve aids the
    under-frequency response; the over-frequency droop is the standard
    Westinghouse-class PWR value).
    Dead-band ±0.036 Hz (NERC BAL-001 reference).
    """
    # ── A5.1 / R1: scram_floor_mw HERE IS NOT DECAY HEAT ────────────────────
    # 231.0 = 3 of 4 modules STILL RUNNING (3 x 77 MWe).  It is an AVAILABILITY
    # figure describing a genuinely partial scram, not the thermal decay-heat
    # floor that make_bwrx300 and make_natrium use.  The same field therefore
    # carries two different physical meanings across the three factories.
    #
    # That is CORRECT, not a bug: S7 gives each plant its own true N-1, and a
    # 4-module plant loses one module where a single-unit plant loses
    # everything.  The asymmetric OUTCOME is the design comparison -- see
    # Track A/A5_1_s7_bwrx_failure.md section 2.  It is commented only
    # because nothing in the code said so, and a reader cannot otherwise tell
    # that NuScale is being given a partial scram and the others a full one.
    return SMR("NuScale VOYGR\n4×77 MWe  [PWR]", 308.0, 0.20, 5.0, 6.0, "#00cfff",
               scram_floor_mw=231.0,   # 3 of 4 modules online -- NOT decay heat
               turbine_survives_scram=True,   # 3 modules keep their own TGs online
               droop_under=0.04, droop_over=0.05, dead_band_hz=0.036)

def make_bwrx300():
    """GE Vernova BWRX-300 [BWR] — CNSC licence to construct, Darlington unit 1
    (OPG), April 2025.  (R-17: was "OPG licence 2024".)

    Ramp 3%/min, Min 25%, H = 5.5 s.
    Governor: R = 5% symmetric (standard BWR reheater path; no asymmetric
    bypass).  Dead-band ±0.036 Hz.

    ── A5.2 CORRECTION (2026-09-10): scram_floor_mw 21.0 -> 0.0 ────────────
    This carried `scram_floor_mw = 300.0 * 0.07 ≈ 21 MW`, commented "ANS-5.1
    decay heat", on the reasoning that "a BWR SCRAM does not instantly reach
    0 MW — decay heat keeps output above zero for hours post-trip."

    The decay heat is real.  Crediting it as ELECTRICAL OUTPUT is not.  Two
    things were conflated:

      * Reactor trip and turbine trip are INTERLOCKED.  The generator breaker
        opens within seconds; the machine is off the bus.
      * BWRX-300's decay-heat path is the ISOLATION CONDENSER SYSTEM -- ~33 MW
        per IC, passive, gravity-driven natural circulation, "decay heat
        removal sustained for seven days without operator action" (GE Vernova
        General Description section 3.3).  Heat goes to a pool and boils off.
        There is NO electrical path from it, by design.

    So a single-unit BWRX-300 delivers 0 MWe after a scram, and then draws
    house load.  This is the direction that makes the S7 result WORSE, and it
    removes a 21 MW credit the plant cannot earn.  See A5_2_scram_physics.md.

    house_load_mw = 7 MWe, band 5-10.  SOURCING ATTEMPTED 10 Sep; no vendor
    station-service figure exists.  What the published record does give:

        GE Vernova General Description   316 MWe, read as GROSS
        IAEA ARIS SMR Catalogue 2024     870 MW(t) / 300 MW(e), NOT labelled
                                         gross or net
        Wikipedia                        no output figures at all

    An at-power auxiliary load of ~16 MWe (5.1 % of gross) is INFERABLE from
    the 316/300 gap -- but that inference is OURS: the two figures come from
    different documents and NEITHER labels itself gross or net, so the pairing
    is not stated anywhere.  Sanity check on the efficiency: 300/870 = 34.5 %
    is squarely typical for a BWR, 316/870 = 36.3 % is high, which is weak
    corroboration that 300 is the net number.

    Post-scram house load is LOWER than at-power: feedwater and condensate are
    off full flow, and the Isolation Condenser System is passive and needs no
    pumping power at all.  Taking 40-60 % of a ~16 MWe at-power load gives
    6.4-9.6 MWe, which brackets the 7.0 assumed here.

    So the number is now DERIVED-AND-BOUNDED rather than guessed, but the
    chain rests on an unstated gross/net pairing.  It belongs with A4.1's
    three no-primary-source parameters, and it moves the S7 unmet figure only
    -- BWRX-300's island collapses on the ANDES layer regardless.
    """
    return SMR("GE Vernova BWRX-300\n300 MWe  [BWR]", 300.0, 0.25, 3.0, 5.5, "#00ff99",
               scram_floor_mw=0.0,            # A5.2: turbine trips with the reactor
               turbine_survives_scram=False,  # single unit -- no other steam source
               house_load_mw=7.0,             # ASSUMPTION, band 5-10 MWe
               droop_under=0.05, droop_over=0.05, dead_band_hz=0.036)

def make_natrium():
    """TerraPower Natrium 345+155 MWe TES [SFR] — Kemmerer WY, DOE ARDP.

    Governor parameters set inside NatriumSMR.__init__:
      R_under = 4.5%, R_over = 6.0%  (asymmetric — see class docstring).
    """
    return NatriumSMR()

ALL_SMR_FACTORIES = [make_nuscale_set1, make_bwrx300, make_natrium]


# ═══════════════════════════════════════════════════════════════════════════════
#  Fast-layer ESS  (unchanged from v4)
# ═══════════════════════════════════════════════════════════════════════════════

class FastLayerESS:
    def __init__(self, name, max_mw, capacity_mwh, response_ms,
                 rte, color, min_soc=0.05, max_soc=0.95):
        self.name = name; self.max_mw = max_mw; self.capacity_mwh = capacity_mwh
        self.response_ms = response_ms; self.response_s = response_ms / 1_000.0
        self.rte = rte; self.color = color
        self.min_soc = min_soc; self.max_soc = max_soc
        self._eff_c = np.sqrt(rte); self._eff_d = np.sqrt(rte)
        self.energy_mwh = 0.65 * capacity_mwh; self.soc = 0.65; self.actual_mw = 0.0

    def _lim_d(self, dt):
        e = self.energy_mwh - self.min_soc * self.capacity_mwh
        return float(max(0.0, min(self.max_mw, e * self._eff_d / (dt / 3_600))))

    def _lim_c(self, dt):
        e = self.max_soc * self.capacity_mwh - self.energy_mwh
        return float(max(0.0, min(self.max_mw, e / self._eff_c / (dt / 3_600))))

    def step(self, request_mw, dt=DT_INTG):
        slew = float(min(self.max_mw, self.max_mw * dt / max(self.response_s, dt)))
        if request_mw >= 0:
            limit = min(request_mw, self._lim_d(dt))
            delta = float(np.clip(limit - self.actual_mw, -slew, slew))
            self.actual_mw = float(np.clip(self.actual_mw + delta, 0.0, self.max_mw))
            self.energy_mwh -= self.actual_mw * (dt / 3_600) / self._eff_d
        else:
            limit = min(-request_mw, self._lim_c(dt))
            delta = float(np.clip(-limit - self.actual_mw, -slew, slew))
            self.actual_mw = float(np.clip(self.actual_mw + delta, -self.max_mw, 0.0))
            self.energy_mwh += (-self.actual_mw) * self._eff_c * (dt / 3_600)
        self.energy_mwh = float(np.clip(self.energy_mwh,
            self.min_soc * self.capacity_mwh, self.max_soc * self.capacity_mwh))
        self.soc = self.energy_mwh / self.capacity_mwh; return self.actual_mw

    def reset(self, initial_soc=0.65):
        self.energy_mwh = initial_soc * self.capacity_mwh
        self.soc = initial_soc; self.actual_mw = 0.0


def make_fast_skelgrid(n_cabinets=8):
    """
    Skeleton SkelGrid 2.0 — curved-graphene supercapacitor cabinets.
    Real spec (2024): 3 MW / 0.578 MWh per 19" cabinet | <1 ms | 97% RTE.
    Source: Skeleton Technologies SkelGrid 2.0 datasheet + white paper.
    n_cabinets drives the fleet size sweep (6 / 8 / 10 cabinets).
    """
    mw_per  = 3.0          # MW per cabinet  (SkelGrid 2.0 spec)
    mwh_per = (0.000578 if R_SUPERCAP_WH  # R-9: 578 Wh usable per cabinet
               else 0.578)        # pre-R: MWh per cabinet -- 1,000x too large
    return FastLayerESS(
        (f"Skeleton SkelGrid 2.0\n{n_cabinets} cabinets × 3 MW / 578 Wh" if R_SUPERCAP_WH else
         f"Skeleton SkelGrid 2.0\n{n_cabinets} cabinets × 3 MW / 0.578 MWh"),
        mw_per * n_cabinets, mwh_per * n_cabinets, 1.0, 0.97, "#ffee00")

def make_fast_cleansource_hd(n_groups=9):
    """
    Active Power CleanSource HD flywheel UPS.
    Real spec: 0.675 MW / ~0.0028 MWh per unit | 50 ms | 98% RTE.
    Grouped 7 units per PDB (power distribution block) — 9 groups standard.
    Source: Active Power CleanSource HD product family datasheet.
    n_groups drives the fleet size sweep (7 / 9 / 11 groups).
    """
    unit_mw  = 0.675
    unit_mwh = 0.675 * (15.0 / 3_600.0)   # ~15 s ride-through per unit
    per_group = 7                           # units per PDB group
    return FastLayerESS(
        f"Active Power CleanSource HD\n{n_groups} groups × 7 units",
        unit_mw * per_group * n_groups,
        unit_mwh * per_group * n_groups,
        50.0, 0.98, "#ff9900")


class FastLayerController:
    def __init__(self, sc, flywheel):
        self.sc = sc; self.fw = flywheel

    def run_subframe(self, gap_array, dt=DT_INTG):
        n = len(gap_array); sc = np.zeros(n); fw = np.zeros(n); um = np.zeros(n)
        for i in range(n):
            g    = float(gap_array[i])
            sc_p = self.sc.step(g, dt=dt) if self.sc is not None else 0.0
            fw_p = self.fw.step(max(0.0, g - sc_p), dt=dt) if self.fw is not None else 0.0
            sc[i] = sc_p; fw[i] = fw_p; um[i] = max(0.0, g - sc_p - fw_p)
        return {"sc_mw_mean": float(sc.mean()), "fw_mw_mean": float(fw.mean()),
                "total_mean": float((sc+fw).mean()), "unmet_mean": float(um.mean()),
                "sc_soc": self.sc.soc if self.sc is not None else 0.0,
                "fw_soc": self.fw.soc if self.fw is not None else 0.0}

    def reset(self, initial_soc=0.65):
        if self.sc is not None: self.sc.reset(initial_soc)
        if self.fw is not None: self.fw.reset(initial_soc)


# ═══════════════════════════════════════════════════════════════════════════════
#  Slow-layer ESS  (unchanged from v4)
# ═══════════════════════════════════════════════════════════════════════════════

class ESS:
    def __init__(self, name, category, max_mw, capacity_mwh,
                 response_ms, rte, color, min_soc=0.05, max_soc=0.95):
        self.name = name; self.category = category
        self.max_mw = max_mw; self.capacity_mwh = capacity_mwh
        self.response_ms = response_ms; self.rte = rte; self.color = color
        self.min_soc = min_soc; self.max_soc = max_soc
        self._eff_c = np.sqrt(rte); self._eff_d = np.sqrt(rte)
        self.energy_mwh = 0.60 * capacity_mwh; self.soc = 0.60
        # v10 FIX: resp_frac penalizes slow response relative to a 5-second
        # "fast-dispatch" reference.  At DT_S=60s the old formula saturated
        # every ESS to 1.0; now a 200 ms unit → 1.0, 500 ms → 1.0 (still fast
        # enough), 2000 ms → 0.83, 5000 ms → 0.33.  All current slow-ESS options
        # are ≤500 ms so they remain at 1.0 — differentiation comes from the
        # redesigned factory sizes below, not response time clamping.
        _RESP_REF_MS = 5_000.0   # reference: 5 s is "slow dispatch"
        self.resp_frac = float(min(1.0, _RESP_REF_MS / max(response_ms, 1.0)))
        self.total_energy_discharged_mwh = 0.0   # v10: track cycling for life scoring

    def avail_discharge_mw(self):
        e = self.energy_mwh - self.min_soc * self.capacity_mwh
        return float(max(0.0, min(self.max_mw * self.resp_frac,
                                  e * self._eff_d / (DT_S / 3_600))))

    def avail_charge_mw(self):
        e = self.max_soc * self.capacity_mwh - self.energy_mwh
        return float(max(0.0, min(self.max_mw * self.resp_frac,
                                  e / self._eff_c / (DT_S / 3_600))))

    def discharge(self, request_mw, dt_s):
        actual = min(request_mw, self.avail_discharge_mw())
        self.energy_mwh -= actual * (dt_s / 3_600) / self._eff_d
        self.energy_mwh = max(self.energy_mwh, self.min_soc * self.capacity_mwh)
        self.soc = self.energy_mwh / self.capacity_mwh
        self.total_energy_discharged_mwh += actual * (dt_s / 3_600)  # v10: cycle tracking
        return actual

    def charge(self, request_mw, dt_s):
        actual = min(request_mw, self.avail_charge_mw())
        self.energy_mwh += actual * self._eff_c * (dt_s / 3_600)
        self.energy_mwh = min(self.energy_mwh, self.max_soc * self.capacity_mwh)
        self.soc = self.energy_mwh / self.capacity_mwh; return actual

    def reset(self, initial_soc=0.60):
        self.energy_mwh = initial_soc * self.capacity_mwh; self.soc = initial_soc
        self.total_energy_discharged_mwh = 0.0   # v10: reset cycle counter

    def label(self): return self.name.split("\n")[0]


# ═══════════════════════════════════════════════════════════════════════════════
#  Slow-layer ESS — v10: Real component counts, 3 chemistries × 3 fleet sizes
# ═══════════════════════════════════════════════════════════════════════════════
#
#  UNIT SPECIFICATIONS (from manufacturer datasheets):
#
#  ┌───────────────────────┬──────────┬──────────┬───────┬──────┬────────────────────────┐
#  │ Product               │ MW/unit  │ MWh/unit │  RTE  │ resp │ Source                 │
#  ├───────────────────────┼──────────┼──────────┼───────┼──────┼────────────────────────┤
#  │ Tesla Megapack 2XL    │  3.9 MW  │ 15.6 MWh │ 93.5% │200ms │ Condor BESS 2024       │
#  │ CATL TENER (LFP)      │  3.125MW │  6.25MWh │ 95%   │200ms │ CATL launch Apr 2024   │
#  │ CATL Naxtra (Na-ion)  │  2.0 MW  │  3.5 MWh │ 92%   │200ms │ Peak Energy Sep 2025   │
#  └───────────────────────┴──────────┴──────────┴───────┴──────┴────────────────────────┘
#
#  FLEET SIZE SWEEP — ±1 unit from a baseline that covers the design load:
#
#  Design target: 150–200 MW sustained discharge for 90–180 min under NuScale
#  (the undersized SMR that stresses ESS most heavily).
#
#  Tesla Megapack 2XL baseline = 38 units → 148 MW / 592 MWh
#    small  = 30 units → 117 MW / 468 MWh   (−8 units, ~−20%)
#    base   = 38 units → 148 MW / 592 MWh   (baseline)
#    large  = 48 units → 187 MW / 749 MWh   (+10 units, ~+26%)
#
#  CATL TENER baseline = 48 units → 150 MW / 300 MWh
#    small  = 36 units → 113 MW / 225 MWh
#    base   = 48 units → 150 MW / 300 MWh
#    large  = 64 units → 200 MW / 400 MWh
#
#  CATL Naxtra Na-ion baseline = 75 units → 150 MW / 263 MWh
#    small  = 56 units → 112 MW / 196 MWh
#    base   = 75 units → 150 MW / 263 MWh
#    large  = 100 units → 200 MW / 350 MWh
#
#  NAMING: make_ess_<chemistry>_<size>
#  ALL_ESS_FACTORIES list order: sm/md/lg for each chemistry → 9 total
#  → 3 SMR × 3 Fast × 9 ESS × 7 Scenarios = 567 runs total
# ═══════════════════════════════════════════════════════════════════════════════

# ── Per-unit constants ────────────────────────────────────────────────────────
_MP2XL_MW    = 3.9      # one MODELLED "unit" = a block of 4 Megapack 2XL 4-hour units
_MP2XL_MWH   = 15.6     # (R-17: datasheet ~0.98 MW / 3.9 MWh per physical 4-h unit, so
                        #  "30 units" in labels = ~120 physical units; fleet MW/MWh unchanged.
                        #  The pre-R comment "3.9 MW / 15.6 MWh per unit" was wrong.)
_MP2XL_RTE   = 0.935    # round-trip efficiency -- panel: a cell-level figure; the datasheet
                        # AC figure for the 4-h unit is lower (~92 %).  Left unchanged in Track R;
                        # Track D carries the AC figure.  OPEN: R-17b.
_MP2XL_MS    = 200      # response time (ms)
_MP2XL_COLOR = "#ff3355"

_TENER_MW    = 3.125    # CATL TENER: MW per 20-ft container
_TENER_MWH   = 6.25     # CATL TENER: MWh per container (6.25 MWh headline spec)
_TENER_RTE   = 0.95     # 95% RTE (best-in-class LFP, zero-degradation design)
_TENER_MS    = 200
_TENER_COLOR = "#00cc88"

_NAION_MW    = 2.0      # CATL Naxtra Na-ion: MW per container
_NAION_MWH   = 3.5      # MWh per container (3.5 MWh grid-scale pilot, Sep 2025)
_NAION_RTE   = 0.92     # 92% RTE (1st-gen commercial Na-ion, per Peak Energy data)
_NAION_MS    = 200
_NAION_COLOR = "#00aaff"


# ── Tesla Megapack 2XL — 3 fleet sizes ───────────────────────────────────────

def make_ess_megapack_sm():
    """Tesla Megapack 2XL — SMALL fleet | 30 units | 117 MW / 468 MWh | LFP 93.5% RTE
    Each modelled unit = 4 physical Megapack 2XL 4-h units (~0.98 MW / 3.9 MWh each).
    30-unit fleet: moderate MW ceiling, strong energy buffer (4.0 hr @ 117 MW).
    Best for: long SCRAM ride-through (S7), inference marathon (S5).
    Weakness: may hit MW ceiling during 200 MW training surge with NuScale.
    """
    n = 30
    return [ESS(
        f"Tesla Megapack 2XL\n{n} units | {n*_MP2XL_MW:.0f} MW / {n*_MP2XL_MWH:.0f} MWh",
        "medium", n * _MP2XL_MW, n * _MP2XL_MWH, _MP2XL_MS, _MP2XL_RTE, _MP2XL_COLOR)]

def make_ess_megapack_md():
    """Tesla Megapack 2XL — BASE fleet | 38 units | 148 MW / 593 MWh | LFP 93.5% RTE
    38-unit baseline sized to cover NuScale ramp gap during S1 training surge.
    """
    n = 38
    return [ESS(
        f"Tesla Megapack 2XL\n{n} units | {n*_MP2XL_MW:.0f} MW / {n*_MP2XL_MWH:.0f} MWh",
        "medium", n * _MP2XL_MW, n * _MP2XL_MWH, _MP2XL_MS, _MP2XL_RTE, _MP2XL_COLOR)]

def make_ess_megapack_lg():
    """Tesla Megapack 2XL — LARGE fleet | 48 units | 187 MW / 749 MWh | LFP 93.5% RTE
    48-unit fleet: highest MW of any LFP option, ~5 hr @ 150 MW.
    Best for: all scenarios with Natrium or BWRX where SMR is well-sized;
    provides deepest energy cushion. Diminishing returns vs cost above this.
    """
    n = 48
    return [ESS(
        f"Tesla Megapack 2XL\n{n} units | {n*_MP2XL_MW:.0f} MW / {n*_MP2XL_MWH:.0f} MWh",
        "medium", n * _MP2XL_MW, n * _MP2XL_MWH, _MP2XL_MS, _MP2XL_RTE, _MP2XL_COLOR)]


# ── CATL TENER (LFP, zero degradation) — 3 fleet sizes ──────────────────────

def make_ess_tener_sm():
    """CATL TENER — SMALL fleet | 36 units | 113 MW / 225 MWh | LFP 95% RTE
    Real spec: 3.125 MW / 6.25 MWh per 20-ft container (CATL launch, Apr 2024).
    36-unit fleet: high efficiency, moderate MWh (~2 hr @ 113 MW).
    Weakness: short duration on SCRAM and black-start events.
    """
    n = 36
    return [ESS(
        f"CATL TENER LFP\n{n} units | {n*_TENER_MW:.0f} MW / {n*_TENER_MWH:.0f} MWh",
        "medium", n * _TENER_MW, n * _TENER_MWH, _TENER_MS, _TENER_RTE, _TENER_COLOR)]

def make_ess_tener_md():
    """CATL TENER — BASE fleet | 48 units | 150 MW / 300 MWh | LFP 95% RTE
    48-unit baseline: matches Megapack MW target at 95% RTE vs 93.5%.
    Best for: training surge (S1) where higher RTE means less total discharge.
    """
    n = 48
    return [ESS(
        f"CATL TENER LFP\n{n} units | {n*_TENER_MW:.0f} MW / {n*_TENER_MWH:.0f} MWh",
        "medium", n * _TENER_MW, n * _TENER_MWH, _TENER_MS, _TENER_RTE, _TENER_COLOR)]

def make_ess_tener_lg():
    """CATL TENER — LARGE fleet | 64 units | 200 MW / 400 MWh | LFP 95% RTE
    64-unit fleet: highest power ceiling of any single-chemistry option.
    Smaller MWh/unit vs Megapack 2XL means more containers for same energy.
    Best for: NuScale pairings where 200 MW surge headroom is needed.
    """
    n = 64
    return [ESS(
        f"CATL TENER LFP\n{n} units | {n*_TENER_MW:.0f} MW / {n*_TENER_MWH:.0f} MWh",
        "medium", n * _TENER_MW, n * _TENER_MWH, _TENER_MS, _TENER_RTE, _TENER_COLOR)]


# ── CATL Naxtra Na-ion — 3 fleet sizes ───────────────────────────────────────

def make_ess_naion_sm():
    """CATL Naxtra Na-ion — SMALL fleet | 56 units | 112 MW / 196 MWh | 92% RTE
    Real spec: 2.0 MW / 3.5 MWh per container (Peak Energy Sep 2025 deployment).
    56-unit fleet: lowest MWh of any option. Fine for short transients only.
    Strength: no critical minerals; cold-weather operation to −40°C.
    Weakness: ~1.75 hr at rated power — depletes fastest on long events.
    """
    n = 56
    return [ESS(
        f"CATL Naxtra Na-ion\n{n} units | {n*_NAION_MW:.0f} MW / {n*_NAION_MWH:.0f} MWh",
        "medium", n * _NAION_MW, n * _NAION_MWH, _NAION_MS, _NAION_RTE, _NAION_COLOR)]

def make_ess_naion_md():
    """CATL Naxtra Na-ion — BASE fleet | 75 units | 150 MW / 263 MWh | 92% RTE
    75-unit baseline: MW-equivalent to Megapack base fleet, 44% less MWh.
    Best compared against: TENER (same MW, TENER has 14% more MWh, higher RTE).
    Makes Na-ion trade-off explicit — power parity, energy deficit.
    """
    n = 75
    return [ESS(
        f"CATL Naxtra Na-ion\n{n} units | {n*_NAION_MW:.0f} MW / {n*_NAION_MWH:.0f} MWh",
        "medium", n * _NAION_MW, n * _NAION_MWH, _NAION_MS, _NAION_RTE, _NAION_COLOR)]

def make_ess_naion_lg():
    """CATL Naxtra Na-ion — LARGE fleet | 100 units | 200 MW / 350 MWh | 92% RTE
    100-unit fleet: matches TENER-LG on MW, still 12.5% less MWh.
    Best for: NuScale pairings needing max MW headroom; viable if supply chain
    favors Na-ion (no Li, no Co) and cold climate (no auxiliary cooling needed).
    """
    n = 100
    return [ESS(
        f"CATL Naxtra Na-ion\n{n} units | {n*_NAION_MW:.0f} MW / {n*_NAION_MWH:.0f} MWh",
        "medium", n * _NAION_MW, n * _NAION_MWH, _NAION_MS, _NAION_RTE, _NAION_COLOR)]


# ── Master list — 9 slow ESS options, ordered sm/md/lg within each chemistry ─
ALL_ESS_FACTORIES = [
    make_ess_megapack_sm, make_ess_megapack_md, make_ess_megapack_lg,  # Tesla LFP
    make_ess_tener_sm,    make_ess_tener_md,    make_ess_tener_lg,     # CATL LFP
    make_ess_naion_sm,    make_ess_naion_md,    make_ess_naion_lg,     # CATL Na-ion
]
# 3 SMR × 3 Fast × 9 ESS × 7 Scenarios = 567 total runs


# ── 3 fast-layer combo factories ─────────────────────────────────────────────
#
#  v10: each factory now parameterized by real unit counts.
#  SkelGrid 2.0: 3 MW/cabinet  →  6 cab = 18 MW | 8 cab = 24 MW | 10 cab = 30 MW
#  CleanSource HD: 4.725 MW/group → 7 grp = 33 MW | 9 grp = 42.5 MW | 11 grp = 52 MW
#  Fleet size sweep is consistent across fast and slow layers.

def make_fast_sc_only():
    """Fast option 1 — SkelGrid 2.0 only | 8 cabinets | 24 MW / 4.6 kWh usable | <1 ms
    (R-9: 578 Wh usable per cabinet -- about 0.7 s at full power.  Pre-R entered 4.6 MWh.)"""
    return make_fast_skelgrid(n_cabinets=8), None

def make_fast_hd_only():
    """Fast option 2 — CleanSource HD only | 9 groups | 42.5 MW | 50 ms"""
    return None, make_fast_cleansource_hd(n_groups=9)

def make_fast_sc_hd():
    """Fast option 3 — SkelGrid 2.0 (8 cab) + CleanSource HD (9 grp) | combined"""
    return make_fast_skelgrid(n_cabinets=8), make_fast_cleansource_hd(n_groups=9)

ALL_FAST_FACTORIES = [make_fast_sc_only, make_fast_hd_only, make_fast_sc_hd]


# ═══════════════════════════════════════════════════════════════════════════════
#  Cooling Thermal Lag Model
# ═══════════════════════════════════════════════════════════════════════════════

class CoolingLagModel:
    """
    Cooling plant power tracks GPU IT load with an exponential lag.
    Real physics: servers heat up → room/liquid temp rises → BMS ramps
    CRAC/CDU → compressor power increases.  Typical lag is 3-5 minutes.

    cooling_target = max(COOLING_MIN_MW, gpu_mw * ratio)
    cooling_actual follows cooling_target with time constant tau.
    """
    def __init__(self, tau_s=COOLING_LAG_TAU_S, ratio=COOLING_RATIO_BASE,
                 min_mw=COOLING_MIN_MW):
        self.tau = tau_s
        self.ratio = ratio
        self.min_mw = min_mw
        self.actual_mw = min_mw     # initial state: minimum cooling

    def step(self, gpu_mw, dt_s):
        """Advance one step.  Returns actual cooling MW this step."""
        target = max(self.min_mw, gpu_mw * self.ratio)
        if _dyn.COOLING_TWO_LAG:
            # FP-11: pumps (fast) + fans and trim chiller (slow); same 130 s mean.
            if not hasattr(self, "_fast"):
                f = _dyn.COOLING_FAST_FRAC
                self._fast, self._slow = f * self.actual_mw, (1.0 - f) * self.actual_mw
            f = _dyn.COOLING_FAST_FRAC
            af = 1.0 - np.exp(-dt_s / _dyn.COOLING_TAU_FAST_S)
            asl = 1.0 - np.exp(-dt_s / _dyn.COOLING_TAU_SLOW_S)
            self._fast += af * (f * target - self._fast)
            self._slow += asl * ((1.0 - f) * target - self._slow)
            self.actual_mw = max(self.min_mw, self._fast + self._slow)
            return self.actual_mw
        alpha  = 1.0 - np.exp(-dt_s / self.tau)
        self.actual_mw += alpha * (target - self.actual_mw)
        self.actual_mw = max(self.min_mw, self.actual_mw)
        return self.actual_mw

    def reset(self, initial_mw=None):
        self.actual_mw = initial_mw if initial_mw is not None else self.min_mw
        for k in ("_fast", "_slow"):
            if hasattr(self, k):
                delattr(self, k)

    def set_ratio(self, ratio):
        """Switch cooling ratio (e.g. during cooling failure scenario)."""
        self.ratio = ratio


def compute_network_mw(gpu_mw):
    """Network/storage load: mostly constant with slight GPU coupling."""
    # G1: the base is per-GPU (A3-b), so it scales with halls.  K == 1.0 exactly
    # at the 8-hall basis, so this is the published expression bit for bit.
    return NETWORK_BASE_MW * _cs.K + gpu_mw * NETWORK_GPU_FRAC


# ═══════════════════════════════════════════════════════════════════════════════
#  9-Bus Pandapower Network
# ═══════════════════════════════════════════════════════════════════════════════

def build_network_v6(smr_rated_mw):
    """
    Build 9-bus pandapower network for multi-load AI data center (v6).

    Bus topology:
      b1  SMR Gen Bus       13.8  kV  ← SMR output (reactor + TES for Natrium)
      b2  Main Substation   138   kV  ← BTM metering point
      b3  Grid Tie          138   kV  ← Utility interconnect
      b4  Data Centre MV    34.5  kV  ← Internal MV distribution hub (MV_KV)
      b5  ESS Bus           34.5  kV  ← Slow BESS (MV_KV)
      b6  Cooling Plant     4.16  kV  ← Chillers, towers, CDU pumps
      b7  IT / Network      0.48  kV  ← Switches, storage arrays
      b8  GPU Rack Bus      0.48  kV  ← 480 VAC GPU racks (A2.4-a)
      b9  Facility BOP      0.48  kV  ← Lighting, security, offices
    """
    if not _PP_AVAILABLE:
        return None

    sn_mva = max(smr_rated_mw * 1.3, 400.0)
    net = pp.create_empty_network(f_hz=60, sn_mva=sn_mva)

    # ── Buses ─────────────────────────────────────────────────────────────
    b1 = pp.create_bus(net, vn_kv=13.8,   name="SMR Gen Bus")
    b2 = pp.create_bus(net, vn_kv=138.0,  name="Main Substation")
    b3 = pp.create_bus(net, vn_kv=138.0,  name="Grid Tie")
    # A2.8-c: campus MV is MV_KV (decision A2.1-a = 34.5 kV).  b1 is the
    # GENERATOR TERMINAL and deliberately stays at 13.8 kV -- A2.1 selected
    # the campus DISTRIBUTION level; no synchronous machine of this rating
    # is wound for 34.5 kV, and T1 steps 13.8 -> 138 kV regardless.
    b4 = pp.create_bus(net, vn_kv=MV_KV,   name="Data Centre MV Bus")
    b5 = pp.create_bus(net, vn_kv=MV_KV,   name="ESS Bus")
    b6 = pp.create_bus(net, vn_kv=4.16,   name="Cooling Plant Bus")
    b7 = pp.create_bus(net, vn_kv=0.48,   name="IT Network Bus")
    # A2.6 correction 5: 0.80 -> 0.48 kV, matching T6's LV and decision A2.4-a
    # (480 VAC selected; the 800 VDC plane rejected on readiness).  These two
    # MUST move together — leaving the bus at 0.80 kV while T6 says 0.48 kV
    # creates an off-nominal ratio of 0.6 and reads b8 as 0.58 pu.
    b8 = pp.create_bus(net, vn_kv=0.48,   name="GPU Rack Bus")
    b9 = pp.create_bus(net, vn_kv=0.48,   name="Facility BOP Bus")

    # ── Generation ────────────────────────────────────────────────────────
    eg  = pp.create_ext_grid(net, bus=b3, vm_pu=1.00,
                              min_p_mw=-1_000, max_p_mw=1_000)
    gen = pp.create_gen(net, bus=b1, p_mw=smr_rated_mw*0.95, vm_pu=1.00,
                        min_p_mw=0, max_p_mw=smr_rated_mw*1.05, name="SMR")

    # ── Slow ESS on b5 ───────────────────────────────────────────────────
    ess_sg = pp.create_sgen(net, bus=b5, p_mw=0.0, q_mvar=0.0,
                             name="Slow ESS", min_p_mw=-200.0, max_p_mw=200.0)

    # ── Fast ESS on b8 (480 VAC GPU bus) ─────────────────────────────────────
    fast_ess_sg = pp.create_sgen(net, bus=b8, p_mw=0.0, q_mvar=0.0,
                                  name="Fast ESS", min_p_mw=-100.0, max_p_mw=100.0)

    # ── Loads (one per bus) ───────────────────────────────────────────────
    load_cool = pp.create_load(net, bus=b6, p_mw=60.0, q_mvar=60.0*0.48,
                                name="Cooling Plant")
    # Cooling motors: PF ~0.85 lagging → tan(acos(0.85)) ≈ 0.62, but
    # mix of VFD chillers + direct-on-line pumps → effective PF ~ 0.90
    # q_mvar/p_mw = tan(acos(0.90)) ≈ 0.48

    load_net  = pp.create_load(net, bus=b7, p_mw=18.0, q_mvar=18.0*0.10,
                                name="IT Network")
    # Switch-mode PSUs → near-unity PF on AC side

    load_gpu  = pp.create_load(net, bus=b8, p_mw=160.0, q_mvar=0.0,
                                name="GPU Racks")
    # Rectifier output is DC → zero reactive on DC bus.  Rectifier
    # itself draws slight reactive on AC side, handled by transformer.

    load_bop  = pp.create_load(net, bus=b9, p_mw=FACILITY_BOP_MW,
                                q_mvar=FACILITY_BOP_MW*0.30, name="Facility BOP")
    # Mixed load: lighting (unity), HVAC (0.85), motors → effective ~0.95 PF

    # ── Transformers ──────────────────────────────────────────────────────
    # T1: SMR step-up  13.8 kV → 138 kV
    pp.create_transformer_from_parameters(net, hv_bus=b2, lv_bus=b1,
        sn_mva=sn_mva, vn_hv_kv=138., vn_lv_kv=13.8,
        vkr_percent=0.5, vk_percent=8., pfe_kw=50, i0_percent=0.1,
        name="T1 SMR Step-Up")

    # T2: Main sub → DC MV distribution  138 kV → MV_KV
    if UPSTREAM_Z_DERIVED:
        # FP-1 (17 Oct 2026): the adopted A2.3-d bank -- 2 x 200 MVA at 15 %Z,
        # carried as the two sections in parallel -- with the on-load tap
        # changer A2.3-d requires (+/-16 x 0.625 %, HV side).  Same data as
        # andes_v13 (regression check upstream_z_sync).
        pp.create_transformer_from_parameters(net, hv_bus=b2, lv_bus=b4,
            sn_mva=MAIN_XFMR_MVA, vn_hv_kv=138., vn_lv_kv=MV_KV,
            vkr_percent=MAIN_XFMR_VKR, vk_percent=MAIN_XFMR_VK, pfe_kw=50, i0_percent=0.1,
            tap_side="hv", tap_neutral=0, tap_min=-OLTC_STEPS, tap_max=OLTC_STEPS,
            tap_step_percent=OLTC_STEP * 100.0, tap_pos=0, tap_changer_type="Ratio",
            name="T2 Sub-DC Step-Down")
    else:
        pp.create_transformer_from_parameters(net, hv_bus=b2, lv_bus=b4,
            sn_mva=sn_mva, vn_hv_kv=138., vn_lv_kv=MV_KV,
            vkr_percent=0.5, vk_percent=6., pfe_kw=50, i0_percent=0.1,
            name="T2 Sub-DC Step-Down")

    # T3: MV → ESS coupling  MV_KV → MV_KV (isolation)
    pp.create_transformer_from_parameters(net, hv_bus=b4, lv_bus=b5,
        sn_mva=200., vn_hv_kv=MV_KV, vn_lv_kv=MV_KV,
        vkr_percent=0.3, vk_percent=4., pfe_kw=20, i0_percent=0.1,
        name="T3 ESS Coupling")

    # T4: MV → Cooling plant  MV_KV → 4.16 kV
    # A2.8: 100 -> 27.5 MVA (11 x 2500 kVA, A2.2 bank), vk 7.0 -> 6.5 %.
    # The 100 MVA placeholder was 3.4x too stiff for the cooling tier.
    pp.create_transformer_from_parameters(net, hv_bus=b4, lv_bus=b6,
        sn_mva=27.5 * _cs.K, vn_hv_kv=MV_KV, vn_lv_kv=4.16,
        vkr_percent=0.6, vk_percent=6.5, pfe_kw=30, i0_percent=0.15,
        name="T4 Cooling Step-Down")

    # T5: MV → IT/Network  MV_KV → 480 V
    pp.create_transformer_from_parameters(net, hv_bus=b4, lv_bus=b7,
        sn_mva=40. * _cs.K, vn_hv_kv=MV_KV, vn_lv_kv=0.48,
        vkr_percent=0.8, vk_percent=5.5, pfe_kw=15, i0_percent=0.12,
        name="T5 IT Network Step-Down")

    # T6: MV → GPU rack plane  MV_KV → 480 V
    # A2.6 correction 3.  This was built at 0.80 kV with vkr_percent = 3.0,
    # the copper term deliberately inflated "to represent rectifier
    # efficiency".  A1.1 then set RECTIFIER_EFF = 1.0 precisely because the
    # in-rack chain (PSU x board VR) is ALREADY inside the IT figure — so the
    # inflated vkr was a second, uncorrected copy of the same double count.
    # It carried 4.80 MW of modelled load loss against ~1.12 MW physical:
    # 3.68 MW of phantom loss, 1.54 % of facility load, flowing straight into
    # PUE and the OPEX model.  vkr_percent restored to a physical 0.7 %.
    # LV also moved 0.80 kV → 0.48 kV per decision A2.4-a, which selected
    # 480 VAC and rejected the 800 VDC plane on readiness.
    pp.create_transformer_from_parameters(net, hv_bus=b4, lv_bus=b8,
        # A2.8: 250 -> 220 MVA (88 x 2500 kVA, A2.2 bank), vk 6.0 -> 6.5 %.
        sn_mva=220. * _cs.K, vn_hv_kv=MV_KV, vn_lv_kv=0.48,
        vkr_percent=0.7, vk_percent=6.5, pfe_kw=100, i0_percent=0.2,
        name="T6 GPU Plane MV-480V")

    # T7: MV → Facility BOP  MV_KV → 480 V
    # A2.8: 15 -> 0.5 MVA (A2.2 sizes ONE 500 kVA unit to a 0.3 MW load),
    # vk 5.0 -> 6.5 %.  The 15 MVA placeholder was 50x oversized, which is why
    # bus 9 looked comfortable in every study before A2.6.
    pp.create_transformer_from_parameters(net, hv_bus=b4, lv_bus=b9,
        sn_mva=0.5 * _cs.K, vn_hv_kv=MV_KV, vn_lv_kv=0.48,
        vkr_percent=0.8, vk_percent=6.5, pfe_kw=8, i0_percent=0.15,
        name="T7 Facility BOP Step-Down")

    # ── Grid tie line ─────────────────────────────────────────────────────
    line = pp.create_line_from_parameters(net, from_bus=b2, to_bus=b3,
        length_km=1.0, r_ohm_per_km=0.05, x_ohm_per_km=0.15,
        c_nf_per_km=0, max_i_ka=2.0, name="Grid Tie Line")
    sw = pp.create_switch(net, bus=b2, element=line, et="l", closed=True)

    # ── MV distribution feeders (A2.6 correction 1) ──────────────────────
    # Until A2.6 this layer had exactly ONE line — the grid tie — and T4..T7
    # hung straight off b4.  ANDES has four MV feeders (L_Cool, L_Net, L_GPU,
    # L_BOP); this layer had none, so A2.3's impedance work had nowhere to
    # land and every dispatch-layer voltage on record was computed with ZERO
    # distribution impedance between the hub and the load.  That is a
    # different failure mode from the four duplicated-load-model copies: the
    # branch was not wrong here, it was ABSENT, so no copy-consistency guard
    # could ever have caught it.
    #
    # Values are A2.2 §3 CABLE impedances (Southwire SPEC 46702 MV feeder +
    # 40 m of 8 uohm/m busway), feeder-only and NOT feeder-plus-transformer,
    # so they stack in series ahead of each transformer without double
    # counting.  Applied via an intermediate MV bus per branch.
    #
    # Effect at the design load point, islanded: worst bus voltage
    # 0.9557 -> 0.9241 pu, governing breaker CB_T6 -> CB_T4 (cooling), and
    # first undervoltage pickup 372 MW (186 % of nameplate) -> 248 MW (124 %).
    # Before this, the per-breaker protection was effectively blind.
    # A2.8-c: MUST be the same kV as the buses these lines connect, or the
    # pu -> ohm -> pu round trip silently rescales every feeder impedance.
    _z_base = MV_KV ** 2 / BASE_MVA         # ohms, MV level on the system base
    for _bus, (_r_pu, _x_pu) in MV_FEEDERS.items():
        _lv = {"b5": b5, "b6": b6, "b7": b7, "b8": b8, "b9": b9}[_bus]
        _rows = net.trafo.index[net.trafo.lv_bus == _lv]
        if len(_rows) == 0:
            continue
        _mid = pp.create_bus(net, vn_kv=MV_KV, name=f"MV feeder to {_bus}")
        pp.create_line_from_parameters(
            net, from_bus=b4, to_bus=_mid, length_km=1.0,
            # G1: K halls of feeders in parallel (b5, the ESS tie, is not per-hall)
            r_ohm_per_km=_r_pu * _z_base / (1.0 if _bus == "b5" else _cs.K),
            x_ohm_per_km=_x_pu * _z_base / (1.0 if _bus == "b5" else _cs.K),
            c_nf_per_km=0.0, max_i_ka=10.0, name=f"MV Feeder {_bus}")
        for _r in _rows:
            net.trafo.at[_r, "hv_bus"] = _mid

    return {
        "net": net,
        "b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5,
        "b6": b6, "b7": b7, "b8": b8, "b9": b9,
        "gen": gen, "ess_sg": ess_sg, "fast_ess_sg": fast_ess_sg,
        "load_cool": load_cool, "load_net": load_net,
        "load_gpu": load_gpu, "load_bop": load_bop,
        "sw": sw, "eg": eg,
    }


def copy_network(pf_template):
    """
    Return independent deep copy of pandapower network dict.

    v9 fix: uses copy.deepcopy on the pandapower net object directly
    instead of creating an empty network and calling .update(), which
    loses internal pandapower state (bus indexing, _ppc cache, etc.).
    """
    if pf_template is None or not _PP_AVAILABLE:
        return None
    import copy
    new_pf = {}
    new_pf["net"] = copy.deepcopy(pf_template["net"])
    # Copy all non-net keys (bus indices, element indices) — these are ints
    for k, v in pf_template.items():
        if k != "net":
            new_pf[k] = v    # ints are immutable, safe to share
    return new_pf


# ═══════════════════════════════════════════════════════════════════════════════
#  Power Flow Validation — multi-load
# ═══════════════════════════════════════════════════════════════════════════════

def validate_powerflow_v6(pf, gen_mw, slow_ess_mw, fast_ess_mw,
                           gpu_mw, cool_mw, net_mw, bop_mw,
                           is_islanded, dc_only=False, oltc_state=None, ac_sample=False):
    """
    Solve power flow with decomposed loads on separate buses.

    oltc_state (FP-1): a dict carrying the main-transformer tap between calls
    ({"tap": None} at the start of a scenario).  With it the OLTC moves at most
    OLTC_MAX_MOVES_PER_STEP positions per call; without it (one-off callers)
    the tap settles fully from neutral.

    gen_mw       = SMR output on b1 (includes TES dispatch)
    slow_ess_mw  = Slow BESS on b5 (positive = discharging)
    fast_ess_mw  = Fast ESS on b8 (SC + CleanSource HD)
    gpu_mw       = GPU rack load on b8 (480 VAC)
    cool_mw      = Cooling plant on b6 (4.16 kV)
    net_mw       = IT/network on b7 (480 V)
    bop_mw       = Facility BOP on b9 (480 V)
    """
    if pf is None or not _PP_AVAILABLE:
        return {"pf_converged": False, "pf_mode": "disabled",
                "v_min_pu": 1.0, "v_max_pu": 1.0, "line_max_pct": 0.0,
                "v_gpu_bus_pu": 1.0,
                "voltage_violation": False, "thermal_violation": False,
                "voltage_trip": False}

    net = pf["net"]

    # Set generation
    net.gen.at[pf["gen"], "p_mw"] = float(np.clip(gen_mw, 0, 1_000))

    # Set ESS injections (negative p_mw = generation in pandapower sgen convention)
    net.sgen.at[pf["ess_sg"], "p_mw"]       = -float(slow_ess_mw)
    net.sgen.at[pf["ess_sg"], "q_mvar"]     = 0.0
    net.sgen.at[pf["fast_ess_sg"], "p_mw"]  = -float(fast_ess_mw)
    net.sgen.at[pf["fast_ess_sg"], "q_mvar"]= 0.0

    # Set loads on each bus
    net.load.at[pf["load_gpu"], "p_mw"]     = float(max(0.0, gpu_mw))
    net.load.at[pf["load_gpu"], "q_mvar"]   = float(gpu_mw * _A13.LOAD_QP["gpu"])  # R-12: one table, both layers

    net.load.at[pf["load_cool"], "p_mw"]    = float(max(0.0, cool_mw))
    net.load.at[pf["load_cool"], "q_mvar"]  = float(cool_mw * (_A13.LOAD_QP["cool"] if _A13.R_QP_UNIFIED else 0.48))  # PF=0.90

    net.load.at[pf["load_net"], "p_mw"]     = float(max(0.0, net_mw))
    net.load.at[pf["load_net"], "q_mvar"]   = float(net_mw * (_A13.LOAD_QP["net"] if _A13.R_QP_UNIFIED else 0.10))   # PF≈0.99

    net.load.at[pf["load_bop"], "p_mw"]     = float(max(0.0, bop_mw))
    net.load.at[pf["load_bop"], "q_mvar"]   = float(bop_mw * (_A13.LOAD_QP["bop"] if _A13.R_QP_UNIFIED else 0.30))   # PF≈0.96

    # Grid tie.
    # v10 fix: when the BTM switch opens, the SMR generator must take over
    # as the system slack — otherwise pandapower's NR has no reference bus
    # left, the AC solve fails, the DC fallback also fails, and the simulator
    # mis-reports a VOLTAGE_COLLAPSE on every islanded step.  Promoting gen
    # to slack lets the NR solve the genuinely-islanded network.
    net.switch.at[pf["sw"], "closed"]         = not is_islanded
    net.ext_grid.at[pf["eg"], "in_service"]   = not is_islanded
    # pandapower 3.x requires both slack=True AND slack_weight>0 for a gen to
    # actually act as the reference bus (default slack_weight on create_gen
    # is 0.0, which makes the slack flag a no-op).
    net.gen.at[pf["gen"], "slack"]            = bool(is_islanded)
    net.gen.at[pf["gen"], "slack_weight"]     = 1.0 if is_islanded else 0.0

    # Solve
    if dc_only and ac_sample and R_PF_HONEST:   # R-7: S5's sampled AC step
        dc_only = False
    pf_mode = "dc" if dc_only else "ac"; converged = False

    if not dc_only:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if UPSTREAM_Z_DERIVED:
                    _tap0 = (oltc_state or {}).get("tap")
                    net.trafo.at[1, "tap_pos"] = int(_tap0) if _tap0 is not None else 0
                pp.runpp(net, algorithm="nr", numba=False,
                         max_iteration=50, tolerance_mva=1e-3, verbose=False)
                converged = bool(net.converged)
                if converged and UPSTREAM_Z_DERIVED:
                    # FP-1: the OLTC brings bus 4 within half a step of target.
                    # HV-side tap: a higher position lowers the MV side.
                    _v4 = float(net.res_bus.vm_pu.at[pf["b4"]])
                    _n = int(round((OLTC_V_TARGET - _v4) / OLTC_STEP))
                    _cur = int(net.trafo.at[1, "tap_pos"])
                    _want = int(max(-OLTC_STEPS, min(OLTC_STEPS, _cur - _n)))
                    if oltc_state is not None and oltc_state.get("tap") is not None:
                        _want = int(max(_cur - OLTC_MAX_MOVES_PER_STEP,
                                        min(_cur + OLTC_MAX_MOVES_PER_STEP, _want)))
                    if _want != _cur:
                        net.trafo.at[1, "tap_pos"] = _want
                        pp.runpp(net, algorithm="nr", numba=False,
                                 max_iteration=50, tolerance_mva=1e-3, verbose=False)
                        converged = bool(net.converged)
                    if oltc_state is not None and converged:
                        oltc_state["tap"] = int(net.trafo.at[1, "tap_pos"])
        except Exception:
            converged = False
        if not converged:
            pf_mode = "dc_fallback" if R_PF_HONEST else "dc"   # R-7: a failed AC solve, marked

    if pf_mode in ("dc", "dc_fallback"):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pp.rundcpp(net, numba=False, verbose=False)
            converged = True
        except Exception:
            converged = False

    if not converged:
        return {"pf_converged": False, "pf_mode": "failed",
                "v_min_pu": 0.0, "v_max_pu": 0.0, "line_max_pct": 0.0,
                "v_gpu_bus_pu": 0.0,
                "voltage_violation": True, "thermal_violation": False,
                "voltage_trip": True}

    v_min = float(net.res_bus.vm_pu.min()) if pf_mode == "ac" else 1.0
    v_max = float(net.res_bus.vm_pu.max()) if pf_mode == "ac" else 1.0
    v_gpu = float(net.res_bus.vm_pu.at[pf["b8"]]) if pf_mode == "ac" else 1.0
    t_max = float(net.res_trafo.loading_percent.max()) if len(net.res_trafo) > 0 else 0.0
    l_max = float(net.res_line.loading_percent.max()) if len(net.res_line) > 0 else 0.0
    thermal = max(t_max, l_max)

    # v7: per-bus voltages for individual breaker monitoring
    if pf_mode == "ac":
        v_per_bus = {
            "b1": round(float(net.res_bus.vm_pu.at[pf["b1"]]), 4),
            "b2": round(float(net.res_bus.vm_pu.at[pf["b2"]]), 4),
            "b3": round(float(net.res_bus.vm_pu.at[pf["b3"]]), 4),
            "b4": round(float(net.res_bus.vm_pu.at[pf["b4"]]), 4),
            "b5": round(float(net.res_bus.vm_pu.at[pf["b5"]]), 4),
            "b6": round(float(net.res_bus.vm_pu.at[pf["b6"]]), 4),
            "b7": round(float(net.res_bus.vm_pu.at[pf["b7"]]), 4),
            "b8": round(float(net.res_bus.vm_pu.at[pf["b8"]]), 4),
            "b9": round(float(net.res_bus.vm_pu.at[pf["b9"]]), 4),
        }
    else:
        v_per_bus = {f"b{i}": 1.0 for i in range(1, 10)}

    # v7: per-transformer loading for individual breaker trips
    # Transformers are indexed 0-6 in pandapower (T1-T7 in order created)
    if len(net.res_trafo) >= 7:
        t_loading = {
            "T1": round(float(net.res_trafo.loading_percent.iloc[0]), 1),
            "T2": round(float(net.res_trafo.loading_percent.iloc[1]), 1),
            "T3": round(float(net.res_trafo.loading_percent.iloc[2]), 1),
            "T4": round(float(net.res_trafo.loading_percent.iloc[3]), 1),
            "T5": round(float(net.res_trafo.loading_percent.iloc[4]), 1),
            "T6": round(float(net.res_trafo.loading_percent.iloc[5]), 1),
            "T7": round(float(net.res_trafo.loading_percent.iloc[6]), 1),
        }
    else:
        t_loading = {f"T{i}": 0.0 for i in range(1, 8)}

    return {"pf_converged": converged, "pf_mode": pf_mode,
            "v_min_pu": round(v_min, 4), "v_max_pu": round(v_max, 4),
            "v_gpu_bus_pu": round(v_gpu, 4),
            "line_max_pct": round(thermal, 2),
            "v_per_bus": v_per_bus,
            "t_loading": t_loading,
            "voltage_violation": (((v_min < V_LOW_PU or v_max > V_HIGH_PU) and pf_mode == "ac")
                                  or pf_mode == "dc_fallback"),
            "thermal_violation": thermal > 100.0,
            "voltage_trip": v_min < V_TRIP_PU and pf_mode == "ac"}


# ═══════════════════════════════════════════════════════════════════════════════
#  Virtual-inertia helper  (Fix 5 — Natrium only)
# ═══════════════════════════════════════════════════════════════════════════════

def _natrium_virtual_inertia_mw(smr, freq_prev, freq_now, dt_s, kw=0.3):
    """
    Fix 5: virtual-inertia injection from TES during falling-frequency events.

    Mirrors the kw=0.3 synthetic-inertia term in the ANDES TGOV1 model
    (andes_base_v13 'improved' design).  Active only when:
      - SMR has TES (NatriumSMR instance)
      - Frequency is falling (df < 0)
      - TES SOC is above the 20% reserve

    P_vi = kw * |df/dt| * rated_mw / f_nominal

    Returns extra MW to inject from TES this timestep (0 if inactive).
    """
    if not hasattr(smr, "tes_energy"):
        return 0.0
    df_dt = (freq_now - freq_prev) / dt_s    # Hz/s — negative = falling
    if df_dt >= 0.0:
        return 0.0
    p_vi = kw * abs(df_dt) * smr.rated_mw / FREQ_NOMINAL
    reserve_mwh  = smr.TES_SOC_RESERVE * smr.TES_CAPACITY_MWH
    available    = max(0.0, smr.tes_energy - reserve_mwh)
    max_from_soc = available * smr.TES_RTE / (dt_s / 3_600.0)
    return float(max(0.0, min(p_vi, smr.TES_MAX_MW, max_from_soc)))


# ═══════════════════════════════════════════════════════════════════════════════
#  Microgrid v6 — multi-bus dispatch
#  Frequency: pass 1 uses droop placeholder, pass 2 overlays ANDES
# ═══════════════════════════════════════════════════════════════════════════════

class Microgrid:
    def __init__(self, smr, mt_lt_ess, fast_sc=None, fast_fw=None,
                 pandapower_net=None):
        self.smr = smr
        self.ess = sorted(mt_lt_ess, key=lambda e: e.response_ms)
        self.fast_ctl = FastLayerController(fast_sc, fast_fw)
        self.pf = pandapower_net
        self.freq = 60.0
        self._freq_prev = 60.0          # Fix 5: track previous step for df/dt
        self._oltc = {"tap": None}      # FP-1: main-transformer tap, carried between steps
        self._sec_hz = 0.0              # C-1 option 1: islanded secondary-restoration term
        self.cooling = CoolingLagModel(min_mw=COOLING_MIN_MW * _cs.K)   # G1
        self._rng = np.random.default_rng(seed=42)

        self.cb_tripped = False; self.cb_events = []; self.cb_trip_min = None
        self.cb_alarmed = False
        self._ufls_s1_armed = True; self._ufls_s2_armed = True
        self._gen_trip_armed = True; self._v_trip_armed = True

        # v7: per-breaker state — one for each transformer + grid tie
        self.breaker_status = {cb_id: True for cb_id in BREAKER_DEFS}  # True = closed
        self._breaker_armed = {cb_id: True for cb_id in BREAKER_DEFS}

        # A2.6-c: device-49 thermal replica state, keyed by transformer.
        # Empty at construction; seeded at K^2 on the first sample.
        self._therm_Ew = {}
        self._therm_Eo = {}
        self._therm_alarmed = {}

        # v10: load-shedding state.  Cumulative fraction of GPU+cooling+network
        # load shed by protection events (UFLS, gen-trip, voltage collapse,
        # master-tie trip).  Once shed, load stays off — there is no auto-
        # restoration; the simulator does not model operator action.
        # Reference values: NERC PRC-006 UFLS bands shed 7% per stage, gen
        # trip and voltage collapse take the data centre fully off-line
        # (BOP / emergency systems remain).
        self.shed_frac = 0.0

    def step(self, load_breakdown, dt_s, fast_noise_std=3.0,
             is_islanded=False, dc_only=False):
        """
        Step the microgrid with decomposed loads.

        load_breakdown = {
            "gpu_mw":      float,   # GPU compute on the 480 VAC GPU bus
            "cool_mw":     float or None,   # If None, use thermal lag model
            "net_mw":      float or None,   # If None, compute from GPU
            "bop_mw":      float,   # Facility BOP (usually constant)
        }
        """
        dt_min = dt_s / 60.0
        gpu_mw = load_breakdown["gpu_mw"]

        # Cooling: use override if provided (S3), else thermal lag model
        cool_override = load_breakdown.get("cool_override")
        if cool_override is not None:
            cool_mw = cool_override
            self.cooling.actual_mw = cool_override
        elif load_breakdown.get("cool_mw") is not None:
            cool_mw = load_breakdown["cool_mw"]
            self.cooling.actual_mw = cool_mw
        else:
            cool_mw = self.cooling.step(gpu_mw, dt_s)

        # Network: use provided or compute
        net_mw = load_breakdown.get("net_mw")
        if net_mw is None:
            net_mw = compute_network_mw(gpu_mw)

        bop_mw = load_breakdown.get("bop_mw", FACILITY_BOP_MW * _cs.K)   # G1

        # ── v10 Load-shedding from latched protection events ──────────────
        # GPU / cooling / network loads are shed by `self.shed_frac`; BOP and
        # emergency systems stay energised because they ride the small
        # standby diesel + UPS path that protection does not isolate.
        if self.shed_frac > 0.0:
            keep = max(0.0, 1.0 - self.shed_frac)
            gpu_mw  *= keep
            cool_mw *= keep
            net_mw  *= keep

        # Total AC-side load (GPU load increased by rectifier losses)
        gpu_ac_mw = gpu_mw / RECTIFIER_EFF
        total_load = gpu_ac_mw + cool_mw + net_mw + bop_mw

        # ── Fast layer (GPU transient noise on the 480 VAC GPU bus) ─────────────────
        # Computed first because its mean output reduces the SMR setpoint.
        # Note: fast layer is a high-frequency trim, not a load-following
        # device, so use a tentative SMR share for the gap calculation.
        smr_share_for_fast = min(self.smr.rated_mw,
                                 self.smr.current_mw + self.smr.ramp_mw_min * dt_min)
        gpu_gap = gpu_mw - (smr_share_for_fast * (gpu_mw / max(total_load, 1.0)))
        noise = self._rng.normal(0.0, fast_noise_std, N_INTG)
        fast_out = self.fast_ctl.run_subframe(gpu_gap + noise, dt=DT_INTG)
        fast_mean = fast_out["total_mean"]

        # ── ESS Dispatch — v10 (corrected): plan ESS first, then SMR ───────
        #
        # The v10 dispatch hierarchy is:
        #  1. Peak-shave: when load > comfort, ESS covers the excess so the
        #     SMR can stay at its comfort setpoint.
        #  2. SOC recovery: when load < comfort and SOC is low, the SMR is
        #     deliberately over-dispatched and the surplus charges the ESS.
        #  3. Ramp-lag back-fill: after the SMR steps, any residual unmet
        #     (because the SMR couldn't reach the lower setpoint fast enough)
        #     is covered by additional ESS discharge, capped by capacity.
        #
        # Crucially, the SMR setpoint is reduced by the planned ESS dispatch
        # *before* smr.step() is called.  That eliminates the v9/v10-original
        # bug where SMR + ESS would both run flat-out and total_gen exceeded
        # total_load, driving frequency above 60 Hz on every peak-shave step.

        SMR_COMFORT_FRAC  = 0.80     # comfortable setpoint = 80% rated
        SOC_RECOVER_FLOOR = 0.55     # start recovering ESS if below this
        SOC_DISCHARGE_FLR = 0.20     # don't discharge ESS below this avg SOC
        RECOVER_RATE_FRAC = 0.30     # charge at up to 30% of ESS max_mw

        comfort_setpoint = self.smr.rated_mw * SMR_COMFORT_FRAC
        avg_soc = float(np.mean([e.soc for e in self.ess])) if self.ess else 0.60

        # Tentative ESS plan: positive = discharge, negative = charge
        if avg_soc > SOC_DISCHARGE_FLR and total_load > comfort_setpoint + fast_mean:
            planned_ess_net = total_load - comfort_setpoint - fast_mean
        elif avg_soc < SOC_RECOVER_FLOOR and total_load < comfort_setpoint - fast_mean:
            max_charge_mw = sum(e.max_mw * RECOVER_RATE_FRAC for e in self.ess)
            headroom_mw   = comfort_setpoint - total_load - fast_mean
            planned_ess_net = -min(headroom_mw, max_charge_mw)
        else:
            planned_ess_net = 0.0

        # SMR setpoint so the bus balance closes:
        #   total_load = smr_p + fast_mean + planned_ess_net
        smr_target = max(0.0, total_load - fast_mean - planned_ess_net)
        smr_p = self.smr.step(smr_target, dt_min)

        # Residual after actual SMR ramp.  Positive → ESS must cover more
        # (ramp-lag back-fill); negative → SMR over-shot, ESS absorbs less.
        residual_gap = total_load - smr_p - fast_mean - planned_ess_net
        if avg_soc > SOC_DISCHARGE_FLR:
            ess_request = planned_ess_net + max(0.0, residual_gap)
        else:
            ess_request = min(planned_ess_net, 0.0)   # only charging allowed

        ess_dispatch = {}
        if ess_request > 0.5:
            remaining = ess_request
            for e in self.ess:
                if remaining <= 1e-3: ess_dispatch[e.name] = 0.0; continue
                p = e.discharge(remaining, dt_s)
                ess_dispatch[e.name] = p; remaining -= p
        elif ess_request < -0.5:
            remaining = -ess_request
            for e in reversed(self.ess):
                if remaining <= 1e-3: ess_dispatch[e.name] = 0.0; continue
                p = e.charge(remaining, dt_s)
                ess_dispatch[e.name] = -p; remaining -= p
        else:
            for e in self.ess: ess_dispatch[e.name] = 0.0

        mt_lt_gen  = sum(max(0.0, v) for v in ess_dispatch.values())
        ess_charge = sum(-v for v in ess_dispatch.values() if v < 0.0)
        # Net injection to the grid: SMR + fast layer + ESS discharge − ESS charge
        total_gen = smr_p + fast_mean + mt_lt_gen - ess_charge
        unmet = max(0.0, total_load - total_gen)

        # ── Frequency: pass 1 governor placeholder ──────────────────────
        # Each SMR exposes its own governor via `governor_freq_target`,
        # which honors its droop_under / droop_over / dead_band_hz.  ANDES
        # then overlays real DAE dynamics in pass 2 via andes_frequency_pass.
        # Fix v7: clamp surplus-side deficit so governor absorbs excess gen.
        # Surplus is bounded to ~0.1 Hz overshoot (governor bandwidth).
        p_deficit_pu = (total_load - total_gen) / max(self.smr.rated_mw, 1.0)
        p_deficit_pu = float(np.clip(p_deficit_pu, -0.03, 1.5))  # v7: limit surplus
        f_ss = self.smr.governor_freq_target(p_deficit_pu, FREQ_NOMINAL)
        f_ss = float(np.clip(f_ss, FREQ_GEN_TRIP - 1.0, FREQ_NOMINAL + 0.3))
        tau = max(self.smr.inertia * 2.0, 10.0)
        alpha = 1.0 - np.exp(-dt_s / tau)
        if DISPATCH_FREQ_C1 and not is_islanded and self.breaker_status.get("CB_GRID", True):
            # C-1 option 1: tie closed -> the grid sets frequency.
            self.freq = FREQ_NOMINAL
            self._sec_hz = 0.0
        else:
            if DISPATCH_FREQ_C1:
                # C-1 option 1: islanded -> ANDES's secondary loop, closed over
                # this step.  It removes the droop offset down to its deadband,
                # within its authority, at Ki; it holds once the reactor has
                # scrammed (andes_v13._attach_secondary_control freezes it).
                sp = _dispatch_sec_params()
                if sp["enabled"] and not getattr(self.smr, "scrammed", False):
                    err = f_ss - FREQ_NOMINAL
                    keep = float(np.clip(err, -sp["db_hz"], sp["db_hz"]))
                    want = float(np.clip(-(err - keep), -sp["clamp_hz"], sp["clamp_hz"]))
                    self._sec_hz += (want - self._sec_hz) * (1.0 - np.exp(-sp["ki_per_s"] * dt_s))
                f_ss = float(np.clip(f_ss + self._sec_hz, FREQ_GEN_TRIP - 1.0, FREQ_NOMINAL + 0.3))
            self.freq = float(np.clip(
                self.freq + alpha * (f_ss - self.freq),
                FREQ_GEN_TRIP - 1.0, FREQ_NOMINAL + 0.3))   # v7: +0.3 max (was +2.0)

        # Fix 5: virtual-inertia injection from TES during falling frequency
        # (Natrium only; mirrors kw=0.3 in andes_v7 improved design)
        if is_islanded or self.smr.scrammed:
            vi_mw = _natrium_virtual_inertia_mw(
                self.smr, self._freq_prev, self.freq, dt_s
            )
            if vi_mw > 0.0:
                self.smr.tes_energy -= vi_mw * (dt_s / 3_600.0) / self.smr.TES_RTE
                self.smr.tes_energy  = max(0.0, self.smr.tes_energy)
                self.smr.tes_soc     = self.smr.tes_energy / self.smr.TES_CAPACITY_MWH
                total_gen += vi_mw
                unmet      = max(0.0, total_load - total_gen)

        self._freq_prev = self.freq     # Fix 5: save for next step df/dt

        # Decision A-imp: a grid-tied shortfall is imported, not unmet.
        grid_import = 0.0
        if DISPATCH_GRID_IMPORT and not is_islanded and self.breaker_status.get("CB_GRID", True):
            grid_import, unmet = unmet, 0.0

        # Power flow validation with decomposed loads.
        # Slow ESS net = discharge − charge (positive = injection, negative = load).
        slow_ess_net = mt_lt_gen - ess_charge
        fast_ess_net = fast_out["sc_mw_mean"] + fast_out["fw_mw_mean"]
        self._pf_k = getattr(self, "_pf_k", -1) + 1
        pf_result = validate_powerflow_v6(
            self.pf, smr_p, slow_ess_net, fast_ess_net,
            gpu_mw, cool_mw, net_mw, bop_mw,
            is_islanded, dc_only=dc_only, oltc_state=self._oltc,
            ac_sample=(self._pf_k % R_S5_AC_EVERY == 0))

        self._check_cb_trips(self.freq, pf_result, total_load, unmet, None)

        return {
            "smr_mw": smr_p, "ess": ess_dispatch, "fast": fast_out,
            "freq": self.freq, "unmet": unmet, "grid_import": grid_import,
            "socs": {e.name: e.soc for e in self.ess}, "pf": pf_result,
            # v12 fix (2026-08-30): the grid tie breaker must follow the island
            # state.  _apply_pf sets net.switch.closed = not is_islanded, but the
            # recorded snapshot never reflected it, so every stored run reported
            # CB_GRID closed while the tie was physically open.  Overlay it here
            # so the dashboard one-line shows the separation.  (Trip-opened
            # breakers still win: a tripped CB_GRID stays open.)
            "breaker_status": {**dict(self.breaker_status),
                               "CB_GRID": bool(self.breaker_status["CB_GRID"]
                                               and not is_islanded)},
            "load_breakdown": {
                "gpu_mw": gpu_mw, "gpu_ac_mw": gpu_ac_mw,
                "cool_mw": cool_mw, "net_mw": net_mw, "bop_mw": bop_mw,
                "total_mw": total_load,
            },
        }

    def _check_cb_trips(self, freq, pf, load_mw, unmet_mw, t_min):
        def _log(stage, breaker_id=None, hard=True):
            # `hard` separates a PROTECTION OPERATION -- a breaker opening, a
            # UFLS stage, a generator trip, a voltage collapse -- from an
            # ALARM, which notifies an operator and opens nothing.  Only a hard
            # event may set `cb_tripped`, because `cb_tripped` is what carries
            # the -30 CB_PENALTY in score_result_weighted.  Letting a thermal
            # alarm set it reinstated, in the scorer, exactly the defect A2.6-c
            # removed from the relay: 108 of 567 runs in the Track F arm-B
            # sweep were scored as breaker trips on an alarm alone, and 54 of
            # them lost a verdict to it.  See hard_cb_trip().
            self.cb_events.append({
                "trip_min": t_min, "stage": stage, "breaker": breaker_id,
                "hard": bool(hard),
                "freq_hz": round(freq, 4),
                "v_min_pu": round(pf.get("v_min_pu", 1.0), 4),
                "load_mw": round(load_mw, 1), "unmet_mw": round(unmet_mw, 1),
            })
            if hard:
                if not self.cb_tripped:
                    self.cb_tripped = True; self.cb_trip_min = t_min
            else:
                self.cb_alarmed = True

        # ── System-wide frequency trips (UFLS, gen trip) ─────────────────
        # v10: each protection event also raises self.shed_frac so the
        # downstream load actually drops on the next step — that lets the
        # frequency model recover (or collapse further) consistently with
        # the CB action.  NERC PRC-006 reference: stage-1 UFLS sheds 7%,
        # stage-2 sheds an additional 7% (14% cumulative).  Generator
        # trip and voltage collapse take the data centre fully off-line;
        # only BOP / emergency systems remain.
        _forced = getattr(self, "_ufls_forced", None)               # FP-10
        if _forced is not None and abs(getattr(self, "_t_now_min", -1e9) - _forced[0]) < 0.5:
            if "UFLS_S1" in _forced[1] and self._ufls_s1_armed:
                _log("UFLS_S1"); self._ufls_s1_armed = False
                self.shed_frac = max(self.shed_frac, UFLS_DISPATCH_SHED[0])
            if "UFLS_S2" in _forced[1] and self._ufls_s2_armed:
                _log("UFLS_S2"); self._ufls_s2_armed = False
                self.shed_frac = max(self.shed_frac, UFLS_DISPATCH_SHED[1])
        else:
            if freq < FREQ_UFLS_S1 and self._ufls_s1_armed:
                _log("UFLS_S1"); self._ufls_s1_armed = False
                self.shed_frac = max(self.shed_frac, UFLS_DISPATCH_SHED[0])
            elif freq >= FREQ_UFLS_S1 + 0.1: self._ufls_s1_armed = True

            if freq < FREQ_UFLS_S2 and self._ufls_s2_armed:
                _log("UFLS_S2"); self._ufls_s2_armed = False
                self.shed_frac = max(self.shed_frac, UFLS_DISPATCH_SHED[1])
            elif freq >= FREQ_UFLS_S2 + 0.1: self._ufls_s2_armed = True

        if freq < FREQ_GEN_TRIP and self._gen_trip_armed:
            _log("GEN_TRIP"); self._gen_trip_armed = False
            self.shed_frac = 1.0
        elif freq >= FREQ_GEN_TRIP + 0.1: self._gen_trip_armed = True

        if pf.get("voltage_trip", False) and self._v_trip_armed:
            _log("VOLTAGE_COLLAPSE"); self._v_trip_armed = False
            # v10: softened — a real voltage trip drops the worst-affected bus
            # first (≈50% of demand), system either stabilises or cascades on
            # follow-up.  Full data-centre disconnect (1.0) is reserved for
            # GEN_TRIP, which is unambiguous loss-of-source.
            self.shed_frac = max(self.shed_frac, 0.50)
        elif not pf.get("voltage_trip", False): self._v_trip_armed = True

        # ── v7: Per-breaker trips (voltage and thermal at each transformer) ──
        v_per_bus = pf.get("v_per_bus", {})
        t_loading = pf.get("t_loading", {})

        # A2.6-c: advance the device-49 thermal replicas ONCE per step, for
        # every transformer, BEFORE any trip decision.  Integrating inside the
        # per-breaker loop would skip units whose breaker is already open --
        # correct, since a de-energised unit cools -- but would also make the
        # integration order-dependent, so it is done explicitly here.
        self._advance_thermal_replicas(t_loading)

        for cb_id, cb_def in BREAKER_DEFS.items():
            if not self.breaker_status[cb_id]:
                continue  # already tripped, skip

            tripped_reason = None

            # Voltage trip: downstream bus voltage below threshold
            bus_key = cb_def["bus"]
            v_trip_thresh = cb_def["v_trip"]
            bus_v = v_per_bus.get(bus_key, 1.0)
            if bus_v < v_trip_thresh and self._breaker_armed[cb_id]:
                tripped_reason = f"{cb_id}_V_TRIP ({bus_key}={bus_v:.3f} < {v_trip_thresh})"

            # ── Thermal trip: device 49 replica, NOT an instantaneous compare ──
            trafo_key = cb_def.get("trafo")
            e_trip = cb_def.get("thermal_k_trip")
            e_trip = THERM_E_TRIP if e_trip is None else float(e_trip) ** 2
            if trafo_key is not None and trafo_key in self._therm_Ew:
                Ew = self._therm_Ew[trafo_key]
                Eo = self._therm_Eo[trafo_key]
                e_max = max(Ew, Eo)
                img = "winding" if Ew >= Eo else "oil"
                # Alarm at sustained nameplate.  Logged once, does NOT trip and
                # does NOT shed -- an alarm is an operator action, and treating
                # it as a trip is the defect A2.6-c exists to remove.
                if e_max > THERM_E_ALARM and not self._therm_alarmed[trafo_key]:
                    self._therm_alarmed[trafo_key] = True
                    _log(f"{cb_id}_THERMAL_ALARM ({trafo_key} {img} E="
                         f"{e_max:.3f} > {THERM_E_ALARM:.2f}, "
                         f"K={t_loading.get(trafo_key, 0.0):.1f}%)",
                         hard=False)
                elif e_max < THERM_E_ALARM * 0.90:
                    self._therm_alarmed[trafo_key] = False
                if e_max > e_trip and self._breaker_armed[cb_id]:
                    tripped_reason = (
                        f"{cb_id}_THERMAL ({trafo_key} {img} image E="
                        f"{e_max:.3f} > {e_trip:.3f}, "
                        f"= {math.sqrt(e_max):.2f} pu sustained equivalent)")

            if tripped_reason:
                self.breaker_status[cb_id] = False  # open the breaker
                self._breaker_armed[cb_id] = False
                _log(tripped_reason, breaker_id=cb_id)
                # v10: tie per-breaker openings into shed_frac.  Values are
                # cumulative (max-of) so multiple trips don't cancel each
                # other; full disconnect (1.0) is GEN_TRIP-only, since a
                # local breaker opening still leaves the SMR feeding what
                # didn't lose its tie.
                #   CB_T2 (sub step-down) → ≈50% of demand isolated
                #   CB_T4 (cooling)        → cooling subset only
                #   CB_T5 (network)        → IT/network subset only
                #   CB_T6 / CB_T7          → minor; ignored for shedding
                if cb_id == "CB_T2":
                    self.shed_frac = max(self.shed_frac, 0.50)
                elif cb_id == "CB_T4":
                    self.shed_frac = max(self.shed_frac, 0.30)   # cooling ≈ 30% of mix
                elif cb_id == "CB_T5":
                    self.shed_frac = max(self.shed_frac, 0.10)   # IT network ≈ 10%
            else:
                # Re-arm if conditions cleared (with hysteresis)
                bus_v_ok = bus_v >= (v_trip_thresh + 0.03)
                if trafo_key is not None and trafo_key in self._therm_Ew:
                    trafo_ok = max(self._therm_Ew[trafo_key],
                                   self._therm_Eo[trafo_key]) < 0.90 * e_trip
                else:
                    trafo_ok = True
                if bus_v_ok and trafo_ok:
                    self._breaker_armed[cb_id] = True

    # ── A2.6-c: IEEE C37.2 device 49 thermal replica ────────────────────────
    def _advance_thermal_replicas(self, t_loading):
        """Two first-order thermal images per transformer:

            E(k+1) = E(k) + (K^2 - E(k)) * dt/tau

        K is loading in pu of nameplate (t_loading arrives in PERCENT).  E is
        the squared-current image in pu of rated rise: E = 1.0 is sustained
        nameplate, and E settles to K^2 under constant loading K.

        Seeded at K^2 on the first sample -- the plant is assumed to arrive at
        t = 0 in thermal steady state at whatever it is carrying, which is the
        conservative choice: seeding at 0 would give every run a free thermal
        head start of up to tau_oil = 150 min.
        """
        for cb_def in BREAKER_DEFS.values():
            key = cb_def.get("trafo")
            if key is None:
                continue
            K = float(t_loading.get(key, 0.0)) / 100.0
            K2 = K * K
            if key not in self._therm_Ew:
                self._therm_Ew[key] = K2
                self._therm_Eo[key] = K2
                self._therm_alarmed[key] = False
                continue
            self._therm_Ew[key] += (K2 - self._therm_Ew[key]) * (DT_S / THERM_TAU_W_S)
            self._therm_Eo[key] += (K2 - self._therm_Eo[key]) * (DT_S / THERM_TAU_O_S)

    def reset(self, initial_soc=0.60):
        self.smr.reset()
        for e in self.ess: e.reset(initial_soc)
        self.fast_ctl.reset(0.65)
        self.cooling.reset()
        self.freq = 60.0; self._freq_prev = 60.0; self.cb_tripped = False
        self._oltc = {"tap": None}
        self._sec_hz = 0.0
        self.cb_events = []; self.cb_trip_min = None; self.cb_alarmed = False
        self._ufls_s1_armed = self._ufls_s2_armed = True
        self._gen_trip_armed = self._v_trip_armed = True
        # v7: reset per-breaker state
        self.breaker_status = {cb_id: True for cb_id in BREAKER_DEFS}
        self._breaker_armed = {cb_id: True for cb_id in BREAKER_DEFS}
        # A2.6-c: clear the thermal replicas.  MUST be cleared, not zeroed --
        # an empty dict re-seeds at K^2 on the next sample, while zeroing would
        # hand every reset run a 150-min thermal head start.
        self._therm_Ew = {}
        self._therm_Eo = {}
        self._therm_alarmed = {}
        # v10: reset load-shedding state
        self.shed_frac = 0.0


# ═══════════════════════════════════════════════════════════════════════════════
#  Scenarios S1-S7 — Decomposed by bus
# ═══════════════════════════════════════════════════════════════════════════════
#
#  Each scenario returns a dict with:
#    "gpu_mw"   — array: GPU compute load on the 480 VAC GPU bus (the dynamic signal)
#    "cool_mw"  — array or None: cooling plant MW (None = use thermal lag)
#    "net_mw"   — array or None: network/storage MW (None = compute from GPU)
#    "bop_mw"   — float: facility BOP (constant)
#    "load"     — array: total facility load (backward compat with scoring)
#    + scenario metadata (t, title, desc, scram_min, island_min, etc.)
#
# ═══════════════════════════════════════════════════════════════════════════════

def _t(dur_min):
    return np.arange(0, dur_min * 60, DT_S)


# L-9 (code audit, 16 Oct 2026): the six profile builders below seeded the GLOBAL
# NumPy generator (np.random.seed(101..107)), so any later global draw depended on
# which builder ran last.  Each now draws from its own RandomState with the same
# seed, which yields the same stream, so every profile is bit-identical.

def scenario_1_training_surge():
    """
    S1 — AI Training Surge: GPU bus ramps from 80 MW (idle inference) to
    200 MW (full training) over 70 minutes.  Cooling lags 3-5 min behind.
    Network stays mostly flat.  BOP constant.
    """
    t = _t(180); _rng = np.random.RandomState(101); n = len(t)
    gpu = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        if m < 30:
            gpu[i] = 80 + _rng.normal(0, 2)     # idle inference
        elif m < 100:
            gpu[i] = 80 + 120 * (1 - np.exp(-4.5 * (m - 30) / 70)) + _rng.normal(0, 4)
        else:
            gpu[i] = 200 + _rng.normal(0, 5)    # full training
    gpu = np.clip(gpu, 30, CAMPUS_IT_NAMEPLATE_MW)   # A1.9: was 250

    # Cooling computed by thermal lag model (None signals the runner)
    # Network computed from GPU (None)
    # Estimate total for backward compat
    cool_est = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    net_est  = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
    total    = gpu / RECTIFIER_EFF + cool_est + net_est + FACILITY_BOP_MW

    return {
        "short_name": "S1: AI Training Surge",
        "title": "Scenario 1 — AI Training Surge",
        "desc": "GPU 80->200 MW (2.5x) | cooling lags 3-5 min | 180 min",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": np.clip(total, 40, 500),
        "island_min": None, "scram_min": None, "reconnect_min": None,
        "color": "#ff7700", "fast_noise_std": 6.0,
        # Fast event: SYNCHRONISED JOB LAUNCH, then the collective oscillation.
        # The 80->200 MW ramp is 0.05 MW/s — 2 MW across a 40 s ANDES window,
        # i.e. nothing.  What is fast is the scheduler admitting a job.
        # A4.2: magnitude and shape are now SOURCED, not assumed.
        #   step  -> ASPLOS'24 Table 4: 37.5 % of provisioned capacity in 2 s,
        #            so a 2 s RAMP is the measured shape, not an instant step.
        #   osc   -> Choukse et al. measured band, at its damaging low end.
        "dyn_events": [
            {"kind": "ramp", "t": 10.0, "dur_s": 2.0,
             "delta_mw": round(AI_TRAIN_SWING_FRAC_2S * CAMPUS_IT_NAMEPLATE_MW, 1)},
            {"kind": "osc", "t": 14.0,
             "amp_mw": round(AI_OSC_AMP_FRAC * AI_TRAIN_SWING_FRAC_2S
                             * CAMPUS_IT_NAMEPLATE_MW, 1),
             "period_s": round(1.0 / AI_OSC_WORST_HZ, 2), "cycles": 8},
        ],
        "dyn_at_min": 30.0,   # job launches at the foot of the ramp (GPU 80 MW)
        **({"dyn_events_2": [
                {"kind": "osc", "t": 10.0,
                 "amp_mw": round(AI_OSC_AMP_FRAC * AI_TRAIN_SWING_FRAC_2S
                                 * CAMPUS_IT_NAMEPLATE_MW, 1),
                 "period_s": round(1.0 / AI_OSC_WORST_HZ, 2), "cycles": 8}],
            "dyn_at_min_2": SECOND_WINDOW_S1_MIN} if SECOND_WINDOW else {}),   # FP-9
    }


def scenario_2_islanding():
    """
    S2 — Grid Islanding: BTM switch opens at t=20 min.
    GPU stays at inference level with ±30% oscillations.
    All buses must survive on SMR + ESS alone.
    """
    t = _t(120); _rng = np.random.RandomState(102); n = len(t)
    gpu = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        if m < 20:
            gpu[i] = 100 + _rng.normal(0, 2)
        else:
            o1 = 0.30 * np.sin(2 * np.pi * (m - 20) / 18)
            o2 = 0.10 * np.sin(2 * np.pi * (m - 20) / 7 + 0.8)
            gpu[i] = 100 * (1 + o1 + o2) + _rng.normal(0, 3)
    gpu = np.clip(gpu, 30, CAMPUS_IT_NAMEPLATE_MW)   # A1.9: was 200

    cool_est = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    net_est  = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
    total    = gpu / RECTIFIER_EFF + cool_est + net_est + FACILITY_BOP_MW

    return {
        "short_name": "S2: Grid Islanding",
        "title": "Scenario 2 — Grid Islanding Event",
        "desc": "BTM opens t=20 min | GPU ±30% inference oscillations | 120 min",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": np.clip(total, 40, 350),
        "island_min": 20.0, "scram_min": None, "reconnect_min": None,
        "color": "#00cfff", "fast_noise_std": 5.0,
    }


def scenario_3_cooling_failure():
    """
    S3 — Cascading Cooling Failure: CRAC/CRAH compressor cycling causes
    cooling bus oscillations.  GPU load stays roughly constant — it's the
    cooling plant that's misbehaving, not the GPUs.
    """
    t = _t(90); _rng = np.random.RandomState(104); n = len(t)
    gpu = 140.0 + _rng.normal(0, 3, n)  # GPU stays constant
    gpu = np.clip(gpu, 80, 180)

    # ── A4.0 fix: this array was the THIRD frozen copy of the load model ──────
    # It read `cool[i] = 55 + osc`, a hardcoded 55 MW baseline against a 140 MW
    # GPU bus — a 39 % cooling ratio, i.e. the pre-A1.3 AIR-COOLED value, still
    # sitting here after A1.7 patched the constants and A1.8 patched the
    # andes_base_v13 load dicts.  It is now DERIVED, like the other six scenarios.
    #
    # The oscillation is kept as a FRACTION of the baseline (it was +-64 % of
    # 55 MW), so the scenario's dynamic character is preserved while its
    # magnitude follows the load model.
    #
    # OPEN FOR A4.2: the stated mechanism — "CRAC/CRAH compressor cycling" — is
    # itself an air-cooled artefact.  The A1.3 plant is direct-to-chip liquid
    # with adiabatic dry coolers and a trim chiller; it has no CRAH fleet to
    # cycle.  The right S3 mechanism is CDU/pump or dry-cooler-bank failure.
    # Magnitude is fixed here; the mechanism is re-parameterized in A4.2.
    cool_base = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    OSC_FRAC = (20.0 / 55.0, 10.0 / 55.0, 5.0 / 55.0)   # preserved swing shares
    cool = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        if m < 10:
            cool[i] = cool_base[i] * (1 + _rng.normal(0, 2.0 / 55.0))
        else:
            osc = cool_base[i] * (
                  OSC_FRAC[0] * np.sin(2 * np.pi * (m - 10) / 9 + 0.3)
                + OSC_FRAC[1] * np.sin(2 * np.pi * (m - 10) / 4.5 + 1.1)
                + OSC_FRAC[2] * np.sin(2 * np.pi * (m - 10) / 11 + 2.0))
            cool[i] = cool_base[i] + osc \
                      + _rng.normal(0, cool_base[i] * 3.0 / 55.0)
    # Floor is the A1.5 critical-cooling figure, not an arbitrary 15 MW: TCS +
    # FWS pumps cannot be shed with the GPUs (10.9 MWh-th parked in the loops).
    cool = np.clip(cool, COOLING_CRITICAL_MW * 0.5, 100)

    net_est = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
    total   = gpu / RECTIFIER_EFF + cool + net_est + FACILITY_BOP_MW

    # ── Fast event: HALL COOLING LOSS -> HALL THERMAL THROTTLE ───────────────
    # A cooling failure's fast event is not the cooling load going away — that
    # is small.  It is that the hall's RACKS cannot run without coolant.  Three
    # coupled stages, which is the second-order coupling the design brief asks
    # for:
    #   t = 10 s                    the hall's CDU/loop trips; its pump and
    #                               dry-cooler load is rejected
    #   t = 10 + DTC_TIME_TO_THROTTLE_S   cold plates reach throttle temperature
    #   over the following 5 s      the hall's GPUs clock down to the idle floor
    #
    # A4.2 corrections to the A4.0c placeholder:
    #   * detect-to-throttle was assumed at 3 s.  It is now 19 s, from the
    #     project's own cold-plate calculation, bounded above by ASHRAE
    #     1972-TRP's 30 s CPU-class measurement.  19 s is a MUCH gentler event
    #     than 3 s and the honest one.
    #   * the racks do not TRIP, they THROTTLE.  Thermal protection clocks a GPU
    #     down; it does not open a breaker.  The floor is the ASPLOS'24 idle
    #     power, 20 % of nameplate — not zero.
    gpu_hall   = 140.0 / N_HALLS                            # 17.5 MW operating
    cool_hall  = gpu_hall * COOLING_RATIO_BASE              # 1.75 MW
    hall_floor = AI_GPU_IDLE_FRAC * HALL_GPU_NAMEPLATE_MW   # 5.00 MW idle
    dyn_events = [
        {"kind": "step", "t": 10.0, "delta_mw": -round(cool_hall, 2)},
        {"kind": "ramp", "t": 10.0 + DTC_TIME_TO_THROTTLE_S, "dur_s": 5.0,
         "delta_mw": -round(max(0.0, gpu_hall - hall_floor), 2)},
    ]

    return {
        "short_name": "S3: Cooling Failure",
        "title": "Scenario 3 — Cascading Cooling Failure",
        "desc": "Cooling bus oscillates ~5-22 MW | GPU steady 140 MW | 90 min",   # R-18: was "30-90 MW" (air-cooled era)
        "t": t, "gpu_mw": gpu, "cool_mw": cool, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": np.clip(total, 60, 400),
        "island_min": None, "scram_min": None, "reconnect_min": None,
        "color": "#ff44aa", "fast_noise_std": 6.0,
        "dyn_events": dyn_events, "dyn_at_min": 30.0,
    }


def _s4_staged_events():
    """R-12b: the 100 MW inrush as two staged blocks (each: step, then decay to 14 %)."""
    ev = []
    for i in range(2):
        t0 = 10.0 + i * S4_BLOCK_GAP_S
        heat = {"heat": 0} if _dyn.COOLING_TWO_LAG else {}
        ev += [{"kind": "step", "t": t0, "delta_mw": S4_BLOCK_MW, **heat},
               {"kind": "ramp", "t": t0, "dur_s": 30.0, "delta_mw": -0.86 * S4_BLOCK_MW, **heat}]
    return ev


def scenario_4_black_start():
    """
    S4 — Black Start / Cold Load Pickup: Full microgrid restart.
    Buses energize in sequence: BOP first, then network, then GPU
    (staged), then cooling follows GPU ramp with thermal lag.
    """
    t = _t(180); _rng = np.random.RandomState(105); n = len(t)
    gpu = np.zeros(n)
    net_load = np.zeros(n)
    bop = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        # Phase 0 (0-2 min): only BOP (emergency lighting, fire systems)
        if m < 2:
            # A2.8 / frozen copy #5.  This was a hardcoded 3.0 MW while
            # FACILITY_BOP_MW is 0.3 — a 10x stale literal left over from
            # when A1.4 changed BOP 6.0 -> 0.3 and this line did not follow.
            # Invisible until A2.8 right-sized T7 from a 15 MVA placeholder
            # to the 500 kVA unit A2.2 actually specifies: at 15 MVA it read
            # as 20 % loading, at 0.5 MVA it read as 1031 % and collapsed
            # bus 9 in 45 of the 81 S4 runs.  Black start energises the FULL
            # BOP block first, so the constant is the right value.
            gpu[i] = 0; net_load[i] = 0; bop[i] = FACILITY_BOP_MW
        # Phase 1 (2-5 min): BOP full + network starting
        elif m < 5:
            gpu[i] = 0
            net_load[i] = NETWORK_BASE_MW * (m - 2) / 3.0 + _rng.normal(0, 1)
            bop[i] = FACILITY_BOP_MW
        # Phase 2 (5-15 min): network up + GPU servers booting
        elif m < 15:
            gpu[i] = 40 * (m - 5) / 10.0 + _rng.normal(0, 2)  # gradual boot
            net_load[i] = NETWORK_BASE_MW + _rng.normal(0, 1)
            bop[i] = FACILITY_BOP_MW
        # Phase 3 (15-18 min): GPU inrush spike (mass power-on)
        elif m < 18:
            gpu[i] = 40 + 100 * np.exp(-2.0 * (m - 15)) + _rng.normal(0, 6)
            net_load[i] = NETWORK_BASE_MW + _rng.normal(0, 1)
            bop[i] = FACILITY_BOP_MW
        # Phase 4 (18-60 min): staggered boot sequence
        elif m < 60:
            gpu[i] = 60 + 80 * (m - 18) / 42 + _rng.normal(0, 4)
            net_load[i] = NETWORK_BASE_MW + _rng.normal(0, 1)
            bop[i] = FACILITY_BOP_MW
        # Phase 5 (60+ min): normal inference operations
        else:
            gpu[i] = 140 + _rng.normal(0, 5)
            net_load[i] = NETWORK_BASE_MW + _rng.normal(0, 1)
            bop[i] = FACILITY_BOP_MW

    gpu = np.clip(gpu, 0, CAMPUS_IT_NAMEPLATE_MW)    # A1.9: was 250
    net_load = np.clip(net_load, 0, 30)
    bop = np.clip(bop, 0, 10)

    # Cooling follows GPU with lag (computed by model)
    cool_est = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    total    = gpu / RECTIFIER_EFF + cool_est + net_load + bop

    return {
        "short_name": "S4: Black Start",
        "title": "Scenario 4 — Black Start / Cold Load Pickup",
        "desc": "Staged restart: BOP->Net->GPU->Cooling | inrush t=15 min | 180 min",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": net_load,
        "bop_mw": None,   # variable during startup
        "_bop_array": bop, # use this array instead of constant
        "load": np.clip(total, 0, 450),
        "island_min": None, "scram_min": None, "reconnect_min": None,
        "color": "#ff9900", "fast_noise_std": 12.0,
        "black_start": True,
        # Fast event: COLD-LOAD PICKUP INRUSH.  This one the scenario already
        # had — Phase 3's +100 MW spike decaying with tau = 30 s is genuinely on
        # the ANDES timescale.  It simply never reached ANDES: v12's router
        # tested only scram_min and island_min, so S4's `black_start` marker was
        # silently dropped (A4.0b).  Reproduced here as step + decay ramp.
        # A black start has no utility by definition, so islanded is not an
        # assumption here — it is the scenario.
        #
        # A4.1 RESULT: [ASSUMPTION — NO SOURCE EXISTS].  A systematic search
        # found NO published data-center-specific cold-load-pickup factor or
        # decay time constant.  The canonical CLPU reference (IEEE PES PSRC
        # Working Group D1, "Cold Load Pickup Issues", report 075: 4.8x initial
        # decaying to 2.2x at 15 min; 3.4-6.7x measured on real feeders) is the
        # WRONG LOAD CLASS and must not be presented as a data-center number:
        # feeder CLPU is dominated by loss of THERMOSTATIC diversity, which a
        # data center does not have.  A data center's restoration inrush is
        # transformer magnetising inrush + UPS battery recharge + chiller and
        # pump motor starting — a different composition with a much shorter
        # tail.  The +100 MW / tau = 30 s below is the project's own assumption,
        # inherited from the S4 dispatch array, and is flagged as such in the
        # A4.3 provenance table.  Closing it properly means deriving it from the
        # equipment list — a real gap, and a candidate original contribution.
        "dyn_events": (_s4_staged_events() if R_S4_STAGED else [
            {"kind": "step", "t": 10.0, "delta_mw": 100.0},
            {"kind": "ramp", "t": 10.0, "dur_s": 30.0, "delta_mw": -86.0},
        ] if not _dyn.COOLING_TWO_LAG else [          # FP-11: the inrush carries no heat
            {"kind": "step", "t": 10.0, "delta_mw": 100.0, "heat": 0},
            {"kind": "ramp", "t": 10.0, "dur_s": 30.0, "delta_mw": -86.0, "heat": 0},
        ]),
        **({"s4_procedure": f"staged: 2 x {S4_BLOCK_MW:.0f} MW blocks, {S4_BLOCK_GAP_S:.0f} s apart (R-12b)"}
           if R_S4_STAGED else {}),
        "dyn_at_min": 15.0,   # the inrush instant, NOT the scenario midpoint
    }


def scenario_5_inference_marathon():
    """
    S5 — 24hr Inference Marathon: GPU bus follows diurnal pattern.
    Cooling tracks with thermal lag.  Network steady.
    dc_only=True to avoid 1440 AC power-flow calls.
    """
    t = _t(1440); _rng = np.random.RandomState(106); n = len(t)
    gpu = np.zeros(n)
    for i, ti in enumerate(t):
        h = ti / 3600
        diurnal = 1.0 + 0.15 * np.sin(np.pi * (h - 6) / 16) if 6 <= h <= 22 else 0.85
        base = 120 * diurnal
        burst = 0.0
        for bh in [2, 10, 18]:
            dt2 = h - bh
            if 0 <= dt2 < 1.5:
                burst += 60 * (1 - np.exp(-4 * dt2)) * np.exp(-1.5 * dt2)
        gpu[i] = base + burst + _rng.normal(0, 3)
    gpu = np.clip(gpu, 60, CAMPUS_IT_NAMEPLATE_MW)   # A1.9: was 250

    cool_est = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    net_est  = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
    total    = gpu / RECTIFIER_EFF + cool_est + net_est + FACILITY_BOP_MW

    return {
        "short_name": "S5: Inference Marathon",
        "title": "Scenario 5 — Sustained Inference Marathon (24 hr)",
        "desc": "GPU 100-140 MW diurnal | 3 training bursts | 1440 min",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": np.clip(total, 60, 400),
        "island_min": None, "scram_min": None, "reconnect_min": None,
        "color": "#44ff99", "fast_noise_std": 4.0,
        "dc_only": True,
        # Fast event: INFERENCE SERVING-FLEET OSCILLATION.  The diurnal profile
        # is 24 h; nothing in it is fast.
        # A4.2 SOURCED: ASPLOS'24 Table 4 gives inference a max power change of
        # 9 % of provisioned capacity in 2 s, against training's 37.5 % — about
        # 4x smoother, because request arrival times are uncorrelated so
        # per-node peaks do not align (Insight 9).  Realised here as a sinusoid
        # whose half-period is 2 s, so its peak-to-peak swing IS the measured
        # 2-second figure: amp = 9 % x 199.9 / 2, period 4 s.
        # This is the scenario that asks whether the fast layer earns its cost
        # during ORDINARY operation rather than during a fault.
        "dyn_events": [
            {"kind": "osc", "t": 10.0,
             "amp_mw": round(AI_INFER_SWING_FRAC_2S * CAMPUS_IT_NAMEPLATE_MW / 2, 1),
             "period_s": 4.0, "cycles": 12},
        ],
        "dyn_at_min": 600.0,   # h=10, inside a training burst
    }


def scenario_6_train_to_inference():
    """
    S6 — Training to Inference Transition: GPU bus drops from 200 MW to
    50 MW in ~60 seconds (cluster stops training, switches to inference).
    Cooling bus lags: still running hot for 3-5 minutes after GPU drops.
    Then GPU rebounds to 160 MW as new inference workload arrives.
    """
    t = _t(180); _rng = np.random.RandomState(107); n = len(t)
    gpu = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        if m < 20:
            gpu[i] = 80 + _rng.normal(0, 3)     # pre-training idle
        elif m < 30:
            gpu[i] = 80 + 120 * (1 - np.exp(-5 * (m - 20) / 10)) + _rng.normal(0, 5)
        elif m < 50:
            gpu[i] = 200 + _rng.normal(0, 5)    # full training
        elif m < 51:
            gpu[i] = 200 - 150 * (m - 50) + _rng.normal(0, 6)  # hard drop
        elif m < 80:
            gpu[i] = 50 + _rng.normal(0, 3)     # light inference
        elif m < 95:
            gpu[i] = 50 + 110 * (1 - np.exp(-4 * (m - 80) / 15)) + _rng.normal(0, 4)
        else:
            gpu[i] = 160 + _rng.normal(0, 5)
    gpu = np.clip(gpu, 20, CAMPUS_IT_NAMEPLATE_MW)   # A1.9: was 250

    cool_est = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    net_est  = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
    total    = gpu / RECTIFIER_EFF + cool_est + net_est + FACILITY_BOP_MW

    return {
        "short_name": "S6: Training to Inference",
        "title": "Scenario 6 — Training to Inference Transition",
        "desc": "GPU 200->50 MW drop in 60s | cooling lags behind | 180 min",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": np.clip(total, 20, 420),
        "island_min": None, "scram_min": None, "reconnect_min": None,
        "color": "#cc44ff", "fast_noise_std": 10.0,
        # Fast event: THE JOB DRAIN.  The largest dispatch step anywhere in the
        # set (166 MW), reported by the transient pass as 7.2 mHz because it
        # never saw it (A4.0b).
        #
        # A4.1 RESULT: no published source gives a checkpoint / job-drain
        # magnitude AND duration together.  Llama 3 (arXiv:2407.21783 Sec 3.3.4)
        # NAMES checkpointing and job shutdown as causes of "instant
        # fluctuations ... on the order of tens of megawatts" but quantifies
        # nothing.  So the event is COMPOSED from two ASPLOS'24 measurements,
        # and the composition is ours:
        #   magnitude [DERIVED]  97 % peak utilisation -> 20 % idle floor
        #                        = a 77-point step in provisioned terms
        #   rate      [SOURCED]  bounded by the observed 37.5 % in 2 s
        # The resulting 8.2 s drop is far harsher than the scenario's own 60 s
        # dispatch ramp — deliberately.  The timescale rule asks for the FASTEST
        # real event inside the scenario, and the fastest rate anyone has
        # published is the one that governs.
        "dyn_events": [
            {"kind": "ramp", "t": 10.0,
             "dur_s": round((AI_TRAIN_PEAK_UTIL - AI_GPU_IDLE_FRAC)
                            / (AI_TRAIN_SWING_FRAC_2S / 2.0), 1),
             "delta_mw": -round((AI_TRAIN_PEAK_UTIL - AI_GPU_IDLE_FRAC)
                                * CAMPUS_IT_NAMEPLATE_MW, 1),
             "n_steps": 20},
        ],
        "dyn_at_min": 49.0,   # just before the drop, GPU at 200 MW
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  S7 SPLIT — decision F-1 (17 Sep 2026), implemented F2-b (24 Sep 2026)
# ═══════════════════════════════════════════════════════════════════════════════
#
#  S7 carried ONE assumed island duration of 115 minutes (A5.1-a, never sourced).
#  F0-a measured the restart distribution from NRC Power Reactor Status Reports
#  (323 scram-like outages over 495 unit-years, 2021-2025) and found it BIMODAL,
#  with 115 min sitting in the gap between the two modes -- "a value for a plant
#  that does not exist" (Nathan, 17 Sep).  The two modes are now two scenarios:
#
#    S7a  PROMPT RESTART, cause KNOWN, and enough excess reactivity to override
#         the xenon already building.  Minutes to ~2 h.  <= 13.3 % of scram-like
#         outages -- and 13.3 % is a CEILING, not a measurement: the NRC data is
#         daily and S7a is shorter than one day by construction (F0-a 5.1).
#         Layer: ANDES transient.  Covered by grid-forming inverter, then BESS
#         energy / shed to the checkpoint floor.
#
#    S7b  EXTENDED OUTAGE, cause UNKNOWN: post-trip review plus xenon decay.
#         24-72 h.  >= 86.7 % of scram-like outages -- the defensible figure.
#         Layer: ADEQUACY / ECONOMICS.  NO BESS covers this.  Covered by grid
#         import, backup generation, or curtailment.
#
#  WHY THE PRE-SCRAM PHASE IS SHARED, AND WHY THAT IS NOT THE INERTNESS DEFECT.
#  S7a and S7b are the SAME TRIP.  The first sixty seconds of a two-hour outage
#  and the first sixty seconds of a seventy-two-hour outage are the same event;
#  the machine does not yet know how long it will be down.  So the two builders
#  use the SAME SEED and the SAME pre-SCRAM operating point ON PURPOSE, they
#  produce the SAME ANDES cache key, and they SHOULD return an identical
#  transient.  That is correct physics, not a silent no-op -- but it looks
#  exactly like this project's recurring defect, so it is MEASURED rather than
#  asserted: `f2b_prove_s1_s6.py` checks that the ANDES traces are identical AND
#  that the dispatch-layer arrays and the island flag are not.
#
#  WHAT S7b DOES NOT DO.  S7b is not a 72-hour transient.  The dispatch layer is
#  180 samples at DT_S = 60 s -- three hours -- and simulating three days of
#  electromagnetic transients to answer an energy question would be absurd.  The
#  180-minute window is the FRONT END of the outage (the island holding reduced
#  ops while the post-trip review runs, which is genuinely what happens in the
#  first three hours of an unexplained trip); the 24-72 h question is answered
#  analytically by `evaluate_s7b_adequacy` below.  Read `scoring_note` on the
#  scenario dict before quoting an S7b score.

# Full-campus island.  ONE definition for both halves of the split.  A second
# literal here would be frozen copy #6, and this project has already found that
# defect five times.  A1.9 (2026-10-14): the rack count, 199.9 MW -- was the
# A1.8 nameplate fill (250 - 16.8) / 1.103 = 211.4 MW.
_S7_GPU_FULL_MW  = CAMPUS_IT_NAMEPLATE_MW
_S7_GPU_SHED_MW  = 0.25 * _S7_GPU_FULL_MW   # 49.975 MW -- the same 25 % curtail (40 / 160)
_S7_SCRAM_MIN    = 30.0                     # trip instant, both modes
_S7_ISLAND_MIN   = 35.0                     # island established, both modes

# F0-a section 7, mode 1: power ascension ALONE floors at 1.42 h (BWRX-300) and
# 2.0 h (NuScale), `derived` from sourced vendor ramp rates.  The scenario is
# reactor-independent -- one load profile swept across all three reactors -- so
# it takes the BINDING (longest) floor across the reactor set, 2.0 h = 120 min.
# This REPLACES the unsourced 115 min of A5.1-a, and it is the BEST case for a
# prompt restart, which is correct: S7a is the best case by definition.
# NOTE the residual conservatism: 120 min is the floor for RETURN TO FULL POWER,
# not for resynchronisation, so S7a's island is if anything slightly long.
_S7A_ISLAND_DURATION_MIN = 120.0
_S7A_RECONNECT_MIN       = _S7_ISLAND_MIN + _S7A_ISLAND_DURATION_MIN   # 155.0

# The horizons S7b is evaluated over.  A RANGE, not a point: the 24 h lower
# bound is UNSOURCED (F0-a 5.2 -- it contains an unpublished post-trip-review
# term), while the xenon physics above it is sourced (peak ~10-11 h, poisoned
# out to ~35 h for a CANDU).  Sweeping the horizon is the only honest form.
S7B_HORIZONS_H = (24.0, 48.0, 72.0)


def _s7_pre_trip_profile(t, rng):
    """The shared pre-SCRAM + immediate-curtailment profile of both S7 modes.

    Minutes 0-30 normal training at the full-campus island load; 30-35 the 25 %
    post-SCRAM GPU curtailment (A4-b); from 35 on, reduced ops.  Returns the GPU
    array already filled through minute 35 and the reduced-ops level.
    """
    n = len(t)
    gpu = np.zeros(n)
    reduced = _S7_GPU_FULL_MW - _S7_GPU_SHED_MW          # 149.925 MW (A1.9; was 158.55)
    for i, ti in enumerate(t):
        m = ti / 60.0
        if m < _S7_SCRAM_MIN:
            gpu[i] = _S7_GPU_FULL_MW + rng.normal(0, 4)
        elif m < _S7_ISLAND_MIN:
            gpu[i] = (_S7_GPU_FULL_MW
                      - _S7_GPU_SHED_MW * (m - _S7_SCRAM_MIN) / 5.0
                      + rng.normal(0, 5))
        else:
            gpu[i] = reduced + rng.normal(0, 4)
    return gpu, reduced


def _s7_facility_from_gpu(gpu):
    """The one derivation chain, shared by both modes.

    Deliberately NOT a literal anywhere: `load_model_sync` exists because this
    project has found five frozen copies of the load model, and a scenario
    builder that hardcodes a cooling or BOP number is how four of them started.
    """
    cool_est = np.clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
    net_est  = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
    total    = gpu / RECTIFIER_EFF + cool_est + net_est + FACILITY_BOP_MW
    return np.clip(total, 66, 350)


def scenario_7_partial_scram_reconnect():
    """
    S7a — largest single generating-unit trip, islanded, PROMPT RESTART.

    (Function name retained: `load_model_sync` reaches this builder by name to
    assert that the dispatch array and `LOAD_S7` describe the same island, and
    renaming it would break a falsification guard to save a cosmetic.  The
    SCENARIO is now S7a; see the S7 SPLIT block above.)

    A5.1 / R1: this scenario was called "Partial SCRAM", which is true for
    exactly ONE of the three reactors.  What it actually applies is each
    plant's own N-1 contingency -- the loss of its largest single generating
    unit -- and that differs by architecture BY DESIGN:

        NuScale 4x77   loses 1 of 4 modules   -> 231 MW remains (75 %)
        Natrium        loses the reactor      -> ~169-179 MW via the TES path
        BWRX-300 1x300 loses the whole plant  ->  21 MW decay heat (7 %)

    The asymmetry is the comparison, not a flaw in it.  A single-unit plant
    has no partial-scram state, and that is precisely the property this
    scenario exists to price.

    GPU curtails to stay within remaining capacity.  The island runs 120 min
    (F0-a mode-1 power-ascension floor, binding reactor) and the plant
    resynchronises at t = 155 min.  All buses present.

    ── AMENDS A FROZEN INPUT (freeze memo section 5, amendment A-W5-a) ────────
    Island duration 115 -> 120 min.  The transient pass is unaffected: it
    snapshots the operating point at `scram_min` = 30 and integrates ~60-90 s,
    so the ANDES nadir, ROCOF and voltage results are IDENTICAL to published
    S7.  What moves is the dispatch-layer energy integral and everything scored
    from it.  The 81 stored `S7: Partial SCRAM+Reconnect` run files are
    invalidated by this change and must be deleted, not reused -- the rename to
    S7a is what forces that rather than letting a stale file survive.
    """
    GPU_FULL    = _S7_GPU_FULL_MW
    GPU_SHED    = _S7_GPU_SHED_MW

    t = _t(180)
    rng = np.random.RandomState(108)
    n = len(t)
    gpu, GPU_REDUCED = _s7_pre_trip_profile(t, rng)
    for i, ti in enumerate(t):
        m = ti / 60.0
        if m < _S7A_RECONNECT_MIN:
            continue                                  # set by the shared profile
        elif m < _S7A_RECONNECT_MIN + 3.0:
            dt2 = m - _S7A_RECONNECT_MIN
            gpu[i] = GPU_REDUCED + 13.2 * np.exp(-1.5 * dt2) \
                     * np.cos(2 * np.pi * dt2 / 1.5) + rng.normal(0, 4)
        else:
            gpu[i] = GPU_REDUCED + GPU_SHED * min(
                (m - _S7A_RECONNECT_MIN - 3.0) / 20.0, 1.0) + rng.normal(0, 5)
    gpu = np.clip(gpu, 66, CAMPUS_IT_NAMEPLATE_MW)   # A1.9: was 265

    return {
        "short_name": "S7a: Prompt Restart (cause known)",
        "title": "Scenario 7a — Short Island, Prompt Restart",
        "desc": f"Full-campus island | SCRAM t=30 min | GPU {GPU_FULL:.1f} -> "
                f"{GPU_REDUCED:.1f} MW (shed {GPU_SHED:.1f}) | island "
                f"{_S7A_ISLAND_DURATION_MIN:.0f} min "
                f"(F0-a mode-1 ramp floor) | resync t={_S7A_RECONNECT_MIN:.0f}",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": _s7_facility_from_gpu(gpu),
        # A4-b: the DECLARED design value, so `load_model_sync` can compare it
        # to LOAD_S7 exactly instead of against a noisy realisation of the
        # array.  DT_S is 60 s, so the pre-SCRAM phase is only ~30 samples of
        # sigma = 4 MW noise -- averaging it leaves ~0.7 MW of standard error,
        # which is the same order as the drift the guard exists to catch.
        # Comparing declared values makes the check deterministic.
        "gpu_full_mw": GPU_FULL,
        "island_min": _S7_ISLAND_MIN, "scram_min": _S7_SCRAM_MIN,
        "reconnect_min": _S7A_RECONNECT_MIN,
        "color": "#ff3355", "fast_noise_std": 4.0,
        "outage_mode": "S7a",
        "trip_event": "unit",          # R-1: the largest generating unit trips
        "mass_share_pct": 13.3,
        "mass_share_kind": "ceiling",      # NOT a measurement -- F0-a 5.1
    }


def scenario_7b_extended_outage():
    """
    S7b — largest single generating-unit trip, islanded, EXTENDED OUTAGE.

    Same trip as S7a.  What differs is what follows it: the cause is NOT
    identified, so a post-trip review is running, and xenon is building toward
    a peak at ~10-11 h that blocks restart until ~35 h for a poisoned-out core.
    The working range is 24-72 h.  >= 86.7 % of scram-like outages land here
    (F0-a 5.1, measured over 495 unit-years).

    ── WHAT THE 180-MINUTE ARRAY REPRESENTS, AND WHAT IT DOES NOT ─────────────
    It represents the FIRST THREE HOURS.  In those three hours the operator does
    not yet know the outage is long: the review is still running, so the island
    holds the same reduced-ops posture S7a holds.  The array therefore differs
    from S7a's only after minute 155 -- and that is DELIBERATE, because the
    physical difference between the two modes does not appear until the review
    concludes, which is outside this window.  Two things change at 155:

      1. no resynchronisation, so the load never recovers; and
      2. `reconnect_min` is None, so `is_islanded` stays True for the remainder
         of the run -- the island never ends.

    It does NOT represent the 24-72 h question.  That is answered analytically
    by `evaluate_s7b_adequacy`, because an energy-balance question does not
    become better answered by integrating three days of swing equations.

    ── ONE THING THIS WINDOW CANNOT SEE, STATED PLAINLY ──────────────────────
    Natrium's TES holds 852.5 MWh deliverable (A-W5-g: 155 MW x 5.5 h, derived
    from two sourced figures, a LOWER bound), which at 155 MW is 5.5 h = 330
    min.  The dispatch window ends at 180 min -- so the TES now OUTLASTS the
    whole window by 150 min, where the old assumed 511.5 MWh had it emptying 18
    min past the end.  The dispatch layer therefore cannot see the TES run out
    AT ALL, which STRENGTHENS the argument for an adequacy layer rather than
    weakening it.
    The single most consequential event in S7b -- the moment Natrium's TES path
    runs out and its S7 advantage disappears -- falls EIGHTEEN MINUTES past the
    end of the window.  The dispatch layer cannot see it.  The adequacy layer
    reports it explicitly, and that gap is the reason S7b needs one.

    ── SCORING ───────────────────────────────────────────────────────────────
    See `scoring_note` in the returned dict.  Several of the 24 metric terms are
    window-truncated for this scenario and one is absent outright; a high S7b
    weighted_score is NOT an adequacy pass and must never be read as one.
    """
    t = _t(180)
    rng = np.random.RandomState(108)          # SAME seed as S7a -- same trip
    gpu, GPU_REDUCED = _s7_pre_trip_profile(t, rng)
    # No reconnect, no restart, no recovery: reduced ops holds to the end of the
    # window.  The deep curtailment to the checkpoint floor is a decision taken
    # when the review CONCLUDES, which is beyond minute 180, so it is not forged
    # into the array here -- it belongs to the adequacy layer.
    gpu = np.clip(gpu, 66, CAMPUS_IT_NAMEPLATE_MW)   # A1.9: was 265

    return {
        "short_name": "S7b: Extended Outage (cause unknown)",
        "title": "Scenario 7b — Extended Island, Xenon-Limited Restart",
        "desc": f"Full-campus island | SCRAM t=30 min | GPU {_S7_GPU_FULL_MW:.1f} -> "
                f"{GPU_REDUCED:.1f} MW (shed {_S7_GPU_SHED_MW:.1f}) | NO restart, "
                "NO reconnect | first 3 h of a 24-72 h outage | adequacy layer "
                "carries the horizon",
        "t": t, "gpu_mw": gpu, "cool_mw": None, "net_mw": None,
        "bop_mw": FACILITY_BOP_MW,
        "load": _s7_facility_from_gpu(gpu),
        "gpu_full_mw": _S7_GPU_FULL_MW,
        "island_min": _S7_ISLAND_MIN, "scram_min": _S7_SCRAM_MIN,
        # None ON PURPOSE.  It is what keeps `is_islanded` True to the end of
        # the run, and it is the honest record that no reconnection outcome
        # exists for this scenario -- ABSENT, not zero.
        "reconnect_min": None,
        "color": "#b3003c", "fast_noise_std": 4.0,
        "outage_mode": "S7b",
        "trip_event": "reactor",       # R-1: the reactor (heat source) is lost
        "mass_share_pct": 86.7,
        "mass_share_kind": "lower_bound",
        "horizon_h": S7B_HORIZONS_H,
        "horizon_provenance": "24 h lower bound UNSOURCED (F0-a 5.2: contains "
                              "an unpublished post-trip-review term); xenon "
                              "peak ~10-11 h and ~35 h poisoned-out are sourced",
        "adequacy_layer": True,
        "scoring_note": (
            "S7b's weighted_score scores THE FIRST THREE HOURS of a 24-72 h "
            "outage. It is a transient-and-front-end score, NOT an adequacy "
            "verdict, and a high value does not mean the outage is survivable. "
            "The adequacy answer is in `s7b_adequacy`, is computed separately, "
            "and is deliberately NOT folded into weighted_score."),
        # Computable, but over a window 8-24x shorter than the outage they are
        # named for.  Reported so nobody quotes them as horizon quantities.
        "metrics_window_truncated": [
            "pa_avg", "pa_peak", "pa_dur", "ee_soc", "ee_head", "ee_cycle"],
        # Not computable for this scenario at all.  ABSENT, not zero --
        # `collapse_recorded` exists because a silently-absent outcome once
        # scored as a pass.
        "metrics_absent": ["andes_reconnect_blocked"],
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  S7b ADEQUACY LAYER — the 24-72 h energy balance
# ═══════════════════════════════════════════════════════════════════════════════

def _flatten_ess(ess_objs):
    """The ESS factories return a LIST of units, so a caller naturally writes
    `[make_ess_megapack_md()]` and hands this function a list of lists.  Doing
    that silently returned 0.0 MWh of usable storage on the first run of this
    code -- a storage fleet that reads as empty is the single most dangerous
    way for an adequacy number to be wrong, because it makes the answer look
    CONSERVATIVE while it is really just blind.  Flatten one level and assert
    that what is left looks like an ESS."""
    flat = []
    for e in (ess_objs or []):
        if isinstance(e, (list, tuple)):
            flat.extend(e)
        else:
            flat.append(e)
    bad = [type(e).__name__ for e in flat if not hasattr(e, "capacity_mwh")]
    if bad:
        raise TypeError(f"evaluate_s7b_adequacy: not an ESS object: {bad}")
    return flat


def _usable_storage_mwh(ess_objs):
    """Deliverable energy above the reserve floor, at the discharge efficiency."""
    tot = 0.0
    for e in _flatten_ess(ess_objs):
        cap = float(getattr(e, "capacity_mwh", 0.0))
        soc = float(getattr(e, "soc", 0.0))
        lo  = float(getattr(e, "min_soc", 0.0))
        rte = float(getattr(e, "rte", 1.0))
        tot += max(0.0, (soc - lo)) * cap * np.sqrt(max(rte, 1e-9))
    return float(tot)


# `scram_floor_mw` carries TWO different physical meanings across the three
# factories, and the catalogue says so in `make_nuscale_set1`'s own comment:
#
#   NuScale  231.0 MW = 3 of 4 modules STILL RUNNING -- MODULE AVAILABILITY
#   Natrium   24.15 MW = ANS-5.1 decay heat into the salt loop -- DECAY HEAT
#   BWRX-300   0.00 MW = turbine trips with the reactor      -- DECAY HEAT (none)
#
# The distinction is the whole of the common-cause branch: a common-cause trip
# takes the OTHER MODULES down, so it zeroes an availability floor, but it does
# not repeal decay heat.  Zeroing all three would have understated Natrium and
# BWRX-300 for a reason that does not exist.  The threshold separates 0.750 from
# 0.070 and 0.000; it is a classifier for three known cases, not a tuned
# parameter, and `scram_floor_kind` is returned so the classification is visible
# rather than buried.
_MODULE_AVAILABILITY_FRAC_MIN = 0.25

# The base SMR class defaults `house_load_mw` to 0.0, so "no house load" and
# "house load never sourced" are the same value in the model.  They are NOT the
# same claim.  Only BWRX-300 carries one (7.0 MWe, itself flagged unsourced in
# freeze memo section 7); for NuScale and Natrium the station-service figure was
# never sought, and reporting that as a measured zero would be a fabrication.
_HOUSE_LOAD_CLASS_DEFAULT = 0.0


# ═══════════════════════════════════════════════════════════════════════════
#  F2-c FIX 2 — FIRM GENERATION vs STORED ENERGY, AND THE HORIZON
# ═══════════════════════════════════════════════════════════════════════════
#
#  THIS IS A DISTINCTION, NOT A CORRECTION TO A NUMBER.  155 MW is the right
#  TES tap rating and (as of A-W5-g) 852.5 MWh is the sourced tank.  What was
#  wrong is that a
#  STORED-ENERGY asset was being carried in the same units, and with the same
#  permanence, as FIRM GENERATION -- and that nothing in the policy expressed
#  a HORIZON, so the same figure reads identically at 2 h and at 72 h.
#
#  The frozen shed policy A4-c-3 credits the tap as firm:
#      shed = 250 - 24.15 - 155 = 70.85 MW     (freeze memo section 5)
#  SUPERSEDED 2026-10-14 by A1.9 (GPU tier = 199.9 MW rack count): the same
#  arithmetic on the derived 237.29 MW campus gives 237.29 - 24.15 - 155 =
#  58.14 MW.  The 70.85 MW figure is historical; `shed_effective` asserts 58.14.
#  Over S7a's island that is SOUND -- the tank holds 852.5 MWh (A-W5-g,
#  sourced), which is 5.5 h at 155 MW, and S7a's island is 2.0 h.  Over S7b's
#  24-72 h it is not:
#  the horizon-averaged contribution is 21.3 / 10.7 / 7.1 MW, i.e. the firm
#  credit is overstated by 7.3x / 14.5x / 21.8x.
#
#  `tes_firm_equivalent_mw` makes the credit a FUNCTION OF THE HORIZON, and
#  the existing 155 MW becomes a SPECIAL CASE of it rather than a contradicted
#  value: below 5.5 h the tap rating binds and the function returns 155.0, so
#  the frozen 70.8 MW shed is reproduced exactly at the S7a horizon.  That is
#  the property that makes this an amendment rather than a rewrite, and
#  `shed_effective` now asserts it at BOTH ends (see run_v13_regression.py).
#
#  WHAT THIS DOES *NOT* FIX, stated here because it is the larger term:
#  `scram_floor_mw` is credited the same way.  Natrium's 24.15 MW is
#  345 MW x 0.07, an ANS-5.1 decay-heat fraction evaluated at the INSTANT of
#  the trip, and the adequacy layer carries it flat across 72 h.  Decay heat
#  falls by roughly an order of magnitude over that span, so the SAME defect
#  class applies to it and it is worth more MW-hours than the TES term.  It is
#  NOT touched here: `scram_floor_mw` is `post_scram_frac`'s sibling, and the
#  (reactor x cause) table is an open decision (F0-b / open item O-1).  Fixing
#  one and not the other is an inconsistency, and it is recorded as one.

# The horizon the frozen shed policy was written against.  115 min was the
# published S7 island; A-W5-a moved S7a to 120 min.  BOTH are below the
# 5.5 h tap-limited knee (A-W5-g), so the policy's 155 MW credit is
# horizon-correct
# at either, and the amendment does not move the shed.  Kept as two named
# values rather than one because the check asserts the published figure.
_SHED_POLICY_HORIZON_H_PUBLISHED = 115.0 / 60.0      # 1.9167 h  (retired S7)
_SHED_POLICY_HORIZON_H_S7A       = 120.0 / 60.0      # 2.0    h  (A-W5-a)


# ═══════════════════════════════════════════════════════════════════════════
#  A-W5-g (2026-09-25) — THE TES CAPACITY IS NOW SOURCED, NOT ASSUMED
# ═══════════════════════════════════════════════════════════════════════════
#
#  WHAT THIS REPLACES.  The adequacy layer derived deliverable TES energy from
#  three ASSUMED class constants with no source behind any of them:
#
#      (0.70 − 0.20) × 1100 MWh × 0.93 = 511.5 MWh  =  3.30 h at the 155 MW tap
#       ^tes_soc ^reserve  ^tank   ^RTE
#
#  WHAT REPLACES IT — two independent published figures, both `sourced`:
#
#    * Natrium is 345 MWe nominal, boosted to 500 MWe -- a 155 MW tap.
#    * The molten-salt store sustains that boost "for MORE THAN five and a half
#      hours when needed."
#        ANS / Nuclear Newswire, article-490, "TerraPower's Natrium pairs a
#        sodium fast reactor with heat storage"
#        https://www.ans.org/news/article-490/
#      corroborated independently by World Nuclear News, "TerraPower, GEH
#      introduce Natrium": "a molten salt energy storage system that will allow
#      OVER FIVE HOURS of energy storage."
#        https://world-nuclear-news.org/Articles/TerraPower,-GEH-introduce-Natrium
#
#  DERIVED from those two:   155 MW × 5.5 h = 852.5 MWh
#
#  This is BOTH a capacity correction (+1.67x, 511.5 -> 852.5 MWh) AND a
#  PROVENANCE UPGRADE (`assumed` -> `derived` from two `sourced` figures).  The
#  old number was not conservative by design; it was three unsourced guesses
#  that happened to land 40 % low.
#
#  IT IS A LOWER BOUND.  Both sources say "more than" / "over".  5.5 h is the
#  floor of the published claim, so every Natrium adequacy figure downstream is
#  a floor too.  Stated rather than rounded up.
#
#  DO NOT DOUBLE-DISCOUNT.  The published 5.5 h at 155 MW already IS the usable
#  window from a charged tank -- the SOC window and the RTE are inside it.
#  Applying the old 0.20-0.70 SOC fraction on top would discount the same tank
#  twice.  A partial-SOC case is therefore kept as an EXPLICIT, SEPARATE scaling
#  of this figure (`tes_partial_soc_case` in the adequacy result), never folded
#  into the headline.
#
#  ── TWO CAVEATS, RECORDED RATHER THAN BURIED ──────────────────────────────
#  1. THE PUBLISHED 5.5 h IS A PEAKING CAPABILITY MEASURED WITH THE REACTOR
#     RUNNING.  In S7b the reactor has SCRAMMED, so the salt loop has no heat
#     input.  The stored ENERGY is what it is, and the tap rating bounds the
#     POWER, so `min(155, 852.5/T)` is defensible arithmetic -- but WHETHER THE
#     TURBINE CAN HOLD 155 MW ON STORED HEAT ALONE, with no reactor input, is a
#     design question NEITHER SOURCE ANSWERS.  It is an open `assumed` step
#     between a sourced figure and the use made of it here.
#  2. THE FIGURE PRESUMES A CHARGED TANK AT THE MOMENT OF THE TRIP.  A trip at
#     low SOC delivers less.  The adequacy layer evaluates from the fresh
#     pre-trip design state and now takes the FULL published window, i.e. it
#     assumes a charged tank.  NOTE THE DIVERGENCE THIS OPENS, because it is
#     the project's recurring defect class: the DISPATCH layer still
#     initialises Natrium at `tes_soc = 0.70` against `TES_CAPACITY_MWH = 1100`
#     and `TES_RTE = 0.93`, all still `assumed`.  Two layers now hold two
#     different numbers for one tank.  Reconciling the dispatch integrator
#     against the sourced figure would move every Natrium dispatch result and
#     is NOT done here -- see F2-c open item O-15.

# (The sourced TES constants are defined ABOVE the Natrium class -- see
# "A-W5-g / A-W5-h -- THE SOURCED TES BASE" near SCORE_DEGRADED -- because the
# class body derives TES_CAPACITY_MWH from them at import time.)


def tes_deliverable_mwh(smr):
    """Deliverable TES electrical energy for a reactor that has one, from the
    SOURCED figures above.  ONE definition, used by the adequacy layer AND by
    the `shed_effective` guard -- recomputing it in the guard would have been
    the seventh frozen copy of a value in this codebase, and six have already
    been found."""
    if not hasattr(smr, "TES_CAPACITY_MWH"):
        return 0.0, 0.0
    return float(TES_DELIVERABLE_MWH), float(getattr(smr, "TES_MAX_MW",
                                                     TES_SOURCED_BOOST_MW))


def tes_partial_soc_mwh(soc_at_trip=TES_DISPATCH_SOC_AT_TRIP_ASSUMED,
                        reserve=0.20):
    """An EXPLICIT scaling of the sourced full-tank window for a trip that
    happens at partial SOC.  `assumed`, and deliberately kept OUT of the
    headline: the published 5.5 h presumes a charged tank, and folding a SOC
    fraction into it would discount the same tank twice.

    The fraction is the share of the DELIVERABLE window still in the tank,
    (soc − reserve) / (1 − reserve) -- 0.625 at the dispatch layer's assumed
    0.70 SOC against a 0.20 reserve.  The reserve appears at both ends because
    it is unavailable whether the tank is full or not."""
    frac = max(0.0, (float(soc_at_trip) - float(reserve))
               / max(1e-9, 1.0 - float(reserve)))
    return float(TES_DELIVERABLE_MWH * frac), float(frac)


# ═══════════════════════════════════════════════════════════════════════════
#  A-W5-i (O-12) — DECAY HEAT IS A HEAT LOAD, NOT A SUSTAINED POWER SOURCE
# ═══════════════════════════════════════════════════════════════════════════
#
#  THE DEFECT.  The adequacy layer credited Natrium with `scram_floor_mw` =
#  345 MW x 0.07 = 24.15 MW of FIRM GENERATION, flat, across 24-72 h.  That is
#  1,739 MWh of credited electrical energy -- more than the whole (sourced)
#  852.5 MWh salt tank.  Two independent things are wrong with it.
#
#  (a) DECAY HEAT DECAYS.  The 0.07 fraction is the value at the INSTANT of
#      trip.  Sourced anchors, two independent references in agreement:
#
#        DOE Fundamentals Handbook (Heat Transfer), via Engineering Library:
#          ~7 % at shutdown, "about 2 % ... within the first hour", "1 % within
#          the first day".
#          https://engineeringlibrary.org/reference/heat-transfer-decay-heat-doe-handbook
#        Decay heat (overview, citing the Way-Wigner 1948 correlation):
#          6.5 % at shutdown, "about 1.5 %" at 1 h, "after a day ... 0.4 %",
#          "after a week ... only 0.2 %".
#          https://en.wikipedia.org/wiki/Decay_heat
#
#      Implemented as the Way-Wigner power law between the sourced anchors
#      rather than an invented exponential: P_d/P_th = A x t_h^-0.2, fitted to
#      the 1-day anchor.  At 840 MWt that is ~3.4 MWt at 24 h, ~2.9 at 48 h,
#      ~2.7 at 72 h -- against 58.8 MWt at the instant of trip.
#
#      PROVENANCE OF THE SUBSTITUTION, NAMED: both sources are LIGHT-WATER
#      REACTOR references.  No SFR-specific decay-heat curve was found.
#      Sodium fast reactors differ in decay-heat fraction and time constant
#      (harder spectrum, different fission-product inventory and actinide
#      contribution).  Using an LWR curve for an SFR is an ASSUMED
#      substitution.  It is recorded as one, and the conclusion below does not
#      depend on it: the margin is two orders of magnitude, not a few percent.
#
#  (b) AND THIS IS THE PART THAT DECIDES IT -- DECAY HEAT CANNOT BE CONVERTED
#      TO ELECTRICITY THROUGH THE MAIN TURBINE AT ALL.  A steam turbine has a
#      MINIMUM STABLE LOAD below which it cannot run: typically 25 % of rated
#      full load.
#          POWER Magazine, "Managing Minimum Load":
#          "the typical 25 % rated full-load limits"
#          https://www.powermag.com/managing-minimum-load/
#
#      Natrium: 840 MWt / 345 MWe nominal, boosted to 500 MWe -- the turbine's
#      rating is 500 MWe.
#          https://smr.nucnet.org/reactor/natrium-reactor      (840 MWt / 345 MWe)
#
#      Minimum stable load  = 0.25 x 500 MWe   = 125 MWe
#      Decay heat at 24 h   ~ 3.4 MWt -> ~1.4 MWe at 41 % thermal efficiency
#                           = 0.3 % of turbine rating
#
#      That is not marginal.  It is ~90x below the minimum load, and the
#      decay-heat power NEVER reaches minimum load -- not even at the instant
#      of trip, where 7 % of 840 MWt = 58.8 MWt = 24.2 MWe = 4.8 % of a 500 MWe
#      turbine.  So the honest claim is not "the credit is optimistic"; it is
#      THE WRONG PHYSICAL CLAIM.  Decay heat is a HEAT LOAD THE PLANT MUST
#      REJECT -- through the decay-heat removal path -- not a source of net
#      electrical output.  A shutdown reactor operator would call this
#      distinction basic, and the model had it backwards over 24-72 h.
#
#  WHAT CHANGES, AND WHAT DOES NOT.
#    CHANGED: the ADEQUACY layer's SUSTAINED firm credit for a floor whose kind
#      is `decay_heat` becomes 0.0 MW across 24-72 h.
#    UNCHANGED: the TRANSIENT / ANDES layer, and `DECAY_HEAT_FRAC = 0.07`
#      itself.  Over the first ~60 s the Natrium turbine genuinely does deliver
#      -- from STORED STEAM and the TES salt path, which is real deliverable
#      energy and is why `turbine_survives_scram=True` is correct for this
#      plant.  `scram_cap` asserts ~7 % of mechanical power at t = 45 s and
#      must go on doing so.  THE TWO LAYERS ARE NOT IN CONFLICT: short-horizon
#      output comes from STORED ENERGY (steam + salt), long-horizon output from
#      decay heat comes to NOTHING.  A-W5-i separates those two claims, which
#      one constant had been making at once.
#
#  STILL OPEN AFTER THIS: decay heat is not merely worth zero, it is a
#  PARASITIC LOAD -- the decay-heat removal path costs pumping or blower power
#  the adequacy layer does not model.  No sourced figure was found for Natrium,
#  so it is reported as ABSENT rather than invented.  The adequacy result is
#  therefore still optimistic by that unquantified amount (F2-c O-17).

# Sourced thermal rating, needed to turn a decay-heat FRACTION into MWt.
NATRIUM_THERMAL_MWT       = 840.0    # sourced: smr.nucnet.org Natrium entry
NATRIUM_NET_MWE           = 345.0    # sourced: same
NATRIUM_TURBINE_MWE       = 500.0    # sourced: boosted rating (A-W5-g sources)
# R-1: auxiliary load drawn from the island after a Natrium TURBINE trip, while
# the reactor and its sodium / salt pumps keep running.  ASSUMED: 5 % of the
# 345 MWe reactor output (band 7-20 MW; no vendor figure found).
NATRIUM_TURBINE_TRIP_HOUSE_MW = 0.05 * 345.0
# R-1b sensitivity (Track R, 26 Oct): None = the published treatment (the turbine
# stays off for the whole S7a horizon).  A number = a hot restart that many minutes
# after the trip.  Not published; set only by r1b_restart.py.
NATRIUM_TURBINE_RESTART_MIN = (float(_os.environ["NATRIUM_TURBINE_RESTART_MIN"])
                               if _os.environ.get("NATRIUM_TURBINE_RESTART_MIN") else None)
THERMAL_EFFICIENCY        = NATRIUM_NET_MWE / NATRIUM_THERMAL_MWT   # 0.4107

# Way-Wigner exponent and the sourced 1-day anchor it is pinned to.
DECAY_HEAT_WW_EXPONENT    = 0.2      # sourced: Way-Wigner 1948 power law
DECAY_HEAT_FRAC_AT_24H    = 0.004    # sourced: 0.4 % of pre-shutdown thermal
DECAY_HEAT_CURVE_IS_LWR   = True     # ASSUMED substitution: no SFR curve found

# Turbine minimum stable load, as a fraction of turbine rating.
TURBINE_MIN_STABLE_LOAD_FRAC = 0.25  # sourced: POWER Magazine, 25 % typical


def decay_heat_frac(hours_after_trip):
    """Decay heat as a fraction of pre-shutdown THERMAL power, from the
    Way-Wigner t^-0.2 power law pinned to the sourced 0.4 % 1-day anchor.

    Sanity, against the OTHER sourced anchors (neither used to fit):
      1 h   -> 0.0076  against a sourced 0.015-0.02.  The single power law
                        UNDERSTATES decay heat early, by about 2x.  Stated
                        plainly; it does not reach any result here, because
                        every adequacy horizon starts at 24 h, which is the
                        anchor itself.
      168 h -> 0.0027  against a sourced 0.002.  The fit is ~35 % HIGH at one
                        week -- i.e. GENEROUS to the plant at the long end,
                        which is the right direction for a floor we are about
                        to argue is worth nothing.
    """
    h = max(1e-6, float(hours_after_trip))
    return float(DECAY_HEAT_FRAC_AT_24H * (h / 24.0) ** -DECAY_HEAT_WW_EXPONENT)


def decay_heat_sustained_firm_mw(hours_after_trip,
                                 thermal_mwt=NATRIUM_THERMAL_MWT,
                                 turbine_mwe=NATRIUM_TURBINE_MWE,
                                 efficiency=THERMAL_EFFICIENCY):
    """NET ELECTRICAL output obtainable from decay heat at `hours_after_trip`.

    Returns (mw, detail).  `mw` is 0.0 whenever the equivalent electrical
    output sits below the turbine's minimum stable load, which for decay heat
    is ALWAYS -- see the block above.  The number is returned as a computed
    zero with its arithmetic attached, not asserted, so that a reviewer who
    doubts it can see exactly which inequality produced it and change the
    inputs rather than the conclusion."""
    frac = decay_heat_frac(hours_after_trip)
    p_th = frac * float(thermal_mwt)
    p_e_ideal = p_th * float(efficiency)
    p_min = TURBINE_MIN_STABLE_LOAD_FRAC * float(turbine_mwe)
    convertible = p_e_ideal >= p_min
    detail = {
        "hours_after_trip": round(float(hours_after_trip), 2),
        "decay_heat_frac_of_thermal": round(frac, 6),
        "decay_heat_mwt": round(p_th, 3),
        "ideal_electrical_mwe_if_convertible": round(p_e_ideal, 3),
        "turbine_min_stable_load_mwe": round(p_min, 1),
        "ratio_to_min_load": round(p_e_ideal / p_min, 4) if p_min > 0 else None,
        "convertible": bool(convertible),
        "sustained_firm_mwe": round(p_e_ideal if convertible else 0.0, 3),
        "why": ("above turbine minimum stable load" if convertible else
                "BELOW turbine minimum stable load -- the heat is REJECTED "
                "through the decay-heat removal path, not converted. Decay "
                "heat is a heat LOAD here, not a power source."),
    }
    return (p_e_ideal if convertible else 0.0), detail


def tes_firm_equivalent_mw(tes_usable_mwh, tes_max_mw, horizon_h):
    """The MW of FIRM generation a fixed tank of stored energy is worth over a
    stated horizon.

        P_equiv(T) = min( tap rating , usable energy / T )

    The `min` is not conservatism, it is the tap: a tank cannot deliver more
    power than its heat exchanger and turbine path allow, however much energy
    it holds.  So the function is flat at the rating out to
    T = E/P_rating (5.5 h for Natrium, A-W5-g sourced) and falls as 1/T
    beyond it.

    Returns 0.0 for a reactor with no TES -- ABSENT is handled by the caller,
    which reports `tes_credit_vs_horizon_average = None` rather than a zero.
    """
    tes_max_mw = float(tes_max_mw)
    if tes_max_mw <= 0.0 or float(horizon_h) <= 0.0:
        return 0.0
    return float(min(tes_max_mw, float(tes_usable_mwh) / float(horizon_h)))


def evaluate_s7b_adequacy(smr, ess_objs=None, horizons_h=S7B_HORIZONS_H,
                          held_fabric_mw=18.4, full_campus_mw=CAMPUS_FACILITY_FULL_MW,
                          reduced_ops_facility_mw=None,
                          scram_floor_is_module_availability=None):
    """Energy balance for an extended island.  NOT a transient.

    Returns unserved energy, required sustained import, and how long storage
    lasts -- per horizon, and per CAUSE BRANCH.  Nothing here is simulated; it
    is arithmetic on rated capability and stored energy, which is the right
    instrument for a question whose answer is an integral.

    ── THE CAUSE BRANCH, AND WHY BOTH ARE REPORTED ───────────────────────────
    S7b is BY DEFINITION the cause-unknown case.  NuScale's 231 MW is
    defensible ONLY for an independent single-module trip with the cause KNOWN
    -- which is S7a's premise, not S7b's.  Decision 2 of the 17 Sep S7-split
    memo says so explicitly: on a common-cause trip `post_scram_frac` goes to 0
    and NuScale becomes BWRX-300.

    That contradiction is REAL.  It was NOT resolved by this layer; it was
    resolved by DECISION, and the distinction matters.

    ── DECIDED 2026-09-25 (A-W5-f, Nathan) — O-1 CLOSED BY ASSUMPTION ────────
    The design basis for S7b is the `independent` branch: `post_scram_frac =
    0.75`, NuScale 231 MW, three of four modules still at power through a
    cause-unknown trip.  Its provenance is **`assumed`** -- not `derived`, not
    `sourced`.  Nobody established it; Nathan chose it, and it DEPARTS from
    freeze memo section 6's asymmetry rule, which is recorded as a departure
    rather than smoothed over.  See the block above `S7B_SCORING_BRANCH`.

    Quietly picking a branch would have been the unstated assumption this
    project keeps finding.  A branch picked out loud, tagged `assumed`, with the
    other end of the band carried beside it, is not the same thing -- and this
    layer still computes and returns BOTH, because the decision changed which
    branch SCORES, not what is known:

      `independent`  -- the model's `scram_floor_mw` as it stands.  OPTIMISTIC
                        for S7b by an unquantified margin.
      `common_cause` -- module-availability floors go to zero; decay-heat
                        floors and stored TES energy do not, because a
                        common-cause trip does not repeal either.

    F1 no longer has to sweep the branch for a SCORE -- A-W5-f fixes the design
    basis -- but both branches remain in the result, so any sensitivity study
    that wants the conservative end finds it present rather than absent.

    ── THE TES CREDIT, WHICH IS THE POINT OF THE WHOLE SCENARIO ──────────────
    The frozen shed policy (A4-c-3) credits Natrium with its 155 MW TES tap as
    FIRM generation: 250 - 24.15 - 155 = 70.85 MW, which is the 70.8 MW shed in
    freeze memo section 5 (58.14 MW on the A1.9 237.29 MW campus, 14 Oct
    2026).  Over a 115-minute island that credit is sound.  Over
    24-72 h it is not: the tank holds a fixed 852.5 MWh (sourced, A-W5-g), so
    the honest
    horizon-averaged contribution is 21.3 MW at 24 h and 7.1 MW at 72 h.
    `tes_credit_vs_horizon_average` reports both, because the gap between them
    is the difference between Natrium's S7 ranking and its S7b ranking.
    """
    ess_flat = _flatten_ess(ess_objs)
    E_bess = _usable_storage_mwh(ess_flat)

    # A-W5-g: SOURCED deliverable energy, 155 MW x 5.5 h = 852.5 MWh, replacing
    # (0.70 - 0.20) x 1100 x 0.93 = 511.5 MWh, which was three assumed class
    # constants with no source.  The SOC window and RTE are INSIDE the published
    # figure -- applying them again here would discount the same tank twice.
    tes_mwh, tes_max_mw = tes_deliverable_mwh(smr)

    house_raw = float(getattr(smr, "house_load_mw", _HOUSE_LOAD_CLASS_DEFAULT))
    house_modelled = house_raw != _HOUSE_LOAD_CLASS_DEFAULT
    house_mw = house_raw if house_modelled else 0.0

    scram_floor = float(getattr(smr, "scram_floor_mw", 0.0))
    rated = float(getattr(smr, "rated_mw", 0.0)) or 1.0
    if scram_floor_is_module_availability is None:
        is_avail = (scram_floor / rated) >= _MODULE_AVAILABILITY_FRAC_MIN
    else:
        is_avail = bool(scram_floor_is_module_availability)

    # ── A-W5-i (O-12): a DECAY-HEAT floor is worth ZERO over these horizons ──
    # Not "optimistic" -- the wrong physical claim.  Decay heat has decayed to
    # ~0.4 % of thermal by 24 h AND sits ~100x below the turbine's minimum
    # stable load, so it is REJECTED through the decay-heat removal path rather
    # than converted.  A MODULE-AVAILABILITY floor is untouched: three healthy
    # modules at power are firm and flat, and nothing here applies to them.
    #
    # The transient layer and `DECAY_HEAT_FRAC` are NOT touched -- over the
    # first ~60 s the turbine delivers from STORED STEAM and the TES salt path,
    # which is real.  This changes only the SUSTAINED horizon credit.
    decay_detail = None
    sustained_floor = scram_floor
    if (not is_avail) and scram_floor > 0.0:
        _turb = rated + float(getattr(smr, "TES_MAX_MW", 0.0))
        _th   = rated / THERMAL_EFFICIENCY
        sustained_floor, decay_detail = decay_heat_sustained_firm_mw(
            min(horizons_h), thermal_mwt=_th, turbine_mwe=_turb)
        decay_detail.update({
            "instantaneous_floor_mw_was": round(scram_floor, 2),
            "sustained_floor_mw_now": round(sustained_floor, 3),
            "credited_energy_removed_mwh": round(
                (scram_floor - sustained_floor) * max(horizons_h), 1),
            "thermal_mwt_used": round(_th, 1),
            "turbine_mwe_used": round(_turb, 1),
            "curve_is_lwr_substitution": bool(DECAY_HEAT_CURVE_IS_LWR),
            "curve_provenance": (
                "Way-Wigner t^-0.2 pinned to a SOURCED 0.4 % 1-day anchor "
                "(DOE Fundamentals Handbook / decay-heat overview). BOTH "
                "SOURCES ARE LWR REFERENCES -- no SFR-specific curve was "
                "found, so applying it to a sodium fast reactor is an ASSUMED "
                "substitution. The conclusion does not depend on it: the "
                "margin to minimum load is ~100x, not a few percent."),
            "min_load_provenance": (
                "POWER Magazine, Managing Minimum Load: 'the typical 25 % "
                "rated full-load limits' https://www.powermag.com/"
                "managing-minimum-load/"),
            "transient_layer_untouched": (
                "DECAY_HEAT_FRAC = 0.07 and the ANDES scram cap are UNCHANGED. "
                "Short-horizon output comes from stored steam + TES, which is "
                "real; long-horizon output from decay heat comes to nothing. "
                "One constant was making both claims at once."),
            "still_optimistic_because": (
                "decay heat is not merely worth zero, it is a PARASITIC LOAD "
                "-- the removal path costs pump/blower power this layer does "
                "not model. No sourced figure found, so ABSENT not invented "
                "(F2-c O-17)."),
        })

    demands = {"held_fabric": float(held_fabric_mw),
               "reduced_ops": (float(reduced_ops_facility_mw)
                               if reduced_ops_facility_mw is not None else None),
               "full_campus": float(full_campus_mw)}

    out = {
        "reactor": getattr(smr, "name", "?"),
        "bess_units": len(ess_flat),
        "bess_usable_mwh": round(E_bess, 2),
        "tes_usable_mwh": round(tes_mwh, 2),
        "tes_max_mw": round(tes_max_mw, 2),
        "tes_hours_at_full_tap": (round(tes_mwh / tes_max_mw, 3)
                                  if tes_max_mw > 0 else None),
        "scram_floor_mw": round(scram_floor, 2),
        "scram_floor_kind": ("module_availability" if is_avail
                             else "decay_heat"),
        # A-W5-i: the INSTANTANEOUS floor above, and what it is worth SUSTAINED.
        "sustained_firm_floor_mw": round(sustained_floor, 3),
        "decay_heat_sustained_credit": decay_detail,      # None if not decay heat
        # ABSENT, not zero.  See _HOUSE_LOAD_CLASS_DEFAULT.
        "house_load_mw": (round(house_mw, 2) if house_modelled else None),
        "house_load_modelled": house_modelled,
        "house_load_note": (None if house_modelled else
                            "station service never sourced for this reactor; "
                            "firm output below is optimistic by that amount"),
        "horizons_h": list(horizons_h),
        "horizon_is_a_range_not_a_point": True,
        "horizon_lower_bound_provenance": "UNSOURCED (F0-a 5.2)",
        # ── A-W5-f (Nathan, 2026-09-25).  The tag travels with the number. ──
        "design_basis_branch": S7B_SCORING_BRANCH,
        "design_basis_provenance": S7B_SCORING_BRANCH_PROVENANCE,   # "assumed"
        "design_basis_decision": (
            "A-W5-f: post_scram_frac = 0.75 (231 MW, 3 of 4 modules at power) "
            "is ASSUMED as the S7b design basis. Not derived, not sourced. "
            "DEPARTS from freeze memo section 6's asymmetry rule, deliberately "
            "and on the record. The conservative branch (common_cause, 0 MW) is "
            "carried below as the other end of the band."),
        "conservative_branch": S7B_CONSERVATIVE_BRANCH,
        # Why the horizon objection in F2-c 2.6 does NOT apply to this floor
        # when it is module availability, and DOES when it is decay heat.
        "firm_floor_horizon_note": (
            "module_availability: three healthy modules at power are firm AND "
            "flat across 72 h -- a module at power does not decay, so the "
            "horizon objection does not apply; the open question is whether "
            "they survive the event at all, which A-W5-f assumes they do. "
            "decay_heat: an ANS-5.1 fraction taken at the INSTANT of the trip "
            "and carried flat across 72 h -- the horizon objection applies in "
            "full. Whether Natrium's floor becomes horizon-averaged is a "
            "SEPARATE PENDING decision (F2-c O-12); it is left flat here."),
        "branches": {},
    }

    if tes_max_mw > 0:
        _part_mwh, _part_frac = tes_partial_soc_mwh()
        out["tes_capacity_provenance"] = {
            "class": "derived",
            "derived_from": ["155 MW boost tap (500 - 345 MWe) [sourced]",
                             "\"more than five and a half hours\" [sourced]"],
            "sources": [
                "ANS / Nuclear Newswire article-490 "
                "https://www.ans.org/news/article-490/"
                "terrapowers-natrium-pairs-a-sodium-fast-reactor-with-heat-storage/",
                "World Nuclear News, TerraPower/GEH introduce Natrium "
                "https://world-nuclear-news.org/Articles/"
                "TerraPower,-GEH-introduce-Natrium "
                "(\"over five hours of energy storage\")"],
            "deliverable_mwh": round(float(TES_DELIVERABLE_MWH), 1),
            "is_lower_bound": bool(TES_SOURCED_IS_LOWER_BOUND),
            "lower_bound_note": ("both sources say \"more than\" / \"over\", so "
                                 "5.5 h is the FLOOR of the published claim and "
                                 "every Natrium adequacy figure below is a floor"),
            "supersedes": ("(0.70 - 0.20) x 1100 MWh x 0.93 = 511.5 MWh, "
                           "three ASSUMED class constants with no source; the "
                           "sourced figure is 1.67x larger"),
            # CAVEAT 1 -- the sourced number is a PEAKING figure.
            "open_assumption_no_reactor_heat_input": (
                "the published 5.5 h is a PEAKING capability measured with the "
                "reactor RUNNING. In S7b the reactor has scrammed and the salt "
                "loop has no heat input. The stored energy is what it is and "
                "the tap bounds the power, so min(155, 852.5/T) is defensible "
                "arithmetic -- but whether the turbine can hold 155 MW on "
                "stored heat alone is a design question NEITHER SOURCE "
                "ANSWERS. ASSUMED."),
            # CAVEAT 2 -- charged tank at trip, and the layer divergence.
            "assumes_charged_tank_at_trip": True,
            "soc_at_trip_assumed_here": 1.0,
            "soc_at_trip_assumed_by_dispatch_layer":
                float(TES_DISPATCH_SOC_AT_TRIP_ASSUMED),
            "layer_divergence_note": (
                "the adequacy layer now takes the FULL published window "
                "(charged tank); the DISPATCH layer still initialises Natrium "
                "at tes_soc = 0.70 against an assumed 1100 MWh / 0.93 RTE. Two "
                "layers, two numbers, one tank. Reconciling the dispatch "
                "integrator would move every Natrium dispatch result and is "
                "NOT done here -- F2-c open item O-15."),
        }
        # An EXPLICIT scaling for a trip at partial SOC, kept SEPARATE from the
        # headline so the sourced figure is never silently discounted twice.
        out["tes_partial_soc_case"] = {
            "provenance": "assumed",
            "soc_at_trip": float(TES_DISPATCH_SOC_AT_TRIP_ASSUMED),
            "reserve": 0.20,
            "fraction_of_sourced_window": round(_part_frac, 4),
            "deliverable_mwh": round(_part_mwh, 1),
            "hours_at_full_tap": round(_part_mwh / tes_max_mw, 3),
            "firm_equivalent_mw": {
                f"{T:.0f}h": round(tes_firm_equivalent_mw(_part_mwh, tes_max_mw, T), 2)
                for T in horizons_h},
            "note": ("a SENSITIVITY on the sourced full-tank figure, NOT the "
                     "headline. It is what the adequacy layer would say if it "
                     "used the dispatch layer's assumed SOC at trip."),
        }
        # F2-c FIX 2.  The credit is now a FUNCTION of the horizon, and the
        # frozen 155 MW is its value below the tap-limited knee rather than a
        # separate, contradicted number.  Both ends are reported so that a
        # reader who quotes one cannot help seeing the other.
        _knee_h = tes_mwh / tes_max_mw            # 5.5 h for Natrium (sourced)
        out["tes_credit_vs_horizon_average"] = {
            "credited_as_firm_by_shed_policy_mw": round(tes_max_mw, 2),
            "tap_limited_knee_h": round(_knee_h, 3),
            "firm_equivalent_mw": {
                f"{T:.0f}h": round(tes_firm_equivalent_mw(tes_mwh, tes_max_mw, T), 2)
                for T in horizons_h},
            "horizon_average_mw": {f"{T:.0f}h": round(tes_mwh / T, 2)
                                   for T in horizons_h},
            "overstatement_factor": {f"{T:.0f}h": round(tes_max_mw / (tes_mwh / T), 1)
                                     for T in horizons_h},
            # The frozen shed at the horizons the shed policy was written for,
            # recomputed through the horizon-aware credit.  These two MUST
            # reproduce A4-c-3's shed -- 58.14 MW on the A1.9 237.29 MW campus
            # (70.85 MW on the retired 250 MW one) -- and `shed_effective` asserts it.
            "shed_policy_check_mw": {
                "115min_published_S7": round(
                    full_campus_mw - scram_floor
                    - tes_firm_equivalent_mw(tes_mwh, tes_max_mw,
                                             _SHED_POLICY_HORIZON_H_PUBLISHED), 2),
                "120min_S7a": round(
                    full_campus_mw - scram_floor
                    - tes_firm_equivalent_mw(tes_mwh, tes_max_mw,
                                             _SHED_POLICY_HORIZON_H_S7A), 2),
            },
            # The same arithmetic at S7b's horizons.  This is the number the
            # shed policy would give if it were ever applied to an extended
            # outage, and it is NOT what A4-c-3 says.
            "shed_if_policy_applied_at_horizon_mw": {
                f"{T:.0f}h": round(
                    full_campus_mw - scram_floor
                    - tes_firm_equivalent_mw(tes_mwh, tes_max_mw, T), 2)
                for T in horizons_h},
            "note": ("A stored-energy asset is credited here in MW only "
                     "against a STATED horizon. The 155 MW tap is firm for "
                     f"{_knee_h:.2f} h and no longer. The frozen A4-c-3 shed "
                     "is unchanged and remains correct for S7a."),
        }
    else:
        out["tes_credit_vs_horizon_average"] = None

    for branch in ("independent", "common_cause"):
        # A-W5-i: `sustained_floor` is the horizon-valid credit -- equal to
        # `scram_floor` for a module-availability floor, and 0.0 for a
        # decay-heat one.
        if branch == "independent":
            floor = sustained_floor
        else:
            # A common-cause trip takes the other MODULES down.  It does not
            # repeal decay heat -- but over 24-72 h decay heat is worth zero
            # anyway (A-W5-i), so for a decay-heat floor both branches agree.
            floor = 0.0 if is_avail else sustained_floor
        firm_mw = floor - house_mw
        E_store = E_bess + tes_mwh
        br = {"firm_mw": round(firm_mw, 2),
              "firm_basis": ("module availability" if is_avail else
                             "decay heat -- worth 0.0 MW sustained (A-W5-i)"),
              "store_mwh": round(E_store, 2),
              "demands": {}}
        for dname, D in demands.items():
            if D is None:
                br["demands"][dname] = None          # ABSENT, not zero
                continue
            deficit = D - firm_mw
            rec = {"demand_mw": round(D, 2),
                   "sustained_deficit_mw": round(max(0.0, deficit), 2),
                   "required_import_or_backup_mw": round(max(0.0, deficit), 2),
                   "storage_hours_at_deficit": (round(E_store / deficit, 3)
                                                if deficit > 1e-9 else None),
                   "per_horizon": {}}
            for T in horizons_h:
                need_mwh = max(0.0, deficit) * T
                unserved = max(0.0, need_mwh - E_store)
                # ── F2-c FIX 2: the two accountings, and the proof they agree
                # VIEW A (this layer, unchanged): the TES is STORED ENERGY, in
                #   E_store, and the deficit is met from firm MW plus a tank.
                #       unserved_A = max(0, (D - firm)*T - (E_bess + E_tes))
                # VIEW B (the shed policy's units): the TES is a HORIZON-AWARE
                #   FIRM EQUIVALENT, and its energy leaves the tank.
                #       unserved_B = max(0, (D - firm - P_eq(T))*T - E_bess)
                # They are identical whenever P_eq(T) = E_tes/T, i.e. for every
                # horizon at or beyond the tap-limited knee (5.5 h).  Below
                # the knee VIEW B is the CONSERVATIVE one, because the tap
                # rating binds and the tank cannot deliver its energy that
                # fast.  Computed rather than asserted -- a claimed identity
                # that nothing evaluates is the failure mode this project
                # keeps finding.
                p_eq = tes_firm_equivalent_mw(tes_mwh, tes_max_mw, T)
                firm_eq = firm_mw + p_eq
                unserved_B = max(0.0, max(0.0, D - firm_eq) * T - E_bess)
                rec["per_horizon"][f"{T:.0f}h"] = {
                    "energy_needed_mwh": round(need_mwh, 1),
                    "unserved_mwh": round(unserved, 1),
                    "storage_covers": bool(need_mwh <= E_store + 1e-9),
                    "sustainable_load_mw": round(firm_mw + E_store / T, 2),
                    # The horizon-aware firm view.  `firm_equivalent_mw` is
                    # what may be quoted in MW against THIS horizon and
                    # nothing else.
                    "tes_firm_equivalent_mw": round(p_eq, 2),
                    "firm_equivalent_mw": round(firm_eq, 2),
                    "required_import_at_horizon_mw": round(max(0.0, D - firm_eq), 2),
                    "unserved_mwh_firm_equivalent_view": round(unserved_B, 1),
                    "accounting_views_agree": bool(abs(unserved_B - unserved) < 0.05),
                }
            br["demands"][dname] = rec
        out["branches"][branch] = br

    # The decision table's claim -- "no BESS covers this" -- as a measurement
    # rather than a statement, at the SHORTEST horizon and the full-campus
    # demand, which is the most favourable case storage will ever be given.
    ind = out["branches"]["independent"]["demands"]["full_campus"]
    out["bess_covers_shortest_horizon_full_campus"] = \
        ind["per_horizon"][f"{min(horizons_h):.0f}h"]["storage_covers"]

    # F2-c FIX 2 roll-up.  If the two accountings ever disagree at a horizon
    # in use, one of them is wrong and the adequacy numbers are not safe to
    # quote -- so it is surfaced as a single boolean at the top level rather
    # than left buried per-horizon.  False is a RESULT to investigate, not a
    # tolerance to widen.
    _agree = [ph["accounting_views_agree"]
              for br in out["branches"].values()
              for dem in br["demands"].values() if dem
              for ph in dem["per_horizon"].values()]
    out["accounting_views_agree_all_horizons"] = bool(all(_agree)) if _agree else None
    out["tes_credit_is_horizon_aware"] = True
    return out


ALL_SCENARIOS = [
    scenario_1_training_surge, scenario_2_islanding, scenario_3_cooling_failure,
    scenario_4_black_start, scenario_5_inference_marathon,
    scenario_6_train_to_inference,
    # S7a MUST precede S7b: `collapse_recorded` and `metric_budgets` both select
    # the first scenario whose short_name starts with "S7", and the case they
    # were written against (the BWRX-300 island collapse, and the 81 runs where
    # frequency never recovers) is S7a.
    scenario_7_partial_scram_reconnect,
    scenario_7b_extended_outage,
]


# ═══════════════════════════════════════════════════════════════════════════════
#  SCENARIO WEIGHTS — decision O-7 (Nathan, 24 Sep 2026), ratified under A-W5-a
# ═══════════════════════════════════════════════════════════════════════════════
#
#  `avg_score` was a PLAIN UNWEIGHTED MEAN over a combo's scenarios.  Splitting
#  S7 into two would therefore have moved the scram family from 1-of-7 (14.3 %)
#  to 2-of-8 (25 %) of every combo's ranking -- a 75 % increase in the influence
#  of one failure family, caused by arithmetic rather than by physics.  A
#  reactor ranking could have flipped on that alone.
#
#  NATHAN'S DECISION AND HIS REASONING, recorded because the numbers alone do
#  not carry it: the two scrams test GENUINELY DIFFERENT FAILURE MODES, so
#  neither should be halved into insignificance; but two scenarios replacing one
#  should not DOUBLE the family's influence either.  Hence 0.75 each.
#
#      S1-S6  1.00 each   <- THE BASELINE.  The 0.75 below is relative to this.
#      S7a    0.75
#      S7b    0.75
#      -----------------
#      total  7.50        scram family = 1.50 / 7.50 = 20.0 %
#                         (14.3 % pre-split; 25 % under a naive 2-of-8 mean)
#
#  THIS MAP IS THE ONLY COPY.  `generate_dashboard_v13.build_rankings` and
#  `make_v13_report` both import it from here rather than defining their own --
#  two copies of a weight map is frozen copy #7, and this project has found six.
#
#  Keyed on the scenario TAG (`short_name` up to the colon) so a display-label
#  edit cannot silently change a weight.  An unknown tag takes the baseline 1.0
#  and is reported by `scenario_weight_audit()` rather than failing silently --
#  a scenario that quietly weights 1.0 because its name was typo'd is the same
#  class of defect as a scenario that quietly runs inert.

SCENARIO_BASELINE_WEIGHT = 1.0

SCENARIO_WEIGHTS = {
    "S1":  1.00,     # baseline
    "S2":  1.00,     # baseline
    "S3":  1.00,     # baseline
    "S4":  1.00,     # baseline
    "S5":  1.00,     # baseline
    "S6":  1.00,     # baseline
    "S7a": 0.75,     # O-7: half the scram family, not half a scenario
    "S7b": 0.75,     # O-7: ditto
}


def scenario_tag(short_name):
    """The stable key: `short_name` up to the first colon."""
    return str(short_name).split(":")[0].strip()


def scenario_weight(short_name):
    """Ranking weight for a scenario.  Unknown tags take the baseline."""
    return float(SCENARIO_WEIGHTS.get(scenario_tag(short_name),
                                      SCENARIO_BASELINE_WEIGHT))


def scenario_weight_audit(short_names):
    """Return (total_weight, [tags that fell through to the baseline]).

    Called by the ranking builders so an unrecognised scenario name is REPORTED
    rather than silently taking 1.0.
    """
    unknown = sorted({scenario_tag(s) for s in short_names
                      if scenario_tag(s) not in SCENARIO_WEIGHTS})
    total = sum(scenario_weight(s) for s in short_names)
    return float(total), unknown


def weighted_avg_score(short_names, scores):
    """The O-7 weighted mean that replaces `np.mean(scores)`.

    Falls back to the unweighted mean only if every weight is zero, which
    cannot happen with the map above but would otherwise divide by zero.
    """
    w = [scenario_weight(s) for s in short_names]
    tot = float(sum(w))
    if tot <= 0:
        return float(np.mean(scores)) if len(scores) else 0.0
    return float(sum(wi * si for wi, si in zip(w, scores)) / tot)


# ═══════════════════════════════════════════════════════════════════════════════
#  S7b ADEQUACY SCORING — decision O-3 (Nathan, 24 Sep 2026)
# ═══════════════════════════════════════════════════════════════════════════════
#
#  S7b is scored on ADEQUACY TERMS ONLY: unserved energy, required import or
#  backup generation, and endurance.  It does NOT score on the frequency,
#  voltage or thermal terms it shares with S7a, and it does not score a
#  reconnect it never performs.
#
#  THIS FIXES TWO THINGS AT ONCE, AND BOTH SHOULD BE VISIBLE.
#
#  1. THE INVERSION.  Measured before this change: S7b scored 58.0 against
#     S7a's 57.4 on identical hardware.  Every differing term moved in S7b's
#     favour -- lower average load, lower peak, less cycling, better thermal
#     margin -- for one reason: S7b never reconnects, so it never ramps back to
#     full load.  The dispatch scorer was measuring "how quiet were the last 25
#     minutes" and calling it merit, so the 24-72 hour outage beat the two-hour
#     one.  Scoring S7b on adequacy removes the terms that produced that.
#
#  2. THE DOUBLE-COUNT.  S7a and S7b share a transient BY CONSTRUCTION -- same
#     trip, same operating point, same ANDES cache entry (F2-b section 3.1).
#     Under O-7's 0.75 / 0.75 that shared physics would have carried 1.5x its
#     pre-split weight while the genuinely NEW information -- the adequacy
#     result -- carried only 0.75.  Scoring the shared transient ONCE, under
#     S7a, and spending S7b's 0.75 on the adequacy result is what makes the
#     weighting defensible rather than merely arithmetic.
#
#  ABSENT, NOT ZERO.  The transient terms are OMITTED from S7b's metrics dict,
#  not set to 0.0.  A zero would be read as "scored badly on frequency"; the
#  truth is "not scored on frequency".  `collapse_recorded` exists because a
#  silently-absent outcome once scored as a pass, and this is the same rule
#  applied to a whole term set.
#
#  NOT LIKE-FOR-LIKE.  S7b's score is built from a different term set than every
#  other scenario's.  `score_basis` is carried on every scored run so the
#  dashboard, the CSV and any reader can tell the two apart.  An S7b score of 43
#  and an S1 score of 43 do not mean the same thing.

# ── WHICH CAUSE BRANCH THE SCORE IS BUILT ON — READ THIS BEFORE QUOTING IT ───
#
#  S7b is BY DEFINITION the cause-unknown case, and the model carries one
#  `scram_floor_mw` per reactor.  NuScale's 231 MW (3 of 4 modules still
#  running) is a CAUSE-KNOWN figure.  Which branch the score is built on is
#  therefore not a detail:
#
#      NuScale S7b score, independent branch   ~100  (PASS)
#      NuScale S7b score, common-cause branch  ~9    (FAIL)
#
#  The branch FLIPS S7b's reactor ranking outright.  Resolving it is F0-b's job
#  and it is NOT resolved here.
#
#  ═══════════════════════════════════════════════════════════════════════════
#  DECIDED 2026-09-25 BY NATHAN (A-W5-f).  O-1 IS CLOSED BY ASSUMPTION.
#  ═══════════════════════════════════════════════════════════════════════════
#
#  DECISION: for S7b the design basis is the INDEPENDENT SINGLE-MODULE branch
#  -- `post_scram_frac = 0.75`, i.e. NuScale's 231 MW (3 of 4 modules still at
#  power).  Nathan's words: "lets assume the NuScale modularity wins on this
#  specific one."
#
#  PROVENANCE: `assumed`.  NOT `derived`, NOT `sourced`.
#  Nobody has established that three of four modules keep running through a
#  CAUSE-UNKNOWN event -- that is the whole content of S7b's premise, and no
#  vendor document, NRC filing or operating record in this project supports or
#  refutes it.  Nathan chose it as a DESIGN BASIS.  The tag travels: it is in
#  this comment, in `adequacy_branch_provenance` on every scored run, in the
#  adequacy result itself, and in every write-up that quotes the number.
#
#  IT INVERTS FREEZE MEMO SECTION 6, AND THAT IS RECORDED AS A DEPARTURE.
#  Section 6's rule reads: "where the error is asymmetric -- headroom on one
#  side, an unrecoverable shortfall on the other -- the design basis takes the
#  conservative value and the optimistic one is recorded as an upside to be
#  earned, not assumed."  Nathan applied that rule to A1.4-b (DSP optics, not
#  LPO) and to A1.5-b (durable checkpoint, 240 s).  He is DEPARTING from it
#  here.  Both sides, stated without argument:
#
#    FOR the departure -- modularity is the thing NuScale is FOR.  A four-module
#    plant whose evaluation assumes all four fail together has been evaluated as
#    a single-unit plant, which is not the machine.  S7b is one scenario of
#    eight and the horizon is already swept, so the assumption is bounded.
#
#    AGAINST it -- the error is genuinely asymmetric.  If three modules do not
#    survive, the campus is dark for 24-72 h, which is the unrecoverable side.
#    The branch moves NuScale's S7b score between 8.8 and 100.0, so this single
#    assumption decides whether NuScale wins or loses the scenario.
#
#  BOTH BRANCHES ARE REPORTED AS A BAND.  The design basis scores; the
#  conservative branch is carried beside it so the WIDTH of the assumption is
#  visible and a reviewer who pushes on it finds the conservative number already
#  present rather than absent.  See `adequacy_score_band` below.
#
#  ── THE DISTINCTION THAT MAKES THIS ASSUMPTION NARROWER THAN IT LOOKS ──────
#  F2-c section 2.6 observes that `scram_floor_mw` is credited the way the TES
#  credit was -- flat, with no horizon.  That objection applies to NATRIUM'S
#  floor and NOT to NuScale's module credit, because the two are different in
#  kind:
#
#    NuScale 231 MW = THREE HEALTHY MODULES AT POWER.  Genuinely firm, and
#      genuinely flat across 72 h.  A module at power does not decay.  The
#      question about it is whether they survive the event AT ALL -- which is
#      exactly what this assumption answers -- not how long their output lasts.
#
#    Natrium 24.15 MW = ANS-5.1 DECAY HEAT at the INSTANT of the trip.  A
#      DECAYING source carried flat across 72 h.  The horizon-awareness
#      objection applies here in full.
#
#  So A-W5-f assumes a BINARY (do the siblings survive a cause-unknown trip?).
#  It does not assume that a decaying source is constant.  Those are separable
#  and they are being decided separately.
#
#  PENDING, AND ITS INTERACTION IS ALREADY ON THE RECORD: whether Natrium's
#  decay-heat floor becomes horizon-averaged in this pass is Nathan's separate
#  decision.  It is LEFT FLAT here and F2-c's O-12 inconsistency note STANDS.
#  If it lands, it lowers Natrium's firm floor across 24-72 h and therefore
#  Natrium's S7b score, while leaving NuScale's 231 MW untouched -- so it would
#  WIDEN the gap this decision opens, not close it.
S7B_SCORING_BRANCH = "independent"   # A-W5-f, ASSUMED -- see the block above
S7B_SCORING_BRANCH_PROVENANCE = "assumed"
S7B_CONSERVATIVE_BRANCH = "common_cause"

# ── DECISION F-11 (Nathan, 2026-09-28): S7b CREDITS THE GRID TIE, PARTIALLY,
#    AS A REGIONAL PARAMETER ──────────────────────────────────────────────────
#  Before F-11 the adequacy scorer took no architecture argument, so arm A --
#  the GRID-PARALLEL architecture -- was scored across a 24-72 h reactor outage
#  as though it had no grid (F2-b section 5), while F3's time-to-power model
#  gave the same tie full credit.  One decision, two layers, opposite answers.
#
#  c = 1 - u_phys - kappa * h_curt / 8760   (expected-energy basis)
#  Derivation, provenance and bands: f11_tie_credit.py -> f11/f11_tie_credit.json,
#  which ASSERTS these constants equal its output.
#
#  Applied as: unserved_eff = (1 - c) * unserved_island,
#              import_eff   = (1 - c) * import_required.
#  The first is slightly PESSIMISTIC -- when the tie drops mid-outage the
#  storage is still full -- and that direction is stated, not hidden.
#
#  Arm B (permanently islanded) gets c = 0 by construction.
#  S7B_TIE_REGION = "none" reproduces every pre-F-11 figure exactly (the
#  off-path proof in f11/ runs the scorer that way against the stored record).
S7B_TIE_CREDIT = {"ERCOT": 0.9956, "PJM_interim": 0.9077,
                  "PJM_firm": 0.9984, "Other_ISO": 0.9979}
S7B_TIE_CREDIT_PROVENANCE = "derived (on assumed kappa, u_phys; see f11_tie_credit.py)"
# The region the SWEEP OF RECORD is scored at -- A CHOSEN POLICY, not a result:
# the lowest-credit STEADY-STATE (firm) service among the studied regions.
S7B_TIE_REGION = _os.environ.get("S7B_TIE_REGION", "ERCOT")


def s7b_tie_credit(scenario=None):
    """Tie credit for THIS run's architecture, at S7B_TIE_REGION."""
    sc = scenario or {}
    if sc.get("arch_islanded_always") or sc.get("architecture") == "B":
        return 0.0
    if str(S7B_TIE_REGION).lower() in ("none", "0", "off"):
        return 0.0
    return float(S7B_TIE_CREDIT[S7B_TIE_REGION])

# Budgets for the three adequacy terms.  Mirrors METRIC_BUDGETS in the
# regression suite, which now carries these keys so an over-budget adequacy
# term cannot pass unnoticed -- the defect `fs_over` demonstrated.
ADEQUACY_BUDGETS = {"ad_unserved": 40.0, "ad_import": 30.0, "ad_endurance": 30.0}


def score_s7b_adequacy(res, scenario=None):
    """Score S7b from its adequacy result.  Adequacy terms ONLY (decision O-3).

    Three terms, 100 points:

      ad_unserved  40  fraction of DEMANDED energy actually served, averaged
                       over the 24 / 48 / 72 h horizons.  Averaged rather than
                       taken at one horizon because the 24 h lower bound is
                       UNSOURCED (F0-a 5.2) and a point estimate on an unsourced
                       bound is false confidence.
      ad_import    30  required sustained import or backup generation, as a
                       fraction of the demand.  Storage cannot supply sustained
                       power across 24-72 h, so this is firm capability only.
      ad_endurance 30  how long the island holds the HELD-FABRIC posture
                       (18.4 MW, A1.5 -- site alive and restart preserved),
                       against the longest horizon.  This is the term where
                       storage ENERGY matters, and it is the only term in the
                       whole sweep that tests it.

    Reference demand for the first two terms is the SCENARIO'S OWN reduced-ops
    load, not the 250 MW nameplate: S7b curtails to reduced ops at the trip, so
    scoring it against a demand it is not making would penalise load it never
    asked to serve.
    """
    a = res.get("s7b_adequacy")
    if not a:
        raise ValueError("score_s7b_adequacy called on a run with no "
                         "s7b_adequacy result -- the scenario must declare "
                         "adequacy_layer")

    tie_c = s7b_tie_credit(scenario)          # F-11

    def _score(branch_name):
        br = a["branches"][branch_name]
        dem = br["demands"].get("reduced_ops") or br["demands"]["full_campus"]
        D = float(dem["demand_mw"])
        horizons = [float(h) for h in a["horizons_h"]]

        served = []
        for T in horizons:
            ph = dem["per_horizon"][f"{T:.0f}h"]
            demanded = D * T
            served.append(0.0 if demanded <= 0 else
                          max(0.0, 1.0 - (1.0 - tie_c) * float(ph["unserved_mwh"])
                              / demanded))
        served_frac = float(np.mean(served)) if served else 0.0
        ad_unserved = ADEQUACY_BUDGETS["ad_unserved"] * served_frac

        imp_req = float(dem["required_import_or_backup_mw"])
        imp = (1.0 - tie_c) * imp_req      # F-11: what the tie cannot cover
        ad_import = ADEQUACY_BUDGETS["ad_import"] * max(0.0, 1.0 - imp / max(D, 1e-9))

        hf = br["demands"]["held_fabric"]
        hrs = hf["storage_hours_at_deficit"]
        # `None` means the deficit is <= 0: firm generation alone holds the
        # fabric indefinitely.  That is the BEST case, not a missing value.
        endurance_frac = 1.0 if hrs is None else min(1.0, float(hrs) / max(horizons))
        ad_endurance = ADEQUACY_BUDGETS["ad_endurance"] * endurance_frac

        return dict(ad_unserved=round(ad_unserved, 1),
                    ad_import=round(ad_import, 1),
                    ad_endurance=round(ad_endurance, 1),
                    served_frac=round(served_frac, 4),
                    required_import_mw=round(imp, 1),
                    required_import_before_tie_mw=round(imp_req, 1),
                    endurance_h=(None if hrs is None else round(float(hrs), 2)),
                    total=round(ad_unserved + ad_import + ad_endurance, 1))

    design = _score(S7B_SCORING_BRANCH)
    other_branch = ("independent" if S7B_SCORING_BRANCH == "common_cause"
                    else "common_cause")
    alt = _score(other_branch)
    # A-W5-f: the design basis is now the OPTIMISTIC branch, so a field called
    # `weighted_score_optimistic` holding `alt` would be holding the
    # CONSERVATIVE number under an optimistic name.  A misnamed field is worse
    # than an absent one, so the band is reported by BRANCH NAME and
    # `weighted_score_optimistic` is computed from the band rather than from
    # "whichever branch is not the design basis".
    _band = {"independent": (design if S7B_SCORING_BRANCH == "independent" else alt),
             "common_cause": (design if S7B_SCORING_BRANCH == "common_cause" else alt)}

    ws = design["total"]

    # A5.3 carries over unchanged: an island that COLLAPSED cannot pass,
    # whatever it scores.  The adequacy layer does not repeal a divergent TDS.
    andes_collapsed = bool(res.get("andes_collapsed", False))
    if andes_collapsed:
        ws = 0.0

    verdict = ("FAIL" if andes_collapsed else
               "PASS" if ws >= SCORE_PASS else
               "DEGRADED" if ws >= SCORE_DEGRADED else "FAIL")

    li = [
        ("CAT", "ADEQUACY (24-72 h)", round(ws, 1), 100.0, "", ""),
        ("  Unserved energy", design["ad_unserved"], ADEQUACY_BUDGETS["ad_unserved"],
         f"{design['served_frac']*100:.1f}% of demanded energy served "
         f"(mean over {a['horizons_h']} h)",
         f"{ADEQUACY_BUDGETS['ad_unserved']:.0f}x{design['served_frac']:.3f}"),
        ("  Required import", design["ad_import"], ADEQUACY_BUDGETS["ad_import"],
         f"{design['required_import_mw']:.1f} MW sustained import / backup gen"
         + (f" not covered by the tie (c={tie_c:.4f}, {S7B_TIE_REGION}, F-11)"
            if tie_c else ""),
         "storage cannot supply sustained power across this horizon"),
        ("  Endurance (held fabric)", design["ad_endurance"],
         ADEQUACY_BUDGETS["ad_endurance"],
         ("firm generation holds the fabric indefinitely"
          if design["endurance_h"] is None
          else f"{design['endurance_h']:.1f} h against a {max(a['horizons_h']):.0f} h horizon"),
         "A1.5 held-fabric posture, 18.4 MW"),
        ("NOTE", "SCORE BASIS", "adequacy", "",
         f"branch={S7B_SCORING_BRANCH} [ASSUMED, A-W5-f -- departs from freeze "
         f"memo section 6]; band {_band['common_cause']['total']:.1f} "
         f"(common-cause) to {_band['independent']['total']:.1f} "
         f"(independent); NOT comparable term-for-term with S1-S7a, which "
         f"score on the transient term set", ""),
        ("TOTAL", "", round(ws, 1), 100.0, "", verdict),
    ]

    # Transient terms are ABSENT from this dict, not zero.  Anything that
    # iterates metric keys will simply not find them, which is the truth.
    return {
        "weighted_score": round(ws, 1), "raw_score": round(design["total"], 1),
        "verdict": verdict, "cb_tripped": bool(res.get("cb_tripped", False)),
        "andes_collapsed": andes_collapsed,
        "collapse_reason": res.get("collapse_reason"),
        "line_items": li,
        "score_basis": "adequacy",
        "score_basis_note": (
            "S7b is scored on adequacy terms only (decision O-3): unserved "
            "energy, required import/backup, endurance. It is NOT scored on the "
            "frequency/voltage/thermal terms it shares with S7a -- those are "
            "scored once, under S7a -- and it does not score a reconnect it "
            "never performs. This score is NOT comparable term-for-term with "
            "any other scenario's."),
        "adequacy_branch": S7B_SCORING_BRANCH,
        # A-W5-f.  The tag travels with the number, on EVERY scored run.
        "adequacy_branch_provenance": S7B_SCORING_BRANCH_PROVENANCE,
        "adequacy_branch_basis": (
            "ASSUMED (A-W5-f, Nathan, 2026-09-25): the independent "
            "single-module branch, post_scram_frac = 0.75 (231 MW, 3 of 4 "
            "modules at power). NOT derived and NOT sourced -- nobody "
            "established that three of four modules survive a CAUSE-UNKNOWN "
            "event; it is a chosen design basis. This DEPARTS from freeze memo "
            "section 6's asymmetry rule, which would take the conservative "
            "branch; the departure is deliberate and recorded as one. Both "
            "branches are reported as a band (adequacy_score_band)."),
        "adequacy_branch_departs_from_freeze_memo_6": True,
        # The band, keyed by BRANCH NAME so neither end can be mislabelled.
        "adequacy_score_band": {
            "design_basis_branch": S7B_SCORING_BRANCH,
            "independent_231mw": _band["independent"]["total"],
            "common_cause_0mw": _band["common_cause"]["total"],
            "band_width_pts": round(abs(_band["independent"]["total"]
                                        - _band["common_cause"]["total"]), 1),
            "note": ("independent = ASSUMED design basis (A-W5-f); "
                     "common_cause = the conservative end, carried so the "
                     "width of the assumption is visible. BOTH ENDS ARE THE "
                     "RAW ADEQUACY SCORE, BEFORE the A5.3 island-collapse "
                     "override -- so on a collapsed run weighted_score is 0.0 "
                     "while this band still shows what the energy balance "
                     "alone would have given. They are different quantities "
                     "and neither is wrong."),
        },
        "adequacy_score_conservative": _band["common_cause"]["total"],
        "weighted_score_optimistic": max(_band["independent"]["total"],
                                         _band["common_cause"]["total"]),
        "optimistic_branch": ("independent"
                              if _band["independent"]["total"]
                              >= _band["common_cause"]["total"]
                              else "common_cause"),
        # F-11: the tie credit travels INTO the record with its region.
        "s7b_tie_credit": tie_c,
        "s7b_tie_region": (None if tie_c == 0.0 else S7B_TIE_REGION),
        "s7b_tie_credit_provenance": S7B_TIE_CREDIT_PROVENANCE,
        "adequacy_required_import_before_tie_mw": design["required_import_before_tie_mw"],
        "cat_adequacy": round(design["total"], 1),
        "ad_unserved": design["ad_unserved"],
        "ad_import": design["ad_import"],
        "ad_endurance": design["ad_endurance"],
        # Measurements, for the CSV and the dashboard detail panes
        "adequacy_served_frac": design["served_frac"],
        "adequacy_required_import_mw": design["required_import_mw"],
        "adequacy_endurance_h": design["endurance_h"],
        "avg_load_mw": float(np.asarray(res["load"]).mean()),
        "peak_load_mw": round(float(np.asarray(res["load"]).max()), 1),
    }


def score_run(res, scenario):
    """Dispatch to the right scorer for a scenario.

    S7b scores on adequacy (O-3); everything else scores on the transient term
    set.  Every scored run carries `score_basis` so the two can never be
    silently compared.
    """
    if scenario is not None and scenario.get("adequacy_layer"):
        return score_s7b_adequacy(res, scenario)
    s = score_result_weighted(res)
    s.setdefault("score_basis", "transient")
    return s


# ═══════════════════════════════════════════════════════════════════════════════
#  Scenario Runner v6 — decomposed loads
# ═══════════════════════════════════════════════════════════════════════════════

def run_scenario(smr_factory, ess_factory, scenario, pandapower_net=None,
                 fast_factory=None):
    """
    Run one scenario with decomposed multi-bus loads.

    fast_factory: callable returning (sc_obj_or_None, fw_obj_or_None).
                  Default: make_fast_sc_hd (both SC + CleanSource HD).
    Backward-compatible: res["load"] = total facility load.
    New:  res["gpu_mw"], res["cool_mw"], res["net_mw"], res["bop_mw"] arrays.
    """
    # G1: the one choke point where campus size enters a run.  At the 8-hall
    # basis this returns the scenario object itself, untouched.
    _scenario_in = scenario                                         # FP-10: unscaled, for pass 2
    scenario = _cs.scale_scenario(scenario)
    smr = smr_factory(); ess = ess_factory()
    pf  = copy_network(pandapower_net)

    # Resolve fast layer
    if fast_factory is not None:
        fast_sc, fast_fw = fast_factory()
    else:
        fast_sc, fast_fw = make_fast_sc_hd()   # default: both

    mg  = Microgrid(smr, ess, fast_sc=fast_sc, fast_fw=fast_fw, pandapower_net=pf)
    dc_only = scenario.get("dc_only", False)

    if scenario.get("black_start"):
        mg.smr.current_mw = smr.rated_mw * 0.05

    t_arr   = scenario["t"]; n = len(t_arr)
    gpu_arr = scenario["gpu_mw"]
    cool_arr = scenario.get("cool_mw")        # None or array
    net_arr  = scenario.get("net_mw")          # None or array
    bop_const= scenario.get("bop_mw", FACILITY_BOP_MW * _cs.K)   # G1
    bop_arr  = scenario.get("_bop_array")      # S4: variable BOP during startup

    res = {
        "time_min":    t_arr / 60.0,
        "load":        np.zeros(n),            # total facility (backward compat)
        "gpu_mw":      np.zeros(n),            # GPU bus only
        "cool_mw":     np.zeros(n),            # cooling bus only
        "net_mw":      np.zeros(n),            # network bus only
        "bop_mw":      np.zeros(n),            # facility BOP bus
        "smr_mw":      np.zeros(n),
        "unmet_mw":    np.zeros(n),
        "freq_hz":     np.zeros(n),
        "sc_mw_slow":  np.zeros(n),
        "fw_mw_slow":  np.zeros(n),
        "ess_power":   {e.name: np.zeros(n) for e in ess},
        "ess_soc":     {e.name: np.zeros(n) for e in ess},
        "pf_v_min":    np.zeros(n),
        "pf_v_max":    np.zeros(n),
        "pf_v_gpu":    np.zeros(n),            # 480 VAC GPU bus voltage (pu)
        "pf_line_pct": np.zeros(n),
        "pf_converged":np.zeros(n, dtype=bool),
        **({"pf_mode": ["ac"] * n} if R_PF_HONEST else {}),     # R-7: per-step solve mode
        # v7: per-bus voltage time series (for dashboard)
        "v_per_bus":   {f"b{i}": np.ones(n) for i in range(1, 10)},
        # v7: per-transformer loading time series
        "t_loading":   {f"T{i}": np.zeros(n) for i in range(1, 8)},
        # v7: per-breaker status time series (True=closed, False=open)
        "breaker_status": {cb_id: np.ones(n, dtype=bool) for cb_id in BREAKER_DEFS},
    }

    island_min    = scenario.get("island_min")
    scram_min     = scenario.get("scram_min")
    reconnect_min = scenario.get("reconnect_min")
    noise_std     = scenario.get("fast_noise_std", 3.0)
    scrammed      = False
    resync_min    = None      # FP-18: the minute the tie actually recloses
    if scenario.get("_ufls_forced") is not None:                 # FP-10, pass 2
        mg._ufls_forced = scenario["_ufls_forced"]

    for i, ti in enumerate(t_arr):
        t_min = ti / 60.0

        if scram_min is not None and t_min >= scram_min and not scrammed:
            mg.smr.scram(event=scenario.get("trip_event", "reactor")); scrammed = True

        # 2026-09-27 (F6 arch fix): `island_min` was doing TWO jobs -- the
        # architectural state boundary AND the timestamp of the islanding
        # DISTURBANCE.  Arm B forced it to 0.0 to mean "islanded always", which
        # silently moved every islanding event to t=0 where nothing happens and
        # deleted the real one.  The state is now a separate flag; `island_min`
        # keeps its single original meaning.
        is_islanded = (scenario.get("arch_islanded_always", False)
                       or (island_min is not None and t_min >= island_min
                           and (reconnect_min is None or t_min < reconnect_min)))
        if (SYNC_CHECK and not is_islanded and reconnect_min is not None
                and island_min is not None and t_min >= reconnect_min
                and not scenario.get("arch_islanded_always", False)):
            if resync_min is None:
                f_prev = float(res["freq_hz"][i - 1]) if i > 0 else 60.0
                v_prev = float(res["v_per_bus"]["b4"][i - 1]) if i > 0 else 1.0
                if abs(f_prev - 60.0) <= SYNC_DF_HZ and abs(v_prev - 1.0) <= SYNC_DV_PU:
                    resync_min = t_min           # sync-check passes: close now
                else:
                    is_islanded = True           # blocked: stay islanded, retry next step

        # Build per-step load breakdown
        lb = {
            "gpu_mw": float(gpu_arr[i]),
            "cool_mw": float(cool_arr[i]) if cool_arr is not None else None,
            "net_mw":  float(net_arr[i])  if net_arr  is not None else None,
            "bop_mw":  float(bop_arr[i])  if bop_arr  is not None else bop_const,
        }

        mg._t_now_min = t_min                                     # FP-10
        out = mg.step(lb, DT_S, fast_noise_std=noise_std,
                      is_islanded=is_islanded, dc_only=dc_only)

        # FP-10 finding (21 Oct 2026): only the LAST event of a step was stamped,
        # so when two operated in one step (UFLS_S1 and UFLS_S2 together) the
        # first kept trip_min None.  Every event of the step is stamped now.
        # Read by no scorer (cb_trip_min is set separately), so no score moves.
        for _e in reversed(mg.cb_events):
            if _e["trip_min"] is not None:
                break
            _e["trip_min"] = t_min

        # Store results
        bd = out["load_breakdown"]
        res["load"][i]         = bd["total_mw"]
        res["gpu_mw"][i]       = bd["gpu_mw"]
        res["cool_mw"][i]      = bd["cool_mw"]
        res["net_mw"][i]       = bd["net_mw"]
        res["bop_mw"][i]       = bd["bop_mw"]
        res["smr_mw"][i]       = out["smr_mw"]
        res["unmet_mw"][i]     = out["unmet"]
        # A-imp: the series exists only when the switch is on AND the architecture
        # can import at all.  Architecture B never ties, so for it import is ABSENT,
        # not a series of zeros (AGENTS.md rule 4; fixed 16 Oct 2026).
        if DISPATCH_GRID_IMPORT and not scenario.get("arch_islanded_always", False):
            res.setdefault("grid_import_mw", np.zeros(n))[i] = out["grid_import"]
        res["freq_hz"][i]      = out["freq"]
        res["sc_mw_slow"][i]   = out["fast"]["sc_mw_mean"]
        res["fw_mw_slow"][i]   = out["fast"]["fw_mw_mean"]

        for name, p in out["ess"].items():  res["ess_power"][name][i] = p
        for name, s in out["socs"].items(): res["ess_soc"][name][i]   = s

        pf = out["pf"]
        res["pf_v_min"][i]     = pf.get("v_min_pu", 1.0)
        res["pf_v_max"][i]     = pf.get("v_max_pu", 1.0)
        res["pf_v_gpu"][i]     = pf.get("v_gpu_bus_pu", 1.0)
        res["pf_line_pct"][i]  = pf.get("line_max_pct", 0.0)
        res["pf_converged"][i] = pf.get("pf_converged", False)
        if R_PF_HONEST:
            res["pf_mode"][i] = pf.get("pf_mode", "ac")

        # v7: per-bus voltage
        for bk, bv in pf.get("v_per_bus", {}).items():
            if bk in res["v_per_bus"]:
                res["v_per_bus"][bk][i] = bv

        # v7: per-transformer loading
        for tk, tv in pf.get("t_loading", {}).items():
            if tk in res["t_loading"]:
                res["t_loading"][tk][i] = tv

        # v7: per-breaker status snapshot
        for cb_id, closed in out.get("breaker_status", {}).items():
            if cb_id in res["breaker_status"]:
                res["breaker_status"][cb_id][i] = closed

    if SYNC_CHECK and reconnect_min is not None:          # FP-18
        res["resync_min"] = resync_min
        res["resync_delay_min"] = (None if resync_min is None
                                   else round(resync_min - float(reconnect_min), 2))
    res["cb_tripped"]  = mg.cb_tripped
    res["cb_alarmed"]  = mg.cb_alarmed
    res["cb_events"]   = mg.cb_events
    res["cb_trip_min"] = mg.cb_trip_min
    res["_smr_obj"]    = smr           # Fix 6: pass SMR into result for ROCOF scoring
    res["_ess_objs"]   = mg.ess        # v10: pass ESS objects for EFC cycle counting

    _disp_events = [dict(e) for e in mg.cb_events]                  # FP-10: dispatch's own
    if DISPATCH_FEEDBACK:
        res["_disp_events"] = _disp_events
    # ── Pass 2: ANDES frequency validation ────────────────────────────────
    # Replaces droop placeholder with real GENCLS+TGOV1 DAE dynamics
    # at critical event windows (SCRAM, islanding, large load steps).
    # Non-event steps keep droop (near-nominal, ANDES would agree).
    if _ANDES_AVAILABLE:
        # H-1 (code audit, fixed 16 Oct 2026).  This used to catch EVERY
        # exception, set andes_validated=False and carry on -- so a fault (a
        # truncated cache file, a Windows sharing error, a code bug) was scored
        # on the droop placeholder as a normal-looking run.  An island COLLAPSE
        # never reaches here: the pass returns it as collapsed=True and A5.3
        # scores it FAIL.  Anything that does reach here is a fault, so the run
        # fails loudly: the sweep drivers log it as ERR and write no record, and
        # resume re-runs it.
        try:
            res = andes_frequency_pass(res, scenario, smr)
        except Exception as e:
            raise RuntimeError(f"ANDES frequency pass failed (a fault, not an island "
                               f"collapse): {type(e).__name__}: {e}") from e
    else:
        res["andes_validated"] = False

    # ── F2-b: the S7b adequacy layer ──────────────────────────────────────
    # S7b asks a 24-72 h energy question that the 180-sample dispatch window
    # cannot answer, so the answer is attached here rather than inferred from a
    # score.  ABSENT (None) for every other scenario -- a scenario that has no
    # adequacy result must say so, not report a zero.  `collapse_recorded`
    # exists because a silently-absent outcome once scored as a pass.
    if scenario.get("adequacy_layer"):
        # Evaluated on FRESH factory instances: the adequacy question is about
        # an outage that begins from the normal pre-trip operating point, not
        # from whatever state 180 minutes of this particular run left behind.
        # An outage beginning from a depleted fleet is WORSE and is not covered
        # here -- stated, not silently assumed away.
        _isl = scenario.get("island_min")
        _ld_arr = np.asarray(res["load"], dtype=float)
        _t_min = np.asarray(scenario["t"], dtype=float) / 60.0
        _win = _t_min >= (float(_isl) + 25.0) if _isl is not None else None
        _red = float(np.median(_ld_arr[_win])) if _win is not None and _win.any() \
            else None
        res["s7b_adequacy"] = evaluate_s7b_adequacy(
            smr_factory(), ess_factory(), reduced_ops_facility_mw=_red,
            held_fabric_mw=18.4 * _cs.K,
            full_campus_mw=CAMPUS_FACILITY_FULL_MW * _cs.K)   # G1; A1.9: was 250.0
        res["s7b_adequacy"]["evaluated_from"] = "fresh pre-trip design state"
    else:
        res["s7b_adequacy"] = None

    # FP-10: feed the transient's UFLS outcome back to the dispatch (one extra
    # pass when the layers disagree at the event minute), then check the fixed point.
    if DISPATCH_FEEDBACK and _ANDES_AVAILABLE and not scenario.get("_fb_pass"):
        _ev = next((scenario.get(k) for k in ("scram_min", "island_min", "dyn_at_min")
                    if scenario.get(k) is not None), None)
        if _ev is not None:
            _rel = (res.get("andes_relay") or {}).get("events") or []
            a_st = sorted({str(e.get("name")) for e in _rel if str(e.get("name", "")).startswith("UFLS")})
            d_st = sorted({e["stage"] for e in _disp_events if str(e.get("stage", "")).startswith("UFLS")
                           and e.get("trip_min") is not None and float(_ev) - 0.5 <= e["trip_min"] <= float(_ev) + 1.5})
            fb = dict(event_min=float(_ev), andes_stages=a_st, dispatch_stages=d_st, passes=1,
                      fixed_point=None)
            if a_st != d_st:
                sc2 = dict(_scenario_in); sc2["_ufls_forced"] = (float(_ev), tuple(a_st)); sc2["_fb_pass"] = 2
                res2 = run_scenario(smr_factory, ess_factory, sc2, pandapower_net=pandapower_net,
                                    fast_factory=fast_factory)
                _rel2 = (res2.get("andes_relay") or {}).get("events") or []
                a2 = sorted({str(e.get("name")) for e in _rel2 if str(e.get("name", "")).startswith("UFLS")})
                d2 = sorted({e["stage"] for e in (res2.get("_disp_events") or [])
                             if str(e.get("stage", "")).startswith("UFLS")
                             and e.get("trip_min") is not None and float(_ev) - 0.5 <= e["trip_min"] <= float(_ev) + 1.5})
                fb.update(passes=2, dispatch_stages_pass2=d2, andes_stages_pass2=a2,
                          fixed_point=bool(a2 == a_st and d2 == a_st))
                res = res2
            else:
                fb["fixed_point"] = True
            res["dispatch_feedback"] = fb

    return res


# ═══════════════════════════════════════════════════════════════════════════════
#  Scoring v7 — 16 metrics / 5 categories / 100 pts
#
#  v7 CHANGES vs v6:
#    - Added 6 new differentiating sub-metrics that break score ties
#    - Tightened denominators so "good" configs must be truly good
#    - Added ramp tracking error (power), freq deviation integral + settle
#      time (frequency), voltage regulation band (voltage), thermal margin
#      (thermal), and ESS cycling depth (endurance)
#    - Over-frequency scoring narrowed to match v7 freq fix (max +0.3 Hz)
#    - All sub-metric weights rebalanced within unchanged category totals
#
#  1. Power Adequacy      25 pts  (avg unmet 8, peak unmet 6, duration 5,
#                                   ramp tracking error 6)
#  2. Frequency Stability 25 pts  (under-freq 8, over-freq 4, ROCOF 5,
#                                   deviation integral 4, settle time 4)
#  3. Voltage Quality     20 pts  (AC bus 6, GPU bus 6, viol steps 4,
#                                   regulation band 4)
#  4. Thermal Compliance  15 pts  (peak loading 7, viol steps 3,
#                                   avg thermal margin 5)
#  5. ESS Endurance       15 pts  (SOC remaining 5, SOC headroom 4,
#                                   cycling depth 6)
#
#  CB trip: -30 pt penalty (not zeroed). Failed combos remain rankable.
#  Verdicts: PASS >= 75, DEGRADED >= 45, FAIL < 45.
#
#  ROCOF: physics-based swing-equation estimate (from v6 Fix 6).
# ═══════════════════════════════════════════════════════════════════════════════

_HARD_CB_STAGES = ("UFLS_S1", "UFLS_S2", "GEN_TRIP", "VOLTAGE_COLLAPSE")


def hard_cb_trip(res):
    """True only for a real PROTECTION OPERATION, never for an alarm.

    `CB_PENALTY` exists to price a breaker opening or a system-wide protection
    action.  A2.6-c replaced the instantaneous transformer overload TRIP with a
    device-49 replica that ALARMS at sustained nameplate and trips only at
    E = 1.69 -- and the in-code comment there says an alarm "does NOT trip and
    does NOT shed", because treating it as a trip is the defect A2.6-c exists
    to remove.  `_log` nevertheless set `cb_tripped` for every logged event,
    so the alarm carried the full -30 anyway.

    Derived from `cb_events` rather than from the stored flag, so run records
    written before the `hard` key existed re-score correctly under
    `rebuild_dashboard_v13.py --from-runs --rescore` -- no re-simulation.
    """
    evs = res.get("cb_events") or []
    if not evs:
        return bool(res.get("cb_tripped", False))
    for e in evs:
        h = e.get("hard")
        if h is not None:
            if h:
                return True
            continue
        # Pre-fix record: recover the distinction from the event itself.
        if e.get("breaker"):
            return True
        if str(e.get("stage", "")).startswith(_HARD_CB_STAGES):
            return True
    return False


def score_result_weighted(res):
    load = res["load"]; unmet = res["unmet_mw"]; freq = res["freq_hz"]
    n_steps = len(load)

    # ── Raw measurements ──────────────────────────────────────────────────
    avg_unmet_pct = float(unmet.mean() / max(load.mean(), 1.0) * 100.0)
    max_unmet_mw  = float(unmet.max())
    peak_load_mw  = float(load.max())
    f_min_hz      = float(freq.min())
    f_max_hz      = float(freq.max())
    if FREQ_ENVELOPE_BOTH:
        # FP-4: the ANDES window's own extremes, which the one-value-per-step
        # envelope can drop when a dip and an overshoot share a minute
        _lo, _hi = res.get("andes_window_f_lo_hz"), res.get("andes_window_f_hi_hz")
        if _lo is not None:
            f_min_hz = min(f_min_hz, float(_lo))
        if _hi is not None:
            f_max_hz = max(f_max_hz, float(_hi))
    f_avg_hz      = float(freq.mean())
    max_f_dev_hz  = max(float(np.abs(freq - FREQ_NOMINAL).max()),
                        FREQ_NOMINAL - f_min_hz, f_max_hz - FREQ_NOMINAL)
    nerc_alert    = f_min_hz < FREQ_NERC_ALERT
    ufls_stage1   = f_min_hz < FREQ_UFLS_S1
    ufls_stage2   = f_min_hz < FREQ_UFLS_S2

    # Unmet duration: count of minutes where unmet > 1% of load
    unmet_pct_arr = unmet / np.maximum(load, 1.0) * 100.0
    unmet_minutes = int(np.sum(unmet_pct_arr > 1.0))

    # v7 NEW: Ramp tracking error — how well does gen follow load changes
    # Measures absolute MW-per-step gap between load delta and gen delta
    smr_mw = res.get("smr_mw", np.zeros(n_steps))
    if n_steps > 1:
        load_diff = np.diff(load)
        gen_diff  = np.diff(smr_mw)
        ramp_err  = np.abs(load_diff - gen_diff)
        ramp_err_avg_mw = float(ramp_err.mean())
    else:
        ramp_err_avg_mw = 0.0

    # ROCOF: physics-based swing equation (v6 Fix 6, unchanged)
    smr_obj    = res.get("_smr_obj")
    inertia_s  = getattr(smr_obj, "inertia", 5.0)
    rated_mw   = getattr(smr_obj, "rated_mw", 300.0)

    andes_rocof = res.get("andes_nadir_rocof")
    if andes_rocof is not None and float(andes_rocof) > 0.0:
        peak_rocof = float(andes_rocof)
    else:
        peak_deficit_pu = float(unmet.max()) / max(rated_mw, 1.0)
        if peak_deficit_pu > 0.001 and inertia_s > 0.0:
            peak_rocof = peak_deficit_pu * FREQ_NOMINAL / (2.0 * inertia_s)
        elif len(freq) > 1:
            peak_rocof = float(np.abs(np.diff(freq)).max() / DT_S)
        else:
            peak_rocof = 0.0

    # v7 NEW: Frequency deviation integral (Hz-minutes)
    # Integral of |f - 60| over time.  Perfect = 0.  Larger = worse.
    f_dev_abs = np.abs(freq - FREQ_NOMINAL)
    f_dev_integral = float(np.sum(f_dev_abs) * (DT_S / 60.0))   # Hz-minutes

    # v7 NEW: Frequency settle time — minutes until freq stays within ±0.05 Hz
    # of 60 Hz after the worst excursion.  If it never recovers, = duration.
    worst_step = int(np.argmax(f_dev_abs))
    settle_min = float(res["time_min"][-1]) - float(res["time_min"][worst_step])
    for k in range(worst_step, n_steps):
        if f_dev_abs[k] <= 0.05:
            t_in = float(res["time_min"][k])
            if FS_SETTLE_CONTINUOUS and k > worst_step:
                # FP-2: interpolate the threshold crossing between k-1 and k
                a, b = float(f_dev_abs[k - 1]), float(f_dev_abs[k])
                if a > b:
                    t0 = float(res["time_min"][k - 1])
                    t_in = t0 + (a - 0.05) / (a - b) * (t_in - t0)
            settle_min = t_in - float(res["time_min"][worst_step])
            break

    # Voltage measurements
    pf_v_min_arr  = res.get("pf_v_min", np.ones(n_steps))
    pf_v_max_arr  = res.get("pf_v_max", np.ones(n_steps))
    pf_v_gpu_arr  = res.get("pf_v_gpu", np.ones(n_steps))
    pf_line_arr   = res.get("pf_line_pct", np.zeros(n_steps))
    converged     = res.get("pf_converged", np.ones(n_steps, dtype=bool))
    ac_mask       = converged.astype(bool)
    _modes = res.get("pf_mode")
    if R_PF_HONEST and _modes is not None:
        # R-7: voltage from AC-solved steps only; a failed AC solve is a
        # violation and caps the voltage terms at the trip level.
        _m = np.asarray(_modes[:n_steps], dtype=object)
        v_mask = (_m == "ac") & ac_mask
        n_fail = int(np.sum((_m == "dc_fallback") | (_m == "failed")))
        v_min_pu  = float(pf_v_min_arr[v_mask].min()) if v_mask.any() else float("nan")
        v_max_pu  = float(pf_v_max_arr[v_mask].max()) if v_mask.any() else float("nan")
        v_gpu_min = float(pf_v_gpu_arr[v_mask].min()) if v_mask.any() else float("nan")
        v_avg_pu  = float(pf_v_min_arr[v_mask].mean()) if v_mask.any() else float("nan")
        v_viol_steps = int(np.sum(pf_v_min_arr[v_mask] < V_LOW_PU)) + n_fail
        if n_fail:
            v_min_pu = min(v_min_pu, V_TRIP_PU) if v_mask.any() else V_TRIP_PU
            v_gpu_min = min(v_gpu_min, V_TRIP_PU) if v_mask.any() else V_TRIP_PU
            v_max_pu = v_max_pu if v_mask.any() else V_TRIP_PU
        if not v_mask.any() and not n_fail:
            raise ValueError("R-7: no AC-solved step in this run -- its voltage "
                             "would be scored on nothing (absent is not perfect)")
        if v_mask.any():
            ac_mask = v_mask          # thermal from the AC steps too (DC has no Q)
    else:
        v_min_pu      = float(pf_v_min_arr[ac_mask].min()) if ac_mask.any() else 1.0
        v_max_pu      = float(pf_v_max_arr[ac_mask].max()) if ac_mask.any() else 1.0
        v_gpu_min     = float(pf_v_gpu_arr[ac_mask].min()) if ac_mask.any() else 1.0
        v_avg_pu      = float(pf_v_min_arr[ac_mask].mean()) if ac_mask.any() else 1.0
        v_viol_steps  = int(np.sum(pf_v_min_arr < V_LOW_PU))

    # v7 NEW: Voltage regulation band — (v_max - v_min) pu
    # Tighter band = better power quality.  Perfect = 0.  Wide = bad.
    v_band_pu     = float(v_max_pu - v_min_pu) if ac_mask.any() else 0.0

    # Thermal measurements
    peak_loading  = float(pf_line_arr[ac_mask].max()) if ac_mask.any() else 0.0
    therm_steps   = int(np.sum(pf_line_arr > 100.0))

    # v7 NEW: Average thermal margin — how much headroom on average
    # avg_margin = 100 - avg_loading.  More margin = better.
    avg_loading   = float(pf_line_arr[ac_mask].mean()) if ac_mask.any() else 0.0
    avg_therm_margin = max(0.0, 100.0 - avg_loading)

    # ESS SOC measurements
    if res.get("ess_soc") and len(res["ess_soc"]) > 0:
        soc_finals = [float(v[-1]) for v in res["ess_soc"].values()]
        soc_mins   = [float(v.min()) for v in res["ess_soc"].values()]
        soc_maxs   = [float(v.max()) for v in res["ess_soc"].values()]
        avg_final_soc = float(np.mean(soc_finals))
        min_soc       = float(np.min(soc_mins))
        # v7 NEW: Cycling depth — max swing (peak - trough) across all banks
        cycling_depth = float(np.max([mx - mn for mx, mn in zip(soc_maxs, soc_mins)]))
    else:
        avg_final_soc = 0.5
        min_soc       = 0.5
        cycling_depth = 0.0

    # v10 NEW: Equivalent Full Cycles (EFC) — total MWh discharged / capacity
    # This is the real battery life metric used by CATL, Tesla, and BYD datasheets.
    # A 300 MWh bank discharging 300 MWh total = 1.0 EFC.
    # Penalty kicks in above 0.5 EFC per scenario (aggressive cycling).
    # Pulls data from ESS objects stored in result; falls back to cycling_depth.
    ess_objs = res.get("_ess_objs", [])
    if ess_objs:
        total_discharged = sum(getattr(e, "total_energy_discharged_mwh", 0.0) for e in ess_objs)
        total_capacity   = sum(e.capacity_mwh for e in ess_objs)
        efc_per_scenario = total_discharged / max(total_capacity, 1.0)
    else:
        # Fallback: estimate EFC from cycling_depth (SOC swing × capacity unknown here)
        efc_per_scenario = cycling_depth  # dimensionless, same scale

    # ═════════════════════════════════════════════════════════════════════
    #  CATEGORY SCORING — v7 rebalanced with new differentiating metrics
    # ═════════════════════════════════════════════════════════════════════

    # ── Category 1: Power Adequacy (25 pts) ───────────────────────────────
    # v7: tighter denominators + new ramp tracking metric
    pa_avg  =  8.0 * max(0.0, 1.0 - avg_unmet_pct / 2.0)          # v7: /2 (was /5)
    pa_peak =  6.0 * max(0.0, 1.0 - max_unmet_mw / max(peak_load_mw * 0.5, 1.0))
    #                                                                 v7: /50% peak (was /100%)
    pa_dur  =  5.0 * max(0.0, 1.0 - unmet_minutes / 10.0)          # v7: /10 (was /20)
    # v7 NEW: ramp tracking — penalizes sluggish load following
    # 0 MW error = full marks; 20 MW avg error = zero
    pa_ramp =  6.0 * max(0.0, 1.0 - ramp_err_avg_mw / (20.0 * _cs.K))   # G1: campus-referenced
    cat_power = pa_avg + pa_peak + pa_dur + pa_ramp

    # ── Category 2: Frequency Stability (25 pts) ─────────────────────────
    # v7: tighter ranges + deviation integral + settle time
    # v13 FIX 2026-08-30: these four terms are of the form w*(x-a)/b and were
    # floored at zero but never CAPPED at their budget, so an input past the
    # full-marks point scored above the documented allowance.  fs_over was
    # actively broken (max 14.6 against a 4.0 budget on the 81 S7 runs, where
    # frequency never recovers to nominal); the other three are the same defect
    # shape that current inputs happen not to trigger.  Clamp all four.
    fs_under =  8.0 * min(1.0, max(0.0, (f_min_hz - FREQ_UFLS_S1) / FREQ_SCORE_UNDER_SPAN_HZ))
    fs_over  =  4.0 * min(1.0, max(0.0, (FREQ_SCORE_OVER_HZ - f_max_hz) / FREQ_SCORE_OVER_SPAN_HZ))
    fs_rocof =  5.0 * max(0.0, 1.0 - peak_rocof / 1.0)            # v7: /1.0 (was /2.0)
    # v7 NEW: deviation integral — cumulative time-weighted freq error
    # 0 Hz-min = perfect; 50 Hz-min = zero (sustained 0.28 Hz deviation)
    fs_devi  =  4.0 * max(0.0, 1.0 - f_dev_integral / 50.0)
    # v7 NEW: settle time — how fast freq recovers after worst event
    # 0 min settle = perfect; 10 min = zero
    fs_settle=  4.0 * max(0.0, 1.0 - settle_min / 10.0)
    cat_freq = fs_under + fs_over + fs_rocof + fs_devi + fs_settle

    # ── Category 3: Voltage Quality (20 pts) ─────────────────────────────
    # v7: regulation band replaces some weight from nadir metrics
    vq_ac   =  6.0 * min(1.0, max(0.0, (v_min_pu - 0.90) / 0.10))
    vq_gpu  =  6.0 * min(1.0, max(0.0, (v_gpu_min - 0.90) / 0.10))
    vq_step =  4.0 * max(0.0, 1.0 - v_viol_steps / 10.0)
    # v7 NEW: voltage regulation band — tighter band = better quality
    # 0.00 pu band = perfect (8 pts); 0.08 pu band = zero
    vq_band =  4.0 * max(0.0, 1.0 - v_band_pu / 0.08)
    cat_volt = vq_ac + vq_gpu + vq_step + vq_band

    # ── Category 4: Thermal Compliance (15 pts) ──────────────────────────
    # v7: tighter peak + average thermal margin
    tc_peak  =  7.0 * max(0.0, 1.0 - peak_loading / 100.0)        # v7: /100 (was /120)
    tc_step  =  3.0 * max(0.0, 1.0 - therm_steps / 5.0)           # v7: /5 (was /10)
    # v7 NEW: average thermal margin — rewards configs that run cool
    # 100% margin (0 loading) = full marks; 0% margin = zero
    tc_margin = 5.0 * max(0.0, min(1.0, avg_therm_margin / 60.0))  # full at ≤40% avg loading
    cat_therm = tc_peak + tc_step + tc_margin

    # ── Category 5: ESS Endurance (15 pts) ───────────────────────────────
    # v7: reduced weight on final SOC, added cycling depth
    ee_soc   = min(5.0, 5.0 * avg_final_soc)                       # v7: 5 (was 8)
    ee_head  = min(4.0, 4.0 * max(0.0, (min_soc - 0.15) / 0.35))  # v7: 4 (was 7), floor 15% (was 10%)
    # v10 UPGRADE: use EFC (Equivalent Full Cycles) per scenario instead of
    # raw SOC swing.  EFC is the real degradation metric on battery datasheets.
    # 0.0 EFC = perfect (no discharge); 1.0 EFC = one full cycle per scenario.
    # >0.5 EFC/scenario is considered aggressive for grid-scale BESS.
    # Score: full marks at ≤0.1 EFC; zero at ≥1.0 EFC.
    ee_cycle = 6.0 * max(0.0, 1.0 - efc_per_scenario / 1.0)
    cat_ess  = ee_soc + ee_head + ee_cycle

    # ── Total + CB penalty ───────────────────────────────────────────────
    raw_score = cat_power + cat_freq + cat_volt + cat_therm + cat_ess
    # A device-49 ALARM is not a breaker operation and must not be priced as
    # one.  hard_cb_trip() reads the events, so a stored record re-scores
    # correctly without re-simulating.
    cb_tripped = hard_cb_trip(res)
    if cb_tripped:
        ws = max(0.0, raw_score - CB_PENALTY)
    else:
        ws = raw_score

    # ── A5.3: an island that COLLAPSED cannot pass, whatever it scores ─────
    # A TDS divergence after the island loses its last synchronous source is
    # the most severe outcome this model can produce, and until now it was
    # invisible to scoring: `andes_validated=False` was read only by the
    # dashboard, so a collapse and a SKIPPED ANDES run were the same record.
    # The dispatch layer has its own, much simpler frequency model and can
    # report a perfectly healthy scenario for an island that does not exist
    # in the transient model -- so the collapse has to override the score
    # rather than be averaged into it.
    #
    # A5.2 makes this live rather than hypothetical: BWRX-300 loses its only
    # synchronous machine on any scram, so 27 runs of the next sweep collapse.
    andes_collapsed = bool(res.get("andes_collapsed", False))
    if andes_collapsed:
        ws = 0.0

    verdict = ("FAIL" if andes_collapsed else
               "PASS" if ws >= SCORE_PASS else
               "DEGRADED" if ws >= SCORE_DEGRADED else "FAIL")

    # ── SOC detail string ────────────────────────────────────────────────
    if res.get("ess_soc") and len(res["ess_soc"]) > 0:
        soc_note = "  |  ".join(
            f"{k.split(chr(10))[0]}: {round(float(v[-1])*100,1)}%"
            for k, v in res["ess_soc"].items())
        soc_min_note = "  |  ".join(
            f"{k.split(chr(10))[0]}: {round(float(v.min())*100,1)}%"
            for k, v in res["ess_soc"].items())
    else:
        soc_note = "not tracked"
        soc_min_note = "not tracked"

    # ── Line items for display ───────────────────────────────────────────
    li = [
        # Category 1: Power Adequacy
        ("CAT", "POWER ADEQUACY", round(cat_power, 1), 25.0, "", ""),
        ("  Avg unmet load",    round(pa_avg, 1),   8.0,
         f"{avg_unmet_pct:.3f}%",
         f"8x(1-{avg_unmet_pct:.3f}/2)"),
        ("  Peak unmet",        round(pa_peak, 1),  6.0,
         f"{max_unmet_mw:.1f} MW / {peak_load_mw:.1f} MW peak",
         f"6x(1-{max_unmet_mw:.1f}/{peak_load_mw*0.5:.1f})"),
        ("  Unmet duration",    round(pa_dur, 1),   5.0,
         f"{unmet_minutes} min >1% unmet",
         f"5x(1-{unmet_minutes}/10)"),
        ("  Ramp tracking",     round(pa_ramp, 1),  6.0,
         f"avg err {ramp_err_avg_mw:.2f} MW/step",
         f"6x(1-{ramp_err_avg_mw:.2f}/20)"),
        # Category 2: Frequency Stability
        ("CAT", "FREQUENCY STABILITY", round(cat_freq, 1), 25.0, "", ""),
        ("  Under-frequency",   round(fs_under, 1), 8.0,
         f"f_min = {f_min_hz:.3f} Hz",
         f"8x({f_min_hz:.3f}-{FREQ_UFLS_S1})/{FREQ_SCORE_UNDER_SPAN_HZ}"),
        ("  Over-frequency",    round(fs_over, 1),  4.0,
         f"f_max = {f_max_hz:.3f} Hz",
         f"4x({FREQ_SCORE_OVER_HZ}-{f_max_hz:.3f})/{FREQ_SCORE_OVER_SPAN_HZ}"),
        ("  ROCOF",             round(fs_rocof, 1), 5.0,
         f"{peak_rocof:.4f} Hz/s",
         f"5x(1-{peak_rocof:.4f}/1.0)"),
        ("  Freq deviation",    round(fs_devi, 1),  4.0,
         f"{f_dev_integral:.1f} Hz-min",
         f"4x(1-{f_dev_integral:.1f}/50)"),
        ("  Settle time",       round(fs_settle, 1),4.0,
         f"{settle_min:.1f} min",
         f"4x(1-{settle_min:.1f}/10)"),
        # Category 3: Voltage Quality
        ("CAT", "VOLTAGE QUALITY", round(cat_volt, 1), 20.0, "", ""),
        ("  AC bus voltage",    round(vq_ac, 1),    6.0,
         f"v_min = {v_min_pu:.4f} pu",
         f"6x({v_min_pu:.4f}-0.90)/0.10"),
        # M-2 (code audit, 16 Oct 2026): was "GPU bus 800VDC" and "(v x 800 V)";
        # b8 is 480 VAC (A2.4-a).  Stated in pu only, which is what is scored.
        ("  GPU bus 480VAC",    round(vq_gpu, 1),   6.0,
         f"v_gpu = {v_gpu_min:.4f} pu",
         f"6x({v_gpu_min:.4f}-0.90)/0.10"),
        ("  Voltage viol steps",round(vq_step, 1),  4.0,
         f"{v_viol_steps} steps <0.95 pu",
         f"4x(1-{v_viol_steps}/10)"),
        ("  Regulation band",   round(vq_band, 1),  4.0,
         f"band = {v_band_pu:.4f} pu",
         f"4x(1-{v_band_pu:.4f}/0.08)"),
        # Category 4: Thermal Compliance
        ("CAT", "THERMAL COMPLIANCE", round(cat_therm, 1), 15.0, "", ""),
        ("  Peak loading",      round(tc_peak, 1),  7.0,
         f"{peak_loading:.1f}%",
         f"7x(1-{peak_loading:.1f}/100)"),
        ("  Thermal viol steps",round(tc_step, 1),  3.0,
         f"{therm_steps} steps >100%",
         f"3x(1-{therm_steps}/5)"),
        ("  Avg thermal margin", round(tc_margin, 1), 5.0,
         f"margin {avg_therm_margin:.1f}%",
         f"5x({avg_therm_margin:.1f}/60)"),
        # Category 5: ESS Endurance
        ("CAT", "ESS ENDURANCE", round(cat_ess, 1), 15.0, "", ""),
        ("  SOC remaining",     round(ee_soc, 1),   5.0,
         f"avg final {avg_final_soc*100:.1f}%",
         soc_note),
        ("  SOC headroom",      round(ee_head, 1),  4.0,
         f"min SOC {min_soc*100:.1f}%",
         soc_min_note),
        ("  EFC (cycling)",     round(ee_cycle, 1), 6.0,
         f"{efc_per_scenario:.3f} EFC  (SOC swing {cycling_depth*100:.1f}%)",
         f"6x(1-{efc_per_scenario:.3f}/1.0)"),
        # CB Trip
        ("CB", "CB TRIP",
         f"-{CB_PENALTY:.0f}" if cb_tripped else "clear",
         "", f"TRIP at t={res.get('cb_trip_min','?')} min" if cb_tripped else "No trip",
         f"raw {raw_score:.1f} - {CB_PENALTY:.0f} = {ws:.1f}" if cb_tripped else "No penalty"),
        # Total
        ("TOTAL", "", round(ws, 1), 100.0, "", verdict),
    ]

    return {
        "weighted_score": round(ws, 1), "raw_score": round(raw_score, 1),
        "verdict": verdict, "cb_tripped": cb_tripped,
        # A5.3: distinct from andes_validated, which is also False when ANDES
        # was simply not run.  This one means the island DIED.
        "andes_collapsed": andes_collapsed,
        "collapse_reason": res.get("collapse_reason"),
        "line_items": li,
        # Category scores
        "cat_power": round(cat_power, 1), "cat_freq": round(cat_freq, 1),
        "cat_volt": round(cat_volt, 1),   "cat_therm": round(cat_therm, 1),
        "cat_ess": round(cat_ess, 1),
        # Sub-scores (v7: includes new metrics)
        "pa_avg": round(pa_avg, 1), "pa_peak": round(pa_peak, 1),
        "pa_dur": round(pa_dur, 1), "pa_ramp": round(pa_ramp, 1),
        "fs_under": round(fs_under, 1), "fs_over": round(fs_over, 1),
        "fs_rocof": round(fs_rocof, 1), "fs_devi": round(fs_devi, 1),
        "fs_settle": round(fs_settle, 1),
        "vq_ac": round(vq_ac, 1), "vq_gpu": round(vq_gpu, 1),
        "vq_step": round(vq_step, 1), "vq_band": round(vq_band, 1),
        "tc_peak": round(tc_peak, 1), "tc_step": round(tc_step, 1),
        "tc_margin": round(tc_margin, 1),
        "ee_soc": round(ee_soc, 1), "ee_head": round(ee_head, 1),
        "ee_cycle": round(ee_cycle, 1),
        # Measurements
        "avg_unmet_pct": round(avg_unmet_pct, 3), "max_unmet_mw": round(max_unmet_mw, 1),
        "peak_load_mw": round(peak_load_mw, 1), "avg_load_mw": float(load.mean()),
        "unmet_minutes": unmet_minutes,
        "ramp_err_avg_mw": round(ramp_err_avg_mw, 2),
        "f_nominal_hz": FREQ_NOMINAL,
        "f_min_hz": round(f_min_hz, 4), "f_max_hz": round(f_max_hz, 4),
        "f_avg_hz": round(f_avg_hz, 4), "max_f_dev_hz": round(max_f_dev_hz, 4),
        "peak_rocof_hz_s": round(peak_rocof, 4),
        "f_dev_integral": round(f_dev_integral, 2),
        "settle_min": round(settle_min, 2),
        "nerc_alert": nerc_alert, "ufls_stage1": ufls_stage1, "ufls_stage2": ufls_stage2,
        "v_nominal_pu": 1.0, "v_min_pu": round(v_min_pu, 4),
        "v_max_pu": round(v_max_pu, 4), "v_avg_pu": round(v_avg_pu, 4),
        "v_gpu_min_pu": round(v_gpu_min, 4), "v_viol_steps": v_viol_steps,
        "v_band_pu": round(v_band_pu, 4),
        "peak_loading_pct": round(peak_loading, 1), "therm_steps": therm_steps,
        "avg_therm_margin": round(avg_therm_margin, 1),
        "avg_final_soc": round(avg_final_soc, 3), "min_soc": round(min_soc, 3),
        "cycling_depth": round(cycling_depth, 3),
        "efc_per_scenario": round(efc_per_scenario, 4),   # v10: EFC battery-life metric
        "duration_min": float(res["time_min"][-1]),
        "sc_peak_mw": float(res["sc_mw_slow"].max()),
        "fw_peak_mw": float(res["fw_mw_slow"].max()),
        "ess_peaks": {k: float(np.clip(v, 0, None).max())
                      for k, v in res["ess_power"].items()},
        "cb_events": res.get("cb_events", []),
        "cb_trip_min": res.get("cb_trip_min"),
        "cb_alarmed": bool(res.get("cb_alarmed", False)),
    }


# ── Score display ─────────────────────────────────────────────────────────────
def print_score_breakdown(score, title=""):
    W = 120; RULE = "─" * W
    print(f"\n  {RULE}")
    if title:
        print(f"  {title[:W]}")
    print(f"  {RULE}")
    print(f"  {'Metric':<24}  {'Earned':>8}  {'Max':>6}  "
          f"{'Measured':<34}  {'Note'}")
    print(f"  {'─'*24}  {'─'*8}  {'─'*6}  {'─'*34}  {'─'*40}")

    for item in score.get("line_items", []):
        kind = item[0]
        if kind == "CAT":
            _, cat_name, earned, max_pts, _, _ = item
            print(f"  {cat_name:<24}  {earned:>8.1f}  {max_pts:>6.0f}")
        elif kind == "CB":
            _, _, earned_s, _, measured, note = item
            print(f"  {'CB Trip':<24}  {str(earned_s):>8}  {'':>6}  "
                  f"{measured:<34}  {note}")
        elif kind == "TOTAL":
            _, _, earned, max_pts, _, verdict = item
            print(f"  {'─'*24}  {'─'*8}  {'─'*6}")
            print(f"  {'TOTAL':<24}  {earned:>8.1f}  {max_pts:>6.0f}  "
                  f"{'':34}  {verdict}  <-")
        else:
            label, earned, max_pts, measured, note = item[0], item[1], item[2], item[3], item[4]
            vs = f"{earned:.1f}" if isinstance(earned, float) else str(earned)
            ms = f"{max_pts:.0f}" if isinstance(max_pts, float) else str(max_pts)
            print(f"  {label:<24}  {vs:>8}  {ms:>6}  {measured:<34}  {note}")

    print(f"  {RULE}")
    # Summary line
    f_min = score.get("f_min_hz", 60); f_max = score.get("f_max_hz", 60)
    v_gpu = score.get("v_gpu_min_pu", 1.0)
    rocof = score.get("peak_rocof_hz_s", 0.0)
    peak_ld = score.get("peak_loading_pct", 0.0)
    print(f"  FREQ  min={f_min:.3f} max={f_max:.3f} ROCOF={rocof:.4f}Hz/s  "
          f"NERC={'Y' if score.get('nerc_alert') else 'n'}  "
          f"UFLS={'Y' if score.get('ufls_stage1') else 'n'}  "
          f"CB={'Y' if score.get('cb_tripped') else 'n'}")
    print(f"  VOLT  AC_min={score.get('v_min_pu',1):.4f}pu  "
          f"GPU={v_gpu:.4f}pu ({v_gpu*480:.0f}V on 480 VAC)  "
          f"THERM  peak={peak_ld:.1f}%  "
          f"unmet={score.get('unmet_minutes',0)}min")
    print(f"  {RULE}\n")


# ═══════════════════════════════════════════════════════════════════════════════
#  Smoke Test  (v10 catalogue: 3 SMR x 3 Fast x 9 ESS)
# ═══════════════════════════════════════════════════════════════════════════════

def _smoke_test():
    n_combos = len(ALL_SMR_FACTORIES) * len(ALL_FAST_FACTORIES) * len(ALL_ESS_FACTORIES)
    n_total  = n_combos * len(ALL_SCENARIOS)
    print(f"\n{'='*120}")
    print("  smr_bess_sim_v13.py — Smoke Test")
    print(f"  v10 governor: per-reactor R + ±0.036 Hz dead-band")
    print(f"  v10 protection: slack-promotion on island, UFLS/voltage shedding wired")
    print(f"  v10 ESS:      3 chemistries x 3 fleet sizes (Megapack/TENER/Naxtra)")
    print(f"  3 SMRs x 3 Fast x 9 Slow = {n_combos} combos x {len(ALL_SCENARIOS)} scenarios "
          f"= {n_total} total runs")
    print(f"{'='*120}")

    smrs = [("NuScale 308",  make_nuscale_set1),
            ("BWRX-300",     make_bwrx300),
            ("Natrium 345",  make_natrium)]
    fasts = [("SC only", make_fast_sc_only),
             ("HD only", make_fast_hd_only),
             ("SC+HD",   make_fast_sc_hd)]
    esses = [("Mega-30", make_ess_megapack_sm),
             ("Mega-38", make_ess_megapack_md),
             ("Mega-48", make_ess_megapack_lg),
             ("TEN-36",  make_ess_tener_sm),
             ("TEN-48",  make_ess_tener_md),
             ("TEN-64",  make_ess_tener_lg),
             ("Na-56",   make_ess_naion_sm),
             ("Na-75",   make_ess_naion_md),
             ("Na-100",  make_ess_naion_lg)]

    for smr_name, smr_f in smrs:
        net = build_network_v6(smr_f().rated_mw) if _PP_AVAILABLE else None
        for fast_name, fast_f in fasts:
            for ess_name, ess_f in esses:
                sc = scenario_1_training_surge()
                r  = run_scenario(smr_f, ess_f, sc, net, fast_factory=fast_f)
                s  = score_result_weighted(r)
                print(f"  {smr_name:<14}  {fast_name:<8}  {ess_name:<10}  "
                      f"{s['verdict']:<10}  Score:{s['weighted_score']:>5.1f}  "
                      f"f_min:{s['f_min_hz']:.4f}Hz  "
                      f"V_gpu:{s.get('v_gpu_min_pu',1.0):.3f}pu")

    print(f"\n  pandapower: {'ON' if _PP_AVAILABLE else 'OFF'}")
    print(f"  frequency model: {'ANDES TDS (DAE solver)' if _ANDES_AVAILABLE else 'droop fallback'}")
    print(f"{'='*120}\n")


if __name__ == "__main__":
    _smoke_test()
