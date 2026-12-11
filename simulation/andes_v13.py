#!/usr/bin/env python3
"""
andes_v13.py
============
Physics-corrected rebuild of andes_v11_reference, implementing the five fixes from
the v11 physics review (v11_physics_review.md):

  FIX 1 — SCRAM caps TGOV1.VMAX.
    v11 only lowered wref0, which leaves the governor in service: when the
    island settles below 60 Hz, the frequency error re-dispatches the
    "scrammed" reactor (verified: ~190 MW output from a unit supposedly at
    30% stored-steam power).  v12 Alters VMAX down to the decay/stored-steam
    fraction at SCRAM time, so mechanical power is physically capped no
    matter what frequency does.  wref0 is still lowered to drive the
    governor through its natural T1/T3 lag.

  FIX 2 — BESS and TES move from ESD1 to REGCA1 + REECA1 + REPCA1.
    ANDES's ESD1/PVD1 `ddn` is WECC down-regulation: it only curtails on
    OVER-frequency (Fdev = fn - fHz sits inside the deadband [fdbd, 999]
    for any under-frequency event), and with pref0 = 0 the [0, pmx] output
    limiter blocks everything else.  Verified by null test: ddn=50 vs ddn=0
    changed the S7 nadir by 0.0015 Hz; ESD1 peak output was 6.7 MW from a
    380 MW fleet.  The WECC renewable plant stack has true bidirectional
    primary frequency response in REPCA1 (Dup = under-frequency support,
    Ddn = over-frequency curtailment).  Each storage device gets its own
    plant bus + tie line so REPCA1's Pline closed loop measures exactly the
    device output (standard plant-controller wiring).
    The TES carries a 3 s power-order lag (Tpord) and a ramp limit to
    represent the salt-loop / steam path instead of ESD1's 20 ms inverter.
    NOTE: REGC stack has no SOC state.  Energy throughput over the 70-100 s
    windows here is < 2% of any device's MWh rating (checked in
    validate_v12), so SOC tracking is not binding at this horizon.  For
    long-horizon studies, re-add an energy bookkeeping layer.

  FIX 3 — Machine MVA bases corrected.
    v11 set GENROU Sn = 500 MVA (system base) while using machine-base
    H and R values, overstating inertia and governor stiffness by
    500/Sn_machine = 1.45-1.6x and letting the turbine deliver up to
    550 MW.  v12 sets Sn = rated_mw / 0.9 (0.9 pf) per machine, and caps
    TGOV1 VMAX at the electrical rating (rated_mw / Sn = 0.9 pu).

  FIX 4 — TDS convergence checks.
    run_tds now checks ANDES's exit code and sanity-checks the voltage
    trace (no bus below 0.5 pu absent a fault).  Failed runs raise
    TDSFailed instead of returning corrupt arrays (the v11 batch carried
    8 rows of v_min = 0.0 into the dashboard as real results).

  FIX 5 — batch runner re-runs the (slow x fast) sizing sweep on the
    corrected physics (run via run_v13_batch.py).

  Honest note on `kw`: ANDES GENROU *accepts* a kw parameter (inherited
  from GENBase) but it appears in no equation — it is a vestigial
  placeholder.  v10/v11's Natrium "synthetic inertia" (kw=0.3) therefore
  never did anything.  v12 drops it; fast frequency support from Natrium's
  TES is now carried by the (real) REPCA1 droop on the TES device.

Imports SMR catalogue / loads / metrics / disturbance helpers from
andes_base_v13 unchanged.
"""

import numpy as np
import campus_scale as _cs   # Track G, G1
import os as _os_fp
_PER_HALL_LINES = ("L_Cool", "L_Net", "L_GPU", "L_BOP")
import sys
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
# 2026-09-23: dropped the archived "../version 10" fallback.
for _p in (_HERE,):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import andes_base_v13 as v10
from andes_base_v13 import (
    BASE_MVA, FN, ANDES_DT,
    SMR_PARAMS, _smr_key, _ANDES_OK,
    extract_metrics, detect_events,
    R_NATRIUM_TANK_FED, R_TRIP_LIKE_FOR_LIKE, R_REACTOR_HEADROOM, R_NO_PFR,
    R_FREQ_BUSFREQ, NUSCALE_MODULE_MWE, NUSCALE_N_MODULES,
    FAST_VALVE_BAND_FRAC, REACTOR_RAMP_PCT_MIN, HEADROOM_STEP_S,
)

# R-12 (Track R): ONE load reactive-power table, read by BOTH layers.  The two
# layers carried different literals (network Q/P 0.143 here, 0.10 in pandapower)
# and the GPU bus ran at unity power factor in both.  Active-PFC power supplies
# at load run at PF ~0.995 (Q/P ~0.10) [ASSUMED, band 0.10-0.14].
R_QP_UNIFIED = os.environ.get("R_QP_UNIFIED", "1") != "0"
LOAD_QP = dict(gpu=(0.10 if R_QP_UNIFIED else 0.0), cool=0.484, net=0.143, bop=0.292)

# R-2: the reactor's synchronous machines on bus 1.  One machine for BWRX-300
# and Natrium; NuScale under R-2 is the three-module remainder plus the module
# that trips.  Each entry: (suffix, share of the plant rating).
def reactor_machines(smr_key):
    if R_TRIP_LIKE_FOR_LIKE and smr_key == "nuscale":
        f1 = NUSCALE_MODULE_MWE / float(SMR_PARAMS["nuscale"]["rated_mw"])
        return [("SMR", 1.0 - f1), ("M4", f1)]
    return [("SMR", 1.0)]

if _ANDES_OK:
    import andes


# ═════════════════════════════════════════════════════════════════════════════
#  PARAMETERS
# ═════════════════════════════════════════════════════════════════════════════

MACHINE_PF = 0.90      # nameplate power factor: Sn_machine = rated_mw / 0.9


def machine_sn(p):
    """Machine MVA base from catalogue entry (FIX 3)."""
    return p["rated_mw"] / MACHINE_PF


# GENROU electrical parameters (Kundur Table 4.2) — unchanged from v11,
# but now interpreted on the *correct* machine base because Sn is right.
GENROU_DEFAULTS = dict(
    ra=0.003, xl=0.16,
    xd=1.81, xq=1.76, xd1=0.30, xq1=0.65, xd2=0.23, xq2=0.25,
    Td10=8.0, Tq10=1.0, Td20=0.03, Tq20=0.07,
    S10=0.10, S12=0.40,
)

SEXS_DEFAULTS = dict(K=50.0, TATB=0.08, TB=5.0, TE=0.1, EMAX=5.0, EMIN=-5.0)

# Storage sizing (same nameplates as v11's recommended config; the sweep
# in run_v13_batch.py varies these)
FAST_BESS_RATED_MW  = 75.0
FAST_BESS_RATED_MWH = 7.5    # the two *_MWH values are set per run by the pipeline
SLOW_BESS_RATED_MW  = 150.0
SLOW_BESS_RATED_MWH = 150.0  # but no physics here reads them (ANDES storage is MW-only)
TES_RATED_MW        = 155.0
# L-4 (code audit, 16 Oct 2026): TES_RATED_MWH = 1000.0 was deleted.  Nothing
# read it, and it contradicted the sourced Natrium TES energy, 852.5 MWh
# (smr_bess_sim_v13), which is where TES energy is modelled.

# REPCA1 frequency droop, device base: D = 1/droop. 50 -> 2% droop.
# REPCA1's ferr is in pu, so the +-0.036 Hz IEEE 1547 Cat III deadband is
# +-0.0006 pu — correct units HERE (unlike ESD1.fdbd, which is in Hz).
SLOW_BESS_DROOP = 50.0
FAST_BESS_DROOP = 50.0
TES_DROOP       = 25.0     # 4% — matches SPRINT3 documentation (slower asset)
F_DEADBAND_PU   = 0.0006

BESS_IMAX_SLOW = 1.2
BESS_IMAX_FAST = 1.5
TES_TPORD_S    = 3.0       # steam-path power-order lag
TES_RAMP_PU_S  = 0.10      # |dP/dt| <= 10%/s of rating (salt->steam path)

# Post-SCRAM mechanical power cap, fraction of pre-event dispatch.
# 30% = stored steam over the first ~30-60 s (same value v11 used; now it
# actually binds).  Two-stage decay left for the long-horizon backlog.
DECAY_HEAT_FRACTION = 0.30

# R-9 (Track R): the fast layer's ENERGY inside the window.  ANDES storage is
# MW-only, so a 24 MW supercapacitor holding 4.6 kWh (0.7 s at full power) could
# deliver 24 MW for the whole 70 s window.  Under R-9 a TDS callback integrates
# the fast plant's output and, when its usable energy is spent, sets its REECA1
# current limit (Imax, a NumParam -- read live, unlike the ConstServices) to
# ~0: an empty device injects nothing.  It may still absorb.  The usable energy
# is set per run by the pipeline from the fast-layer objects (FAST_BESS_USABLE_MWH);
# None = no limit (the pre-R behaviour).
R_FAST_ENERGY_LIMIT = _os_fp.environ.get("R_FAST_ENERGY_LIMIT", "1") != "0"
FAST_BESS_USABLE_MWH = None
FAST_LAST = {}

HEADROOM_HORIZON_S = 150.0   # R-3: longest ANDES window is 90 s; staircase past it is inert


def _headroom_vmax(smr_key, gen_pu, share, t):
    """R-3: the turbine's upper limit at time t (SYSTEM-base pu) -- the
    pre-event output plus a fast-valving band at once, rising at the plant's
    own ramp rate (the dispatch layer's %/min), capped at the rating.  +0.5 %
    of the pre-event output covers the machine's losses so the cap never binds
    at the operating point itself.  R_NO_PFR: no band and no ramp."""
    p = SMR_PARAMS[smr_key]
    r_m = float(p["rated_mw"]) / BASE_MVA * share
    p0 = min(float(gen_pu) * share, r_m)
    band = 0.0 if R_NO_PFR else FAST_VALVE_BAND_FRAC
    ramp = 0.0 if R_NO_PFR else REACTOR_RAMP_PCT_MIN.get(smr_key, 5.0) / 100.0 / 60.0
    return min(r_m, p0 * 1.005 + (band + ramp * t) * r_m)


def _apply_reactor_headroom(ss, smr_key, gen_pu, machines):
    """R-3 (Track R): limit each reactor turbine's mechanical power INSIDE the
    window to what the plant can deliver (see _headroom_vmax).  The t = 0
    value is the governor's own VMAX (set in build_9bus); this adds the 5 s
    staircase as Alter events on TGOV1N.VMAX in SYSTEM-base pu (ANDES converts
    TGOV1 limits to system base at setup; see _apply_scram_v12).  Downward is
    not limited: turbine bypass dumps steam to the condenser."""
    n_steps = int(HEADROOM_HORIZON_S / HEADROOM_STEP_S)
    for sfx, sh in machines:
        prev = _headroom_vmax(smr_key, gen_pu, sh, 0.0)
        r_m = float(SMR_PARAMS[smr_key]["rated_mw"]) / BASE_MVA * sh
        for k in range(1, n_steps + 1):
            if prev >= r_m - 1e-9:
                break
            vmax = _headroom_vmax(smr_key, gen_pu, sh, k * HEADROOM_STEP_S)
            if vmax <= prev + 1e-9:
                break                       # R_NO_PFR: flat -- nothing to add
            ss.add("Alter", dict(idx=f"HR_{sfx}_{k}", model="TGOV1N", dev=f"GOV_{sfx}",
                                 src="VMAX", method="=", amount=round(vmax, 6),
                                 t=k * HEADROOM_STEP_S))
            prev = vmax


class TDSFailed(RuntimeError):
    """Raised when ANDES TDS does not converge or produces garbage (FIX 4)."""


def _get_state_data(ss, var):
    arr = np.asarray(ss.dae.ts.get_data([var]))
    return arr.reshape(-1, 1) if arr.ndim == 1 else arr


# ═════════════════════════════════════════════════════════════════════════════
#  STORAGE PLANT BUILDER (FIX 2)
# ═════════════════════════════════════════════════════════════════════════════

def _add_storage_plant(ss, tag, host_bus, plant_bus, rated_mw, droop_ddn,
                       imax=1.2, tpord=0.02, dpmax=999.0, busf_idx=None):
    """
    Add one storage device as a WECC renewable plant:
      plant bus --(short tie line)-- host bus
      PV (p0=0) + REGCA1 + REECA1 + REPCA1(Fflag=1, PLflag=1, Dup=Ddn=droop)

    The dedicated tie line makes REPCA1's Pline measurement equal to the
    device's own output, closing the plant power loop correctly.
    """
    ss.add("Bus", dict(idx=plant_bus, Vn=110.0, v0=1.0, a0=0.0,
                       name=f"{tag} Plant Bus"))
    line_idx = f"L_{tag}"
    _r, _x = storage_tie_z(rated_mw) if host_bus == 5 else (0.0005, 0.002)   # FP-19
    ss.add("Line", dict(idx=line_idx, bus1=host_bus, bus2=plant_bus,
                        Sn=BASE_MVA, fn=FN, Vn1=110.0, Vn2=110.0,
                        r=_r, x=_x))
    pv_idx = f"PV_{tag}"
    ss.add("PV", dict(idx=pv_idx, bus=plant_bus, Sn=rated_mw,
                      p0=0.0, q0=0.0, v0=1.0,
                      pmax=rated_mw / BASE_MVA, pmin=-rated_mw / BASE_MVA,
                      qmax=0.4, qmin=-0.4))
    regc_idx = f"REGC_{tag}"
    ss.add("REGCA1", dict(idx=regc_idx, bus=plant_bus, gen=pv_idx,
                          Sn=rated_mw, Tg=0.02, Rrpwr=10.0))
    reec_idx = f"REEC_{tag}"
    ss.add("REECA1", dict(idx=reec_idx, reg=regc_idx,
                          PFFLAG=0, VFLAG=1, QFLAG=0, PFLAG=0, PQFLAG=1,
                          PMAX=1.0, PMIN=-1.0,        # discharge AND charge
                          Imax=imax, Tpord=tpord,
                          dPmax=dpmax, dPmin=-dpmax))
    # ANDES REPCA1's P loop (Pline, Pext) works in SYSTEM-base pu, so a
    # device-base droop gain (1/droop on the device's own MVA) must be
    # scaled by Sn/BASE_MVA.  Without this, every device injects the same
    # MW regardless of rating and a sizing sweep is meaningless (the v11
    # heatmap failure mode).
    ddn_sys = droop_ddn * rated_mw / BASE_MVA
    repc_kwargs = dict(idx=f"REPC_{tag}", ree=reec_idx, line=line_idx,
                       VCFlag=0, RefFlag=0, Fflag=1, PLflag=1,
                       fdbd1=-F_DEADBAND_PU, fdbd2=F_DEADBAND_PU,
                       Ddn=ddn_sys, Dup=ddn_sys,
                       Kpg=0.1, Kig=0.5)
    if busf_idx is not None:
        repc_kwargs["busf"] = busf_idx
    ss.add("REPCA1", repc_kwargs)


# ═════════════════════════════════════════════════════════════════════════════
#  9-BUS NETWORK BUILDER (v12)
# ═════════════════════════════════════════════════════════════════════════════

def build_9bus(smr_key,
               load_gpu_mw, load_cool_mw, load_net_mw, load_bop_mw,
               ess_slow_mw=0.0, ess_fast_mw=0.0,
               design="improved", extra_shunts=None,
               avr_enabled=True, bess_dynamic=True, tes_dynamic=True,
               gfm_slow_mw=None, island_meters=False):
    """v12 9-bus builder.  Same topology as v10/v11 on buses 1-9; storage
    plants append buses 10-12 so v_buses[:, :9] keeps the v10 meaning.

    ── F2-a (2026-09-24) — THE GRID-FORMING FLAG, DEFAULT OFF ──────────────
    `add_gfm_plant` landed with C2-int on 2026-09-17 but `build_9bus` never
    called it, so all 567 published runs and both dashboards contain ZERO
    grid-forming cases and Track C's grid-forming results were measured in
    exactly one hand-built cell.  These two keywords wire it in.

    BOTH DEFAULT TO OFF AND THE OFF PATH IS BYTE-IDENTICAL TO THE CODE THAT
    PRODUCED THE 567 RUNS — no default, no pinned constant and no existing
    call site moves.  Proved, not asserted: `f2a_prove_offpath.py` builds
    every model in both the pre-change and post-change module over a grid of
    argument combinations and compares every parameter of every device.

    gfm_slow_mw : float or None
        Rating in MW of the GRID-FORMING INVERTER that REPLACES the slow
        grid-following BESS plant at bus 5 / plant bus 10.  This is an
        inverter rating, never a reactor rating (Track C units rule).  The
        fast BESS at bus 8 stays grid-FOLLOWING, which is the arrangement
        every Track C grid-forming case and the `grid_forming_null`
        regression check were measured in.  None = no former (the published
        architecture).
    island_meters : bool
        Add `add_island_meters` (BusFreq at buses 8 and 5).  FORCED ON
        whenever `gfm_slow_mw` is set: without the meters `island_freq`
        falls back to GENROU.omega, and a tripped rotor coasts on its own
        equations reporting a healthy number forever (C2.0-a).  Available
        separately so a grid-FOLLOWING baseline arm can be measured on the
        same signal — otherwise the comparison is not like-for-like.
    """
    if not _ANDES_OK:
        return None
    if gfm_slow_mw is None and GFM_SLOW_DEFAULT_MW is not None:   # G5 switch
        gfm_slow_mw = float(GFM_SLOW_DEFAULT_MW)

    p = SMR_PARAMS[smr_key]
    T3 = p["T3_impr"] if design == "improved" else p["T3_orig"]
    sn_m = machine_sn(p)                       # FIX 3

    total_load_mw = load_gpu_mw + load_cool_mw + load_net_mw + load_bop_mw
    smr_dispatch_mw = max(0.0, total_load_mw - ess_slow_mw - ess_fast_mw)
    gen_pu = smr_dispatch_mw / BASE_MVA

    ss = andes.System(no_output=True)
    ss.config.mva = BASE_MVA

    BUS_NAMES = {1: "SMR Gen Bus", 2: "Main Substation", 3: "Grid Tie",
                 4: "DataCentre MV", 5: "ESS Bus", 6: "Cooling Plant",
                 7: "IT Network", 8: "GPU DC Bus", 9: "Facility BOP"}
    for idx in range(1, 10):
        ss.add("Bus", dict(idx=idx, Vn=110.0, v0=1.0, a0=0.0,
                           name=BUS_NAMES[idx]))

    ss.add("Slack", dict(idx="Slack_Grid", bus=3, Sn=BASE_MVA * 100,
                         v0=1.0, a0=0.0, p0=0.0, q0=0.0,
                         pmax=99999, pmin=-99999, qmax=99999, qmin=-99999))

    _machines = reactor_machines(smr_key)
    for _sfx, _sh in _machines:
        _sn = sn_m * _sh
        _pv_kw = dict(pmin=0.02) if _sfx == "SMR" else dict(pmin=0.0)
        ss.add("PV", dict(idx=f"PV_{_sfx}", bus=1, Sn=_sn,
                          p0=round(gen_pu * _sh, 5), q0=round(gen_pu * _sh * 0.08, 5),
                          v0=1.0, pmax=p["rated_mw"] * _sh / BASE_MVA,
                          qmax=0.6 * _sh, qmin=-0.4 * _sh, **_pv_kw))

        # GENROU on the machine's own MVA base (FIX 3).  No kw — see header.
        ss.add("GENROU", dict(idx=f"GENROU_{_sfx}", bus=1, gen=f"PV_{_sfx}",
                              Sn=_sn, Vn=110.0, fn=FN,
                              M=p["M"], D=2.0, **GENROU_DEFAULTS))

        # TGOV1N, not TGOV1 (decision D1).  R acts on the machine base.
        # VMAX = electrical rating in machine pu (turbine can't exceed it).
        #
        # WHY TGOV1N: the secondary loop below writes paux0.  In plain TGOV1 the
        # paux signal is summed BEFORE the droop and is therefore multiplied by
        # gain = ue/R = 20 at R = 0.05 -- an integral gain twenty times what was
        # intended.  TGOV1N sums pref and paux AFTER the droop, which is what the
        # ANDES docstring says the model exists for: "useful for incorporating AGC
        # and scheduling signals, which will not be multiplied by 1/R".
        _vmax_m = p["rated_mw"] / sn_m                       # machine pu
        if R_REACTOR_HEADROOM:                                   # R-3: the first step
            _vmax_m = _headroom_vmax(smr_key, gen_pu, _sh, 0.0) * BASE_MVA / _sn
        ss.add("TGOV1N", dict(idx=f"GOV_{_sfx}", syn=f"GENROU_{_sfx}",
                             R=p["R"], T1=p["T1"], T2=p["T2"], T3=T3,
                             VMAX=round(_vmax_m, 5), VMIN=0.02,
                             Dt=0.02))

        if avr_enabled:
            ss.add("SEXS", dict(idx=f"AVR_{_sfx}", syn=f"GENROU_{_sfx}", **SEXS_DEFAULTS))

    # R-3: the turbine's upward limit inside the window (reactor headroom)
    if R_REACTOR_HEADROOM:
        _apply_reactor_headroom(ss, smr_key, gen_pu, _machines)

    ss.add("BusFreq", dict(idx="BF_SMR", bus=1, fn=FN))

    # ── A2.10 — FACILITY LOAD MODEL (ZIP composition) ──────────────────────
    # ANDES's PQ config is MODEL-WIDE, not per-device, so this one setting
    # governs every load tier.  That is acceptable here and the arithmetic is
    # in A2_10_load_model.md: GPU + network are 91.4 % of the 250 MW island
    # and are pure rectifier load, the liquid-cooling plant is VFD-driven and
    # therefore also power-electronic, and facility BOP is 0.3 MW = 0.12 %.
    # A per-tier mix would differ from a uniform one below the noise floor.
    _apply_load_zip(ss)

    # Loads
    _pe = dict(vmin=RECT_VBRK_PU) if RECTIFIER_LOAD else {}                 # FP-12
    ss.add(LOAD_MODEL_PE, dict(idx="PQ_GPU", bus=8, Vn=110.0, Sn=BASE_MVA,
                      p0=round(load_gpu_mw / BASE_MVA, 5),
                      q0=round(load_gpu_mw * LOAD_QP["gpu"] / BASE_MVA, 5), **_pe))
    ss.add(LOAD_MODEL_PE, dict(idx="PQ_Cool", bus=6, Vn=110.0, Sn=BASE_MVA,
                      p0=round(load_cool_mw / BASE_MVA, 5),
                      q0=round(load_cool_mw * LOAD_QP["cool"] / BASE_MVA, 5), **_pe))
    ss.add(LOAD_MODEL_PE, dict(idx="PQ_Net", bus=7, Vn=110.0, Sn=BASE_MVA,
                      p0=round(load_net_mw / BASE_MVA, 5),
                      q0=round(load_net_mw * LOAD_QP["net"] / BASE_MVA, 5), **_pe))
    ss.add(LOAD_MODEL_PE, dict(idx="PQ_BOP", bus=9, Vn=110.0, Sn=BASE_MVA,
                      p0=round(load_bop_mw / BASE_MVA, 5),
                      q0=round(load_bop_mw * LOAD_QP["bop"] / BASE_MVA, 5), **_pe))

    # Disturbance shunts on bus 8 (GPU shed etc.)
    for sh in extra_shunts or []:
        ss.add("Shunt", dict(idx=sh, bus=8, Sn=BASE_MVA, Vn=110.0,
                             g=0.0, b=0.0))

    # Main lines (buses 1-9 first, so Bus.v columns 0-8 stay canonical)
    # ── A2.3 (2026-09-09): REAL impedances from A2.2 replace the placeholders.
    # The old set treated a 34.5 kV -> 415 V distribution path as a transmission
    # line: 0.20 MW of modelled loss against 3.29 MW derived, and x understated
    # by x21 on L_GPU.  Values from A2.2 §3 (88 x 3000 kVA at 6.5 %Z, X/R 7,
    # plus the 34.5 kV feeder), applied per decisions A2.3-a and A2.3-b.
    #
    # WHAT THIS DID AND DID NOT MOVE (measured, A2_3_output.txt):
    #   MV fault duty   UNCHANGED - it is set by the SOURCE, not the load side
    #   CCT at bus 4    UNCHANGED - the fault is upstream of these impedances
    #   frequency       ~1 % (S7 812 -> 823 mHz) - the A4 findings survive
    #   VOLTAGE         materially changed, and this is the point: v_min on S7
    #                   goes 0.9933 -> 0.9581.  The old model had almost no
    #                   voltage regulation because x was 21x too small.
    #
    # L_GPU and L_Net split the SAME hall transformer bank in proportion to
    # load (decision A2.3-a) — both buses sit behind the same transformers, so
    # allocating capacity by load gives each the correct per-unit drop.
    LINES = [("L_Grid", 3, 2, 0.001, 0.005), ("L_SMR", 1, 2, 0.002, 0.020),
             ("L_MV", 2, 4, 0.001, 0.008), ("L_ESS", 4, 5, 0.001, 0.004),
             ("L_Cool", 4, 6, 0.1961, 1.3497),
             ("L_Net", 4, 7, 0.22891, 1.59947),
             ("L_GPU", 4, 8, 0.01942, 0.13307),
             ("L_BOP", 4, 9, 9.197, 64.3559)]
    # G1 (Track G, 2026-10-05): the four load branches are the per-hall
    # unit-substation banks + feeders; K halls means K banks in parallel, so
    # their impedance divides by K and per-unit drop is held constant.  The
    # reactor side (L_SMR, L_MV, L_Grid) and the ESS tie are not per-hall.
    # K == 1.0 exactly at 8 halls, and r / 1.0 == r in IEEE-754.
    _K = _cs.K
    if UPSTREAM_Z_DERIVED:
        # FP-1 (17 Oct 2026): the main transformer and the GSU from the SAME
        # transformer data the dispatch layer uses (upstream_z_pu), replacing
        # the 0.008 / 0.020 placeholders.  L_MV is the adopted A2.3-d bank.
        _zu = upstream_z_pu(float(p["rated_mw"]))
        LINES = [(n, b1, b2) + (_zu[n] if n in _zu else (r, x))
                 for n, b1, b2, r, x in LINES]
    for name, b1, b2, r, x in LINES:
        if name in _PER_HALL_LINES:
            r, x = r / _K, x / _K
        ss.add("Line", dict(idx=name, bus1=b1, bus2=b2, Sn=BASE_MVA, fn=FN,
                            Vn1=110.0, Vn2=110.0, r=r, x=x))

    # Storage plants (FIX 2) — appended after the 9 canonical buses.
    # A rating < 1 MW skips the device entirely (used by the bridge N-1
    # contingency study to take one asset offline).
    if bess_dynamic:
        if gfm_slow_mw is not None:
            # F2-a: grid-FORMING former in place of the grid-following slow
            # plant, same host bus / plant bus / tie line so the comparison
            # against the published build is like-for-like.
            add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                          rated_mw=float(gfm_slow_mw))
        elif SLOW_BESS_RATED_MW >= 1.0:
            _add_storage_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                               rated_mw=SLOW_BESS_RATED_MW,
                               droop_ddn=SLOW_BESS_DROOP, imax=BESS_IMAX_SLOW)
        if FAST_BESS_RATED_MW >= 1.0:
            _add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                               rated_mw=FAST_BESS_RATED_MW,
                               droop_ddn=FAST_BESS_DROOP, imax=BESS_IMAX_FAST)
    else:
        if abs(ess_slow_mw) > 1e-4:
            ss.add("Shunt", dict(idx="Sh_ESS_Slow", bus=5, Sn=BASE_MVA,
                                 Vn=110.0, g=-round(ess_slow_mw / BASE_MVA, 5),
                                 b=0.0))
        if abs(ess_fast_mw) > 1e-4:
            ss.add("Shunt", dict(idx="Sh_ESS_Fast", bus=8, Sn=BASE_MVA,
                                 Vn=110.0, g=-round(ess_fast_mw / BASE_MVA, 5),
                                 b=0.0))

    if tes_dynamic and p.get("has_tes") and TES_RATED_MW >= 1.0:
        _add_storage_plant(ss, "TES", host_bus=1, plant_bus=12,
                           rated_mw=TES_RATED_MW, droop_ddn=TES_DROOP,
                           imax=1.2, tpord=TES_TPORD_S,
                           dpmax=TES_RAMP_PU_S)

    # F2-a.  Last, so the BusFreq ordering matches every hand-built Track C
    # case and the C2-int regression checks, which call add_island_meters
    # after everything else.  No-op unless asked for.
    if island_meters or gfm_slow_mw is not None or R_FREQ_BUSFREQ:   # R-8
        add_island_meters(ss)

    # G5: above the reactor rating the former carries the excess before any
    # event (load-following reactor at its rating, G-8; G2 handoff #2).  Only
    # under the switch -- the published runs dispatch the reactor to the load.
    if GFM_SLOW_DEFAULT_MW is not None and gfm_slow_mw is not None and bess_dynamic:
        _exc = smr_dispatch_mw - float(p["rated_mw"])
        if _exc > 0:
            _pv = ss.PV
            for _sfx, _sh in _machines:
                _pv.p0.v[_pv.idx.v.index(f"PV_{_sfx}")] = round(float(p["rated_mw"]) * _sh / BASE_MVA, 5)
            _pv.p0.v[_pv.idx.v.index("PV_BESS_S")] = round(_exc / BASE_MVA, 5)

    return ss


# ═════════════════════════════════════════════════════════════════════════════
#  TDS RUNNER WITH CONVERGENCE CHECKS (FIX 4)
# ═════════════════════════════════════════════════════════════════════════════

# ═════════════════════════════════════════════════════════════════════════════
#  A4.7 — REECA1 CANNOT CHARGE AS SHIPPED
# ═════════════════════════════════════════════════════════════════════════════
# ANDES's REECA1 hard-codes the lower limit on the ACTIVE CURRENT command:
#
#     self.Ipmin = ConstService(v_str='0.0')
#     self.IpHL  = GainLimiter(u='s5_y / vp', lower=self.Ipmin, upper=self.Ipmax)
#
# It is a ConstService, not a parameter, so it cannot be set through ss.add()
# and nothing in the model card advertises it.  REECA1 was written for wind and
# PV, which never consume real power.  Used as a BATTERY it is a one-way device.
#
# Consequence, measured on S6 x BWRX-300 before this fix:
#   REPCA1 commanded  Pext = -0.0975 pu = -48.7 MW of absorption at 62.05 Hz
#   REGCA1 delivered  Pe   =  0.00 MW, exactly, for the whole event
#   the same storage delivered +91.42 MW on S7's under-frequency event
#
# So the storage supported UNDER-frequency and was electrically INERT on OVER-
# frequency.  That is the mirror image of the v11 ESD1 defect FIX 2 was written
# to eliminate ("ESD1's ddn only curtails on OVER-frequency"): the replacement
# only acts on UNDER-frequency.  `PMAX=1.0, PMIN=-1.0  # discharge AND charge`
# in _add_storage_plant was believed to enable charging.  It limits the POWER
# ORDER; the CURRENT limiter downstream pins at zero regardless.
#
# storage_null could not see it: it tests the S7 under-frequency nadir only.
# Guarded from A4.7 by `storage_bidirectional`.
def _unblock_reeca1_charging(ss):
    """Make REECA1's active-current limiter symmetric so the device can charge.

    Ipmin is set to -Imax per device, mirroring the discharge limit.  Called
    after ss.setup() because ConstService values do not exist before it.
    Returns the number of devices modified (0 is legitimate — not every case
    builds storage).
    """
    if not hasattr(ss, "REECA1") or ss.REECA1.n == 0:
        return 0
    # L-7 (code audit, 16 Oct 2026): this was wrapped in `except Exception:
    # return 0`, so a failure here silently left storage discharge-only and the
    # A4.7 two-way fix inert.  REECA1 exists, so a failure is an error: raise.
    imax = np.asarray(ss.REECA1.Imax.v, dtype=float)
    ss.REECA1.Ipmin.v = -imax
    return int(ss.REECA1.n)


FAST_CUTOFF_RAMP_S = 0.5     # R-9b: wind-down of an exhausted fast device


def _attach_fast_energy_limit(ss):
    """R-9: energy-limit the fast plant (REGC_BESS_F) inside the window.
    Chains onto whatever callback is already installed (the D1 secondary
    loop), so call it after `_attach_secondary_control`."""
    FAST_LAST.clear()
    if not R_FAST_ENERGY_LIMIT or FAST_BESS_USABLE_MWH is None:
        return
    if not hasattr(ss, "REGCA1") or "REGC_BESS_F" not in list(ss.REGCA1.idx.v):
        return
    col_g = list(ss.REGCA1.idx.v).index("REGC_BESS_F")
    col_e = list(ss.REECA1.idx.v).index("REEC_BESS_F")
    e_max = float(FAST_BESS_USABLE_MWH)
    h = float(ss.TDS.h)
    prev = getattr(ss.TDS, "callpert", None)
    st = {"mwh": 0.0, "t_out": None, "peak_mwh": 0.0}
    FAST_LAST.update(usable_mwh=e_max, drawn_mwh=0.0, exhausted_t_s=None)

    def pert(t, system):
        if prev is not None:
            prev(t, system)
        pe_mw = float(system.REGCA1.Pe.v[col_g]) * BASE_MVA      # + = discharging
        st["mwh"] = max(0.0, st["mwh"] + pe_mw * h / 3600.0)     # charging refills it
        st["peak_mwh"] = max(st["peak_mwh"], st["mwh"])
        if st["t_out"] is None and st["mwh"] >= e_max:
            st["t_out"] = float(t)
            st["i0"] = float(system.REECA1.Imax.v[col_e])     # limits at exhaustion
            st["i0r"] = float(system.REECA1.Imaxr.v[col_e])
        if st["t_out"] is not None:
            # Imax (NumParam) feeds the Q-priority path; Imaxr (ConstService,
            # not recomputed after init -- the A4.7 Ipmin write relies on the
            # same) feeds the P-priority Ipmax that PQFLAG=1 uses.
            # R-9b (25 Oct): the current limit RAMPS to zero over
            # FAST_CUTOFF_RAMP_S instead of stepping there in one solver step.
            # A one-step cut of 42-66 MW made the DAE solver diverge (12 NuScale
            # S7a/S7b runs recorded as collapses); a real device winds down as
            # its DC link sags, over a fraction of a second.
            # Only the P-priority limit (Imaxr -> Ipmax) is lowered.  Lowering
            # Imax too made Iqmax = sqrt(Imax^2 - Ipcmd^2) the root of a negative
            # number whenever Ipcmd was still above the new Imax: NaN, and the
            # DAE solver diverged (R-9b, the 12 NuScale "collapses").
            k = (max(0.0, 1.0 - (float(t) - st["t_out"]) / FAST_CUTOFF_RAMP_S)
                 if FAST_CUTOFF_RAMP_S > 0 else 0.0)
            system.REECA1.Imaxr.v[col_e] = max(1e-4, k * st["i0r"])
        FAST_LAST.update(drawn_mwh=round(st["peak_mwh"], 6), exhausted_t_s=st["t_out"])

    ss.TDS.callpert = pert


# ═════════════════════════════════════════════════════════════════════════════
#  D1 — SECONDARY FREQUENCY RESTORATION
# ═════════════════════════════════════════════════════════════════════════════
# The plant had droop only, so every load rejection parked the island at a
# permanent offset.  Measured on S6 x BWRX-300 over a 300 s horizon, AFTER the
# A4.7 charging fix:
#
#     f settles at 60.5957 Hz, DEAD FLAT (spread 0.00000 Hz, t = 30 .. 300 s)
#     the storage holds -80.31 MW of absorption for the entire 300 s
#
# Two failure modes, and the second is the one that matters:
#   1. It clears PRC-024's 60.6 Hz / 180 s stage by 4.3 mHz.  That is not a
#      margin; it is inside the noise of every assumption feeding it.
#   2. REPCA1's own PI is doing the restoring, so the restoring power parks on
#      an ENERGY-LIMITED asset.  At 80.31 MW into a 150 MWh fleet starting at
#      60 % SOC, the headroom is 60 MWh -- about 45 minutes.  After that the
#      BESS saturates and frequency walks back up.  "No trip" is temporary.
#
# The fix is a slow integral loop on the TURBINE that drives frequency to
# nominal.  As it does, REPCA1's own frequency error goes to zero and the BESS
# unloads itself -- one loop fixes both failure modes.
#
# Architecture note: this is the standard islanded-microgrid arrangement (SEL,
# "Isochronous Load Sharing Principles for an Islanded System With Steam":
# "In islanded power systems, droop-only control ... is not recommended because
# of its inability to actively maintain the system frequency").  Droop is kept
# for grid-parallel operation and for sharing during the transient; the
# secondary loop is what removes the offset.
SEC_ENABLED   = True
SEC_KI_STEP   = 0.005    # pu speed-reference per pu frequency error PER STEP.
                         # NOT per second: TDS runs with fixt=True at
                         # h = ANDES_DT, and callpert fires once per fixed
                         # step, so a per-call increment IS a fixed-dt
                         # integration.  An earlier version computed dt from
                         # successive callback times and never accumulated --
                         # the callback timing does not give a usable dt.
                         # 0.005/step at h = 1/30 s is Ki ~ 0.15 /s.
SEC_DB_HZ     = 0.010    # deadband.  TIGHTER than REPCA1's +-0.036 Hz on
                         # purpose: the turbine must pull frequency INSIDE the
                         # BESS deadband, or the BESS never unloads.
SEC_CLAMP_PU  = 0.05     # authority on the speed reference, pu (+-3 Hz)
SEC_T_START_S = 2.0      # let the primary transient develop first


def _attach_secondary_control(ss):
    """Install the secondary frequency loop as a TDS perturbation callback.

    ANDES ships ACEc/ACE to COMPUTE area control error but nothing that
    CONSUMES it -- there is no AGC model in the governor registry.  The loop
    has to be closed externally.

    WHICH HANDLE, AND WHY NOT paux0.  The documented AGC hook is TGOV1N.paux0
    ("changing paux0 is allowed ... a way how one can input from external
    programs", tgbase.py).  It does not work: paux0 is a ConstService and ANDES
    recomputes ConstServices during the step, so the write is reverted before
    it reaches an equation.  Verified -- the callback fired 3600+ times with
    omega at 1.00993 and paux0 read back 0.00000 every time.  Same trap as
    A4.7's Ipmin.

    wref0 is a NumParam and is not recomputed.  Biasing the speed reference is
    also the physically standard implementation: SEL, "Isochronous Load Sharing
    Principles for an Islanded System With Steam" -- "the regulation at each
    unit is performed by biasing the speed governor using a control signal
    (typically an analog bias)".  FIX 1's SCRAM Alters the same handle, which
    is why this loop re-bases when something else moves it.

    Verified authority: forcing wref0 = 0.90 drives omega 1.0383 -> 0.9906.
    Verified closure: on S6 x BWRX-300 the frequency error goes to +0.000000
    and the integrator settles at -0.02286 pu, against -0.0231 pu predicted
    from the droop arithmetic (154 MW / 333 MVA / 20).
    """
    if not SEC_ENABLED or not hasattr(ss, "TGOV1N") or ss.TGOV1N.n == 0:
        return
    _scram_t = None
    if hasattr(ss, "Alter") and ss.Alter.n:
        for _k, _ix in enumerate(ss.Alter.idx.v):
            if str(_ix) == "SCRAM_vmax":
                _scram_t = float(ss.Alter.t.v[_k])
    state = {"i": 0.0, "base": None, "last": None,
             "vmax0": float(np.max(ss.TGOV1N.VMAX.v)), "scram_t": _scram_t}
    db_pu = SEC_DB_HZ / FN

    def pert(t, system):
        g = system.TGOV1N
        cur = float(g.wref0.v[0])
        if state["base"] is None:
            state["base"] = cur
        elif state["last"] is not None and abs(cur - state["last"]) > 1e-9:
            # something else moved the reference -- the SCRAM Alter.  Adopt it
            # as the new baseline rather than fighting it.
            state["base"] = cur - state["i"]
        if t <= SEC_T_START_S:
            return

        # Freeze the integrator once the turbine has been capped by a SCRAM.
        # Secondary control chasing frequency through a reactor trip is not
        # what a real plant does, and it would fight FIX 1 directly.
        if R_REACTOR_HEADROOM:
            # R-3 moves VMAX on purpose (the headroom staircase), so the
            # scram is read from its own event, not from VMAX falling.
            scrammed = state["scram_t"] is not None and t >= state["scram_t"]
        else:
            scrammed = float(np.max(g.VMAX.v)) < state["vmax0"] - 1e-9

        _om = np.asarray(system.GENROU.omega.v, float)
        _on = np.asarray(system.GENROU.u.v, float) > 0.5
        err = float(np.mean(_om[_on] if _on.any() else _om)) - 1.0   # + = over-frequency
        if not scrammed and abs(err) > db_pu:
            # over-frequency -> lower the speed reference -> less turbine power
            state["i"] -= SEC_KI_STEP * err
            state["i"] = max(-SEC_CLAMP_PU, min(SEC_CLAMP_PU, state["i"]))

        new = state["base"] + state["i"]
        g.wref0.v[:] = new
        state["last"] = new

    ss.TDS.callpert = pert


# ── FP-1 (Final processes, 17 Oct 2026): the upstream branches are derived ──
# The 9-bus carried placeholders on the main-transformer branch (L_MV, x 0.008
# pu on 500 MVA) and the generator step-up (L_SMR, x 0.020), while the dispatch
# layer modelled real units (A2.5-b, the one-decision-two-layers family).  Both
# layers now read ONE set of transformer data:
#   main transformer: decision A2.3-d -- 2 x 200 MVA, 15 %Z, normally-open split
#     bus.  The two sections in parallel are 400 MVA at 15 %Z -> x 0.1875 pu.
#   GSU: the dispatch layer's T1 -- 8 %Z on max(1.3 x rated MW, 400) MVA.
# A2.3-d REQUIRES on-load tap changers on the main transformers, so the MV bus
# is held at OLTC_V_TARGET: the tap is set at the pre-event power flow (+/-16
# steps of 0.625 %) and held through the transient window -- an OLTC acts in
# tens of seconds, after the events the windows resolve.  0 = the published
# placeholders and no tap.
UPSTREAM_Z_DERIVED = _os_fp.environ.get("UPSTREAM_Z_DERIVED", "1") != "0"
MAIN_XFMR_MVA = 400.0      # 2 x 200 MVA sections (A2.3-d)
MAIN_XFMR_VK = 15.0        # %Z (A2.3-d)
MAIN_XFMR_VKR = 0.5        # % resistive part -> X/R ~ 30
GSU_VK = 8.0               # %Z on the GSU rating (dispatch T1)
GSU_VKR = 0.5
GSU_MVA_PER_MW = 1.3       # GSU rating = max(1.3 x rated MW, GSU_MVA_MIN), as dispatch T1
GSU_MVA_MIN = 400.0
OLTC_V_TARGET = 1.0        # pu at the MV bus (bus 4)
OLTC_STEP = 0.00625        # pu per tap step
OLTC_STEPS = 16            # +/- steps

# ── FP-19 (21 Oct 2026): the storage step-up transformer, per fleet ──────────
# The slow-storage plant (grid-following fleet or grid-forming inverter) sat on
# bus 5 behind a fixed tie of x 0.002 pu on BASE_MVA (500) -- 0.08 %Z on the
# fleet's own rating for a 200 MW fleet, the same for a 113 MW and a 400 MW
# fleet, and about 1/75 of a real step-up bank.  A battery fleet
# reaches 34.5 kV through its own pad-mount MV transformers; in parallel they are
# one bank of (fleet MVA) at their nameplate %Z.  Under the switch the plant tie
# is that bank.  The fast layer sits on the 480 V GPU bus (bus 8) and has no MV
# step-up, and the TES discharges through the turbine; neither moves.
#   ESS_XFMR_VK  6.0 %Z  ASSUMED: pad-mount MV step-ups for utility BESS are
#                        typically 5.75-7 %Z (IEEE C57.12.34 ranges; no vendor
#                        figure for the Megapack 2 XL step-up was found)
#   MVA = rated MW / 0.95 (the fleet's own reactive capability)
STORAGE_Z_DERIVED = _os_fp.environ.get("STORAGE_Z_DERIVED", "1") != "0"   # published from FP2 (22 Oct)
ESS_XFMR_VK = 6.0
ESS_XFMR_VKR = 0.6
ESS_XFMR_PF = 0.95


def storage_tie_z(rated_mw):
    """(r, x) on BASE_MVA of the slow-storage plant tie (FP-19)."""
    if not STORAGE_Z_DERIVED:
        return (0.0005, 0.002)
    mva = max(float(rated_mw) / ESS_XFMR_PF, 1.0)
    r = ESS_XFMR_VKR / 100.0 * BASE_MVA / mva
    x = (max(ESS_XFMR_VK ** 2 - ESS_XFMR_VKR ** 2, 0.0)) ** 0.5 / 100.0 * BASE_MVA / mva
    return (round(r, 6), round(x, 6))


def upstream_z_pu(rated_mw):
    """(r, x) on BASE_MVA for L_MV and L_SMR from the transformer data."""
    gsu = max(GSU_MVA_PER_MW * float(rated_mw), GSU_MVA_MIN)
    def z(vk, vkr, mva):
        r = vkr / 100.0 * BASE_MVA / mva
        x = (max(vk * vk - vkr * vkr, 0.0)) ** 0.5 / 100.0 * BASE_MVA / mva
        return (round(r, 6), round(x, 6))
    return {"L_MV": z(MAIN_XFMR_VK, MAIN_XFMR_VKR, MAIN_XFMR_MVA),
            "L_SMR": z(GSU_VK, GSU_VKR, gsu)}


def _oltc_settle(ss):
    """Set the main-transformer tap so bus 4 sits within half a step of
    OLTC_V_TARGET at the pre-event power flow.  Returns the tap ratio."""
    if not UPSTREAM_Z_DERIVED or "L_MV" not in list(ss.Line.idx.v):
        return None
    j = list(ss.Line.idx.v).index("L_MV")
    i4 = list(ss.Bus.idx.v).index(4)
    lo, hi = 1.0 - OLTC_STEPS * OLTC_STEP, 1.0 + OLTC_STEPS * OLTC_STEP
    for _ in range(4):
        v4 = float(ss.Bus.v.v[i4])
        n = round((OLTC_V_TARGET - v4) / OLTC_STEP)
        if n == 0:
            break
        tap = float(ss.Line.tap.v[j]) - n * OLTC_STEP     # a lower ratio raises bus 4
        tap = min(hi, max(lo, round(tap / OLTC_STEP) * OLTC_STEP))
        if abs(tap - float(ss.Line.tap.v[j])) < 1e-12:
            break
        ss.Line.alter("tap", "L_MV", tap)
        ss.PFlow.run()
        if not ss.PFlow.converged:
            raise TDSFailed("power flow did not converge after the OLTC step")
    return float(ss.Line.tap.v[j])


def former_current(ss, fm, t_arr):
    """FP-3: the grid-forming converter CURRENT, pu of each device's rating
    (REGF1's Id, Iq are on the system base), worst former per sample.

    For REGF1L the REFERENCES are bounded; the averaged inner current loop
    (Te 5 ms) lets the instantaneous current overshoot for a few ms at an
    event -- a hardware limiter clips that, the model cannot.  So the peak is
    reported with the time at the limit and the worst current once the first
    100 ms after first reaching it have passed (the quantity the limit test
    reads)."""
    t_arr = np.asarray(t_arr, float)
    sn = np.array([float(x) for x in fm.Sn.v])
    i_d = np.asarray(ss.dae.ts.get_data([fm.Id])).reshape(len(t_arr), -1)
    i_q = np.asarray(ss.dae.ts.get_data([fm.Iq])).reshape(len(t_arr), -1)
    imx = (np.sqrt(i_d ** 2 + i_q ** 2) * BASE_MVA / sn).max(axis=1)
    out = dict(i_peak_pu=float(imx.max()))
    if fm.class_name == "REGF1L":
        at = imx >= 0.995 * GFM_I_LIMIT_PU
        dt = np.diff(t_arr, prepend=t_arr[0])
        if at.any():
            t1 = float(t_arr[int(np.argmax(at))])
            late = imx[t_arr >= t1 + 0.1]
            i_after = float(late.max()) if len(late) else float(imx.max())
        else:
            i_after = float(imx.max())
        out.update(t_at_limit_s=float(dt[at].sum()), i_after_100ms_pu=i_after,
                   limit_in_loop=True)
    return out


# R-16a (Track R, 25 Oct 2026): REACTIVE-BALANCED pre-island dispatch.  The
# reactor is already dispatched to the campus's real power, so the tie opens at
# about zero MW (S2, S7, every dyn window).  Its reactive power was NOT balanced:
# with both the generator and the grid slack at v0 = 1.0, the grid supplied tens
# of Mvar, and once R-12 gave the GPUs their Q (0.10 Q/P) opening the tie at 9-11
# halls dropped the island's voltage to ~0.75 pu in 0.3 s and the solver failed
# -- scored as a collapse (39 runs per 10-hall store in R1).  A plant that is
# dispatched to island runs its generator on power-factor control so the tie
# carries ~0 Mvar as well.  Here: the SMR machines' voltage setpoint is set by
# bisection so the grid exchanges < Q_BAL_TOL_MVAR before the event.
R_Q_BALANCED = _os_fp.environ.get("R_Q_BALANCED", "1") != "0"
Q_BAL_TOL_MVAR = 1.0
Q_BAL_V_RANGE = (0.95, 1.08)
Q_BAL_LAST = {}


def _q_balance(ss):
    """R-16a: zero the grid tie's reactive exchange before the event."""
    Q_BAL_LAST.clear()
    if not R_Q_BALANCED or not hasattr(ss, "Slack") or ss.Slack.n == 0:
        return
    li = list(ss.Line.idx.v)
    if "L_Grid" not in li or not float(ss.Line.u.v[li.index("L_Grid")]):
        return
    pvs = [i for i in ss.PV.idx.v if str(i) in ("PV_SMR", "PV_M4")]
    if not pvs:
        return
    col = [list(ss.PV.idx.v).index(p) for p in pvs]
    v_start = float(ss.PV.v0.v[col[0]])

    def q_at(v):
        for p in pvs:
            ss.PV.alter("v0", p, v)
        ss.PFlow.run()
        if not ss.PFlow.converged:
            raise TDSFailed("power flow did not converge during the reactive balance")
        return float(ss.Slack.q.v[0]) * BASE_MVA        # + = the grid supplies Mvar

    q0 = float(ss.Slack.q.v[0]) * BASE_MVA
    lo, hi = Q_BAL_V_RANGE
    qlo, qhi = q_at(lo), q_at(hi)
    if (qlo > 0) == (qhi > 0):                  # no setpoint in range zeroes it
        q_at(v_start)
        Q_BAL_LAST.update(q_before_mvar=q0, q_after_mvar=q0, v0=v_start, bracketed=False)
        return
    v = v_start; q = q0
    for _ in range(30):
        v = 0.5 * (lo + hi); q = q_at(v)
        if abs(q) < Q_BAL_TOL_MVAR:
            break
        if (q > 0) == (qlo > 0):
            lo, qlo = v, q
        else:
            hi, qhi = v, q
    Q_BAL_LAST.update(q_before_mvar=round(q0, 2), q_after_mvar=round(q, 3), v0=round(v, 5),
                      bracketed=True)


def _solver_stop_detail(ss):
    """R-20 (26 Oct 2026): classify a solver stop from the last integrated state,
    so a record can tell a voltage collapse, a frequency collapse and a numerical
    stop apart (R-9b and R-16a were numerical stops scored as collapses).
        voltage   some bus below 0.80 pu at the stop
        frequency a machine or island meter more than 2 Hz off nominal
        numerical neither -- the state was healthy when the solver stopped"""
    try:
        tt = np.asarray(ss.dae.ts.t)
        if len(tt) == 0:
            return {"message": "TDS did not converge", "class": "numerical", "t_end_s": None}
        y = np.asarray(ss.dae.ts.y)[-1]
        x = np.asarray(ss.dae.ts.x)[-1]
        v = y[ss.Bus.v.a]
        w = [float(x[a]) for a in ss.GENROU.omega.a] if ss.GENROU.n else []
        u = [float(z) for z in ss.GENROU.u.v] if ss.GENROU.n else []
        w_on = [wi for wi, ui in zip(w, u) if ui > 0] or w
        df = max((abs(wi - 1.0) * FN for wi in w_on), default=0.0)
        cls = "voltage" if float(v.min()) < 0.80 else ("frequency" if df > 2.0 else "numerical")
        return {"message": "TDS did not converge", "class": cls, "t_end_s": round(float(tt[-1]), 3),
                "v_min_pu": round(float(v.min()), 3), "max_df_hz": round(df, 3)}
    except Exception as ex:                       # never mask the original failure
        return {"message": "TDS did not converge", "class": "unknown", "detail_error": str(ex)}


def run_tds(ss, tf=60.0, v_floor=0.5, h=None):
    """Run TDS; raise TDSFailed on non-convergence or garbage voltages.
    Set v_floor<=0 to skip the voltage sanity check (fault studies put a
    bus at ~0 V on purpose).  h overrides the integration step (fault-on
    dynamics need h<=1/240)."""
    if h is None and gfm_on():               # G5: grid-formed step (C2.3-a)
        h = ANDES_TSTEP_GRIDFORMED
    ss.setup()
    ss.PFlow.run()
    if not ss.PFlow.converged:
        raise TDSFailed("power flow did not converge")
    _oltc_settle(ss)                       # FP-1: no-op on the published path
    _q_balance(ss)                         # R-16a: the tie carries ~0 Mvar too
    ss.TDS.config.tf = tf
    # ── C2.3-a / C2-int (2026-09-17) ──────────────────────────────────────
    # This line used to read `ss.TDS.config.h = ...`.  ANDES TDS.config has
    # NO `h` key, so that silently created an unused attribute and the real
    # step was `tstep`'s default of 1/30 s.  Every TDS in this project --
    # six sweeps -- ran at 33.3 ms, including calls that explicitly asked
    # for 1/240 s.
    #
    # NOTE the trap: ANDES_DT is 1/60, so simply correcting the key would
    # have HALVED the step on every sweep and moved all 567 published
    # numbers.  The sweep default is therefore pinned to the value those
    # results were actually computed at.  Q13 (2026-09-17) measured the
    # grid-following S7 cases at 33.3 ms vs 4.17 ms: nadirs move < 2 mHz,
    # no verdict transitions, no relay event appears or disappears -- at
    # ~6x the runtime.  Resolving the sweep further buys nothing.
    # Grid-FORMED cases are step-sensitive and pass h=1/240 explicitly.
    ss.TDS.config.tstep = h if h is not None else ANDES_TSTEP_SWEEP
    ss.TDS.config.fixt = True
    ss.TDS.init()
    # Assert the EFFECTIVE value, never the requested one.  That is this
    # defect family's only reliable countermeasure: the failure mode is a
    # requested value being silently ignored.
    _eff = float(ss.TDS.h)
    _req = h if h is not None else ANDES_TSTEP_SWEEP
    if abs(_eff - _req) > 1e-12:
        raise TDSFailed(f"solver step not applied: requested {_req:g} s, "
                        f"TDS.h is {_eff:g} s")
    # A4.7 — MUST be after TDS.init(): Ipmin is a ConstService and init
    # recomputes it, silently reverting an earlier assignment.
    _unblock_reeca1_charging(ss)
    _attach_secondary_control(ss)          # D1
    _attach_fast_energy_limit(ss)          # R-9
    _fm = former_model(ss)
    _g5 = gfm_on() and _fm is not None
    if _g5:                                # G5: the former's own loop (C2.1)
        import c2_1_former as _cf
        _cf.install_former_controls(ss, h=ANDES_TSTEP_GRIDFORMED)
    ok = ss.TDS.run()
    # NOTE: ss.exit_code is a CLI accumulator in ANDES, NOT a TDS status —
    # the boolean return of TDS.run() is the convergence indicator.
    if not ok:
        _e = TDSFailed("TDS did not converge")
        _e.detail = _solver_stop_detail(ss)        # R-20: what the solver saw
        raise _e

    t_arr = np.array(ss.dae.ts.t)
    if len(t_arr) < 10 or t_arr[-1] < 0.95 * tf:
        raise TDSFailed(f"TDS stopped early at t={t_arr[-1]:.2f}s of {tf}s")

    if R_FREQ_BUSFREQ:
        # R-8: every run is scored on the island's bus frequency at the relay
        # bus -- the signal the relays and an operator see -- never on a rotor
        # (which may have tripped, or be one of two machines under R-2).
        f_hz, _src_f = island_freq(ss, bus=8)
        if _src_f != "BusFreq":
            raise TDSFailed("R-8: no BusFreq meter on bus 8 (build_9bus adds it)")
        f_hz = np.asarray(f_hz, float).flatten()
    else:
        f_hz = _get_state_data(ss, ss.GENROU.omega).flatten() * FN
    if _g5:
        # G5: the island's own frequency, not a rotor that may have tripped
        f_isl, _src = island_freq(ss, bus=8)
        if _src == "BusFreq":
            f_hz = np.asarray(f_isl, float).flatten()
        _sn = np.array([float(x) for x in _fm.Sn.v])
        _pe = np.asarray(ss.dae.ts.get_data([_fm.Pe])).reshape(len(t_arr), -1) * BASE_MVA
        GFM_LAST.clear()
        _ratio = (np.abs(_pe) / _sn).max(axis=1)       # per sample, worst former
        GFM_LAST.update(peak_pu=float((np.max(np.abs(_pe), axis=0) / _sn).max()),
                        # L-3: when the peak happened, so an over-current event
                        # is charged at its own time, not at t[0]
                        t_peak_s=float(t_arr[int(np.argmax(_ratio))]),
                        signal=_src, rating_mw=float(_sn.sum()))
        # FP-3: the converter CURRENT, pu of the device rating
        GFM_LAST.update(former_current(ss, _fm, t_arr))
    v_raw = _get_state_data(ss, ss.Bus.v)
    n_buses = min(v_raw.shape[1], 9)
    v_buses = np.ones((len(t_arr), 9))
    v_buses[:, :n_buses] = v_raw[:, :n_buses]

    if v_floor > 0 and np.nanmin(v_buses) < v_floor:
        raise TDSFailed(f"voltage trace below {v_floor} pu "
                        f"(min={np.nanmin(v_buses):.3f}) — diverged/garbage")
    if np.any(~np.isfinite(f_hz)) or f_hz.min() < 40 or f_hz.max() > 80:
        raise TDSFailed("frequency trace non-physical")

    return t_arr, f_hz, v_buses


def device_outputs_mw(ss):
    """Per-storage-device electrical output traces in MW (for validation).
    Returns dict tag -> (t, p_mw)."""
    out = {}
    t = np.array(ss.dae.ts.t)
    if hasattr(ss, "REGCA1") and ss.REGCA1.n > 0:
        pe = _get_state_data(ss, ss.REGCA1.Pe)   # system-base pu
        for i, idx in enumerate(ss.REGCA1.idx.v):
            out[str(idx)] = (t, pe[:, i] * BASE_MVA)
    return out


# ═════════════════════════════════════════════════════════════════════════════
#  A2.10 — FACILITY LOAD MODEL
# ═════════════════════════════════════════════════════════════════════════════
#
# WHAT WAS WRONG: nothing in this project ever chose a load model.  ANDES's
# PQ defaults are p2p=0, p2i=0, p2z=1 (and q2z=1) -- every load in the
# facility was converted to CONSTANT IMPEDANCE for the TDS, by default, for
# every run in every sweep.  It was found while testing A4-c's premise.
#
# WHY THAT IS WRONG FOR THIS FACILITY: constant impedance is the behaviour of
# a resistor.  An AI data centre has almost none.  GPU racks and network gear
# sit behind switch-mode PSUs with active PFC, and the liquid-cooling plant
# runs on VFDs -- all rectifier front ends, all of which hold POWER as
# terminal voltage moves, drawing more current as voltage falls.  That is the
# opposite dependence.
#
# BASIS (NERC, Oct 2025 Dynamic Load Modeling Technical Reference): power
# electronic load is represented as CONSTANT POWER down to Vd1 ~ 0.70 pu,
# reducing linearly to zero between Vd1 and Vd2 ~ 0.50 pu, at unity power
# factor.  NERC's companion Data Center Load Modeling Technical Reference
# goes further and prescribes PERC1, a voltage-exponent model with explicit
# cease/reconnect logic, and states plainly that static ZIP and simplified
# electronic-load representations are inadequate for this load class.
#
# WHAT THIS MODEL CAN AND CANNOT DO: ANDES 1.10 has no PERC1 and no
# voltage-exponent load.  It offers a ZIP mix, so the honest implementation
# is the constant-power SEGMENT of NERC's characteristic -- valid above
# Vd1 = 0.70 pu -- with the roll-off below 0.70 pu carried, separately and
# only partially, by the existing undervoltage element (UV_TRIP_V_PU = 0.70,
# UV_TRIP_FRAC = 0.50).  Those two thresholds coincide with NERC's Vd1 by
# derivation, not by luck: both come from the ITIC/CBEMA dropout knee.
#
# VALIDITY BOUND, and it must travel with any result quoted from this model:
# the ZIP representation is defensible only while bus voltages stay above
# 0.70 pu.  Measured across all 567 stored runs the minimum bus voltage after
# t = 10 s is 0.9730 pu, so every stored run sits comfortably inside the
# valid region.  A future scenario that drives a bus below 0.70 pu is
# OUTSIDE this model's stated basis and needs PERC1 or an equivalent, not a
# ZIP coefficient.
#
# `pq2z` is left at ANDES's default of 1: it converts to constant impedance
# only when a bus leaves the PQ voltage limits, i.e. exactly in the region
# where the constant-power segment stops being valid anyway.  It is a
# convergence guard, not a load-model choice.

LOAD_ZIP_P = (1.0, 0.0, 0.0)   # (p2p, p2i, p2z) - constant power.  Decision A2.10-a
LOAD_ZIP_Q = (1.0, 0.0, 0.0)   # (q2q, q2i, q2z)


def _apply_load_zip(ss):
    """Push the A2.10 ZIP composition into ANDES's model-wide PQ config.

    MUST be called before `ss.setup()` / `TDS.init()`.  The conversion from
    (p0, q0) to whatever the TDS actually integrates happens at init, so a
    write afterwards is silently ignored -- the same ConstService trap that
    reverted `Ipmin` and `paux0`.  The `load_model_zip` regression guard
    reads the config back off a fully initialised system for that reason.
    """
    p2p, p2i, p2z = LOAD_ZIP_P
    q2q, q2i, q2z = LOAD_ZIP_Q
    if abs(p2p + p2i + p2z - 1.0) > 1e-9 or abs(q2q + q2i + q2z - 1.0) > 1e-9:
        raise ValueError(f"ZIP fractions must sum to 1: P={LOAD_ZIP_P} "
                         f"Q={LOAD_ZIP_Q}")
    ss.PQ.config.p2p, ss.PQ.config.p2i, ss.PQ.config.p2z = p2p, p2i, p2z
    ss.PQ.config.q2q, ss.PQ.config.q2i, ss.PQ.config.q2z = q2q, q2i, q2z
    if RECTIFIER_LOAD:                                                       # FP-12
        ss.PQR.config.p2p, ss.PQR.config.p2i, ss.PQR.config.p2z = p2p, p2i, p2z
        ss.PQR.config.q2q, ss.PQR.config.q2i, ss.PQR.config.q2z = q2q, q2i, q2z


# ═════════════════════════════════════════════════════════════════════════════
#  A4-c — LOAD SHEDDING: SIZING (b) AND APPLICATION (c)
# ═════════════════════════════════════════════════════════════════════════════
#
# ── (c) APPLICATION — why a shed needs TWO paths ────────────────────────────
#
# Every shed in this model (the SCRAM block and all UFLS stages) was applied
# as a negative-conductance Shunt.  A4-c originally called that a defect on
# the grounds that the loads are constant power while a shunt is constant
# impedance.  THAT PREMISE WAS WRONG AND IS WITHDRAWN.  Measured:
#
#     ss.PQ.config  ->  p2p=0.0  p2i=0.0  p2z=1.0  (and q2z=1.0)
#
# ANDES converts every PQ to CONSTANT IMPEDANCE for the TDS by default, and
# this project never chose otherwise.  So the shunt shed and the load model
# already agree, and the original (c) was solving a problem that did not
# exist in the shipped configuration.
#
# What the test DID find is worse.  Under p2z=1 the load has become a fixed
# admittance by the time the TDS runs, and Ppf/p0 are no longer in the
# dynamic equations, so:
#
#   load model          shunt shed              PQ (Ppf/p0) shed
#   p2z=1  (shipped)    works, +0.6185 Hz       SILENT NO-OP, -0.0007 Hz
#   p2p=1  (const P)    works, +0.5680 Hz       works,        +0.5561 Hz
#
# ANDES logs the Alter firing in both rows.  Implementing (c) as specified --
# moving the shed to a PQ alteration -- would have produced a shed that
# announces itself in the log and does nothing, on the shipped config.  That
# is the SEVENTH silent no-op in this project (Ipmin, paux0, the four A4.6
# storage handles, and now this), and the only reason it was caught is that
# the mechanism was tested before it was trusted.
#
# THE FIX: apply every shed through BOTH paths, weighted by the configured
# ZIP mix, so the shed always matches whatever load model is in force.  Under
# the shipped p2z=1 this is bit-identical to the old shunt-only behaviour, so
# it lands without disturbing any result; under any constant-power mix it
# keeps working instead of silently dying.
#
# THE LOAD MODEL ITSELF IS NOW AN OPEN DECISION, tracked as A2.10, and it is
# NOT settled here.  Constant impedance is wrong for this facility -- GPU
# racks, network gear and VFD-driven pumps all sit behind rectifiers and are
# very nearly constant power -- and it is worth ~100 mHz on the S7 nadir
# (58.7279 const-Z vs 58.8255 const-P, base design).  Changing it moves all
# 567 runs, so it is a decision, not a patch.  See A4_c_scram_shed.md.

# ── (b) SIZING — and why "deficit-matched" is NOT the default ───────────────
#
# A4-c proposed sizing the SCRAM shed to the island's deficit:
#     shed = L - P_decay - credit * P_storage_nameplate
# Implemented below as SHED_POLICY = "deficit".  It is NOT the default, and
# the reason is a measurement.
#
# The formula needs a credit factor for storage: how much of the fleet's
# NAMEPLATE POWER is actually delivered at the frequency nadir.  There is no
# defensible constant.  Measured across the stored S7 runs, peak storage
# output against a 225 MW nameplate:
#     NuScale      25.7 -  25.8 MW    (11 %)
#     Natrium      75.0 -  75.0 MW    (33 %)
#     BWRX-300    112.0 - 197.6 MW    (50 - 88 %)
# An 8x spread across the designs the sweep exists to compare.  Any constant
# credit is wrong for most of the sweep, and at credit = 0.80 the formula
# returns a shed of 0.0 MW for a 250 MW island that measurably falls to
# 57.40 Hz without one.
#
# ── The shed-vs-nadir curve, measured (S7, 250 MW island, tf = 70 s) ────────
#     shed MW    BWRX-300    Natrium
#           0     57.4008    57.0249
#          20     58.1851    57.7224
#          40     58.7453    58.3093
#          60     59.1085    58.7467      <- the historical hardcoded value
#          80     59.3035    59.0703
#         100     59.4413    59.2612
# Concave, ~39 mHz/MW at the origin falling to ~9.5 mHz/MW by 80 MW.
#
# Reading UFLS stage 1 (59.3 Hz) off that curve: clearing it preemptively
# needs ~80 MW on BWRX-300 and ~104 MW on Natrium, and ~110-135 MW to clear
# it with useful margin.  So the hardcoded 60 MW under-sheds by 33-125 %
# against a "never let UFLS pick up" target, and THAT is the mechanism behind
# A4.9's 81/81 UFLS S1 result.
#
# ── Why that does not automatically mean "shed more" ────────────────────────
# The preemptive shed and UFLS are SUBSTITUTES, and UFLS is the cheaper one.
# UFLS stage 1 sheds 10 % of facility load -- 25 MW -- and all 81 S7 runs
# survive it.  Shedding ~110 MW preemptively to avoid a 25 MW UFLS block
# spends 85 MW of additional compute (about 600 racks, 43,000 GPUs) to avoid
# 25 MW, and both paths carry the same 10+ minute checkpoint-restart penalty.
# On the economics as they stand, that trade is backwards.
#
# So the defect in `60.0` is NOT primarily its magnitude.  It is that it is a
# LITERAL: it does not scale with load, it fired into a healthy grid tie, and
# it was constant across every design the sweep varies.  The default policy
# below fixes exactly those three things and holds the magnitude where the
# stored results put it, pending decision A4-c-2 on the shed/UFLS trade.

SHED_POLICY = "postscram_deficit"   # "postscram_deficit" | "proportional"
                                    #  | "deficit" | "fixed"

# ── DECISION A4-c-2 (2026-09-10) — shed magnitude ───────────────────────────
# The earlier reasoning in A4_c_scram_shed_worst_case.md §6 -- "the shed and
# UFLS are substitutes and UFLS is the cheaper one, so do not raise the
# magnitude" -- IS WITHDRAWN.  It was wrong twice, and the measurement below
# is what corrected it:
#
#   * It compared a ~110 MW preemptive shed against the 25 MW UFLS stage-1
#     block, ignoring that the 60 MW preemptive shed is spent in BOTH cases.
#     The honest comparison is total load lost, not the marginal block.
#   * It assumed only stage 1 fires.  Run through the ANDES relay loop, the
#     60 MW shed lets BOTH stages fire on ALL THREE reactors.
#
# TOTAL LOAD LOST = preemptive shed + every UFLS block, S7 at 250 MW:
#
#   shed MW   BWRX-300              Natrium               NuScale
#        60   S1+S2, 122.5, 58.48   S1+S2, 122.5, 58.42   S1+S2, 122.5, 58.43
#        90   none,   90.0, 59.43   S1+S2, 152.5, 58.44   none,   90.0, 59.34
#       100                         none,  100.0, 59.37
#       110   none,  110.0, 59.55   none,  110.0, 59.44   none,  110.0, 59.51
#       120   none,  120.0, 59.61   none,  120.0, 59.50   none,  120.0, 59.59
#
# The 60 MW literal was the WORST option on every axis at once: most load
# lost (122.5 MW), deepest nadir (58.42 Hz, below the stage-2 pickup), and
# three separate shedding events instead of one controlled action.
#
# NOTE THE CLIFF AT 90 MW.  For Natrium a 90 MW shed is not enough to prevent
# UFLS and still costs the compute, so it lands at 152.5 MW total -- WORSE
# than shedding 60.  Shed size is NOT monotonic in outcome, which is the
# whole argument for sizing with margin rather than at the knee.
#
# SELECTED: 0.44 -> 110 MW at design intent.
#   * Clears UFLS on all three reactors with >= 136 mHz over the 59.3 pickup.
#   * Sits 10 % above the worst clearing point measured (Natrium, 100 MW),
#     which matters because A1.4-b and A1.5-b are still open load inputs.
#   * Costs 110 MW against the literal's 122.5 MW -- it saves 12.5 MW of
#     compute AND improves the nadir by about 1.0 Hz.  Strictly better.
#   * Avoids stage 2 entirely.  Reaching 58.5 Hz is a serious excursion, and
#     UFLS blocks latch: restoration is operator-paced, in small blocks,
#     minutes apart, on top of the same 10+ minute checkpoint restart.
# Rejected: 0.36 (90 MW) -- on the wrong side of the Natrium cliff.
#           0.40 (100 MW) -- clears, but by 68 mHz, with two load inputs open.
#           0.48 (120 MW) -- +10 MW for +65 mHz; margin already sufficient.
SHED_LOAD_FRACTION = 0.44    # "proportional": shed as a fraction of facility
                             # load.  Decision A4-c-2.  The historical literal
                             # was 0.24 (60 MW at 250 MW); see above for why
                             # that was the worst available choice.
SHED_FIXED_MW = 60.0         # "fixed": the historical literal, retained so
                             # the old behaviour can be reproduced on demand.
SHED_STORAGE_CREDIT = 0.80   # "deficit" only.  See the measurement above for
                             # why no constant here is defensible.  Band
                             # 0.11-0.88 measured; 0.80 is near the ceiling.
SHED_SECURITY_MARGIN = 1.05  # "deficit" only: shed 5 % beyond the bare
                             # deficit so the island RECOVERS rather than
                             # merely stops falling.  Band 1.00-1.15.


def _shed_deficit_mw(smr_key, total_load_mw, gpu_mw, decay_fraction,
                     islanded=True, bess_dynamic=True, tes_dynamic=True,
                     unit_trip=False):
    """(b) Shed sizing, replacing the hardcoded 60 MW literal.

    Three properties the literal did not have, common to ALL policies:

      * It SCALES with load.  The literal was 24 % of facility load at
        250 MW and 31 % at 193.3 MW, purely because the load moved.  A1.4-b
        and A1.5-b are still open and can only move it again.
      * It is ZERO WHEN GRID-TIED.  `run_s7_turbine_trip(islanded=False)`
        used to shed 60 MW -- 422 racks, 30,422 GPUs, 30 % of the fleet --
        against a healthy 138 kV tie that was going to serve it.  There is
        no deficit when the slack bus is present, so there is no shed.
      * It is CLAMPED TO THE GPU TIER.  A hard physical bound, not a policy:
        the shed acts on bus 8, and bus 8 cannot give up more than it
        carries.

    The policies differ only in magnitude.  See SHED_POLICY above.
    """
    if not islanded:
        return 0.0

    if SHED_POLICY == "postscram_deficit":
        # ── DECISION A4-c-3 (A5.2 re-derivation) ────────────────────────────
        # Shed the POST-SCRAM GENERATION DEFICIT, crediting firm generation
        # only.  A fixed fraction of load is wrong once the scram physics is
        # right, because what survives a scram is a property of the PLANT,
        # not of the campus:
        #
        #   shed = L - P_reactor_post_scram - P_TES        clamped to [0, gpu]
        #
        # Measured against the ANDES relay loop under corrected A5.2 physics:
        #     NuScale   250 - 231   -   0 =  19 MW   (measured optimum 0)
        #     Natrium   250 -  17.5 - 155 =  77.5 MW (measured optimum 80)
        #     BWRX-300  250 -   0   -   0 = 250 -> clamped to the GPU tier
        #
        # STORAGE IS DELIBERATELY NOT CREDITED, and that is the principle
        # rather than a fudge: the BESS arrests the TRANSIENT, the shed closes
        # the STEADY-STATE gap so the battery is never asked to hold it.  That
        # is the same division of labour A4.5 found ("bandwidth, not MW"), and
        # crediting nameplate storage here is what made the older "deficit"
        # policy return 0 MW for an island that measurably collapses.
        # Credit the SUSTAINED post-scram capacity, on the plant's RATED
        # output, not the instantaneous share of pre-event load.  A tripped
        # module's siblings pick up its share within minutes at 5 %/min, and
        # bridging that ramp is exactly what the BESS is for -- shedding
        # revenue load to cover a ramp the plant will complete on its own is
        # the over-shed A4-c-2 was written to avoid.  Measured: the
        # pre-event-output basis sheds 62.5 MW on NuScale where the measured
        # optimum is 0.
        p_r = SMR_PARAMS[smr_key]
        if unit_trip:
            p_gen = 0.0          # R-1: the turbine-generator itself trips
        elif p_r.get("turbine_survives_scram", True):
            p_gen = (float(p_r.get("post_scram_frac", decay_fraction))
                     * float(p_r["rated_mw"]))
        else:
            p_gen = 0.0
        p_firm = 0.0
        if (tes_dynamic and p_r.get("has_tes") and TES_RATED_MW >= 1.0):
            p_firm += TES_RATED_MW
        raw = total_load_mw - p_gen - p_firm
    elif SHED_POLICY == "fixed":
        raw = SHED_FIXED_MW
    elif SHED_POLICY == "proportional":
        raw = SHED_LOAD_FRACTION * total_load_mw
    elif SHED_POLICY == "deficit":
        p_storage = 0.0
        if bess_dynamic:
            if SLOW_BESS_RATED_MW >= 1.0:
                p_storage += SLOW_BESS_RATED_MW
            if FAST_BESS_RATED_MW >= 1.0:
                p_storage += FAST_BESS_RATED_MW
        if (tes_dynamic and SMR_PARAMS[smr_key].get("has_tes")
                and TES_RATED_MW >= 1.0):
            p_storage += TES_RATED_MW
        raw = SHED_SECURITY_MARGIN * (total_load_mw
                                      - decay_fraction * total_load_mw
                                      - SHED_STORAGE_CREDIT * p_storage)
    else:
        raise ValueError(f"unknown SHED_POLICY {SHED_POLICY!r}")

    return float(max(0.0, min(raw, gpu_mw)))


def _apply_load_shed(ss, shed_mw, t, tag, shunt_dev, pq_dev=None,
                     pq_base_mw=None):
    """(c) Apply a shed through whichever path the configured ZIP mix makes
    effective.  See the block comment above for why both are needed.

    The `p2p` share goes to the PQ (constant power responds to `Ppf`); the
    `p2i + p2z` share goes to the shunt.

    ── CORRECTED 2026-09-10, A2.10 ────────────────────────────────────────
    The first version of this split the other way -- `p2z` to the shunt and
    `1 - p2z` to the PQ -- on the stated grounds that constant-current load
    "has no clean ANDES handle of its own" and differs from constant power
    "by under 3 %" at our voltages.  BOTH HALVES OF THAT WERE WRONG, and it
    was caught by measuring a const-I run whose nadir came out WORSE than
    both const-Z and const-P, which is not physically possible:

        model      no-shed    shunt-shed    pq-shed
        const-Z    57.4008      59.1085     57.4003   <- no-op
        const-I    57.5075      59.1810     57.5071   <- no-op
        const-P    57.6135      59.2432     59.2135

    `Ppf` is dead for BOTH const-Z and const-I -- ANDES freezes each into its
    conversion at TDS init -- so the old split sent 100 % of a const-I shed
    into a dead path.  Not a 3 % error: a total no-op, and the eighth in this
    project.  Only the const-P share may use the PQ handle; everything else
    must go through the shunt, which acts under every mix.

    Residual approximation, declared: the const-I share is applied as
    constant IMPEDANCE, because ANDES offers no constant-current shed
    handle.  At the >= 0.95 pu this model operates in, a 5 % sag makes that
    share 0.9025 of nominal instead of 0.95 -- a ~5 % error ON THAT SHARE
    ONLY, and the shipped config has p2i = 0, so it is currently exact.
    """
    if shed_mw <= 1e-6:
        return
    try:
        f_p = float(ss.PQ.config.p2p)
    except Exception:
        f_p = 0.0                       # match ANDES's own default
    f_p = min(max(f_p, 0.0), 1.0)
    f_z = 1.0 - f_p                     # const-I folded in with const-Z

    if f_z > 1e-9 and shunt_dev is not None:
        ss.add("Alter", dict(idx=tag, model="Shunt", dev=shunt_dev,
                             src="g", method="=",
                             amount=round(-f_z * shed_mw / BASE_MVA, 6), t=t))

    if f_p > 1e-9 and pq_dev is not None and pq_base_mw is not None:
        # ── A5.2 BUGFIX: the PQ leg is ABSOLUTE, so it must accumulate ──────
        # `Alter ... src="Ppf" method="="` SETS the load, it does not subtract
        # from it.  Each shed therefore has to be computed against every shed
        # already applied to the same PQ device, or a later one silently
        # RESTORES an earlier one.
        #
        # That is exactly what happened: the SCRAM shed reduced PQ_GPU, then a
        # UFLS block recomputed `remaining` from the untouched `gpu_mw` and set
        # the load back UP.  Symptom, on Natrium under corrected A5.2 physics:
        # raising the SCRAM shed 110 -> 170 MW made the nadir WORSE, 57.21 ->
        # 56.33 Hz, because a bigger shed meant a bigger restoration.  A load
        # shed that deepens the nadir is not physical, which is what exposed it.
        #
        # Latent until A2.10: under the old p2z=1 the PQ leg was a no-op and
        # every shed went to an additive shunt, where this cannot happen.
        # The accumulator lives on the system object so no caller can forget
        # it -- the same single-point-of-control fix used for the storage pin.
        acc = float(getattr(ss, "_pq_shed_total_mw", 0.0)) + f_p * shed_mw
        ss._pq_shed_total_mw = acc
        remaining = max(0.0, pq_base_mw - acc)
        ss.add("Alter", dict(idx=f"{tag}_PQ", model=LOAD_MODEL_PE, dev=pq_dev,
                             src="Ppf", method="=",
                             amount=round(remaining / BASE_MVA, 6), t=t))


# ═════════════════════════════════════════════════════════════════════════════
#  REALISTIC SCRAM (FIX 1)
# ═════════════════════════════════════════════════════════════════════════════

def _apply_scram_v12(ss, smr_key, gen_pu, design, t0=10.0,
                     decay_fraction=DECAY_HEAT_FRACTION,
                     total_load_mw=None, gpu_mw=None, islanded=True,
                     bess_dynamic=True, tes_dynamic=True, trip_event="reactor"):
    """
    SCRAM with a physically capped turbine:
      1. VMAX -> decay_fraction * (pre-event mech power, machine base).
         The governor can no longer re-dispatch the scrammed unit when
         frequency falls (v11's flaw).
      2. wref0 lowered (as v11) so the output *ramps down* through the
         governor's own T1/T3 lag rather than stepping.
      3. A4-c: the GPU shed is DEFICIT-MATCHED (see _shed_deficit_mw) and
         applied through the ZIP-aware path (see _apply_load_shed).  The
         hardcoded 60 MW literal is gone.
    """
    p = SMR_PARAMS[smr_key]

    # ── R-1 (Track R): a Natrium REACTOR scram is not an electrical event ──
    # The turbine runs on the hot-salt tank; the reactor only stops heating it.
    # Nothing on the island changes in the window, so nothing is applied and
    # nothing is shed.  (Its worst single failure, a turbine trip, is a
    # separate study: run_turbine_trip.)
    if p.get("scram_is_electrical_event", True) is False:
        if trip_event != "unit":
            return
        # S7a under R-1: the LARGEST GENERATING UNIT trips -- for Natrium that
        # is the one turbine-generator, not the reactor.  Same physics as the
        # BWRX-300 machine trip: the machine leaves, the shed is deficit-matched.
        ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU",
                              dev="GENROU_SMR", t=t0))
        if design == "improved":
            if total_load_mw is None:
                total_load_mw = gen_pu * BASE_MVA
            if gpu_mw is None:
                gpu_mw = total_load_mw
            shed = _shed_deficit_mw(smr_key, total_load_mw, gpu_mw,
                                    decay_fraction=0.0, islanded=islanded,
                                    bess_dynamic=bess_dynamic,
                                    tes_dynamic=tes_dynamic, unit_trip=True)
            if gfm_on() and islanded:
                shed = max(0.0, min(shed, gpu_mw - GFM_CKPT_RETAIN_MW * _cs.K))
            _apply_load_shed(ss, shed, t0 + (GFM_SHED_DELAY_S if gfm_on() else 0.2),
                             "GPU_Shed", "Sh_GPU",
                             pq_dev="PQ_GPU", pq_base_mw=gpu_mw)
        return

    # ── R-2 (Track R): NuScale's trip is a machine trip, like BWRX-300's ────
    # One module's turbine trips (stop valves 0.1-0.3 s) and its generator
    # leaves the bus; the three-module machine stays, its governor and
    # headroom (R-3) carrying the pick-up.
    if R_TRIP_LIKE_FOR_LIKE and smr_key == "nuscale":
        ss.add("Toggle", dict(idx="SCRAM_M4_TRIP", model="GENROU",
                              dev="GENROU_M4", t=t0))
        if design == "improved":
            if total_load_mw is None:
                total_load_mw = gen_pu * BASE_MVA
            if gpu_mw is None:
                gpu_mw = total_load_mw
            shed = _shed_deficit_mw(smr_key, total_load_mw, gpu_mw, decay_fraction,
                                    islanded=islanded, bess_dynamic=bess_dynamic,
                                    tes_dynamic=tes_dynamic)
            _apply_load_shed(ss, shed, t0 + (GFM_SHED_DELAY_S if gfm_on() else 0.2),
                             "GPU_Shed", "Sh_GPU",
                             pq_dev="PQ_GPU", pq_base_mw=gpu_mw)
        return

    # ── A5.2: does a synchronous machine survive this plant's scram? ────────
    # Reactor trip and turbine trip are interlocked in essentially every
    # commercial plant, so for a SINGLE-UNIT plant the machine leaves the bus
    # within seconds and the island loses its only grid-forming source.  That
    # is not a bounding case -- it is the base case, and modelling it as a
    # capped-but-online turbine hands the plant output it cannot produce.
    # Per-reactor basis is in andes_base_v13.SMR_PARAMS.
    if not p.get("turbine_survives_scram", True):
        ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU",
                              dev="GENROU_SMR", t=t0))
        if design == "improved":
            if total_load_mw is None:
                total_load_mw = gen_pu * BASE_MVA
            if gpu_mw is None:
                gpu_mw = total_load_mw
            shed = _shed_deficit_mw(smr_key, total_load_mw, gpu_mw,
                                    decay_fraction=0.0, islanded=islanded,
                                    bess_dynamic=bess_dynamic,
                                    tes_dynamic=tes_dynamic)
            if gfm_on() and islanded:
                # G5: with a former the checkpoint is held (C-P1), as in G2
                shed = max(0.0, min(shed, gpu_mw - GFM_CKPT_RETAIN_MW * _cs.K))
            _apply_load_shed(ss, shed, t0 + (GFM_SHED_DELAY_S if gfm_on() else 0.2),
                             "GPU_Shed", "Sh_GPU",
                             pq_dev="PQ_GPU", pq_base_mw=gpu_mw)
        return

    # A5.2: the surviving-turbine fraction is per reactor, not shared.  It was
    # a single 0.30 "stored steam bridge" for all three, which understated
    # NuScale (3 of 4 modules keep running -> 0.75) by a factor of 2.5.
    decay_fraction = float(p.get("post_scram_frac", decay_fraction))

    sn_m = machine_sn(p)
    # ANDES converts TGOV1 power params/limits to SYSTEM base at setup
    # (verified: VMAX=0.9 machine pu reads back as 0.9*Sn/mva after setup),
    # so Alter amounts must be given in system-base pu.
    vmax_scram = max(0.01, decay_fraction * gen_pu)        # system pu

    ss.add("Alter", dict(idx="SCRAM_vmax", model="TGOV1N", dev="GOV_SMR",
                         src="VMAX", method="=",
                         amount=round(vmax_scram, 5), t=t0))

    R_sys = p["R"] * BASE_MVA / sn_m                       # R on system base
    wref_target = 1.0 - (1.0 - decay_fraction) * gen_pu * R_sys
    ss.add("Alter", dict(idx="SCRAM_wref", model="TGOV1N", dev="GOV_SMR",
                         src="wref0", method="=",
                         amount=round(wref_target, 5), t=t0))

    if design == "improved":
        if total_load_mw is None:
            total_load_mw = gen_pu * BASE_MVA
        if gpu_mw is None:
            gpu_mw = total_load_mw      # no tier split supplied; clamp is loose
        shed = _shed_deficit_mw(smr_key, total_load_mw, gpu_mw, decay_fraction,
                                islanded=islanded, bess_dynamic=bess_dynamic,
                                tes_dynamic=tes_dynamic)
        _apply_load_shed(ss, shed, t0 + (GFM_SHED_DELAY_S if gfm_on() else 0.2),
                         "GPU_Shed", "Sh_GPU",
                         pq_dev="PQ_GPU", pq_base_mw=gpu_mw)


# ═════════════════════════════════════════════════════════════════════════════
#  SCENARIO RUNNERS
# ═════════════════════════════════════════════════════════════════════════════

def run_s2_islanding(smr_key, design="improved", load=None,
                     avr_enabled=True, bess_dynamic=True,
                     return_system=False):
    if not _ANDES_OK:
        return None
    ld = load or v10.LOAD_S2
    gpu_pu = ld["gpu_mw"] / BASE_MVA

    ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                    ld["bop_mw"], design=design, extra_shunts=["Sh_Osc"],
                    avr_enabled=avr_enabled, bess_dynamic=bess_dynamic,
                    tes_dynamic=False)
    v10._apply_island(ss, t_island=5.0)
    v10._apply_gpu_oscillation(ss, gpu_pu, t_start=15.0)
    res = run_tds(ss, tf=100.0)
    return (res, ss) if return_system else res


def run_s7_scram(smr_key, design="improved", load=None,
                 avr_enabled=True, bess_dynamic=True, tes_dynamic=True,
                 decay_fraction=DECAY_HEAT_FRACTION, return_system=False,
                 try_reconnect=True, relays=True, trip_event="reactor"):
    """
    S7 with corrected physics.

    Reconnect handling: with the SCRAM properly capped (FIX 1), the island
    settles ~0.4-0.5 Hz below the grid.  Re-closing the tie at that slip is
    physically inadmissible (an IEEE 1547 / C37 sync-check relay would
    block it) and the DAE solver correctly diverges on the attempt.  v11
    only "survived" reconnect because its scrammed reactor re-dispatched
    itself back toward 60 Hz.  v12 therefore attempts the reclose; if the
    TDS diverges at the reclose instant, it re-runs the scenario as a
    continued island and reports info["reconnect_blocked"] = True.
    """
    if not _ANDES_OK:
        return None
    ld = load or v10.LOAD_S7
    gen_pu = sum(ld.values()) / BASE_MVA
    shunts = ["Sh_GPU"] if design == "improved" else []

    def _build(with_reclose):
        ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design=design, extra_shunts=shunts,
                        avr_enabled=avr_enabled, bess_dynamic=bess_dynamic,
                        tes_dynamic=tes_dynamic)
        v10._apply_island(ss, t_island=5.0)
        _apply_scram_v12(ss, smr_key, gen_pu, design, t0=10.0,
                         decay_fraction=decay_fraction,
                         total_load_mw=sum(ld.values()), gpu_mw=ld["gpu_mw"],
                         islanded=True, bess_dynamic=bess_dynamic,
                         tes_dynamic=tes_dynamic, trip_event=trip_event)
        if with_reclose:
            v10._apply_reconnect(ss, t_recon=50.0)
        return ss

    info = dict(reconnect_attempted=bool(try_reconnect),
                reconnect_blocked=False, relay_events=[])
    total_mw = sum(ld.values())

    def _run(with_reclose):
        if relays:
            def _bf(extra):
                ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"],
                                ld["net_mw"], ld["bop_mw"], design=design,
                                extra_shunts=shunts + extra,
                                avr_enabled=avr_enabled,
                                bess_dynamic=bess_dynamic,
                                tes_dynamic=tes_dynamic)
                v10._apply_island(ss, t_island=5.0)
                _apply_scram_v12(ss, smr_key, gen_pu, design, t0=10.0,
                                 decay_fraction=decay_fraction,
                                 total_load_mw=total_mw, gpu_mw=ld["gpu_mw"],
                                 islanded=True, bess_dynamic=bess_dynamic,
                                 tes_dynamic=tes_dynamic, trip_event=trip_event)
                if with_reclose:
                    v10._apply_reconnect(ss, t_recon=50.0)
                return ss
            # F2-c FIX 3: `return_signal=True` so the run RECORDS which meter
            # the relay column came from.  A relay result and a frequency
            # result measured on different signals must say so -- they are
            # both correct and they are not the same quantity.
            t, f, vb, ev, rinfo = run_with_relays(_bf, 70.0, total_mw,
                                                  ld["gpu_mw"],
                                                  return_signal=True)
            info["relay_events"] = ev
            info.update(rinfo)
            return (t, f, vb), None
        ss = _build(with_reclose)
        return run_tds(ss, tf=70.0), ss

    if try_reconnect:
        try:
            res, ss = _run(True)
            return (res, ss, info) if return_system else (res, info)
        except TDSFailed:
            info["reconnect_blocked"] = True   # sync-check would block

    res, ss = _run(False)
    return (res, ss, info) if return_system else (res, info)


# ═════════════════════════════════════════════════════════════════════════════
#  S8: THREE-PHASE BUS FAULT + CRITICAL CLEARING TIME (gap #2 fix)
# ═════════════════════════════════════════════════════════════════════════════
#
#  S2/S7 are power-balance events; S8 is the short-circuit class that the
#  Sprint-1 AVR and the inverter ride-through logic exist for.  A 3-phase
#  fault is applied at a bus (default: bus 4, DataCentre MV), held for
#  t_clear seconds, then cleared.  Stability = machine stays synchronized
#  and frequency recovers; instability = pole slip / solver divergence.
#
#  Critical clearing time (CCT) is found by sweeping t_clear.

FAULT_T0 = 5.0            # fault application time (s)
FAULT_XF = 0.03           # fault reactance. A truly bolted fault (1e-4) makes
                          # the algebraic system singular at fault-on (ANDES
                          # docs warn of this); 0.03 pu still collapses the
                          # faulted bus to ~0.07 pu — severe and solvable.
S8_TF    = 25.0           # simulation horizon
S8_H     = 1.0 / 240.0    # fault dynamics need a finer step than 1/60


def run_s8_fault(smr_key, t_clear_s, fault_bus=4, islanded=True,
                 design="improved", load=None,
                 bess_dynamic=True, tes_dynamic=True, return_system=False):
    """Apply a 3-phase fault at `fault_bus` for `t_clear_s` seconds.

    Returns (t, f, v_buses, stable).  stable=False when the TDS diverges
    (numerical proxy for loss of synchronism) or frequency fails to
    recover to within 1 Hz of 60 in the final 3 s.
    """
    if not _ANDES_OK:
        return None
    ld = load or v10.LOAD_S7
    ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                    ld["bop_mw"], design=design, extra_shunts=[],
                    avr_enabled=True, bess_dynamic=bess_dynamic,
                    tes_dynamic=tes_dynamic)
    if islanded:
        v10._apply_island(ss, t_island=1.0)
    ss.add("Fault", dict(idx="F_S8", bus=fault_bus, tf=FAULT_T0,
                         tc=FAULT_T0 + t_clear_s, xf=FAULT_XF, rf=0.0))
    try:
        t, f, vb = run_tds(ss, tf=S8_TF, v_floor=-1.0, h=S8_H)
    except TDSFailed:
        if return_system:
            return None, None, None, False, ss
        return None, None, None, False
    tail = f[t >= (S8_TF - 3.0)]
    stable = bool(np.all(np.isfinite(tail)) and np.max(np.abs(tail - FN)) < 1.0)
    if return_system:
        return t, f, vb, stable, ss
    return t, f, vb, stable


def find_cct(smr_key, fault_bus=4, islanded=True,
             cycles_grid=(2, 4, 6, 8, 10, 12, 15, 18, 21, 24, 30),
             **kwargs):
    """Sweep clearing time (in 60 Hz cycles) and return
    (cct_cycles_lo, cct_cycles_hi, results) — the last stable and first
    unstable clearing times bracketing the CCT."""
    results = []
    last_stable, first_unstable = None, None
    for cyc in cycles_grid:
        t_clear = cyc / FN
        out = run_s8_fault(smr_key, t_clear, fault_bus=fault_bus,
                           islanded=islanded, **kwargs)
        stable = out[3]
        nadir = float(np.min(out[1])) if stable and out[1] is not None else None
        vmin = float(np.min(out[2])) if stable and out[2] is not None else None
        results.append(dict(cycles=cyc, t_clear_s=round(t_clear, 4),
                            stable=stable, nadir_hz=nadir, v_min_pu=vmin))
        if stable:
            last_stable = cyc
        else:
            first_unstable = cyc
            break
    return last_stable, first_unstable, results


# ═════════════════════════════════════════════════════════════════════════════
#  PROTECTION-IN-LOOP (gap #4 fix): UFLS + GPU undervoltage relays
# ═════════════════════════════════════════════════════════════════════════════
#
#  ANDES 1.10 has no condition-triggered relay model, so relays are coupled
#  by fixed-point iteration (same pattern as Sprint 3b's cooling loop):
#  run the TDS, scan the trace for relay pickups, schedule the corresponding
#  shed as Alters at the detected times, re-run; repeat until the event set
#  is self-consistent (relays LATCH — events are only ever added).
#
#  Settings (all parameterized, with basis):
#    UFLS: NERC PRC-006-style regional scheme — stage pickups at 59.3 and
#    58.5 Hz with a 6-cycle (0.1 s) intentional delay; block sizes 10% and
#    15% of facility load, applied to the GPU bus (the only discretionary
#    load tier in an AI data center).
#    GPU undervoltage: ITIC/CBEMA curve.  Pre-Track R: below 0.70 pu for
#    0.5 s, UV_TRIP_FRAC = 0.5 ("half the fleet behind a UPS layer" -- a layer
#    A2.4-b never chose).  Under R-5: the whole GPU load drops, after 0.5 s
#    below 0.70 pu or 20 ms below 0.50 pu (PSU hold-up).
#    RESTORATION IS NOT SIMULATED: PRC-006 restoration is operator-paced
#    (small blocks, minutes apart, only after f >= ~59.8 Hz holds) — outside
#    the TDS horizon.  Sheds latch; restoration belongs to the dispatch /
#    economics layer (GPU checkpoint restart ~10+ min).

UFLS_STAGES = [
    # (name, pickup_hz, delay_s, shed_frac_of_total_load)
    ("UFLS_S1", 59.3, 0.100, 0.10),
    ("UFLS_S2", 58.5, 0.100, 0.15),
]
UV_TRIP_V_PU    = 0.70    # ITIC dropout threshold
UV_TRIP_T_S     = 0.500   # was 0.020.  A2.6 finding: 20 ms was the WRONG ROW of
                          # the ITIC curve.  ITIC's 20 ms applies to a COMPLETE
                          # 0 V DROPOUT.  At 0.70 pu the governing rows are ITIC
                          # "sag to 70 %, 0.5 s" and ERCOT NOGRR 282 / NPRR 1308
                          # "0.50-0.80 pu, ride through 0.5 s minimum", which
                          # binds this site at >= 75 MW (A4.1).  The element was
                          # therefore set 25x too fast FOR ITS OWN STATED BASIS
                          # and as written violated the Large Electronic Load
                          # ride-through obligation.
                          # Direction: the model now trips LESS, so anything
                          # that passed before still passes.  What can change is
                          # a run that previously SHED and now does not -- the
                          # sweep must be re-run.
                          # See Track A/A2_6_protection_recheck.md.

# ── A4.6 NOTE — the over-frequency element is NOT actuated ──────────────────
# andes_of.py SCANS a finished trace for IEEE 1547 / PRC-024 crossings.  It is
# called post-hoc in v13_full_pipeline (of_prot.scan(t_a, f_a)) and is NOT part
# of the run_with_relays fixed-point loop, which handles only UFLS and the GPU
# undervoltage element.  So in the 27 BWRX-300 x S6 runs the inverters trip in
# the REPORT while the SIMULATION continues with the storage connected and
# regulating.  This is NOT marginal: the S6 x BWRX-300 excursion sits above
# 62.0 Hz for 1.200 s against an OF2 requirement of 0.16 s + 50 ms measurement
# window = 0.21 s, i.e. 5.7x over.
# Detection inside run_with_relays works (verified: OF_STORAGE picks up at
# t = 14.643 s and latches correctly).  ACTUATION does not: toggling the plant
# tie line islands the plant bus and the TDS fails; toggling REGCA1, toggling
# the PV, and altering REECA1 PMAX/PMIN to 0 all leave the trace bit-identical.
# Finding the handle that actually blocks the converter is a modelling task,
# not a scoring change.  Deliberately left UNIMPLEMENTED rather than shipped as
# a no-op that looks wired in.  See Track A/A4_6_of_actuation.md.
UV_TRIP_FRAC    = 0.50    # fraction of GPU load lost (rest behind UPS layer)
# ── R-5 (Track R): VOLTAGE-DEPENDENT POWER-SUPPLY DROPOUT, NO UPS ──────────
# A2.4-b chose NO UPS and NO rack battery, so nothing on bus 8 rides through
# behind anything: the 0.50 above credited a layer that does not exist.  The
# panel split on the 0.5 s delay; both halves are kept, each where it holds:
#   * a PARTIAL sag (to ~0.70 pu): the supply keeps drawing current and rides
#     the ITIC 70 % / 0.5 s row (ERCOT NOGRR 282) -- UV_TRIP_V_PU / UV_TRIP_T_S;
#   * a DEEP sag or zero-volt fault: the supply runs on its DC-link hold-up,
#     10-33 ms (A2.4 sec 2, rectload.py) -- UV_DEEP_V_PU for UV_DEEP_T_S.
# Either way the whole GPU load on the bus drops (fraction 1.0).
R_PSU_DROPOUT = _os_fp.environ.get("R_PSU_DROPOUT", "1") != "0"
UV_DEEP_V_PU = 0.50          # ASSUMED knee of the hold-up region
UV_DEEP_T_S  = 0.020         # PSU DC-link hold-up, 10-33 ms (A2.4) -- low end
if R_PSU_DROPOUT:
    UV_TRIP_FRAC = 1.0
RELAY_MAX_ITER  = 4
GPU_BUS_COL     = 7       # bus 8 -> column index 7 in v_buses


def _first_sustained(t, below, hold_s):
    """Start time of the first run of `below` that lasts at least `hold_s`,
    or None.  Every run is scanned, not just the first one.

    L-12 (code audit, 16 Oct 2026): the run length is t[j] - t[i] on the solver
    grid, so it is resolved to +-1 step: 33 ms at the sweep step (1/30 s),
    a third of the 100 ms UFLS delay.  A dip "shorter than 100 ms" in any note
    is a statement at that resolution."""
    i = 0
    while i < len(t):
        if below[i]:
            j = i
            while j < len(t) and below[j]:
                j += 1
            if t[min(j, len(t)-1)] - t[i] >= hold_s:
                return t[i]
            i = j
        else:
            i += 1
    return None


def _scan_relay_events(t, f, v_buses, total_load_mw, gpu_mw, events):
    """Scan a finished trace for relay pickups not already in `events`.
    Returns list of new events: dict(name, t, shed_mw)."""
    new = []
    have = {e["name"] for e in events}
    # UFLS stages on frequency with intentional delay
    for name, pickup, delay, frac in UFLS_STAGES:
        if name in have:
            continue
        t0 = _first_sustained(t, f < pickup, delay)
        if t0 is not None:
            new.append(dict(name=name, t=float(t0 + delay),
                            shed_mw=round(frac * total_load_mw, 2)))
    # GPU undervoltage (ITIC).  M-1 (code audit, 16 Oct 2026): this used to
    # examine only the FIRST sub-0.70 pu sample's run; a short sag followed by a
    # sustained one (an S7 island dip, then the post-scram sag) never tripped.
    # It now scans every sag, like the UFLS stages above.  No stored window
    # moved: across the 2,359 converged relay-loop windows in acache only 6 sag
    # below 0.70 pu at all, each once (Track A/M_L_audit_fixes_20261016.md).
    if "UV_GPU" not in have:
        cands = []
        t0 = _first_sustained(t, v_buses[:, GPU_BUS_COL] < UV_TRIP_V_PU, UV_TRIP_T_S)
        if t0 is not None:
            cands.append(float(t0 + UV_TRIP_T_S))
        if R_PSU_DROPOUT:                                               # R-5
            t1 = _first_sustained(t, v_buses[:, GPU_BUS_COL] < UV_DEEP_V_PU, UV_DEEP_T_S)
            if t1 is not None:
                cands.append(float(t1 + UV_DEEP_T_S))
        if cands:
            new.append(dict(name="UV_GPU", t=min(cands),
                            shed_mw=round(UV_TRIP_FRAC * gpu_mw, 2)))
    return new


def _schedule_relay_events(ss, events, gpu_mw=None):
    """Add latching shed Alters for relay events.

    A4-c (c): routed through `_apply_load_shed` so UFLS blocks follow the
    configured ZIP mix like every other shed.  Under the shipped p2z=1 this
    is bit-identical to the previous shunt-only code.

    A5.2: the running total that used to live here was WRONG and is gone.
    It started at zero, so it accounted for earlier UFLS stages but not for
    the SCRAM shed already applied to the same PQ device by
    `_apply_scram_v12` -- and a UFLS Alter then restored it.  Accumulation is
    now owned by `_apply_load_shed` via `ss._pq_shed_total_mw`, which sees
    every shed on the system regardless of who applied it.
    """
    for k, e in enumerate(events):
        _apply_load_shed(ss, e["shed_mw"], round(e["t"], 4),
                         f"RLY_{e['name']}", f"Sh_{e['name']}",
                         pq_dev="PQ_GPU", pq_base_mw=gpu_mw)


# ═════════════════════════════════════════════════════════════════════════════
#  F2-c FIX 3 — THE RELAY LOOP READS THE ISLAND, NOT THE ROTOR
# ═════════════════════════════════════════════════════════════════════════════
#
#  `run_with_relays` scanned the trace `run_tds` returns, which is
#  `GENROU.omega` -- the synchronous machine's ROTOR SPEED.  A real UFLS relay
#  measures a PT on the load bus, never the generator rotor, and the two part
#  company exactly when the machine is CAPPED BY A SCRAM BUT NOT TRIPPED: the
#  rotor decouples and coasts on its own equations while the island falls away
#  underneath it.  Measured in F2-a section 7.2:
#
#      case A0 gfm   island 58.2463 Hz   rotor 59.9969 Hz   1750.6 mHz apart
#      case A3 gfm   island 59.0781 Hz   rotor 59.9987 Hz    920.6 mHz apart
#
#  On the island signal both cases cross UFLS stage 1 AND stage 2.  On the
#  rotor signal the relay loop reported NO UFLS AT ALL.  C2-int fixed
#  `island_freq`; this function was left one layer downstream still reading
#  the rotor, which is the same defect the project has now found at four
#  different layers: one decision landing in one layer and not the other.
#
#  THIS IS A RE-BASELINE, NOT A BUG FIX.  It can move any case where the two
#  signals straddle a pickup threshold, and Natrium x S7 sits deliberately
#  close to the 59.3 Hz stage-1 line (freeze memo section 5: the nadir
#  "asymptotes just below the pickup").  The size of the shift is measured in
#  `Track F/F2_c_prerun_fixes.md`, not assumed.
#
#  ── THE FALLBACK QUESTION, DECIDED ───────────────────────────────────────
#  `island_freq` falls back to GENROU.omega when no BusFreq meter exists, and
#  says so in its return value.  A silent fallback here would give a relay
#  loop that LOOKS wired to the island and is, in the published configuration,
#  still reading the rotor -- an inert path with a correct-looking name, which
#  is this project's single most recurrent failure mode and the reason
#  `island_freq_discriminates` exists at all.
#
#  So the relay path REFUSES the fallback: if the scan signal is not BusFreq
#  it raises, it does not degrade.  And to make that refusal unreachable
#  rather than merely threatened, this function ADDS THE METERS ITSELF, on
#  the system `build_fn` returns and before `run_tds` calls `setup()`.  The
#  guarantee is then structural: there is no way to call the relay loop and
#  have it quietly measure the wrong thing.
#
#  `RELAY_SIGNAL = "rotor"` reproduces the pre-F2-c behaviour exactly and
#  exists so the re-baseline can be MEASURED as a difference rather than
#  argued about.  It is not a supported operating mode.
RELAY_SIGNAL   = "island"    # "island" (BusFreq, correct) | "rotor" (pre-F2-c)
RELAY_BUS      = 8           # GPU DC bus -- where the UFLS blocks actually are


class RelaySignalUnavailable(TDSFailed):
    """The relay loop was asked for the island signal and could not get it.
    Deliberately a hard failure: see the note above on silent fallback."""


def _ensure_island_meters(ss):
    """Add the BusFreq island meters if they are not already there.  Must run
    BEFORE `setup()`, which `run_tds` calls.  Idempotent, because
    `build_9bus` already adds them whenever a grid-forming former is wired
    in and adding a duplicate `idx` would abort the build."""
    have = set()
    if hasattr(ss, "BusFreq") and getattr(ss.BusFreq, "n", 0):
        have = {str(x) for x in ss.BusFreq.idx.v}
    if f"BF_ISL{RELAY_BUS}" not in have:
        add_island_meters(ss)
        return True
    return False


def run_with_relays(build_fn, tf, total_load_mw, gpu_mw,
                    v_floor=0.5, h=None, max_iter=RELAY_MAX_ITER,
                    relay_signal=None, return_signal=False):
    """Fixed-point relay coupling.  `build_fn(extra_shunts)` must return a
    fully-disturbed system ready for run_tds; relay shunts are passed in
    via extra_shunts and scheduled here.

    The relays scan the ISLAND frequency (BusFreq at bus 8), not the machine
    rotor -- see the block comment above for why, and for why the fallback is
    refused rather than taken.

    Returns (t, f, v_buses, events), where `f` is still the ROTOR trace, so
    every downstream frequency metric keeps the signal it was defined on and
    this change does not silently re-baseline `f_min_hz` as well.  Pass
    `return_signal=True` for a fifth element carrying the signal actually
    scanned and both nadirs -- because a run whose relay column and frequency
    column come from different meters must say so."""
    sig = (relay_signal or RELAY_SIGNAL)
    if sig not in ("island", "rotor"):
        raise ValueError(f"relay_signal must be 'island' or 'rotor', got {sig!r}")
    relay_shunts = [f"Sh_{n}" for n, *_ in UFLS_STAGES] + ["Sh_UV_GPU"]
    events = []
    info = {}
    for it in range(max_iter):
        ss = build_fn(relay_shunts)
        if sig == "island":
            _ensure_island_meters(ss)
        _schedule_relay_events(ss, events, gpu_mw=gpu_mw)
        t, f, vb = run_tds(ss, tf=tf, v_floor=v_floor, h=h)
        if sig == "island":
            f_relay, src = island_freq(ss, bus=RELAY_BUS)
            if src != "BusFreq":
                # Unreachable by construction (the meters are added above).
                # Kept because "unreachable" is a claim, and this project has
                # been wrong about that claim before.
                raise RelaySignalUnavailable(
                    "relay loop asked for the island signal and got "
                    f"{src!r}; refusing to scan relays on a rotor trace "
                    "(F2-c FIX 3 -- a tripped or capped rotor coasts and "
                    "reports a healthy number forever)")
        else:
            f_relay, src = f, "GENROU.omega"
        info = dict(relay_signal=src, relay_bus=RELAY_BUS,
                    f_min_relay_hz=float(np.nanmin(f_relay)),
                    f_min_rotor_hz=float(np.nanmin(f)),
                    signal_divergence_mhz=float(
                        np.nanmax(np.abs(np.asarray(f_relay) - np.asarray(f))) * 1e3),
                    iterations=it + 1)
        new = _scan_relay_events(t, f_relay, vb, total_load_mw, gpu_mw, events)
        if not new:
            return (t, f, vb, events, info) if return_signal else (t, f, vb, events)
        # Admit only the EARLIEST new event per iteration: a stage-1 shed
        # may prevent stage 2 from ever picking up, so later events must be
        # re-detected on the protected trace (causality).
        new.sort(key=lambda e: e["t"])
        events.append(new[0])
        events.sort(key=lambda e: e["t"])
    return (t, f, vb, events, info) if return_signal else (t, f, vb, events)


# ═════════════════════════════════════════════════════════════════════════════
#  S7T: TURBINE-GENERATOR TRIP BOUNDING CASE (gap #8)
# ═════════════════════════════════════════════════════════════════════════════
#
#  The S7 SCRAM scenario assumes the turbine-generator REMAINS online after
#  the reactor trips — that assumption is where both the 30% stored-steam
#  bridge and (for Natrium) the TES discharge path come from, since the TES
#  salt loop discharges through the same turbine.  S7T is the bounding
#  case where the turbine trips WITH the reactor: the island loses its
#  stored steam, its TES path, and its only grid-forming source in one
#  event.  With grid-following-only storage, the expected islanded outcome
#  is collapse; the grid-tied outcome is survivable (slack becomes the
#  former).  Implemented as a Toggle on the GENROU at the SCRAM instant.

def run_s7_turbine_trip(smr_key, islanded=True, design="improved",
                        load=None, return_system=False):
    """Returns (t, f, v_buses, survived).  survived=False means the TDS
    diverged after the trip — the numerical signature of island collapse
    (no synchronous source remains to form the grid)."""
    if not _ANDES_OK:
        return None
    ld = load or v10.LOAD_S7
    ss = build_9bus(smr_key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                    ld["bop_mw"], design=design,
                    extra_shunts=["Sh_GPU"], avr_enabled=True,
                    bess_dynamic=True, tes_dynamic=True)
    if islanded:
        v10._apply_island(ss, t_island=5.0)
    # reactor SCRAM and turbine-generator trip together
    ss.add("Toggle", dict(idx="T_TG_TRIP", model="GENROU",
                          dev="GENROU_SMR", t=10.0))
    if design == "improved":
        # A4-c: deficit-matched, and ZERO when grid-tied.  The old hardcoded
        # 60 MW fired here even with `islanded=False`, dropping 30 % of the
        # fleet against a healthy 138 kV tie.  decay_fraction=0.0 because in
        # S7T the turbine trips WITH the reactor -- there is no stored-steam
        # bridge and no TES path, so post-event generation is zero.
        shed = _shed_deficit_mw(smr_key, sum(ld.values()), ld["gpu_mw"],
                                decay_fraction=0.0, islanded=islanded,
                                bess_dynamic=True, tes_dynamic=True)
        _apply_load_shed(ss, shed, 10.2, "GPU_Shed", "Sh_GPU",
                         pq_dev="PQ_GPU", pq_base_mw=ld["gpu_mw"])
    try:
        t, f, vb = run_tds(ss, tf=30.0, v_floor=-1.0)
        survived = True
    except TDSFailed:
        t, f, vb, survived = None, None, None, False
    if return_system:
        return t, f, vb, survived, ss
    return t, f, vb, survived


# ═════════════════════════════════════════════════════════════════════════
#  C2-int (2026-09-17) — ISLAND FREQUENCY MEASUREMENT AND THE GRID-FORMING
#  FORMER, moved in from Track C so both sit under the regression gate.
#
#  WHY THE MEASUREMENT MATTERS (C2.0-a):  run_tds reports GENROU.omega, the
#  synchronous machine's ROTOR SPEED.  That is correct while the machine is
#  in service, which is every case in the A6.0 sweep.  It is WRONG the
#  instant the machine trips and something else holds the island up: a
#  disconnected rotor coasts on its own equations and reports a healthy
#  number forever.  Measured during C1: 59.9979 Hz across a 190 MW swing in
#  which the island itself moved 10 Hz.
# ═════════════════════════════════════════════════════════════════════════

# ── The step the SWEEP runs at (C2-int, 2026-09-17) ──────────────────────
# ANDES_DT (1/60) is what run_tds INTENDED; 1/30 is what it actually used for
# six sweeps, because the step was written to a non-key.  Pinned here so the
# defect fix does not silently re-baseline every published result.  Q13: the
# difference is immaterial for grid-following cases (nadirs move < 2 mHz).
ANDES_TSTEP_SWEEP      = 1 / 30.0
ANDES_TSTEP_GRIDFORMED = 1 / 240.0   # C2.3-a convergence study

# ── Track G G5 (2026-10-06): the grid-forming CATALOGUE OPTION — OFF BY DEFAULT ──
# Nathan: "a full run of both architectures, all SMR/ESS iterations, all campus
# sizes", with the G2 minimum grid-forming inverter added as a 10th slow-storage
# option.  The sweep never switched the former on (F2-a); this is the switch.
#
# GFM_SLOW_DEFAULT_MW = None  ->  every code path below is the published one.
# Set to an inverter rating (MW) for ONE run and the run becomes the G2 design:
#   * build_9bus puts a REGF1 former of that rating at bus 5 / plant bus 10 in
#     place of the grid-following slow plant (the F2-a keyword), with island
#     meters; above the reactor rating the former carries the pre-trip excess
#     (G1 handoff #2, as in G2);
#   * run_tds runs at the grid-formed step 1/240 s (C2.3-a), installs the
#     former's anti-windup + restoration (C2.1), REPORTS THE ISLAND SIGNAL
#     (BusFreq, bus 8) as the frequency trace -- a tripped rotor coasts and
#     reports a healthy number forever (C2.0) -- and records the former's peak
#     output against its 1.2 pu verdict (C2.1);
#   * the scram shed lands at 20 ms (D-2, the transfer trip the former was sized
#     with) and a single-unit plant keeps the 58.7 MW checkpoint (C-P1) rather
#     than shedding the whole GPU tier -- the basis every G2 inverter minimum was
#     measured on.
# Guarded by regression check `gfm_option_switch` (off path untouched, on path
# does all of the above).
GFM_SLOW_DEFAULT_MW = None
GFM_SHED_DELAY_S = 0.020
GFM_CKPT_RETAIN_MW = 58.7          # x campus K; 58.7 MW IT checkpoint at the rack PDU. RECTIFIER_EFF = 1.0
                                   # (A1.1): no conversion stage between the 480 VAC GPU bus and the PDU.
                                   # Was 58.7 / 0.945 = 62.1 MW (audit 14 Oct 2026); 0.945 was the
                                   # 199.9 / 211.4 load-figure ratio, not an efficiency. Reverted 14 Oct 2026.
GFM_I_LIMIT_PU = 1.2
GFM_LAST = {}                      # peak_pu of the most recent run_tds

# ── FP-3 (Final processes, 17 Oct 2026): the current limit is a CONTROL ──────
# Until 17 Oct the 1.2 pu limit was a verdict applied after the run, because no
# ANDES REGF model bounds Id/Iq (c2_1_former note 5) -- optimistic about what a
# real unit does once it reaches its limit.  With the switch on the former is
# REGF1L (regf1l.py): REGF1 with its outer-PI current references bounded at
# GFM_I_LIMIT_PU of the device rating, d-axis (real power) priority, anti-windup.
# Past the limit the unit is a current source; in a constant-power island only
# load shedding can then reduce what it carries, and the run shows whatever
# follows -- a deeper sag, a relay operation or a collapse -- instead of a
# 30-point verdict standing in for it.  0 = the published REGF1 + verdict path.
GFM_ILIM_IN_LOOP = _os_fp.environ.get("GFM_ILIM_IN_LOOP", "1") != "0"


if GFM_ILIM_IN_LOOP:
    # REGF1L must be registered before the first andes.System is built.
    import regf1l as _regf1l
    _regf1l.register()

# ── FP-12 (21 Oct 2026): rectifier load ──────────────────────────────────────
# Under the switch all four load tiers are PQR (rectload.py): constant power
# above RECT_VBRK_PU, falling to zero at zero volts below it.  GPU rectifiers,
# network PSUs and cooling VFDs are power-electronic; BOP (0.3 MW: LED lighting,
# offices, security) is too, and it must be -- a 0.3 MW constant-power load
# behind L_BOP's 64 pu cannot be served at a faulted MV bus, and was alone enough
# to make every fault unsolvable (FP-7, found here).  The ZIP mix (A2.10-a,
# constant power) applies to PQR as to PQ.
RECTIFIER_LOAD = _os_fp.environ.get("RECTIFIER_LOAD", "1") != "0"   # published from FP2 (22 Oct)
RECT_VBRK_PU = 0.70
LOAD_MODEL_PE = "PQR" if RECTIFIER_LOAD else "PQ"
if RECTIFIER_LOAD:
    import rectload as _rectload
    _rectload.register()


def former_model(ss):
    """The grid-forming model actually in this build (REGF1L or REGF1), or None."""
    for name in ("REGF1L", "REGF1"):
        m = getattr(ss, name, None)
        if m is not None and m.n > 0:
            return m
    return None


def gfm_on():
    return GFM_SLOW_DEFAULT_MW is not None

GFM_XF   = 0.05     # filter reactance, pu on the DEVICE base (z=True: set pre-setup)
GFM_RF   = 0.06     # virtual resistance — C2-a Rev B, measured free
GFM_DROOP_DEV = 0.02    # frequency droop, 2 % on the DEVICE's own rating
GFM_QDRP_DEV  = 0.045   # voltage droop, 4.5 % on the DEVICE's own reactive rating
GFM_DW_LIM_HZ = 3.0     # frequency-deviation limiter (ANDES default is ±11.94)


def gfm_wdrp_sys(sn_mw, droop_dev=GFM_DROOP_DEV):
    """REGF1's `wdrp` multiplies a SYSTEM-base power error and carries no base
    flag, so a requested device-base droop must be pre-scaled (C2.0)."""
    return droop_dev * BASE_MVA / sn_mw


def gfm_qdrp_sys(sn_mw, droop_dev=GFM_QDRP_DEV):
    """Same defect on the reactive side — C2-a Rev C.  Without this the
    effective voltage droop changes with the unit's rating (1.35 % at 150 MW,
    3.15 % at 350)."""
    return droop_dev * BASE_MVA / sn_mw


def add_island_meters(ss):
    """BusFreq on the GPU bus (8) and the ESS bus (5).  Must precede setup().
    Idempotent (R-8 adds them in every build_9bus, and the Track C / G scripts
    call this again after building)."""
    have = set()
    if hasattr(ss, "BusFreq") and getattr(ss.BusFreq, "n", 0):
        have = {str(x) for x in ss.BusFreq.idx.v}
    if "BF_ISL8" not in have:
        ss.add("BusFreq", dict(idx="BF_ISL8", bus=8, fn=FN))
    if "BF_ISL5" not in have:
        ss.add("BusFreq", dict(idx="BF_ISL5", bus=5, fn=FN))


def island_freq(ss, bus=8):
    """The island's own frequency in Hz, from BusFreq — valid with or without
    a synchronous machine in service.  Falls back to GENROU.omega only if the
    meters were never added, and says so, rather than silently reporting a
    tripped rotor."""
    idx = f"BF_ISL{bus}"
    if hasattr(ss, "BusFreq") and ss.BusFreq.n and idx in list(ss.BusFreq.idx.v):
        col = list(ss.BusFreq.idx.v).index(idx)
        return np.asarray(_get_state_data(ss, ss.BusFreq.f))[:, col] * FN, "BusFreq"
    return _get_state_data(ss, ss.GENROU.omega).flatten() * FN, "GENROU.omega"


def add_gfm_plant(ss, tag, host_bus, plant_bus, rated_mw):
    """Grid-FORMING counterpart of `_add_storage_plant`, at the C2-a Rev C
    parameter set.  Same plant-bus + tie-line topology so a comparison against
    the grid-following build is like-for-like; REGF1 replaces
    REGCA1+REECA1+REPCA1 and needs no plant controller because it IS the
    reference — which also removes the tau = 2.2 s REPCA1 plant-PI lag the
    MATLAB anchor identified as the reason the fleet is not arresting the
    nadir.

    NOTE on bases: `xf` and `rf` carry z=True and ARE converted device->system
    at setup(), so they are set here (pre-setup) in DEVICE pu.  `wdrp` and
    `Qdrp` carry no base flag and are never converted, so they are pre-scaled.
    """
    ss.add("Bus", dict(idx=plant_bus, Vn=110.0, v0=1.0, a0=0.0,
                       name=f"{tag} GFM Plant Bus"))
    ss.add("Line", dict(idx=f"L_{tag}", bus1=host_bus, bus2=plant_bus,
                        Sn=BASE_MVA, fn=FN, Vn1=110.0, Vn2=110.0,
                        r=storage_tie_z(rated_mw)[0], x=storage_tie_z(rated_mw)[1]))   # FP-19 (host bus 5)
    pv_idx = f"PV_{tag}"
    ss.add("PV", dict(idx=pv_idx, bus=plant_bus, Sn=rated_mw,
                      p0=0.0, q0=0.0, v0=1.0,
                      pmax=rated_mw / BASE_MVA, pmin=-rated_mw / BASE_MVA,
                      qmax=0.4, qmin=-0.4))
    _model = "REGF1"
    _extra = {}
    if GFM_ILIM_IN_LOOP:
        _model = "REGF1L"
        _extra = dict(Ilim=GFM_I_LIMIT_PU)
    ss.add(_model, dict(idx=f"REGF_{tag}", bus=plant_bus, gen=pv_idx, **_extra,
                         Sn=rated_mw, fn=FN,
                         rf=GFM_RF, xf=GFM_XF,
                         wdrp=gfm_wdrp_sys(rated_mw),
                         Qdrp=gfm_qdrp_sys(rated_mw),
                         dwmax=2 * np.pi * GFM_DW_LIM_HZ,
                         dwmin=-2 * np.pi * GFM_DW_LIM_HZ,
                         Pmax=1.0, Pmin=-1.0,
                         Qmax=1.0, Qmin=-1.0))
    return pv_idx
