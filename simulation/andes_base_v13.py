#!/usr/bin/env python3
"""
andes_base_v13.py
=================
Unified ANDES dynamic frequency engine for smr_bess_sim_v13.

Replaces all three v5 ANDES files (andes_workshop_v3, andes_frequency,
andes_cosim) with a single authoritative module.

v10 CHANGES vs v9
─────────────────
  1. Fixed _smr_key() to handle both SMR objects and raw strings robustly
  2. Hardcoded Windows paths removed — uses portable OUTPUT resolution
  3. All references updated v9 → v10
  4. ANDES frequency pass remains by design: full TDS at every timestep
     (~40 hours for 252-run batch — this is intentional correctness)

WHAT THIS FILE DOES
───────────────────
  1. build_9bus()         — single canonical 9-bus ANDES network builder
                            (full per-bus load decomposition, correct reactive
                             power on every bus, all 3 SMRs parameterised)

  2. run_tds()            — run ANDES Transient Dynamic Simulation, return
                            (t, f_hz, v_bus array for all 9 buses)

  3. detect_events()      — scan a v6 result dict for critical frequency
                            events (SCRAM, island, reconnect, load steps)

  4. andes_frequency_pass() — Pass 2 of v6 batch: replaces droop placeholder
                              freq values with ANDES TDS results at event
                              windows; called automatically by run_scenario()

  5. validate_against_v6()  — post-hoc comparison: run ANDES standalone for
                               S2/S7 and diff against v6 freq trace; used for
                               design studies and sanity checks

  6. run_design_study()     — standalone mode: runs all 3 SMRs × S2 + S7
                              × original/improved design, produces plots +
                              CSV (replaces andes_workshop_v3 functionality)

  7. main()               — entry point; run as a script for the design study

9-BUS TOPOLOGY (matches smr_bess_sim_v13 pandapower network exactly)
────────────────────────────────────────────────────────────────────
  b1  SMR Gen Bus         13.8 kV   Natrium / NuScale / BWRX output
  b2  Main Substation     138  kV   BTM metering point
  b3  Grid Tie            138  kV   Utility interconnect (slack)
  b4  Data Centre MV      34.5 kV   Internal MV distribution hub (A2.1-a)
  b5  ESS Bus             34.5 kV   Slow BESS (LFP / Na-ion)
  b6  Cooling Plant       4.16 kV   Chillers, CDU pumps  PF=0.90
  b7  IT / Network        0.48 kV   Switches, NVMe       PF≈0.99
  b8  GPU Rack Bus        0.48 kV   480 VAC GPU racks    PF=1.00 (A2.4-a; was 800 VDC)
  b9  Facility BOP        0.48 kV   Lighting, security   PF=0.96

SMR PARAMETERS (v6 — Natrium updated per smr_bess_sim_v13 fixes)
────────────────────────────────────────────────────────────────
  NuScale VOYGR  308 MW  H=6.0s  R=0.04  T3=4.0s  kw=0.0
  BWRX-300       300 MW  H=5.5s  R=0.05  T3=5.0s  kw=0.0
  Natrium v6     345 MW  H=5.2s  R=0.045 T3=3.5s  kw=0.3  (Fix3 inertia,
                                                            Fix2 TES shunts)

GOVERNOR DESIGNS (applied to whichever SMR is running)
───────────────────────────────────────────────────────
  "original"  T3=8.0s  kw=0.0   slow steam governor, no synthetic inertia
  "improved"  T3=3.5s  kw=0.3   fast governor, virtual inertia (default)
  Per-SMR defaults override these when running all-SMR design study.

TES SHUNT SEQUENCE (Natrium v6 improved — post-SCRAM bridge)
─────────────────────────────────────────────────────────────
  Matches Fix 2 from smr_bess_sim_v13: TES stays active post-SCRAM.
    t+0.0s  decay heat floor: ~24 MW (modelled as reduced gen, not shunt)
    t+0.1s  TES burst:  155 MW (Sh_TES g = -155/BASE_MVA)
    t+5.0s  TES ramp:    80 MW (Sh_TES g = -80/BASE_MVA)
    t+45.0s TES off:      0 MW (Sh_TES g = 0)
  BESS fast 120 MW @ t+0.2s, slow 75 MW @ t+0.5s (unchanged from v5)
  GPU shed 60 MW permanent @ t+0.2s (unchanged from v5)

USAGE
─────
  # As Pass 2 inside run_scenario() (automatic):
      from andes_base_v13 import andes_frequency_pass
      res = andes_frequency_pass(res, scenario, smr)

  # As a design study (manual):
      python andes_base_v13.py

  # As a post-hoc validator:
      from andes_base_v13 import validate_against_v6
      comp = validate_against_v6(v6_result, scenario, smr, output_dir=".")
"""

import os
import warnings
import logging
import numpy as np
import pandas as pd

import matplotlib
if os.path.isdir("/mnt/user-data/outputs"):
    matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
logging.disable(logging.CRITICAL)

try:
    import andes
    _ANDES_OK = True
except ImportError:
    _ANDES_OK = False
    print("  andes_base_v13: ANDES not installed — frequency validation disabled.")

# ── Output directory ──────────────────────────────────────────────────────────
# L-8 (code audit, 16 Oct 2026): this switched SILENTLY to /mnt/user-data/outputs
# whenever that path existed.  The redirect is now explicit: set V13_OUTPUT_DIR.
OUTPUT = os.environ.get("V13_OUTPUT_DIR") or os.path.dirname(os.path.abspath(__file__))

# ── System constants ──────────────────────────────────────────────────────────
BASE_MVA   = 500.0
FN         = 60.0
ANDES_DT   = 1 / 60.0     # TDS integration step (matches v5)
DT_S       = 60.0          # v6 slow-layer timestep

# ── NERC / IEEE thresholds ────────────────────────────────────────────────────
FREQ_NERC_ALERT = 59.5
FREQ_UFLS_S1    = 59.3
FREQ_UFLS_S2    = 58.5
FREQ_GEN_TRIP   = 57.0
V_LOW_PU        = 0.95
V_TRIP_PU       = 0.90

# ── Event detection ───────────────────────────────────────────────────────────
LOAD_STEP_THRESHOLD_MW = 50.0
LOAD_STEP_MAX_EVENTS   = 2
EVENT_WINDOW_S         = 90.0
EVENT_DEDUP_S          = 300.0

# ── Plot style (matches v6 dark theme) ───────────────────────────────────────
BG = "#06060f"; AX = "#0a0a18"; TC = "#e0e0ff"
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": AX, "savefig.facecolor": BG,
    "text.color": TC, "axes.labelcolor": TC, "xtick.color": TC,
    "ytick.color": TC, "axes.edgecolor": "#2a2a50",
    "grid.color": "#1c1c35", "grid.alpha": 0.55,
    "font.family": "DejaVu Sans", "font.size": 8.5,
    "axes.titlesize": 9.5, "legend.fontsize": 7.5,
    "legend.framealpha": 0.45, "legend.facecolor": "#101028",
    "legend.edgecolor": "#2a2a50",
})

FREQ_THRESHOLDS = [
    (60.5, "#88ff88", "-",  0.5, "60.5 Hz over-freq"),
    (60.0, "#ffffff", "-",  0.4, "60.0 Hz nominal"),
    (59.5, "#ffaa44", "--", 0.7, "59.5 Hz NERC alert"),
    (59.3, "#ff6644", ":",  0.8, "59.3 Hz UFLS S1"),
    (58.5, "#ff3333", ":",  0.9, "58.5 Hz UFLS S2"),
    (57.0, "#ff0000", "-.", 1.0, "57.0 Hz gen trip"),
]


# ═════════════════════════════════════════════════════════════════════════════
#  SMR CATALOGUE  (v6 parameters)
# ═════════════════════════════════════════════════════════════════════════════

SMR_PARAMS = {
    # name              rated_mw  H_s   R       T1    T2    T3    kw   color
    # v10: R synced with smr_bess_sim_v13 per-reactor droop_under values
    # (ANDES TGOV1 takes one R; the under-frequency value is used because
    # under-frequency events drive UFLS / load-shed and are safety-critical;
    # the over-frequency response only matters for surplus-gen scenarios
    # which the pandapower placeholder clips at +0.3 Hz anyway).
    "nuscale": dict(
        rated_mw=308.0, H=6.0, R=0.04, T1=0.5, T2=2.0,
        T3_orig=8.0, T3_impr=4.0,    # NuScale: light-water → moderate governor
        kw_orig=0.0, kw_impr=0.0,    # no synthetic inertia (LWR rotor adequate)
        color="#00cfff", label="NuScale VOYGR 4×77 MWe [PWR]",
        M=12.0,                        # M = 2H in ANDES GENCLS
        # ── A5.2 post-scram behaviour, mirroring smr_bess_sim_v13 ──────────
        # 1 of 4 modules trips; the other three keep their own steam supplies
        # AND their own turbine-generators, so synchronous generation stays on
        # the bus.  0.75 = 231/308, the same figure the dispatch layer uses.
        # This previously ran at the shared 0.30 "stored steam" fraction --
        # a two-layer divergence of the same family as A2.8-c and A2.10.
        turbine_survives_scram=True, post_scram_frac=0.75,
    ),
    "bwrx300": dict(
        rated_mw=300.0, H=5.5, R=0.05, T1=0.5, T2=2.0,
        T3_orig=8.0, T3_impr=5.0,    # BWR slightly slower steam response
        kw_orig=0.0, kw_impr=0.0,
        color="#00ff99", label="GE Vernova BWRX-300 [BWR]",
        M=11.0,
        # ── A5.2 ───────────────────────────────────────────────────────────
        # Single unit.  Reactor trip and turbine trip are interlocked, so the
        # machine leaves the bus within seconds and decay heat goes to the
        # Isolation Condenser System, not through the turbine.  The island
        # therefore loses its ONLY synchronous source -- which is exactly the
        # event run_s7_turbine_trip was written to bound.  post_scram_frac is
        # unused when the turbine does not survive.
        turbine_survives_scram=False, post_scram_frac=0.0,
    ),
    "natrium": dict(
        rated_mw=345.0, H=5.2, R=0.045, T1=0.5, T2=2.0,
        T3_orig=8.0, T3_impr=3.5,    # SFR sodium loop → fast governor response
        kw_orig=0.0, kw_impr=0.3,    # virtual inertia from TES (v6 Fix 3)
        color="#ff4488", label="TerraPower Natrium 345+155 MWe [SFR+TES]",
        M=10.4,                        # M = 2 * 5.2 s
        has_tes=True,                  # enables TES shunt sequence post-SCRAM
        # ── A5.2 ───────────────────────────────────────────────────────────
        # The TG survives, and this is the one case where that is genuinely
        # true rather than assumed: salt from the hot tank keeps feeding the
        # steam generator whether or not the reactor is critical.  The 0.30
        # fraction below is the reactor's own decay contribution into the salt
        # loop; the TES itself is modelled separately as a REGCA1 plant on
        # bus 1, so it must NOT also be folded into this number.
        #
        # A5.2: this was 0.30, the shared "stored steam bridge" fraction, and
        # it DOUBLE-COUNTED the TES -- the salt path is already a separate
        # REGCA1 plant on bus 1, so crediting it again through the turbine cap
        # gave Natrium ~75 MW of reactor output where the dispatch layer gives
        # 24.2 MW (7 % decay).  Set to 0.07 so the two layers agree on the
        # reactor's own contribution and the TES is counted exactly once.
        turbine_survives_scram=True, post_scram_frac=0.07,
    ),
}


# ═════════════════════════════════════════════════════════════════════════════
#  TRACK R -- REFINEMENT (expert panel review, 23 Oct 2026)
# ═════════════════════════════════════════════════════════════════════════════
# Every switch below defaults ON: it is the published state from the Track R
# re-sweep.  Each one is OFF-able by environment variable so the pre-Track-R
# physics (fingerprint dd80bea525) can be rebuilt and compared.
#
# R-1  NATRIUM IS ONE TANK-FED TURBINE.  The reactor heats the salt; a single
#      turbine-generator sized for the 500 MWe boost draws steam from the hot
#      tank whether or not the reactor is critical (TerraPower: 345 MWe base,
#      500 MWe peak for 5.5 h).  The pre-R model split it into a 345 MWe
#      machine whose turbine a scram capped at 7 % plus a separate 155 MW
#      zero-inertia inverter for the TES -- a loss of turbine power the real
#      plant does not have, and ~31 % too little inertia (383 vs 556 MVA).
#      Under R-1 a REACTOR scram is not an electrical event for Natrium; its
#      worst single failure is a TURBINE trip, studied separately.
#      [SOURCED: TerraPower Natrium fact sheet -- 345 MWe, 500 MWe peak;
#       ASSUMED: H = 5.2 s kept, now on the 500 MWe / 0.9 = 556 MVA machine]
R_NATRIUM_TANK_FED = os.environ.get("R_NATRIUM_TANK_FED", "1") != "0"
NATRIUM_TURBINE_MWE = 500.0
if R_NATRIUM_TANK_FED:
    SMR_PARAMS["natrium"].update(
        rated_mw=NATRIUM_TURBINE_MWE,      # the machine: turbine-generator rating
        reactor_mwe=345.0,                 # the reactor's continuous output (dispatch)
        has_tes=False,                     # no separate TES inverter in ANDES
        kw_orig=0.0, kw_impr=0.0,          # no "virtual inertia" from a thermal store
        scram_is_electrical_event=False,   # R-1: the turbine stays on the tank
        turbine_survives_scram=True, post_scram_frac=1.0,
        label="TerraPower Natrium 345 MWe reactor, 500 MWe tank-fed turbine [SFR+TES]")

# R-2  ONE TRIP EVENT FOR EVERY REACTOR.  A module scram trips its turbine:
#      stop valves close in 0.1-0.3 s and the generator leaves the bus.  The
#      pre-R model applied NuScale's trip by lowering the governor limit, so the
#      loss passed through the 2 s / 4 s lead-lag and the tripped module's rotor
#      stayed online.  Under R-2 NuScale is two machines on bus 1 -- one module
#      (77 MWe) and the three-module remainder (231 MWe) -- and the trip TOGGLES
#      the one-module machine out, exactly as BWRX-300's single machine is.
R_TRIP_LIKE_FOR_LIKE = os.environ.get("R_TRIP_LIKE_FOR_LIKE", "1") != "0"
NUSCALE_MODULE_MWE = 77.0
NUSCALE_N_MODULES = 4

# R-3  REACTOR HEADROOM INSIDE THE TRANSIENT.  The dispatch layer limits the
#      reactors to 3-10 %/min; inside the ANDES window the governor plus the
#      secondary loop could move them tens of MW in seconds.  A light-water
#      reactor's turbine can pick up only what stored steam gives it at once
#      (fast valving, ~5-10 % of rating), then follows reactor power at its
#      ramp rate.  Under R-3 the turbine's upper limit starts at the pre-event
#      output plus a fast-valving band and rises at the plant's ramp rate.
#      Down is not limited (steam bypass).  Natrium's turbine runs on the tank,
#      so its band is the steam generator's, taken as the same 10 % [ASSUMED].
#      R_NO_PFR=1 is the sensitivity with no reactor frequency response at all.
R_REACTOR_HEADROOM = os.environ.get("R_REACTOR_HEADROOM", "1") != "0"
R_NO_PFR = os.environ.get("R_NO_PFR", "0") == "1"
FAST_VALVE_BAND_FRAC = 0.10            # ASSUMED, band 0.05-0.10 of rating
REACTOR_RAMP_PCT_MIN = {"nuscale": 5.0, "bwrx300": 3.0, "natrium": 10.0}   # = dispatch layer
HEADROOM_STEP_S = 5.0                  # the ramp is applied as a 5 s staircase

# R-8  ONE FREQUENCY SIGNAL, ROCOF OVER A FIXED WINDOW.  Scoring read rotor
#      speed on grid-following runs and bus frequency on grid-forming runs;
#      the relays read bus frequency.  ROCOF was the largest point-to-point
#      slope in the first 30 samples -- 1 s at the 1/30 s step, 0.125 s at
#      1/240 s.  Under R-8 every run is scored on BusFreq at the relay bus (8)
#      and ROCOF is the largest change over a sliding 500 ms window.
R_FREQ_BUSFREQ = os.environ.get("R_FREQ_BUSFREQ", "1") != "0"
ROCOF_WINDOW_S = 0.5

# The pre-Track-R Natrium entry, kept so a mechanism check written against the
# split-machine Natrium (storage_null, sizing_sense, ...) can still be run on
# it -- inside `pre_r_physics()` only.  Not used by any published path.
_NATRIUM_PRE_R = dict(rated_mw=345.0, has_tes=True, kw_orig=0.0, kw_impr=0.3,
                      turbine_survives_scram=True, post_scram_frac=0.07,
                      label="TerraPower Natrium 345+155 MWe [SFR+TES]")


import contextlib as _ctx
@_ctx.contextmanager
def pre_r_physics(**only):
    """Run a block on the pre-Track-R physics (dd80bea525's model form): the
    split-machine Natrium, NuScale's governor-lag trip, no reactor headroom,
    rotor-speed scoring and the 30-sample ROCOF.  `only` limits it to named
    switches, e.g. pre_r_physics(natrium=True).  Patches every module that
    imported the switches by value, and restores them on exit."""
    import sys as _sys
    names = dict(natrium="R_NATRIUM_TANK_FED", trip="R_TRIP_LIKE_FOR_LIKE",
                 headroom="R_REACTOR_HEADROOM", freq="R_FREQ_BUSFREQ",
                 qbal="R_Q_BALANCED")   # R-16a: lives in andes_v13 only; the pre-R
                                        # Natrium (two regulating PVs on the
                                        # reactor side) does not solve with it
    pick = [v for k, v in names.items() if not only or only.get(k)]
    mods = [m for m in (_sys.modules.get("andes_base_v13"), _sys.modules.get("andes_v13"))
            if m is not None]
    saved = [(m, n, getattr(m, n)) for m in mods for n in pick if hasattr(m, n)]
    nat = dict(SMR_PARAMS["natrium"])
    try:
        for m, n, _v in saved:
            setattr(m, n, False)
        if "R_NATRIUM_TANK_FED" in pick:
            SMR_PARAMS["natrium"].update(_NATRIUM_PRE_R)
            SMR_PARAMS["natrium"].pop("scram_is_electrical_event", None)
            SMR_PARAMS["natrium"].pop("reactor_mwe", None)
        yield
    finally:
        for m, n, v in saved:
            setattr(m, n, v)
        SMR_PARAMS["natrium"].clear(); SMR_PARAMS["natrium"].update(nat)

# Map from v6/v9 smr object name fragments → catalogue key
def _smr_key(smr):
    """
    Identify SMR type from its name string.

    v9 fix: handles SMR objects, plain strings, and objects where .name
    might be missing.  Also handles factory functions accidentally passed
    instead of instances (checks for rated_mw attribute as SMR indicator).
    """
    # If smr is a string directly (e.g. "natrium")
    if isinstance(smr, str):
        n = smr.lower()
    elif hasattr(smr, "name"):
        # Normal SMR instance with .name attribute
        n = smr.name.lower()
    elif hasattr(smr, "__name__"):
        # Factory function passed by mistake — use its function name
        n = smr.__name__.lower()
    else:
        n = str(smr).lower()

    if "natrium" in n:   return "natrium"
    if "nuscale" in n:   return "nuscale"
    if "bwrx"    in n:   return "bwrx300"
    if "voygr"   in n:   return "nuscale"
    # L-11 (code audit, 16 Oct 2026): this returned "natrium" for any name it did
    # not recognise, so a fourth reactor or a renamed label was silently
    # simulated as Natrium.  Refuse instead.
    raise ValueError(f"_smr_key: unrecognised reactor {smr!r}; add it to the "
                     "catalogue (SMR_PARAMS) and to this map")


# ═════════════════════════════════════════════════════════════════════════════
#  9-BUS NETWORK BUILDER  (canonical — used by all functions)
# ═════════════════════════════════════════════════════════════════════════════

def build_9bus(
    smr_key,
    load_gpu_mw, load_cool_mw, load_net_mw, load_bop_mw,
    ess_slow_mw=0.0,    # slow BESS on b5 (positive = generating)
    ess_fast_mw=0.0,    # fast ESS on b8 (positive = generating)
    design="improved",
    extra_shunts=None,
):
    """
    Build the canonical 9-bus ANDES system for smr_bess_sim_v13.

    Parameters
    ──────────
    smr_key        : "natrium" | "nuscale" | "bwrx300"
    load_*_mw      : real MW on each load bus (AC-side; GPU already corrected
                     for rectifier efficiency before being passed in)
    ess_slow_mw    : slow BESS dispatch on b5 (positive = injecting)
    ess_fast_mw    : fast ESS dispatch on b8 (positive = injecting)
    design         : "original" | "improved" (governor + inertia settings)
    extra_shunts   : list of shunt idx strings for disturbance injection

    Bus assignments (ANDES idx, 1-based):
      1 = SMR Gen Bus (13.8 kV)
      2 = Main Substation (138 kV)
      3 = Grid Tie / Slack (138 kV)
      4 = Data Centre MV (34.5 kV)
      5 = ESS Bus (34.5 kV)
      6 = Cooling Plant (4.16 kV)
      7 = IT / Network (0.48 kV)
      8 = GPU Rack Bus (480 VAC)
      9 = Facility BOP (0.48 kV)

    Note: ANDES uses a single per-unit voltage base (110 kV for all buses
    in this simplified model), so voltage-level differences are absorbed
    into transformer impedances implicit in the line reactances.
    """
    if not _ANDES_OK:
        return None

    p = SMR_PARAMS[smr_key]
    T3 = p["T3_impr"] if design == "improved" else p["T3_orig"]
    kw = p["kw_impr"] if design == "improved" else p["kw_orig"]

    # Total generation = SMR dispatch = total load - ESS injection
    total_load_mw = load_gpu_mw + load_cool_mw + load_net_mw + load_bop_mw
    smr_dispatch_mw = max(0.0, total_load_mw - ess_slow_mw - ess_fast_mw)

    gen_pu       = smr_dispatch_mw  / BASE_MVA
    gpu_pu       = load_gpu_mw      / BASE_MVA
    cool_pu      = load_cool_mw     / BASE_MVA
    net_pu       = load_net_mw      / BASE_MVA
    bop_pu       = load_bop_mw      / BASE_MVA
    ess_slow_pu  = ess_slow_mw      / BASE_MVA
    ess_fast_pu  = ess_fast_mw      / BASE_MVA

    ss = andes.System(no_output=True)
    ss.config.mva = BASE_MVA

    # ── Buses (all Vn=110 kV for ANDES per-unit simplicity) ──────────────
    BUS_NAMES = {
        1: "SMR Gen Bus",       2: "Main Substation",  3: "Grid Tie",
        4: "DataCentre MV",     5: "ESS Bus",          6: "Cooling Plant",
        7: "IT Network",        8: "GPU DC Bus",        9: "Facility BOP",
    }
    for idx in range(1, 10):
        ss.add("Bus", dict(idx=idx, Vn=110.0, v0=1.0, a0=0.0,
                           name=BUS_NAMES[idx]))

    # ── Slack (Grid Tie, bus 3) ───────────────────────────────────────────
    ss.add("Slack", dict(
        idx="Slack_Grid", bus=3, Sn=BASE_MVA * 100,
        v0=1.0, a0=0.0, p0=0.0, q0=0.0,
        pmax=99999, pmin=-99999, qmax=99999, qmin=-99999,
    ))

    # ── SMR generator (bus 1) ─────────────────────────────────────────────
    ss.add("PV", dict(
        idx="PV_SMR", bus=1, Sn=BASE_MVA,
        p0=round(gen_pu, 5), q0=round(gen_pu * 0.08, 5),
        v0=1.0, pmax=1.0, pmin=0.02, qmax=0.6, qmin=-0.4,
    ))

    # ── GENCLS: classical swing-equation machine ──────────────────────────
    # M = 2H (ANDES convention); D = damping coefficient
    ss.add("GENCLS", dict(
        idx="GENCLS_SMR", bus=1, gen="PV_SMR",
        Sn=BASE_MVA, Vn=110.0, fn=FN,
        M=p["M"], D=2.0, ra=1e-4, xl=0.05, xd1=0.20, kw=kw,
    ))

    # ── TGOV1: steam / sodium governor ───────────────────────────────────
    # R  = droop (5%)
    # T1 = valve/actuator time constant
    # T2 = lead compensation
    # T3 = main steam chest / sodium loop thermal time constant
    # Dt = turbine damping
    ss.add("TGOV1", dict(
        idx="GOV_SMR", syn="GENCLS_SMR",
        R=p["R"], T1=p["T1"], T2=p["T2"], T3=T3,
        VMAX=1.10, VMIN=0.02, Dt=0.02,
    ))

    # ── BusFreq: frequency measurement on SMR bus ─────────────────────────
    ss.add("BusFreq", dict(idx="BF_SMR", bus=1, fn=FN))

    # ── Loads on individual buses ─────────────────────────────────────────
    # GPU bus (b8): DC load through rectifier → unity PF on AC side
    ss.add("PQ", dict(idx="PQ_GPU", bus=8, Vn=110.0, Sn=BASE_MVA,
                       p0=round(gpu_pu, 5), q0=0.0))

    # Cooling plant (b6): chiller motors, VFDs → PF≈0.90 → q/p≈0.484
    ss.add("PQ", dict(idx="PQ_Cool", bus=6, Vn=110.0, Sn=BASE_MVA,
                       p0=round(cool_pu, 5),
                       q0=round(cool_pu * 0.484, 5)))

    # IT / Network (b7): switch-mode PSUs → PF≈0.99 → q/p≈0.143
    ss.add("PQ", dict(idx="PQ_Net", bus=7, Vn=110.0, Sn=BASE_MVA,
                       p0=round(net_pu, 5),
                       q0=round(net_pu * 0.143, 5)))

    # Facility BOP (b9): mixed lighting/UPS → PF≈0.96 → q/p≈0.292
    ss.add("PQ", dict(idx="PQ_BOP", bus=9, Vn=110.0, Sn=BASE_MVA,
                       p0=round(bop_pu, 5),
                       q0=round(bop_pu * 0.292, 5)))

    # ── ESS shunts (steady-state injection, positive g = absorbing) ───────
    # Slow BESS on b5: generating → negative conductance in ANDES shunt
    if abs(ess_slow_pu) > 1e-4:
        ss.add("Shunt", dict(idx="Sh_ESS_Slow", bus=5, Sn=BASE_MVA,
                              Vn=110.0, g=-round(ess_slow_pu, 5), b=0.0))

    # Fast ESS on b8
    if abs(ess_fast_pu) > 1e-4:
        ss.add("Shunt", dict(idx="Sh_ESS_Fast", bus=8, Sn=BASE_MVA,
                              Vn=110.0, g=-round(ess_fast_pu, 5), b=0.0))

    # ── Disturbance shunts (all on GPU bus b8 unless noted) ──────────────
    for sh in extra_shunts or []:
        ss.add("Shunt", dict(idx=sh, bus=8, Sn=BASE_MVA, Vn=110.0,
                              g=0.0, b=0.0))

    # ── Lines (radial topology — impedances tuned for ANDES stability) ────
    #
    # Topology:   3(slack) ─ L_Grid ─ 2(substation) ─ L_SMR ─ 1(SMR gen)
    #                                       │
    #                                   L_MV
    #                                       │
    #                               4(DataCentre MV)
    #                    ┌──────┬──────┬──────┬──────┐
    #                L_ESS  L_Cool L_Net  L_GPU  L_BOP
    #                  │      │      │      │      │
    #                  5      6      7      8      9
    #
    LINES = [
        ("L_Grid",  3, 2,  0.001, 0.005),  # Grid Tie → Main Substation
        ("L_SMR",   1, 2,  0.002, 0.020),  # SMR Gen → Main Substation
        ("L_MV",    2, 4,  0.001, 0.008),  # Main Sub → DataCentre MV
        ("L_ESS",   4, 5,  0.001, 0.004),  # MV → ESS Bus
        ("L_Cool",  4, 6,  0.002, 0.010),  # MV → Cooling Plant
        ("L_Net",   4, 7,  0.003, 0.012),  # MV → IT Network
        ("L_GPU",   4, 8,  0.001, 0.006),  # MV → GPU DC Bus
        ("L_BOP",   4, 9,  0.004, 0.015),  # MV → Facility BOP
    ]
    for name, b1, b2, r, x in LINES:
        ss.add("Line", dict(idx=name, bus1=b1, bus2=b2,
                             Sn=BASE_MVA, fn=FN,
                             Vn1=110.0, Vn2=110.0, r=r, x=x))

    return ss


# ═════════════════════════════════════════════════════════════════════════════
#  TDS RUNNER
# ═════════════════════════════════════════════════════════════════════════════

def run_tds(ss, tf=60.0):
    """
    Setup, power-flow initialise, run TDS.

    Returns
    ───────
    t_arr   : np.ndarray  (N,)    time in seconds
    f_hz    : np.ndarray  (N,)    SMR bus frequency in Hz
    v_buses : np.ndarray  (N, 9)  per-unit voltages for all 9 buses
                                  columns ordered bus 1..9
    """
    ss.setup()
    ss.PFlow.run()
    ss.TDS.config.tf   = tf
    ss.TDS.config.h    = ANDES_DT
    ss.TDS.config.fixt = True
    ss.TDS.init()
    ss.TDS.run()

    # F2-c O-10 (fixed 7 Oct 2026): `TDS.get_timeseries` does not exist in
    # ANDES 1.10.1, so this runner raised AttributeError on every call and the
    # standalone `run_scenario` ANDES pass fell back to droop silently.  The
    # production pipeline never reached it (v13_full_pipeline replaces
    # andes_frequency_pass before import), so no stored run moves.  Read the
    # series the way andes_v13._get_state_data does.
    def _series(var):
        a = np.asarray(ss.dae.ts.get_data([var]))
        return a.reshape(-1, 1) if a.ndim == 1 else a

    t_arr = np.array(ss.dae.ts.t)
    f_hz  = _series(ss.GENCLS.omega)[:, 0].flatten() * FN

    v_raw = _series(ss.Bus.v)                          # shape (N, n_buses)
    n_buses = min(v_raw.shape[1], 9)
    v_buses = np.ones((len(t_arr), 9))
    v_buses[:, :n_buses] = v_raw[:, :n_buses]

    return t_arr, f_hz, v_buses


# ═════════════════════════════════════════════════════════════════════════════
#  METRICS EXTRACTOR
# ═════════════════════════════════════════════════════════════════════════════

def extract_metrics(t, f_hz, v_buses, t_dist=5.0):
    """
    Extract standard frequency and voltage metrics from TDS output.

    t_dist : seconds after which to search for nadir (avoids pre-event noise)

    Returns dict with:
      nadir_hz, nadir_t_s, f_min_hz, f_max_hz, rocof_hz_s, settle_time_s
      v_min_pu (worst bus, post-event), v_gpu_min_pu (bus 8, GPU DC)
      nerc_alert, ufls_s1, ufls_s2, gen_trip_risk
    """
    si = np.searchsorted(t, t_dist)
    si = min(si, len(f_hz) - 1)

    # Nadir: minimum frequency after t_dist
    post = f_hz[si:]
    if len(post) == 0:
        post = f_hz
        si = 0
    ni_rel = int(np.argmin(post))
    nadir   = float(post[ni_rel])
    nadir_t = float(t[si + ni_rel])

    f_min = float(f_hz.min())
    f_max = float(f_hz.max())

    if R_FREQ_BUSFREQ:
        # R-8: largest |f(t + 0.5 s) - f(t)| / 0.5 s after the event -- a fixed
        # time window, the same at every solver step (NERC/ENTSO-E practice).
        tt = np.asarray(t[si:], float); ff = np.asarray(f_hz[si:], float)
        if len(tt) > 2 and tt[-1] - tt[0] > ROCOF_WINDOW_S:
            f_shift = np.interp(tt + ROCOF_WINDOW_S, tt, ff)
            ok_ = tt + ROCOF_WINDOW_S <= tt[-1]
            rocof = float(np.abs(f_shift[ok_] - ff[ok_]).max() / ROCOF_WINDOW_S)
        else:
            rocof = 0.0
    else:
        # ROCOF: peak instantaneous from the first 30 TDS points after event
        rocof_end = min(si + 30, len(f_hz))
        if rocof_end > si + 1:
            df  = np.diff(f_hz[si:rocof_end])
            dt  = np.maximum(np.diff(t[si:rocof_end]), 1e-9)
            rocof = float(np.abs(df / dt).max())
        else:
            rocof = 0.0

    # Settling: first time frequency returns within 0.1 Hz of final steady state
    ss_f    = float(f_hz[-10:].mean())
    settled = np.where(np.abs(f_hz[si:] - ss_f) < 0.1)[0]
    settle_t = float(t[si + settled[0]] - t[si]) if len(settled) > 0 else float("inf")

    # Voltage: worst bus and GPU bus (index 7 = bus 8, 0-based)
    post_v = v_buses[si:, :]
    v_min  = float(post_v.min()) if post_v.size > 0 else 1.0
    v_gpu  = float(post_v[:, 7].min()) if post_v.shape[1] > 7 else 1.0

    return dict(
        nadir_hz      = round(nadir,   3),
        nadir_t_s     = round(nadir_t, 2),
        f_min_hz      = round(f_min,   3),
        f_max_hz      = round(f_max,   3),
        rocof_hz_s    = round(rocof,   4),
        settle_time_s = round(settle_t, 1),
        v_min_pu      = round(v_min,   4),
        v_gpu_min_pu  = round(v_gpu,   4),
        nerc_alert    = f_min < FREQ_NERC_ALERT,
        ufls_s1       = f_min < FREQ_UFLS_S1,
        ufls_s2       = f_min < FREQ_UFLS_S2,
        gen_trip_risk = f_min < FREQ_GEN_TRIP,
    )


# ═════════════════════════════════════════════════════════════════════════════
#  DISTURBANCE SEQUENCES  (one function per scenario type)
# ═════════════════════════════════════════════════════════════════════════════

def _apply_island(ss, t_island=5.0):
    """Open grid-tie line at t_island seconds."""
    ss.add("Toggle", dict(idx="T_Island", model="Line", dev="L_Grid",
                           t=t_island))


def _apply_gpu_oscillation(ss, gpu_pu, t_start=15.0):
    """GPU workload oscillation: +30% at t_start, -15% at t+50s, zero at t+80s."""
    ss.add("Alter", dict(idx="GPU_Up", model="Shunt", dev="Sh_Osc", src="g",
                          method="=", amount=round(gpu_pu * 0.30, 5), t=t_start))
    ss.add("Alter", dict(idx="GPU_Dn", model="Shunt", dev="Sh_Osc", src="g",
                          method="=", amount=round(-gpu_pu * 0.15, 5),
                          t=t_start + 50.0))
    ss.add("Alter", dict(idx="GPU_Z",  model="Shunt", dev="Sh_Osc", src="g",
                          method="=", amount=0.0, t=t_start + 80.0))


def _apply_scram(ss, gen_pu, smr_key, design, t0=10.0):
    """
    Apply SCRAM disturbance sequence.

    For Natrium v6 (improved design):
      - TES bridge activates immediately post-SCRAM (Fix 2)
      - TES decays over 45 s matching real thermal store discharge
      - BESS fast + slow response layered on top
      - GPU curtailment as automatic cluster response

    For NuScale / BWRX:
      - Operator load shed only (no TES)
      - BESS fast + slow (if improved design)
    """
    # SCRAM: increase load on shunt = reduce effective generation
    ss.add("Alter", dict(idx="A_Scram", model="Shunt", dev="Sh_Scram", src="g",
                          method="=", amount=round(gen_pu * 0.85, 5), t=t0))

    if design == "improved":
        p = SMR_PARAMS[smr_key]

        if p.get("has_tes"):
            # ── v6 Natrium: TES bridge (Fix 2) ───────────────────────────
            # TES dispatches at full burst immediately, then tapers
            ss.add("Alter", dict(idx="TES_Full", model="Shunt", dev="Sh_TES", src="g",
                                  method="=", amount=round(-155.0 / BASE_MVA, 5),
                                  t=t0 + 0.1))
            ss.add("Alter", dict(idx="TES_Half", model="Shunt", dev="Sh_TES", src="g",
                                  method="=", amount=round(-80.0 / BASE_MVA, 5),
                                  t=t0 + 5.0))
            ss.add("Alter", dict(idx="TES_Off",  model="Shunt", dev="Sh_TES", src="g",
                                  method="=", amount=0.0, t=t0 + 45.0))

        # ── BESS fast layer (SC + HD) ─────────────────────────────────────
        ss.add("Alter", dict(idx="BF_On",  model="Shunt", dev="Sh_BF", src="g",
                              method="=", amount=round(-120.0 / BASE_MVA, 5),
                              t=t0 + 0.2))
        ss.add("Alter", dict(idx="BF_Off", model="Shunt", dev="Sh_BF", src="g",
                              method="=", amount=0.0, t=t0 + 40.0))

        # ── BESS slow layer ───────────────────────────────────────────────
        ss.add("Alter", dict(idx="BS_On",  model="Shunt", dev="Sh_BS", src="g",
                              method="=", amount=round(-75.0 / BASE_MVA, 5),
                              t=t0 + 0.5))
        ss.add("Alter", dict(idx="BS_Off", model="Shunt", dev="Sh_BS", src="g",
                              method="=", amount=0.0, t=t0 + 40.0))

        # ── GPU curtailment (automatic cluster throttle) ──────────────────
        ss.add("Alter", dict(idx="GPU_Shed", model="Shunt", dev="Sh_GPU", src="g",
                              method="=", amount=round(-60.0 / BASE_MVA, 5),
                              t=t0 + 0.2))

    # Operator shed (replaces SCRAM shunt with zero after 2 s)
    ss.add("Alter", dict(idx="A_Shed", model="Shunt", dev="Sh_Scram", src="g",
                          method="=", amount=0.0, t=t0 + 2.0))


def _apply_reconnect(ss, t_recon=10.0):
    """Re-close grid-tie line after islanding."""
    ss.add("Toggle", dict(idx="T_Recon", model="Line", dev="L_Grid",
                           t=t_recon))


# ═════════════════════════════════════════════════════════════════════════════
#  SCENARIO RUNNERS  (S2 and S7 as standalone, all 3 SMRs)
# ═════════════════════════════════════════════════════════════════════════════

# Load snapshots matching smr_bess_sim_v13 multi-load decomposition
# These are pre-event steady-state operating points for each scenario
# ── Scenario loads ────────────────────────────────────────────────────────────
# WARNING: this is a SECOND COPY of the load model.  These dicts were derived
# from the constants at the top of smr_bess_sim_v13.py and then frozen as
# literals, so patching those constants does NOT reach here.  A1.8 (2026-09-03)
# found that they had silently gone 23 % out of date the moment A1.7 landed.
#
# The regression check `load_model_sync` recomputes these from the constants
# and FAILS on drift.  Do not edit one without the other.
#   cool = clip(gpu * COOLING_RATIO_BASE, COOLING_MIN_MW, 100)
#   net  = NETWORK_BASE_MW + gpu * NETWORK_GPU_FRAC
#   bop  = FACILITY_BOP_MW
# Derived 2026-09-03 from ratio 0.10, min 1.0, net 16.5 + 0.003*gpu, bop 0.3.
LOAD_S2 = dict(gpu_mw=100.0, cool_mw=10.00, net_mw=16.80, bop_mw=0.3)  # 127.1 MW
# DECISION A4-b (2026-09-07): raised 160 -> 211.4 GPU together with the S7
# scenario array, so S7 islands the FULL campus rather than 77 % of it.  At
# 193.3 MW only bwrx300 tripped UFLS S1; natrium and nuscale cleared it by
# 21 and 8 mHz, which is not a pass.  At 250 MW all three trip, restoring the
# v12 headline as a true statement about a real full-campus island.
#
# DECISION A1.9 (2026-10-14, Nathan) supersedes A4-b's GPU figure: the GPU tier
# is the 199.9 MW RACK COUNT (A1.2: 1,408 racks x 142 kW at the PDU), not the
# 211.4 MW that filled the 250 MW nameplate.  The full-campus island is
# therefore 199.9 x 1.103 + 16.8 = 237.29 MW.  Its UFLS outcomes are re-run,
# not carried over from the 250 MW island.  See Track A/A1_9_gpu_tier_rack_basis.md.
LOAD_S7 = dict(gpu_mw=199.9, cool_mw=19.99, net_mw=17.10, bop_mw=0.3)  # 237.29 MW (was 211.4 / 21.14 / 17.13 / 0.3 = 250.0)

# A1.8 finding: LOAD_S7's gpu_mw was chosen so the OLD constants summed to the
# 250 MW campus nameplate.  Under the corrected constants the same gpu leaves
# the island 23 % under-loaded, which makes S7 look easier than design intent.
# Restoring a full-campus island needs gpu = (250 - 16.8) / 1.103 = 211.4 MW.
# Raising it is a SCENARIO decision and belongs to A4, not to A1 - but note
# that at this load all three SMRs still trip UFLS S1, exactly as v12 found.
# Retained as an ALIAS after A4-b: LOAD_S7 now IS the design-intent case.
# Kept rather than deleted because a18_intent.py and the A1.8 record import it.
LOAD_S7_DESIGN_INTENT = dict(LOAD_S7)  # 237.29 MW since A1.9 - full campus island at the rack count


def run_s2_islanding(smr_key, design="improved",
                     load=None, ess_slow_mw=0.0, ess_fast_mw=0.0):
    """
    S2 — Grid Islanding.

    Sequence (ANDES time):
      t=5s   Grid-tie line opens (islanding)
      t=15s  GPU load oscillation +30% (inference workload burst)
      t=65s  GPU oscillation -15% (partial recovery)
      t=90s  GPU oscillation returns to baseline
    """
    if not _ANDES_OK:
        return None
    ld = load or LOAD_S2
    gpu_pu = ld["gpu_mw"] / BASE_MVA

    ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                    ld["bop_mw"], ess_slow_mw, ess_fast_mw, design,
                    extra_shunts=["Sh_Osc"])
    if ss is None:
        return None

    _apply_island(ss, t_island=5.0)
    _apply_gpu_oscillation(ss, gpu_pu, t_start=15.0)

    return run_tds(ss, tf=100.0)


def run_s7_scram(smr_key, design="improved",
                 load=None, ess_slow_mw=0.0, ess_fast_mw=0.0):
    """
    S7 — Partial SCRAM + Grid Reconnect.

    Sequence (ANDES time):
      t=5s   Grid-tie opens (island first, then SCRAM)
      t=10s  Partial SCRAM: lose 85% SMR generation
      t=10+  TES bridge (Natrium) / BESS response / GPU shed
      t=50s  Grid reconnect
    """
    if not _ANDES_OK:
        return None
    ld = load or LOAD_S7
    gen_pu = sum(ld.values()) / BASE_MVA
    p = SMR_PARAMS[smr_key]

    shunts = ["Sh_Scram"]
    if design == "improved":
        shunts += ["Sh_BF", "Sh_BS", "Sh_GPU"]
        if p.get("has_tes"):
            shunts.append("Sh_TES")

    ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                    ld["bop_mw"], ess_slow_mw, ess_fast_mw, design,
                    extra_shunts=shunts)
    if ss is None:
        return None

    _apply_island(ss, t_island=5.0)
    _apply_scram(ss, gen_pu, smr_key, design, t0=10.0)
    _apply_reconnect(ss, t_recon=50.0)

    return run_tds(ss, tf=70.0)


# ═════════════════════════════════════════════════════════════════════════════
#  EVENT DETECTION  (for andes_frequency_pass)
# ═════════════════════════════════════════════════════════════════════════════

def detect_events(scenario, res):
    """
    Scan a v6 scenario + result dict for critical frequency events.

    Returns list of event dicts sorted by time:
      {"type": str, "t_s": float, "t_min": float, "step_idx": int, ...}
    """
    events = []
    t_arr  = scenario["t"]

    def _add(etype, t_min, extra=None):
        t_s = t_min * 60.0
        idx = int(np.searchsorted(t_arr, t_s))
        ev  = {"type": etype, "t_s": t_s, "t_min": t_min, "step_idx": idx}
        if extra:
            ev.update(extra)
        events.append(ev)

    # 2026-09-27 (F6 arch fix): a permanently islanded architecture has no tie,
    # so there is no tie-OPENING and no RECONNECTION disturbance to model.  Both
    # events are suppressed.  `island_min` itself is left untouched -- the S7b
    # adequacy layer uses it to locate the reduced-ops window, and zeroing or
    # clearing it corrupted that too.  Arm A is unaffected: the flag is absent,
    # so this reduces to the original three lines.
    _arch_always_islanded = bool(scenario.get("arch_islanded_always", False))
    if scenario.get("scram_min")     is not None:
        _add("scram",     scenario["scram_min"])
    if scenario.get("island_min")    is not None and not _arch_always_islanded:
        _add("island",    scenario["island_min"])
    if scenario.get("reconnect_min") is not None and not _arch_always_islanded:
        _add("reconnect", scenario["reconnect_min"])
    if scenario.get("black_start"):
        _add("black_start", 0.0)

    # Large load steps (catch sudden GPU ramps, inrush, etc.)
    load = res.get("load", np.array([]))
    ls_events = []
    for i in range(1, len(load)):
        delta = abs(float(load[i]) - float(load[i - 1]))
        if delta >= LOAD_STEP_THRESHOLD_MW:
            t_s = float(t_arr[i])
            dup = any(abs(e["t_s"] - t_s) < EVENT_DEDUP_S
                      for e in events + ls_events)
            if not dup:
                ls_events.append({"type": "load_step", "t_s": t_s,
                                   "t_min": t_s / 60.0, "step_idx": i,
                                   "delta_mw": float(delta)})
    ls_events.sort(key=lambda e: e.get("delta_mw", 0), reverse=True)
    events.extend(ls_events[:LOAD_STEP_MAX_EVENTS])

    return sorted(events, key=lambda e: e["t_s"])


# ═════════════════════════════════════════════════════════════════════════════
#  PASS 2 FREQUENCY ENGINE  (called automatically by run_scenario)
# ═════════════════════════════════════════════════════════════════════════════

def _build_event_window(smr_key, gen_mw, gpu_mw, cool_mw, net_mw, bop_mw,
                         ess_slow_mw, ess_fast_mw, event_type, smr_key_design,
                         design):
    """
    Build a focused ANDES system for a single event window.
    Selects shunts and disturbances based on event type.
    """
    p = SMR_PARAMS[smr_key]
    gen_pu = gen_mw / BASE_MVA

    if event_type == "scram":
        shunts = ["Sh_Scram"]
        if design == "improved":
            shunts += ["Sh_BF", "Sh_BS", "Sh_GPU"]
            if p.get("has_tes"):
                shunts.append("Sh_TES")
        ss = build_9bus(smr_key, gpu_mw, cool_mw, net_mw, bop_mw,
                        ess_slow_mw, ess_fast_mw, design,
                        extra_shunts=shunts)
        if ss is None:
            return None, None
        _apply_island(ss, t_island=5.0)
        _apply_scram(ss, gen_pu, smr_key, design, t0=10.0)
        tf = EVENT_WINDOW_S

    elif event_type == "island":
        gpu_pu = gpu_mw / BASE_MVA
        ss = build_9bus(smr_key, gpu_mw, cool_mw, net_mw, bop_mw,
                        ess_slow_mw, ess_fast_mw, design,
                        extra_shunts=["Sh_Osc"])
        if ss is None:
            return None, None
        _apply_island(ss, t_island=5.0)
        _apply_gpu_oscillation(ss, gpu_pu, t_start=15.0)
        tf = EVENT_WINDOW_S

    elif event_type == "reconnect":
        ss = build_9bus(smr_key, gpu_mw, cool_mw, net_mw, bop_mw,
                        ess_slow_mw, ess_fast_mw, design)
        if ss is None:
            return None, None
        _apply_island(ss, t_island=5.0)
        _apply_reconnect(ss, t_recon=10.0)
        tf = EVENT_WINDOW_S

    elif event_type in ("load_step", "black_start"):
        ss = build_9bus(smr_key, gpu_mw, cool_mw, net_mw, bop_mw,
                        ess_slow_mw, ess_fast_mw, design)
        if ss is None:
            return None, None
        tf = EVENT_WINDOW_S

    else:
        return None, None

    return ss, tf


# ═════════════════════════════════════════════════════════════════════════════
#  v9.1: PARALLEL ANDES CONFIGURATION
# ═════════════════════════════════════════════════════════════════════════════

ANDES_PARALLEL = False     # set True via enable_parallel() or --parallel flag
ANDES_WORKERS  = None      # None = os.cpu_count(); set to int to override

def enable_parallel(workers=None):
    """Enable parallel ANDES TDS.  Call before run_scenario()."""
    global ANDES_PARALLEL, ANDES_WORKERS
    ANDES_PARALLEL = True
    ANDES_WORKERS = workers
    n = workers or os.cpu_count() or 4
    print(f"  andes_base_v13: parallel mode enabled — {n} workers")


def _solve_single_step(args):
    """
    Worker function for parallel ANDES TDS.

    Must be a module-level function (not a lambda or closure) so that
    multiprocessing can pickle it.  Each worker gets a fully independent
    andes.System() — no shared state between workers.

    args = (i, smr_key, design, gpu_mw, cool_mw, net_mw, bop_mw,
            ess_slow_mw, ess_fast_mw, event_type_or_none, is_islanded,
            gen_mw, load_mw, rated_mw)

    Returns (i, freq_hz, v_bus_row_9, nadir_hz, rocof_hz_s, success)
    """
    import warnings
    import logging
    warnings.filterwarnings("ignore")
    logging.disable(logging.CRITICAL)

    (i, smr_key, design, gpu_mw, cool_mw, net_mw, bop_mw,
     ess_slow_mw, ess_fast_mw, event_type, is_islanded,
     gen_mw, load_mw, rated_mw) = args

    try:
        if event_type is not None:
            gen_pu = gen_mw / BASE_MVA
            ss, tf = _build_event_window(
                smr_key, gen_mw, gpu_mw, cool_mw, net_mw, bop_mw,
                ess_slow_mw, ess_fast_mw, event_type, smr_key, design
            )
            if ss is None:
                raise RuntimeError(f"Failed to build event window: {event_type}")
        else:
            ss = build_9bus(smr_key, gpu_mw, cool_mw, net_mw, bop_mw,
                            ess_slow_mw, ess_fast_mw, design)
            if ss is None:
                raise RuntimeError("Failed to build ANDES system")

            if is_islanded:
                _apply_island(ss, t_island=2.0)
                tf = 30.0
            else:
                tf = 15.0

        t_andes, f_andes, v_andes = run_tds(ss, tf=tf)

        f_step = float(f_andes.min())
        v_row  = v_andes.min(axis=0)   # (9,)
        t_dist = 2.0 if event_type else 0.5
        m      = extract_metrics(t_andes, f_andes, v_andes, t_dist=t_dist)

        return (i, f_step, v_row, m["nadir_hz"], m["rocof_hz_s"], True)

    except Exception:
        # Droop fallback for this step
        deficit_pu = (load_mw - gen_mw) / max(rated_mw, 1.0)
        deficit_pu = float(np.clip(deficit_pu, -0.03, 1.5))
        f_fb = float(np.clip(FN - 0.05 * FN * deficit_pu, 57.0, FN + 0.3))
        return (i, f_fb, np.ones(9), FN, 0.0, False)


def andes_frequency_pass(res, scenario, smr, design="improved"):
    """
    Pass 2: FULL ANDES frequency coverage — every timestep gets a TDS run.

    v9.1: supports parallel execution via multiprocessing.Pool when
    ANDES_PARALLEL is True.  Each timestep is solved in an independent
    worker process with its own andes.System() — no shared state.
    Falls back to sequential mode when ANDES_PARALLEL is False.

    v9 (inherited from v7): eliminates the droop fallback entirely.  Instead of running
    ANDES only at detected event windows and filling the rest with algebraic
    droop, this version runs a short ANDES TDS window at every 60s dispatch
    step.  Each window uses the actual operating point (gen, load, ESS) from
    Pass 1, builds a fresh 9-bus ANDES system, and solves the real swing
    equation.

    For timesteps near critical events (SCRAM, islanding, reconnect, large
    load steps), the TDS window includes the appropriate disturbance shunts
    so the nadir/ROCOF captured is physically correct.

    For non-event timesteps, ANDES still solves the DAE — the frequency
    will be very close to 60 Hz (as expected), but it's computed from the
    swing equation rather than an approximation.

    This is slower (~5-10x more TDS calls) but produces a physically
    correct frequency trace at every point.  Correctness > speed.

    Writes:
      res["freq_hz"]          overwritten at every step with ANDES result
      res["andes_validated"]  True if any TDS succeeded
      res["andes_events"]     list of detected events (still useful for plots)
      res["andes_nadir_hz"]   worst nadir across all windows
      res["andes_nadir_rocof"] worst ROCOF for scoring
      res["v_buses"]          (n_steps, 9) voltage array from ANDES
    """
    n     = len(res["freq_hz"])
    t_arr = scenario["t"]
    dt_s  = float(t_arr[1] - t_arr[0]) if n > 1 else DT_S

    smr_key = _smr_key(smr)
    p       = SMR_PARAMS[smr_key]

    # Initialise per-bus voltage array
    if "v_buses" not in res:
        res["v_buses"] = np.ones((n, 9))

    if not _ANDES_OK:
        # Fallback: if ANDES truly not installed, use clamped droop
        def _droop(gen_mw, load_mw):
            deficit_pu = (load_mw - gen_mw) / max(smr.rated_mw, 1.0)
            deficit_pu = float(np.clip(deficit_pu, -0.03, 1.5))
            return float(np.clip(FN - 0.05 * FN * deficit_pu, 57.0, FN + 0.3))
        for i in range(n):
            res["freq_hz"][i] = _droop(
                float(res["smr_mw"][i]), float(res["load"][i]))
        res.update({"andes_validated": False, "andes_events": [],
                    "andes_nadir_hz": None, "andes_nadir_rocof": None})
        return res

    # Detect events for disturbance injection (same as v6)
    events = detect_events(scenario, res)
    res["andes_events"] = events

    # Build event lookup: for each timestep, what events fall near it?
    # An event "covers" a step if the event time is within [step_t - 10s, step_t + TDS_window]
    TDS_WINDOW_S = 90.0   # length of each ANDES TDS run
    ANDES_PRE_S  = 10.0   # ANDES starts 10s before the focus point

    scram_min     = scenario.get("scram_min")
    island_min    = scenario.get("island_min")
    reconnect_min = scenario.get("reconnect_min")

    rated_mw = getattr(smr, "rated_mw", 300.0)

    # ── Pre-compute per-step arguments (shared by both paths) ────────────
    step_args = []
    for i in range(n):
        step_t_s   = float(t_arr[i])
        step_t_min = step_t_s / 60.0

        gen_mw  = float(res["smr_mw"][i])
        load_mw = float(res["load"][i])
        gpu_mw  = float(res.get("gpu_mw",  np.full(n, load_mw * 0.60))[i])
        cool_mw = float(res.get("cool_mw", np.full(n, load_mw * 0.25))[i])
        net_mw  = float(res.get("net_mw",  np.full(n, load_mw * 0.08))[i])
        bop_mw  = float(res.get("bop_mw",  np.full(n, 6.0))[i])

        ess_names   = list(res.get("ess_power", {}).keys())
        ess_slow_mw = sum(float(res["ess_power"][k][i]) for k in ess_names)
        ess_fast_mw = (float(res["sc_mw_slow"][i]) +
                       float(res["fw_mw_slow"][i])) if "sc_mw_slow" in res else 0.0

        # 2026-09-27 (F6 arch fix): see smr_bess_sim_v13 -- state flag, not a
        # forced island_min.  An architecture that is islanded from the start
        # has no tie-opening instant, so there is no event to place.
        is_islanded = (scenario.get("arch_islanded_always", False)
                       or (island_min is not None and step_t_min >= island_min
                           and (reconnect_min is None or step_t_min < reconnect_min)))

        # Find event in this step's window
        event_type = None
        for ev in events:
            if step_t_s <= ev["t_s"] < step_t_s + dt_s:
                event_type = ev["type"]
                break

        step_args.append((
            i, smr_key, design, gpu_mw, cool_mw, net_mw, bop_mw,
            ess_slow_mw, ess_fast_mw, event_type, is_islanded,
            gen_mw, load_mw, rated_mw
        ))

    # ══════════════════════════════════════════════════════════════════════
    #  v9.1: PARALLEL PATH — multiprocessing.Pool
    # ══════════════════════════════════════════════════════════════════════
    if ANDES_PARALLEL and n > 1:
        import multiprocessing as mp

        n_workers = ANDES_WORKERS or min(mp.cpu_count() or 4, n)
        print(f"    andes_base_v13: PARALLEL — {n} steps across {n_workers} workers ...")

        # Use 'spawn' context to guarantee fresh interpreter per worker.
        # This avoids any ANDES global-state leakage between workers.
        ctx = mp.get_context("spawn")
        with ctx.Pool(processes=n_workers) as pool:
            results = pool.map(_solve_single_step, step_args)

        # Collect results
        andes_nadir = FN
        andes_rocof = 0.0
        n_success   = 0
        n_fail      = 0

        for (i, f_step, v_row, nadir_hz, rocof_hz_s, success) in results:
            res["freq_hz"][i]  = f_step
            res["v_buses"][i]  = v_row
            if success:
                n_success += 1
                andes_nadir = min(andes_nadir, nadir_hz)
                andes_rocof = max(andes_rocof, rocof_hz_s)
            else:
                n_fail += 1

        andes_ran = n_success > 0

    # ══════════════════════════════════════════════════════════════════════
    #  SEQUENTIAL PATH — original v9 loop (default)
    # ══════════════════════════════════════════════════════════════════════
    else:
        andes_nadir = FN
        andes_rocof = 0.0
        andes_ran   = False
        n_success   = 0
        n_fail      = 0

        for args in step_args:
            (i, f_step, v_row, nadir_hz, rocof_hz_s, success) = \
                _solve_single_step(args)

            res["freq_hz"][i] = f_step
            res["v_buses"][i] = v_row

            if success:
                andes_ran = True
                n_success += 1
                andes_nadir = min(andes_nadir, nadir_hz)
                andes_rocof = max(andes_rocof, rocof_hz_s)
            else:
                n_fail += 1
                if n_fail <= 3:
                    step_t_min = float(t_arr[i]) / 60.0
                    print(f"    andes_base_v13: step {i} ({step_t_min:.1f} min) "
                          f"TDS failed (droop fallback)")

        if n_fail > 3:
            print(f"    andes_base_v13: ... {n_fail} total TDS failures "
                  f"(showing first 3 only)")

    # ── Common finish ────────────────────────────────────────────────────
    res["andes_validated"]   = andes_ran
    res["andes_nadir_hz"]    = round(andes_nadir, 3) if andes_ran else None
    res["andes_nadir_rocof"] = round(andes_rocof, 4) if andes_ran else None
    res["andes_n_tds_ok"]    = n_success
    res["andes_n_tds_fail"]  = n_fail

    mode_str = f"PARALLEL {ANDES_WORKERS or 'auto'}" if ANDES_PARALLEL else "sequential"
    if n_success > 0:
        print(f"    andes_base_v13: {n_success}/{n} steps validated "
              f"({n_fail} fallback) [{mode_str}] "
              f"nadir={andes_nadir:.3f} Hz  ROCOF={andes_rocof:.4f} Hz/s")

    return res


# ═════════════════════════════════════════════════════════════════════════════
#  POST-HOC VALIDATOR  (compare v6 dispatch trace against fresh ANDES run)
# ═════════════════════════════════════════════════════════════════════════════

def validate_against_v6(v6_result, scenario, smr,
                         output_dir=None, design="improved"):
    """
    Run ANDES standalone for the scenario's critical event and compare
    against v6's stored freq_hz trace.

    Useful for:
      - sanity-checking after code changes
      - droop-fallback mode accuracy assessment
      - post-batch deep-dive on interesting combos

    Returns comparison dict.  Saves overlay plot if output_dir is given.
    """
    if not _ANDES_OK:
        return {"error": "ANDES not installed"}

    smr_key    = _smr_key(smr)
    sc_name    = scenario.get("short_name", "unknown")
    is_scram   = scenario.get("scram_min")  is not None
    is_island  = scenario.get("island_min") is not None

    if not (is_scram or is_island):
        return {"error": f"No SCRAM or island event in {sc_name} — nothing to validate"}

    # Choose the right runner
    if is_scram:
        result = run_s7_scram(smr_key, design=design)
        t_dist = 10.0
    else:
        result = run_s2_islanding(smr_key, design=design)
        t_dist = 5.0

    if result is None:
        return {"error": "ANDES TDS run failed"}

    t_a, f_a, v_a = result
    m = extract_metrics(t_a, f_a, v_a, t_dist=t_dist)

    v6_freq = v6_result["freq_hz"]
    v6_fmin = round(float(v6_freq.min()), 3)
    v6_fmax = round(float(v6_freq.max()), 3)

    comparison = {
        "scenario":       sc_name,
        "smr":            smr_key,
        "design":         design,
        "andes_nadir_hz": m["nadir_hz"],
        "andes_f_min":    m["f_min_hz"],
        "andes_f_max":    m["f_max_hz"],
        "andes_rocof":    m["rocof_hz_s"],
        "andes_settle_s": m["settle_time_s"],
        "andes_v_min_pu": m["v_min_pu"],
        "andes_v_gpu_pu": m["v_gpu_min_pu"],
        "andes_nerc":     m["nerc_alert"],
        "andes_ufls_s1":  m["ufls_s1"],
        "v6_f_min":       v6_fmin,
        "v6_f_max":       v6_fmax,
        "delta_nadir_hz": round(m["nadir_hz"] - v6_fmin, 3),
        # Raw traces for plotting
        "t_andes":        t_a,
        "f_andes":        f_a,
        "v_gpu_andes":    v_a[:, 7] if v_a.shape[1] > 7 else v_a[:, -1],
    }

    print(f"  [{sc_name} | {smr_key} | {design}]  "
          f"ANDES nadir={m['nadir_hz']:.3f} Hz  "
          f"v6 f_min={v6_fmin:.3f} Hz  "
          f"delta={comparison['delta_nadir_hz']:+.3f} Hz  "
          f"ROCOF={m['rocof_hz_s']:.3f} Hz/s  "
          f"NERC={'Y' if m['nerc_alert'] else 'n'}  "
          f"UFLS={'Y' if m['ufls_s1'] else 'n'}")

    if output_dir:
        _plot_validation(comparison, v6_result, output_dir)

    return comparison


# ═════════════════════════════════════════════════════════════════════════════
#  DESIGN STUDY  (standalone — replaces andes_workshop_v3)
# ═════════════════════════════════════════════════════════════════════════════

def run_design_study(output_dir=None):
    """
    Run all 3 SMRs × S2 + S7 × original / improved design.
    Produces per-scenario comparison plots and a summary CSV.

    This is the equivalent of andes_workshop_v3.main() but now covers
    all three SMRs, not just Natrium, and uses the v6 parameters.
    """
    if not _ANDES_OK:
        print("  ANDES not installed — design study skipped.")
        return []

    out = output_dir or OUTPUT
    all_rows = []

    STUDY = [
        ("S2", run_s2_islanding, 5.0),
        ("S7", run_s7_scram,     5.0),
    ]

    print()
    print("=" * 90)
    print("  andes_base_v13 Design Study — All 3 SMRs × S2 + S7 × Original / Improved")
    print("  9-bus topology  |  Full per-bus load decomposition  |  v6 parameters")
    print("=" * 90)

    for sc_name, runner, t_dist in STUDY:
        print(f"\n  {'─' * 4}  {sc_name}  {'─' * 78}")
        sc_runs = {}   # (smr_key, design) → (t, f, v)

        for smr_key in ("nuscale", "bwrx300", "natrium"):
            p = SMR_PARAMS[smr_key]
            for design in ("original", "improved"):
                tag = f"{p['label'][:38]:<38}  {design}"
                print(f"  {tag} ... ", end="", flush=True)
                try:
                    result = runner(smr_key, design=design)
                    if result is None:
                        print("SKIP (ANDES build failed)")
                        continue
                    t, f, v = result
                    m = extract_metrics(t, f, v, t_dist=t_dist)
                    sc_runs[(smr_key, design)] = (t, f, v)

                    flag_nerc = "NERC!" if m["nerc_alert"] else ""
                    flag_ufls = "UFLS!" if m["ufls_s1"]    else ""
                    print(f"nadir={m['nadir_hz']:.3f}Hz  "
                          f"ROCOF={m['rocof_hz_s']:.3f}Hz/s  "
                          f"settle={m['settle_time_s']:.1f}s  "
                          f"v_gpu={m['v_gpu_min_pu']:.3f}pu  "
                          f"{flag_nerc}{flag_ufls}")

                    all_rows.append({
                        "scenario":       sc_name,
                        "smr":            smr_key,
                        "smr_label":      p["label"],
                        "design":         design,
                        "nadir_hz":       m["nadir_hz"],
                        "nadir_t_s":      m["nadir_t_s"],
                        "f_min_hz":       m["f_min_hz"],
                        "f_max_hz":       m["f_max_hz"],
                        "rocof_hz_s":     m["rocof_hz_s"],
                        "settle_time_s":  m["settle_time_s"],
                        "v_min_pu":       m["v_min_pu"],
                        "v_gpu_min_pu":   m["v_gpu_min_pu"],
                        "nerc_alert":     int(m["nerc_alert"]),
                        "ufls_s1":        int(m["ufls_s1"]),
                        "ufls_s2":        int(m["ufls_s2"]),
                        "gen_trip_risk":  int(m["gen_trip_risk"]),
                    })

                except Exception as e:
                    import traceback
                    print(f"ERROR — {e}")
                    traceback.print_exc()

        if sc_runs:
            _plot_design_study(sc_runs, sc_name, out)

    # ── Summary CSV ───────────────────────────────────────────────────────
    if all_rows:
        df = pd.DataFrame(all_rows)
        csv_path = os.path.join(out, "andes_base_v13_design_summary.csv")
        df.to_csv(csv_path, index=False)
        print(f"\n  Saved → andes_base_v13_design_summary.csv")

    # ── Console summary ───────────────────────────────────────────────────
    if all_rows:
        df = pd.DataFrame(all_rows)
        print()
        print("=" * 100)
        print("  Nadir improvements: Improved vs Original (averaged across combos)")
        print("=" * 100)
        for sc in ["S2", "S7"]:
            sub = df[df["scenario"] == sc]
            for smr_key in ("nuscale", "bwrx300", "natrium"):
                sm = sub[sub["smr"] == smr_key]
                if sm.empty:
                    continue
                orig = sm[sm["design"] == "original"]["nadir_hz"]
                impr = sm[sm["design"] == "improved"]["nadir_hz"]
                if orig.empty or impr.empty:
                    continue
                delta = float(impr.mean() - orig.mean())
                label = SMR_PARAMS[smr_key]["label"].split("[")[0].strip()[:30]
                print(f"  {sc}  {label:<30}  "
                      f"{float(orig.mean()):.3f} Hz → {float(impr.mean()):.3f} Hz  "
                      f"({delta:+.3f} Hz)")

    print()
    print("  Output files:")
    for sc in ["S2", "S7"]:
        print(f"    {out}/andes_base_v13_{sc}_design_study.png")
    print(f"    {out}/andes_base_v13_design_summary.csv")
    print()

    return all_rows


# ═════════════════════════════════════════════════════════════════════════════
#  PLOTTING
# ═════════════════════════════════════════════════════════════════════════════

SMR_COLORS = {
    "nuscale":  "#00cfff",
    "bwrx300":  "#00ff99",
    "natrium":  "#ff4488",
}
SMR_SHORT = {
    "nuscale":  "NuScale",
    "bwrx300":  "BWRX-300",
    "natrium":  "Natrium v6",
}


def _plot_design_study(runs, sc_name, out):
    """
    Comparison plot for design study: freq + GPU bus voltage.
    runs = {(smr_key, design): (t, f, v_buses)}
    """
    fig, axes = plt.subplots(3, 1, figsize=(13, 10), facecolor=BG)
    ax_f, ax_v, ax_rocof = axes
    for ax in axes:
        ax.set_facecolor(AX)
        ax.grid(True, alpha=0.35)

    # ── Frequency traces ─────────────────────────────────────────────────
    for (smr_key, design), (t, f, v) in runs.items():
        col = SMR_COLORS.get(smr_key, "#ffffff")
        ls  = "-" if design == "improved" else "--"
        lw  = 2.0 if design == "improved" else 1.2
        lbl = f"{SMR_SHORT[smr_key]} {'Improved' if design=='improved' else 'Original'}"
        ax_f.plot(t, f, color=col, linestyle=ls, linewidth=lw, label=lbl)
        if design == "improved":
            ni = int(np.argmin(f))
            ax_f.scatter(t[ni], f[ni], color=col, s=60, zorder=5, marker="v")
            ax_f.annotate(f" {f[ni]:.3f} Hz",
                          xy=(t[ni], f[ni]), color=col, fontsize=7,
                          xytext=(4, -10), textcoords="offset points")

    for hz, col, ls, al, lbl in FREQ_THRESHOLDS:
        ax_f.axhline(hz, color=col, linestyle=ls, linewidth=0.8, alpha=al,
                     label=lbl)
    ax_f.axhspan(FREQ_GEN_TRIP, FREQ_UFLS_S1, color="#ff0000", alpha=0.04)

    all_f = np.concatenate([v[1] for v in runs.values()])
    ax_f.set_ylim(min(all_f.min() - 0.5, 56.0), max(all_f.max() + 0.5, 61.5))
    ax_f.set_ylabel("Frequency (Hz)")
    ax_f.set_title(
        f"{'S2 — Grid Islanding' if sc_name=='S2' else 'S7 — Partial SCRAM + Reconnect'}"
        f"  |  9-bus  |  All 3 SMRs  |  Dashed=Original  Solid=Improved (v6)",
        color=TC, pad=6
    )
    ax_f.legend(loc="lower right", fontsize=7, ncol=2)

    # ── GPU bus voltage (bus 8 = column 7) ───────────────────────────────
    for (smr_key, design), (t, f, v) in runs.items():
        col = SMR_COLORS.get(smr_key, "#ffffff")
        ls  = "-" if design == "improved" else "--"
        lw  = 1.8 if design == "improved" else 1.0
        v_gpu = v[:, 7] if v.shape[1] > 7 else v[:, -1]
        ax_v.plot(t, v_gpu, color=col, linestyle=ls, linewidth=lw)

    for thresh, col, ls in [(1.05, "#ffaa44", "--"), (V_LOW_PU, "#ff6644", "--"),
                             (V_TRIP_PU, "#ff0000", ":")]:
        ax_v.axhline(thresh, color=col, linestyle=ls, linewidth=0.8, alpha=0.8)

    all_v = np.concatenate([v[2][:, 7] if v[2].shape[1]>7 else v[2][:,-1]
                             for v in runs.values()])
    ax_v.set_ylim(min(all_v.min() - 0.02, 0.85), max(all_v.max() + 0.02, 1.10))
    ax_v.set_ylabel("GPU Bus Voltage (pu)")

    # ── ROCOF trace ───────────────────────────────────────────────────────
    for (smr_key, design), (t, f, v) in runs.items():
        if design != "improved":
            continue
        col = SMR_COLORS.get(smr_key, "#ffffff")
        if len(f) > 1:
            roc = np.abs(np.diff(f) / np.maximum(np.diff(t), 1e-9))
            ax_rocof.plot(t[1:], roc, color=col, linewidth=1.5,
                          label=SMR_SHORT[smr_key])

    ax_rocof.axhline(0.5, color="#ffaa44", linestyle="--", linewidth=0.8,
                     alpha=0.8, label="0.5 Hz/s (IEEE 1547)")
    ax_rocof.axhline(2.0, color="#ff3333", linestyle=":",  linewidth=0.8,
                     alpha=0.9, label="2.0 Hz/s (NERC)")
    ax_rocof.set_ylabel("ROCOF (Hz/s)")
    ax_rocof.set_xlabel("Time (seconds)")
    ax_rocof.set_ylim(0, max(2.5, ax_rocof.get_ylim()[1]))
    ax_rocof.legend(loc="upper right", fontsize=7)

    for ax in axes:
        ax.tick_params(colors=TC)

    fig.tight_layout(pad=1.5)
    path = os.path.join(out, f"andes_base_v13_{sc_name}_design_study.png")
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print(f"    Saved → andes_base_v13_{sc_name}_design_study.png")


def _plot_validation(comp, v6_res, output_dir):
    """Overlay plot: ANDES TDS vs v6 stored frequency trace."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), facecolor=BG)
    fig.subplots_adjust(hspace=0.12)
    ax1.set_facecolor(AX); ax2.set_facecolor(AX)

    ax1.plot(comp["t_andes"], comp["f_andes"],
             color="#00cfff", lw=2.0, label=f"ANDES TDS ({comp['design']})")
    v6_t = v6_res["time_min"] * 60.0
    ax1.plot(v6_t, v6_res["freq_hz"],
             color="#ff4488", lw=1.5, ls="--", label="v6 droop/ANDES freq")

    for hz, col, ls, al, lbl in FREQ_THRESHOLDS:
        ax1.axhline(hz, color=col, linestyle=ls, linewidth=0.7, alpha=al)

    ax1.set_ylabel("Frequency (Hz)")
    ax1.set_title(
        f"{comp['scenario']} | {SMR_SHORT.get(comp['smr'], comp['smr'])} | "
        f"{comp['design']}  —  ANDES vs v6",
        color=TC, fontsize=11
    )
    ax1.legend(fontsize=8)
    ax1.grid(True, alpha=0.3)
    ax1.tick_params(colors=TC)

    ax2.plot(comp["t_andes"], comp["v_gpu_andes"],
             color="#00ff99", lw=1.5, label="GPU bus voltage (ANDES)")
    ax2.axhline(V_LOW_PU,  color="#ffaa44", ls="--", lw=0.7, alpha=0.7)
    ax2.axhline(V_TRIP_PU, color="#ff0000", ls=":",  lw=0.8, alpha=0.9)
    ax2.set_ylabel("GPU Bus Voltage (pu)")
    ax2.set_xlabel("Time (seconds)")
    ax2.legend(fontsize=8)
    ax2.grid(True, alpha=0.3)
    ax2.tick_params(colors=TC)

    path = os.path.join(output_dir,
                        f"andes_base_v13_validation_{comp['scenario']}_{comp['smr']}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print(f"    Saved → {os.path.basename(path)}")


# ═════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═════════════════════════════════════════════════════════════════════════════

def main():
    run_design_study(output_dir=OUTPUT)


if __name__ == "__main__":
    main()
