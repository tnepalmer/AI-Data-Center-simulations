"""
campus_scale.py -- Track G, sub-step G1 (2026-10-05).

ONE knob for campus size, in whole HALLS.  A hall is the A1.2 electrical block:
176 racks, 24.99 MW of GPU nameplate, 29.66 MW of facility load (A1.9; was
31.25).  The sweep of record is 8 halls (237.29 MW since A1.9; was 249.97 MW);
every published figure was produced there.

HOW IT SCALES -- at the boundary, not in the constants
-------------------------------------------------------
The scenario builders, the Track A load constants and every regression guard
stay written at the 8-hall basis.  Campus size is applied in four places only:

  1. scale_scenario()   every MW quantity in a scenario dict x K
                        (load arrays, the GPU/cooling/network/BOP tiers,
                        gpu_full_mw, fast_noise_std, dyn_events *_mw)
  2. the runtime load derivations in smr_bess_sim_v13 that build a tier from
     GPU MW: network base, cooling floor, BOP default            x K
  3. the per-hall electrical assets: unit-substation banks T4-T7 (MVA x K),
     their MV feeders and the ANDES load branches (impedance / K -- K banks
     in parallel), so per-unit voltage drop is held constant
  4. campus-referenced scoring/adequacy constants (S7b held-fabric and
     full-campus MW, the 20 MW ramp-error denominator)              x K

What does NOT scale, on purpose: the reactor (published 300/308/345 MWe,
never adjusted), its step-up and the 138 kV substation (T1/T2, L_SMR, L_MV,
L_Grid), the Natrium TES tap, storage ratings (Track G's G2 solves for those),
and anything already expressed as a fraction of load (UFLS blocks, the A4-c-3
shed, which is computed from the load it is handed).

Linearity is the A1.2 rack-up result: every tier is per-rack or per-GPU
(A3-b), diversity is 1.00 (A1.2-a), so load is proportional to halls.  The
only non-linear terms are the COOLING_MIN_MW floor (1.0 MW) and the scenario
clip bounds, which are scaled with everything else.

IDENTITY: at N_HALLS = 8, K == 1.0 exactly, x * 1.0 and x / 1.0 are exact in
IEEE-754, and scale_scenario returns its input untouched -- so the 8-hall
model is the published model bit for bit.  Proved by campus_scale_identity.

Set the size with the CAMPUS_HALLS environment variable (read at import, so
spawned sweep workers inherit it) or set_halls(n) in-process.  Consumers read
campus_scale.K at CALL time, never a copy taken at import.
"""
import os
import copy

N_HALLS_BASE = 8
# A1.9 (14 Oct 2026): the 8-hall campus is 237.29 MW (smr_bess_sim_v13.
# CAMPUS_FACILITY_FULL_MW: GPU on the 199.9 MW rack count).  Was 249.97 / 8 =
# 31.246 MW.  A literal because smr_bess_sim_v13 imports this module; it labels
# and stamps records only -- every physical MW is scaled by K, never by this.
HALL_FACILITY_MW = 237.29 / N_HALLS_BASE      # 29.661 MW (A1.9 / LOAD_S7)
HALL_GPU_NAMEPLATE_MW = 24.99

N_HALLS = int(os.environ.get("CAMPUS_HALLS", str(N_HALLS_BASE)))
K = N_HALLS / N_HALLS_BASE


def set_halls(n):
    """Set campus size in-process.  Also exports CAMPUS_HALLS so worker
    processes spawned afterwards agree with the parent."""
    global N_HALLS, K
    n = int(n)
    if n < 1:
        raise ValueError(f"campus must have at least one hall, got {n}")
    N_HALLS = n
    K = n / N_HALLS_BASE
    os.environ["CAMPUS_HALLS"] = str(n)
    return K


def is_base():
    return N_HALLS == N_HALLS_BASE


def campus_mw():
    return HALL_FACILITY_MW * N_HALLS


def tag():
    """Short label carried in cache keys and run records ('' at the base)."""
    return "" if is_base() else f"h{N_HALLS}"


_SERIES_KEYS = ("gpu_mw", "cool_mw", "net_mw", "load", "_bop_array")
_SCALAR_KEYS = ("bop_mw", "gpu_full_mw", "fast_noise_std")


def scale_scenario(sc):
    """Return the scenario at the current campus size.

    At the base size the input object itself is returned, untouched -- not a
    copy -- so nothing about the published path can move.  Otherwise a deep
    copy with every MW quantity multiplied by K.  Idempotent: a dict already
    scaled carries `campus_halls` and is returned as is if it matches.
    """
    if is_base() and "campus_halls" not in sc:
        return sc
    if sc.get("campus_halls") == N_HALLS:
        return sc
    if "campus_halls" in sc:
        raise ValueError(f"scenario already scaled to {sc['campus_halls']} halls; "
                         f"campus is now {N_HALLS} -- rebuild it from its builder")
    s = copy.deepcopy(sc)
    for k in _SERIES_KEYS:
        if s.get(k) is not None:
            s[k] = s[k] * K
    for k in _SCALAR_KEYS:
        if s.get(k) is not None:
            s[k] = float(s[k]) * K
    for ev in (s.get("dyn_events") or []) + (s.get("dyn_events_2") or []):   # FP-9: both windows
        for k in list(ev):
            if k.endswith("_mw"):
                ev[k] = float(ev[k]) * K
    s["campus_halls"] = N_HALLS
    s["campus_k"] = K
    s["campus_mw"] = round(campus_mw(), 2)
    for k in ("title", "desc"):
        if s.get(k):
            s[k] = (f"{s[k]} [campus {N_HALLS} halls = {campus_mw():.1f} MW; "
                    f"MW figures in this text are the 8-hall basis x {K:.3f}]")
    return s
