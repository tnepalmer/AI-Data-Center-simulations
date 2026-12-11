#!/usr/bin/env python3
"""
andes_dyn.py — the third disturbance path (A4.0c, 2026-09-03).

WHY THIS EXISTS
---------------
`v13_full_pipeline.v12_frequency_pass` could route a scenario to exactly two
disturbances:

    kind = "s7" if scram_min else ("s2" if island_min else "ss")

and the `ss` branch built a 9-bus system with `extra_shunts=[]` and ran it flat
for 40 s.  Measured (A4.0b): five of seven scenarios — 405 of 567 runs, 71 % of
the sweep — produced a peak frequency deviation of ~7 mHz, which is numerical
settling.  Their disturbances shaped only the 60 s dispatch trace and were
discarded before ANDES ran.  S6 steps 166 MW on the dispatch grid and its
transient pass reported 7.2 mHz.

This module adds a general LOAD-EVENT path so a scenario can specify what
happens on the 40–90 s ANDES timescale.

THE TIMESCALE RULE — read before writing a dyn_events list
----------------------------------------------------------
The ANDES window is 40–90 s.  A disturbance is only meaningful here if it lives
on that timescale.  S1's "80 -> 200 MW over 70 min" is 0.05 MW/s; across a 40 s
window that is 2 MW, i.e. nothing.  Putting it in `dyn_events` would be
theatre.

So the question each scenario must answer is not "what is its load profile"
but **"what is the fastest real event inside it?"**  For a training surge that
is the job-start step and the collective oscillation, not the hour-long ramp.

SIGN CONVENTION
---------------
Shunt `g` is in per-unit on BASE_MVA.  Positive g = ADDED LOAD.
Negative g = load removed / generation injected.  (Matches
`_apply_gpu_oscillation`, which uses +gpu_pu*0.30 for "GPU up", and the UFLS
shed, which uses -shed_mw/BASE_MVA.)

EVENT KINDS
-----------
    {"kind": "step", "t": 10.0, "delta_mw": +120.0}
        Instantaneous load change at t seconds.

    {"kind": "ramp", "t": 10.0, "dur_s": 20.0, "delta_mw": -25.0}
        Linear change over dur_s, applied as `n` discrete Alters.

    {"kind": "osc",  "t": 10.0, "amp_mw": 60.0, "period_s": 1.0,
     "cycles": 20}
        Sinusoid about the operating point.  For the published 0.5–1.5 Hz AI
        collective band, period_s = 0.67–2.0.

All events act on one shunt (`Sh_Dyn`) at the GPU bus, and their effects are
CUMULATIVE — each Alter writes the running total, because ANDES `Alter` with
method "=" sets an absolute value rather than adding to it.
"""
import contextlib
import hashlib
import io
import os
import numpy as np

# ANDES announces every Alter/Toggle firing with `tqdm.write`, which bypasses
# the logging module entirely (andes/models/timer.py:351) — so the project's
# usual `logging.disable(ERROR)` does not silence it.  A 20-cycle oscillation
# is ~240 Alters and the sweep is 567 runs.  Set DYN_VERBOSE=1 to see them.
QUIET = os.environ.get("DYN_VERBOSE", "") not in ("1", "true", "yes")


def _hush():
    return contextlib.redirect_stdout(io.StringIO()) if QUIET \
        else contextlib.nullcontext()


DYN_SHUNT = "Sh_Dyn"
DYN_BUS = 8                 # GPU bus
RAMP_STEPS_DEFAULT = 12     # discrete Alters used to approximate a ramp
OSC_PTS_PER_CYCLE = 12      # sampling of a sinusoid
MAX_ALTERS = 400            # guard: ANDES event lists are not free


def _q(x):
    return round(float(x), 6)


def expand(events, base_mva):
    """Turn a dyn_events list into an ordered list of (t_seconds, g_pu).

    Returned values are ABSOLUTE shunt conductances, already cumulative.
    Pure function - unit-testable without ANDES.
    """
    pts = []                       # (t, delta_mw) impulses on the running total
    for ev in events or []:
        k = ev.get("kind")
        t0 = float(ev["t"])
        if k == "step":
            pts.append((t0, float(ev["delta_mw"])))

        elif k == "ramp":
            dur = float(ev.get("dur_s", 10.0))
            total = float(ev["delta_mw"])
            n = int(ev.get("n_steps", RAMP_STEPS_DEFAULT))
            for i in range(1, n + 1):
                pts.append((t0 + dur * i / n, total / n))

        elif k == "osc":
            amp = float(ev["amp_mw"])
            per = float(ev["period_s"])
            cyc = float(ev.get("cycles", 10))
            n = int(round(cyc * OSC_PTS_PER_CYCLE))
            prev = 0.0
            for i in range(n + 1):
                t = t0 + per * i / OSC_PTS_PER_CYCLE
                val = amp * np.sin(2.0 * np.pi * i / OSC_PTS_PER_CYCLE)
                pts.append((t, val - prev))
                prev = val
            pts.append((t0 + per * n / OSC_PTS_PER_CYCLE + 1e-3, -prev))

        else:
            raise ValueError(f"unknown dyn event kind: {k!r}")

    if not pts:
        return []
    pts.sort(key=lambda p: p[0])
    if len(pts) > MAX_ALTERS:
        raise ValueError(f"dyn_events expand to {len(pts)} Alters "
                         f"(max {MAX_ALTERS}) - coarsen the oscillation")

    out, run = [], 0.0
    for t, d in pts:
        run += d
        out.append((_q(t), _q(run / base_mva)))
    return out


def signature(events):
    """Stable short hash of a dyn_events list.

    The ANDES result cache is keyed on (smr, kind, sizing, loads).  Adding a
    disturbance WITHOUT extending that key would silently return the cached
    flat trace and look like 'the change had no effect' - the exact failure
    this module exists to fix.  Include this in the cache key.
    """
    if not events:
        return "none"
    parts = []
    for ev in events:
        parts.append("|".join(f"{k}={ev[k]}" for k in sorted(ev)))
    return hashlib.sha1(";".join(parts).encode()).hexdigest()[:10]


def apply_dyn_events(ss, events, base_mva):
    """Schedule a dyn_events list onto a built system as ANDES Alters.

    `Sh_Dyn` must already exist (pass extra_shunts=[DYN_SHUNT] to build_9bus).
    Returns the number of Alters scheduled - callers should assert > 0.
    """
    sched = expand(events, base_mva)
    for i, (t, g) in enumerate(sched):
        ss.add("Alter", dict(idx=f"Dyn_{i:03d}", model="Shunt", dev=DYN_SHUNT,
                             src="g", method="=", amount=g, t=t))
    return len(sched)


def peak_mw(events, base_mva=1.0):
    """Largest absolute excursion the events produce, in MW. For reporting."""
    sched = expand(events, base_mva)
    return max((abs(g) for _, g in sched), default=0.0) * base_mva


# ═════════════════════════════════════════════════════════════════════════════
#  RUNNER — the third disturbance kind
# ═════════════════════════════════════════════════════════════════════════════
#
#  Evaluated ISLANDED by decision A4-a (2026-09-03).  Measured on the same
#  day: grid-parallel load steps of +25, +100 and +200 MW all produce
#  6.45 mHz — identical to no event at all, because the infinite-bus slack
#  absorbs them.  Running these events grid-parallel would reproduce exactly
#  the inert result this module exists to eliminate.
#
#  Protection is IN THE LOOP (`run_with_relays`), so a dyn scenario that
#  drives frequency below 59.3 Hz sheds load like S7 does, rather than
#  reporting an unprotected nadir.

ISLAND_T_S = 5.0          # grid tie opens; matches S2/S7
EVENT_T0_MIN_S = 10.0     # earliest a dyn event should fire (island settle)
TF_MARGIN_S = 30.0        # simulate this long past the last event
TF_MIN_S, TF_MAX_S = 40.0, 120.0

# ── FP-11 (21 Oct 2026): two-lag cooling, the fast branch inside the window ──
# The dispatch layer's cooling follows IT load through ONE 130 s lag (A1.3, the
# power-weighted aggregate of 39 s secondary-loop transport, 80 s primary
# transport and control lags), so inside a 40-120 s ANDES window cooling never
# moves.  Under the switch it splits into two branches:
#   fast  -- TCS + FWS pumps on VFDs: the A1.5 critical cooling, 7.9 of 19.99 MW
#            at 8 halls (0.395), following the secondary-loop transport, 40 s
#   slow  -- dry-cooler fans and the trim chiller: the rest, with the slow lag
#            chosen so the power-weighted mean stays A1.3's 130 s:
#            0.40 x 40 + 0.60 x 190 = 130 s
# Here only the fast branch can act within a window: a second shunt on the
# cooling bus (6) follows the GPU dyn events through the 40 s lag.  Events that
# carry no heat (S4's power-on inrush: magnetising current, UPS recharge, motor
# starts) are marked "heat": 0 by their scenario and are not followed.
COOLING_TWO_LAG = os.environ.get("COOLING_TWO_LAG", "1") != "0"   # published from FP2 (22 Oct)
COOLING_FAST_FRAC = 0.40
COOLING_TAU_FAST_S = 40.0
COOLING_TAU_SLOW_S = 190.0
COOL_SHUNT = "Sh_DynC"
COOL_BUS = 6
COOL_SAMPLE_S = 1.0          # follower sampling
COOL_MIN_STEP_MW = 0.05      # skip Alters smaller than this


def cooling_follow(events, base_mva, ratio, tf):
    """(t, g_pu) schedule for the cooling fast branch following the HEAT-
    carrying dyn events through COOLING_TAU_FAST_S.  Pure function."""
    heat = [e for e in (events or []) if e.get("heat", 1)]
    sched = expand(heat, base_mva)
    if not sched:
        return []
    t0 = sched[0][0]
    out, y, last, j, g = [], 0.0, 0.0, 0, 0.0
    t = t0
    while t <= tf + 1e-9:
        while j < len(sched) and sched[j][0] <= t + 1e-9:
            g = sched[j][1] * base_mva; j += 1      # running GPU change, MW
        y += (1.0 - np.exp(-COOL_SAMPLE_S / COOLING_TAU_FAST_S)) * (COOLING_FAST_FRAC * ratio * g - y)
        if abs(y - last) >= COOL_MIN_STEP_MW:
            out.append((_q(t), _q(y / base_mva))); last = y
        t += COOL_SAMPLE_S
    return out


def horizon(events, base_mva=500.0):
    """Simulation end time for a dyn_events list."""
    sched = expand(events, base_mva)
    t_last = sched[-1][0] if sched else EVENT_T0_MIN_S
    return float(np.clip(t_last + TF_MARGIN_S, TF_MIN_S, TF_MAX_S))


def run_dyn(smr_key, loads, events, design="improved", islanded=True,
            relays=True, bess_dynamic=True, tes_dynamic=True):
    """Build a 9-bus, island it, inject `events`, run with protection.

    Returns (t, f, v_buses, relay_events).
    Raises andes_v13.TDSFailed on non-convergence, like the other runners.
    """
    import andes_v13 as v12

    if not events:
        raise ValueError("run_dyn called with no dyn_events - use the "
                         "steady-state branch instead of pretending")

    tf = horizon(events, v12.BASE_MVA)
    total_mw = float(sum(loads.values()))

    def _build(extra):
        ss = v12.build_9bus(smr_key, loads["gpu_mw"], loads["cool_mw"],
                            loads["net_mw"], loads["bop_mw"],
                            design=design,
                            extra_shunts=list(extra) + [DYN_SHUNT],
                            bess_dynamic=bess_dynamic,
                            tes_dynamic=tes_dynamic)
        if islanded:
            v12.v10._apply_island(ss, t_island=ISLAND_T_S)
        n = apply_dyn_events(ss, events, v12.BASE_MVA)
        if n == 0:
            raise RuntimeError("dyn events expanded to zero Alters")
        if COOLING_TWO_LAG:                                       # FP-11
            from smr_bess_sim_v13 import COOLING_RATIO_BASE
            ss.add("Shunt", dict(idx=COOL_SHUNT, bus=COOL_BUS, Sn=v12.BASE_MVA,
                                 Vn=110.0, g=0.0, b=0.0))
            for i, (tc, gc) in enumerate(cooling_follow(events, v12.BASE_MVA,
                                                        COOLING_RATIO_BASE, tf)):
                ss.add("Alter", dict(idx=f"DynC_{i:03d}", model="Shunt", dev=COOL_SHUNT,
                                     src="g", method="=", amount=gc, t=tc))
        return ss

    with _hush():
        if relays:
            t, f, vb, ev = v12.run_with_relays(_build, tf, total_mw,
                                               loads["gpu_mw"])
        else:
            t, f, vb = v12.run_tds(_build([]), tf=tf)
            ev = []
    return t, f, vb, ev
