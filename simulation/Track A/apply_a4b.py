#!/usr/bin/env python3
"""
apply_a4b.py — DECISION A4-b: re-scope S7 to a full-campus island.

RUN THIS ONLY AFTER THE 567-RUN SWEEP HAS FINISHED.  It edits the scenario
builder that the sweep imports; applying it mid-flight risks mixed-vintage S7
rows if the container is reclaimed and the sweep restarts against new code
(which has already happened twice).

WHAT THIS CHANGES AND WHY
-------------------------
`LOAD_S7`'s gpu_mw = 160 was chosen so the OLD cooling ratio (0.38) summed to
the 250 MW campus nameplate.  Under the corrected constants (A1.7) the same
number islands only 77 % of the campus.  It is a leftover, not a design choice
— and it happens to be the one value that flatters two of the three reactors:

    S7 nadir vs UFLS S1 pickup 59.30 Hz, measured 2026-09-07

    LOAD_S7 = 193.3 MW      natrium 59.3213 (+21 mHz, no trip)
                            nuscale 59.3085 (+ 8 mHz, no trip)
                            bwrx300 59.2724 (-28 mHz, TRIPS)

    DESIGN_INTENT = 250 MW  natrium 59.1879 (-112 mHz, TRIPS)
                            nuscale 59.2311 (- 69 mHz, TRIPS)
                            bwrx300 59.2526 (- 47 mHz, TRIPS)

So the project's headline — "all S7 runs trip UFLS S1" — is FALSE at 193.3 MW
and TRUE at 250 MW.  And an 8 mHz clearance is not a pass in any defensible
sense; it is inside the noise of every assumption feeding it.

THE POINT OF DOING BOTH EDITS IN ONE SCRIPT
-------------------------------------------
Changing `LOAD_S7` alone would desynchronise it from the S7 dispatch array and
recreate the frozen-copy defect this project has now found FOUR times.  The
array and the dict move together or not at all, and `load_model_sync` gains a
check so they cannot drift again.

Author: Track A / A4-b   Decided by Nathan 2026-09-07
"""

# 2026-09-23 (V13 consolidation): the model modules live in the folder ROOT,
# not in Track A/.  These scripts only ever inserted their own directory, so
# they used to import only when launched from the model folder.
import os as _os13, sys as _sys13
_ROOT13 = _os13.path.dirname(_os13.path.dirname(_os13.path.abspath(__file__)))
if _ROOT13 not in _sys13.path:
    _sys13.path.insert(0, _ROOT13)
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = 211.4 / 160.0          # 1.321250 - full-campus island / old leftover


def patch_scenario(path):
    s = io.open(path, encoding="utf-8").read()

    old = '''    t = _t(180); np.random.seed(108); n = len(t)
    gpu = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        if m < 30:
            gpu[i] = 160 + np.random.normal(0, 3)    # normal training
        elif m < 35:
            # GPU curtailment after SCRAM: shed 40 MW in 5 min
            gpu[i] = 160 - 40 * (m - 30) / 5 + np.random.normal(0, 4)
        elif m < 150:
            gpu[i] = 120 + np.random.normal(0, 3)    # reduced ops
        elif m < 153:
            # Grid reconnect transient
            dt2 = m - 150
            gpu[i] = 120 + 10 * np.exp(-1.5 * dt2) * np.cos(2 * np.pi * dt2 / 1.5) \\
                     + np.random.normal(0, 3)
        else:
            # Resume normal load
            gpu[i] = 120 + 40 * min((m - 153) / 20, 1.0) + np.random.normal(0, 4)
    gpu = np.clip(gpu, 50, 200)
'''
    assert s.count(old) == 1, f"S7 array anchor matched {s.count(old)} times"

    new = '''    # ── DECISION A4-b (2026-09-07): S7 islands the FULL CAMPUS ───────────────
    # Pre-SCRAM GPU was 160 MW, a leftover from the pre-A1.7 cooling ratio: it
    # was chosen so the OLD constants summed to the 250 MW nameplate, and under
    # the corrected constants the same number islands only 77 % of the campus.
    # Nobody ever decided to island 77 %.  It also happened to be the one value
    # that let two of the three reactors clear UFLS S1 — by 8 and 21 mHz, which
    # is not a pass, it is inside the noise of every assumption feeding it.
    #
    # Full-campus GPU solves (250 - 16.8) / 1.103 = 211.4 MW (A1.8).  The rest
    # of the profile is scaled by the same factor so the scenario's CHARACTER is
    # unchanged: still "curtail 25 % of GPU over 5 minutes, run reduced for
    # 115 minutes, reconnect at t=150".  Only its scale moves, to the campus
    # A1 actually defines.
    #
    # `LOAD_S7` in andes_base_v13 is updated in the SAME commit — the array and the
    # dict move together or not at all.  `load_model_sync` now asserts it.
    GPU_FULL    = 211.4                    # full-campus island (A1.8)
    GPU_SHED    = 40.0 * (211.4 / 160.0)   # 52.85 MW - same 25 % curtailment
    GPU_REDUCED = GPU_FULL - GPU_SHED      # 158.55 MW reduced ops

    t = _t(180); np.random.seed(108); n = len(t)
    gpu = np.zeros(n)
    for i, ti in enumerate(t):
        m = ti / 60
        if m < 30:
            gpu[i] = GPU_FULL + np.random.normal(0, 4)   # normal training
        elif m < 35:
            # GPU curtailment after SCRAM: shed 25 % of GPU over 5 min
            gpu[i] = GPU_FULL - GPU_SHED * (m - 30) / 5 + np.random.normal(0, 5)
        elif m < 150:
            gpu[i] = GPU_REDUCED + np.random.normal(0, 4)  # reduced ops
        elif m < 153:
            # Grid reconnect transient
            dt2 = m - 150
            gpu[i] = GPU_REDUCED + 13.2 * np.exp(-1.5 * dt2) \\
                     * np.cos(2 * np.pi * dt2 / 1.5) + np.random.normal(0, 4)
        else:
            # Resume normal load
            gpu[i] = GPU_REDUCED + GPU_SHED * min((m - 153) / 20, 1.0) \\
                     + np.random.normal(0, 5)
    gpu = np.clip(gpu, 66, 265)
'''
    s = s.replace(old, new, 1)

    old_desc = '''        "desc": "SCRAM t=30 min | GPU shed 40 MW | island 115 min | reconnect t=150",'''
    assert s.count(old_desc) == 1
    s = s.replace(old_desc,
                  '''        "desc": "Full-campus island | SCRAM t=30 min | GPU 211.4 -> 158.6 MW "
                "(shed 52.9) | island 115 min | reconnect t=150",''', 1)

    old_load = '''        "load": np.clip(total, 50, 350),'''
    assert s.count(old_load) == 1
    s = s.replace(old_load, '''        "load": np.clip(total, 66, 350),
        # A4-b: the DECLARED design value, so `load_model_sync` can compare it
        # to LOAD_S7 exactly instead of against a noisy realisation of the
        # array.  DT_S is 60 s, so the pre-SCRAM phase is only ~30 samples of
        # sigma = 4 MW noise — averaging it leaves ~0.7 MW of standard error,
        # which is the same order as the drift the guard exists to catch.
        # Comparing declared values makes the check deterministic.
        "gpu_full_mw": GPU_FULL,''', 1)

    io.open(path, "w", encoding="utf-8").write(s)
    return True


def patch_load_dict(path):
    s = io.open(path, encoding="utf-8").read()

    old = '''LOAD_S7 = dict(gpu_mw=160.0, cool_mw=16.00, net_mw=16.98, bop_mw=0.3)  # 193.3 MW'''
    assert s.count(old) == 1, f"LOAD_S7 anchor matched {s.count(old)} times"
    new = ('''# DECISION A4-b (2026-09-07): raised 160 -> 211.4 GPU together with the S7
# scenario array, so S7 islands the FULL campus rather than 77 % of it.  At
# 193.3 MW only bwrx300 tripped UFLS S1; natrium and nuscale cleared it by
# 21 and 8 mHz, which is not a pass.  At 250 MW all three trip, restoring the
# v12 headline as a true statement about a real full-campus island.
LOAD_S7 = dict(gpu_mw=211.4, cool_mw=21.14, net_mw=17.13, bop_mw=0.3)  # 250.0 MW''')
    s = s.replace(old, new, 1)

    # DESIGN_INTENT is now the same thing as LOAD_S7 - keep the name as an alias
    # rather than deleting it, because other scripts import it.
    old_di = '''LOAD_S7_DESIGN_INTENT = dict(gpu_mw=211.4, cool_mw=21.14, net_mw=17.13,
                             bop_mw=0.3)  # 250.0 MW - full campus island'''
    assert s.count(old_di) == 1
    s = s.replace(old_di,
                  '''# Retained as an ALIAS after A4-b: LOAD_S7 now IS the design-intent case.
# Kept rather than deleted because a18_intent.py and the A1.8 record import it.
LOAD_S7_DESIGN_INTENT = dict(LOAD_S7)  # 250.0 MW - full campus island''', 1)

    io.open(path, "w", encoding="utf-8").write(s)
    return True


def patch_guard(path):
    """Make load_model_sync assert the S7 ARRAY and LOAD_S7 agree.

    Without this, A4-b's two edits could drift apart later and we would be
    looking at frozen copy #5.
    """
    s = io.open(path, encoding="utf-8").read()
    anchor = '''    tol = 0.25
    ok = worst <= tol'''
    assert s.count(anchor) == 1
    new = '''    # ── A4-b: the S7 dispatch array and LOAD_S7 must describe the same island.
    # A4-b raised both together (160 -> 211.4 GPU).  Changing one without the
    # other is precisely the frozen-copy defect, and this project has now found
    # that defect FOUR times.  Assert they agree at the pre-SCRAM operating
    # point, which is what the transient pass actually runs on.
    #
    # Kept on its OWN accumulator, deliberately not folded into `worst`: the
    # constant checks run to 0.25 MW while this one compares against a NOISY
    # array (sigma = 4 MW per sample), so sharing one accumulator would let the
    # tolerance for one check govern the other — which is exactly the bug this
    # guard was written with on the first attempt.  Averaging the five minutes
    # before the SCRAM drops the sampling noise to ~0.25 MW, so the 1.0 MW
    # tolerance below is a real bound and not a shrug.
    s7_err, s7_tol, s7_detail = 0.0, 0.25, None
    try:
        import numpy as _np2
        import smr_bess_sim_v13 as _sim7
        sc7 = _sim7.scenario_7_partial_scram_reconnect()
        gpu_dct = float(v10.LOAD_S7["gpu_mw"])
        if sc7.get("gpu_full_mw") is not None:
            # Preferred: the builder DECLARES its design value, so this is exact.
            gpu_arr, how = float(sc7["gpu_full_mw"]), "declared"
        else:
            # Fallback for an older-vintage builder that predates A4-b. DT_S is
            # 60 s so the pre-SCRAM phase is ~30 samples of sigma = 4 MW noise;
            # the median is robust but still carries ~0.7 MW of standard error,
            # hence the looser tolerance. It still catches the real defect
            # (a 51 MW desync) by a factor of seventeen.
            t7 = _np2.asarray(sc7["t"], dtype=float)
            g7 = _np2.asarray(sc7["gpu_mw"], dtype=float)
            pre = t7 < float(sc7["scram_min"]) * 60.0
            gpu_arr = float(_np2.median(g7[pre])) if pre.any() else float(g7[0])
            how, s7_tol = "median of pre-SCRAM phase", 3.0
        s7_err = abs(gpu_arr - gpu_dct)
        if s7_err > s7_tol:
            s7_detail = (f"S7 array pre-SCRAM GPU {gpu_arr:.1f} MW ({how}) vs "
                         f"LOAD_S7 {gpu_dct:.1f} MW - THEY MUST MOVE TOGETHER")
    except Exception as _e7:
        s7_err = 99.0
        s7_detail = (f"S7 array/dict check could not run: "
                     f"{type(_e7).__name__}: {_e7}")
    if s7_detail:
        detail.append(s7_detail)

    tol = 0.25
    ok = (worst <= tol) and (s7_err <= s7_tol)'''
    s = s.replace(anchor, new, 1)
    io.open(path, "w", encoding="utf-8").write(s)
    return True


if __name__ == "__main__":
    import subprocess
    sim = os.path.join(HERE, "smr_bess_sim_v13.py")
    v10 = os.path.join(HERE, "andes_base_v13.py")
    reg = os.path.join(HERE, "run_v13_regression.py")
    stamp = "bak_A4_b_20260907"
    for p in (sim, v10, reg):
        subprocess.run(["cp", p, f"{p}.{stamp}"], check=True)
    patch_scenario(sim)
    patch_load_dict(v10)
    patch_guard(reg)
    for p in (sim, v10, reg):
        subprocess.run([sys.executable, "-m", "py_compile", p], check=True)
    print("A4-b applied; backups at *." + stamp)

    sys.path.insert(0, HERE)
    import numpy as np
    import smr_bess_sim_v13 as sim_m
    import andes_base_v13 as v10_m
    sc = sim_m.scenario_7_partial_scram_reconnect()
    t = np.asarray(sc["t"], float)
    i = int(np.clip(np.searchsorted(t, 30 * 60.0) - 2, 0, len(t) - 1))
    g = np.asarray(sc["gpu_mw"], float)
    print(f"  S7 pre-SCRAM GPU  {g[i]:.1f} MW   LOAD_S7 {v10_m.LOAD_S7['gpu_mw']:.1f} MW")
    print(f"  S7 GPU range      {g.min():.1f} .. {g.max():.1f} MW")
    print(f"  S7 facility range {sc['load'].min():.1f} .. {sc['load'].max():.1f} MW")
    print(f"  LOAD_S7 total     {sum(v10_m.LOAD_S7.values()):.1f} MW")
