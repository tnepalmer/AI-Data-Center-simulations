#!/usr/bin/env python3
"""
C2-int — integrate Track C into andes_v13.py, and C4's null test into the gate.

WHAT LANDS, AND THE ONE TRAP IN IT

1. THE SOLVER-STEP DEFECT (C2.3-a).  `run_tds` line 507 writes
   `ss.TDS.config.h`, a key ANDES does not have, so a caller's requested step
   has ALWAYS been silently discarded and the runtime step has been
   `config.tstep`'s default of 1/30 s.

   **The trap: `ANDES_DT` is 1/60.**  So the code INTENDS 16.7 ms while the
   model has actually run at 33.3 ms for six sweeps.  Naively fixing the key
   would therefore HALVE the step on all 567 runs and silently move every
   published number -- the exact failure mode this project keeps finding.

   So the fix is two parts: honour the requested step, AND pin the sweep
   default to **1/30 s, the value every published result actually used**,
   as a deliberate documented choice.  Q13 (2026-09-17) measured that the
   grid-following cases do not move between 33.3 ms and 4.17 ms (nadirs shift
   under 2 mHz, no verdict transitions) at 6x the cost, so nothing is bought
   by resolving the sweep further.

2. AN ASSERT ON THE EFFECTIVE STEP.  This defect family's only reliable
   countermeasure is to assert the value the solver actually has, never the
   value that was requested.

3. THE ISLAND FREQUENCY MEASUREMENT (C2.0-a) and THE GRID-FORMING FORMER
   (C2-a Rev C) move into the model, so both are under the regression gate.

4. TWO NEW REGRESSION CHECKS, each written against a defect that already
   shipped: `solver_step_effective` (C2.3-a) and `grid_forming_null` (C4).
"""
import os, re, shutil, sys

V12 = "/root/c2/andes_v13.py"
REG = "/root/c2/run_v13_regression.py"
STAMP = "20260917"

for p in (V12, REG):
    os.chmod(p, 0o644)
    bak = f"{p}.bak_C2int_{STAMP}"
    if not os.path.exists(bak):
        shutil.copy2(p, bak)
        print("backup ->", os.path.basename(bak))

# ══════════════════════════════════════════════════════════════════════════
s = open(V12, encoding="utf-8").read()
n0 = len(s)

# ── 1 · the step fix, with the sweep default pinned ───────────────────────
OLD = """    ss.TDS.config.tf = tf
    ss.TDS.config.h = h if h is not None else ANDES_DT
    ss.TDS.config.fixt = True
    ss.TDS.init()"""
NEW = '''    ss.TDS.config.tf = tf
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
                        f"TDS.h is {_eff:g} s")'''
assert s.count(OLD) == 1, "run_tds step block not found exactly once"
s = s.replace(OLD, NEW)

# ── 3 · island frequency + the grid-forming former ────────────────────────
ADD = '''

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
    """BusFreq on the GPU bus (8) and the ESS bus (5).  Must precede setup()."""
    ss.add("BusFreq", dict(idx="BF_ISL8", bus=8, fn=FN))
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
                        r=0.0005, x=0.002))
    pv_idx = f"PV_{tag}"
    ss.add("PV", dict(idx=pv_idx, bus=plant_bus, Sn=rated_mw,
                      p0=0.0, q0=0.0, v0=1.0,
                      pmax=rated_mw / BASE_MVA, pmin=-rated_mw / BASE_MVA,
                      qmax=0.4, qmin=-0.4))
    ss.add("REGF1", dict(idx=f"REGF_{tag}", bus=plant_bus, gen=pv_idx,
                         Sn=rated_mw, fn=FN,
                         rf=GFM_RF, xf=GFM_XF,
                         wdrp=gfm_wdrp_sys(rated_mw),
                         Qdrp=gfm_qdrp_sys(rated_mw),
                         dwmax=2 * np.pi * GFM_DW_LIM_HZ,
                         dwmin=-2 * np.pi * GFM_DW_LIM_HZ,
                         Pmax=1.0, Pmin=-1.0,
                         Qmax=1.0, Qmin=-1.0))
    return pv_idx
'''
s = s.rstrip() + "\n" + ADD
open(V12, "w", encoding="utf-8").write(s)
print(f"andes_v13.py  {n0} -> {len(s)} bytes")
