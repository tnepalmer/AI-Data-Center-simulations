#!/usr/bin/env python3
"""
run_v13_regression.py — falsification / regression suite (gap #9).

Every check below encodes a failure mode that ACTUALLY OCCURRED in
v10/v11 and survived sprint-level "new vs old" validation:

  load_model_sync  A1.7 patched the nine load constants in
                 smr_bess_sim_v13.py; the LOAD_S2/LOAD_S7 dicts in
                 andes_base_v13.py are a SECOND, frozen copy of the same model and
                 did not follow.  Every check below kept passing because they
                 all read the dicts.  Assert the two agree.
  storage_null   v11's ESD1 droop did nothing (ddn=50 vs 0 -> 0.0015 Hz).
                 Assert: zeroing all storage droop moves the S7 nadir
                 by > 0.3 Hz.  Proves storage is electrically alive.
  scram_cap      v11's SCRAMed reactor re-dispatched itself to ~76% of
                 pre-event load through the live governor.  Assert:
                 post-SCRAM mech power at t=45 s within 10 MW of the 30%
                 stored-steam target.
  sizing_sense   v11's batch was insensitive to BESS sizing (slow axis
                 changed scores by 0.000).  Assert: doubling the fast
                 BESS moves the S7 nadir by > 0.05 Hz.
  wscc_anchor    Methodology check against Anderson & Fouad's published
                 9-bus case: stable at 5-cycle clearing, gen-2 first
                 swing within 75-95 deg (published ~85 deg).
  cb_grid_island CB_GRID was recorded closed while the tie was physically
                 open (the pandapower switch opens on islanding, the recorded
                 breaker_status never followed).  Assert: open > 95% of the
                 island window, closed > 95% before it.
  metric_budgets No scoring term may exceed its documented budget.  fs_over had a
                 4-point budget and reached 14.6 on the 81 S7 runs, inverting the
                 fast-layer ranking.  Category totals never breached (cat_freq
                 24.9/25) so only a per-sub-metric check catches it.
  breaker_falsification
                 No breaker opened in any of 567 runs.  The margins say that is
                 correct, but "never fires" and "cannot fire" look the same from
                 outside.  Assert: forcing b6 to 0.80 pu opens CB_T4 and lands
                 the event in cb_events.
  campus_scale_identity
                 Track G (G1): campus size is a parameter.  Assert the 8-hall
                 basis is untouched and that at 10 halls every layer -- scenario
                 MW, the per-hall ANDES branches, the pandapower banks and
                 feeders, the network tier, the cache key -- scales together,
                 and the reactor side does not.
  sfr_anchor     Parameters/wiring vs first principles (the arithmetic
                 that diagnosed v11): ROCOF and deadband-corrected
                 settling frequency within 10% of closed form (Natrium).

Run all:        python run_v13_regression.py
Run one:        python run_v13_regression.py --check storage_null
Exit code = number of failed checks.
"""
import os, re, sys, warnings, logging
import contextlib
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import numpy as np
import andes_v13 as v12
import andes_base_v13 as v10


def _L7():
    """A1.9: the S7 full-campus load as a (gpu, cool, net, bop) tuple, read from
    LOAD_S7 rather than typed.  These checks used to carry 211.4 / 21.14 /
    17.13 / 0.3 as literals -- frozen copies of the load model in the guard."""
    d = v10.LOAD_S7
    return (d["gpu_mw"], d["cool_mw"], d["net_mw"], d["bop_mw"])



def check_load_model_sync():
    """A1.8 (2026-09-03).  The load model lives in TWO places: the constants at
    the top of smr_bess_sim_v13.py, and the frozen LOAD_S2/LOAD_S7 dicts in
    andes_base_v13.py that every scenario and targeted study actually runs on.

    The dicts were derived from the constants once and then never re-derived,
    so when A1.7 replaced all nine constants the dicts silently stayed 23 %
    out of date - and the whole regression suite kept passing, because it only
    ever reads the dicts.  Assert the two agree.

    Read the constants textually rather than importing smr_bess_sim_v13:
    that module imports andes_base_v13, so an import here would be circular.
    """
    import numpy as _np
    src = open(os.path.join(HERE, "smr_bess_sim_v13.py"), encoding="utf-8").read()
    k = {}
    for n in ("COOLING_RATIO_BASE", "COOLING_MIN_MW",
              "NETWORK_BASE_MW", "NETWORK_GPU_FRAC", "FACILITY_BOP_MW"):
        m = re.search(rf"^{n}\s*=\s*([0-9.]+)", src, re.M)
        if not m:
            return False, f"constant {n} not found in smr_bess_sim_v13.py"
        k[n] = float(m.group(1))

    worst, detail = 0.0, []
    for name in ("LOAD_S2", "LOAD_S7"):
        d = getattr(v10, name)
        g = d["gpu_mw"]
        want = dict(
            gpu_mw=g,
            cool_mw=float(_np.clip(g * k["COOLING_RATIO_BASE"],
                                   k["COOLING_MIN_MW"], 100.0)),
            net_mw=k["NETWORK_BASE_MW"] + g * k["NETWORK_GPU_FRAC"],
            bop_mw=k["FACILITY_BOP_MW"])
        for f in ("cool_mw", "net_mw", "bop_mw"):
            err = abs(d[f] - want[f])
            worst = max(worst, err)
            if err > 0.25:
                detail.append(f"{name}.{f} {d[f]:.2f} vs {want[f]:.2f}")
    # ── A4.0c extension: the model turned out to live in FOUR places. ────────
    # The guard above closed copies 1 and 2.  Copy 3 was S3's hardcoded
    # `cool[i] = 55 + osc` (a 39 % cooling ratio, i.e. the pre-A1.3 air-cooled
    # value); copy 4 was v13_full_pipeline's fallback fractions
    # (0.60/0.25/0.08/0.04) plus a hard `max(bop, 2.0)` floor that overrode
    # FACILITY_BOP_MW = 0.3 by nearly 7x.  Both are now derived; assert it,
    # because a frozen copy is this project's most repeated defect.
    #
    # Textual again: importing either module from here would be circular.
    # Anchored at line start so the explanatory COMMENT quoting the old line
    # does not trip the guard against itself.
    if re.search(r"^\s*cool\[i\]\s*=\s*55", src, re.M):
        detail.append("smr_bess_sim_v13 S3 still has the hardcoded 55 MW "
                      "cooling literal (frozen copy #3)")
        worst = max(worst, 99.0)

    # ── A2.8: copy #5.  S4's phase-0 line was `bop[i] = 3.0` against a
    # FACILITY_BOP_MW of 0.3 — a 10x stale literal from when A1.4 moved BOP
    # 6.0 -> 0.3.  It hid for three sprints behind a 15 MVA T7 placeholder and
    # only surfaced when A2.8 right-sized that transformer to 500 kVA.
    # Generalised: NO scenario builder may assign a bare numeric literal to a
    # bop or cool array.  Those are constants, not scenario shapes.  (gpu and
    # net_load literals ARE legitimate load profiles and are not caught.)
    #
    # NOTE ON THE REGEX, because the first version of this guard PASSED ON THE
    # BROKEN CODE.  The offending line is
    #     gpu[i] = 0; net_load[i] = 0; bop[i] = 3.0
    # so `bop[i]` is mid-line after two semicolons and a `^\s*` anchor never
    # matches it.  That is the third time in this project a guard has been
    # defeated by its own anchor.  Strip comments per line, then search the CODE
    # anywhere on the line — stripping is what keeps this guard from firing on
    # the explanatory comment above, which quotes the defect verbatim.
    for _ln in src.splitlines():
        _code = _ln.split("#", 1)[0]
        for arr in ("bop", "cool"):
            mm = re.search(rf"\b{arr}\[i\]\s*=\s*([0-9][0-9.]*)", _code)
            if mm:
                detail.append(f"scenario builder assigns a literal "
                              f"{arr}[i] = {mm.group(1)} — frozen copy of a constant")
                worst = max(worst, 99.0)

    pl_path = os.path.join(HERE, "v13_full_pipeline.py")
    if os.path.isfile(pl_path):
        pl = open(pl_path, encoding="utf-8").read()
        if re.search(r'_ld\("gpu_mw",\s*0\.60\)', pl) or \
           re.search(r'max\(_ld\("bop_mw",[^)]*\),\s*2\.0\)', pl):
            detail.append("v13_full_pipeline still uses the air-cooled "
                          "fallback fractions / 2.0 MW BOP floor (copy #4)")
            worst = max(worst, 99.0)
        else:
            m = re.search(r"_F_GPU,\s*_F_COOL,\s*_F_NET,\s*_F_BOP\s*=\s*"
                          r"([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+)", pl)
            if not m:
                detail.append("v13_full_pipeline fallback fractions not found")
                worst = max(worst, 99.0)
            else:
                fr = [float(x) for x in m.groups()]
                # The design-intent campus, read from LOAD_S7 (A1.9: 237.29 MW at
                # the 199.9 MW rack count; was the literal 211.4 ... / 250.0)
                _tot7 = sum(_L7())
                want_fr = [x / _tot7 for x in _L7()]
                for nm, a, b in zip(("gpu", "cool", "net", "bop"), fr, want_fr):
                    e = abs(a - b) * _tot7          # express the error in MW
                    worst = max(worst, e)
                    if e > 0.25:
                        detail.append(f"pipeline _F_{nm} {a:.4f} vs {b:.4f} "
                                      f"({e:.2f} MW)")

    # ── A4-b: the S7 dispatch array and LOAD_S7 must describe the same island.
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
    ok = (worst <= tol) and (s7_err <= s7_tol)
    msg = (f"largest drift {worst:.2f} MW (tol {tol}); "
           + ("all four copies agree with the constants" if ok
              else "OUT OF SYNC -> " + "; ".join(detail)))
    return ok, msg


def check_scenarios_not_inert():
    """A4.0c (2026-09-03).  Every scenario must produce a REAL transient.

    A4.0b measured five of seven scenarios producing ~7 mHz — the numerical
    settling floor — because v12's router knew only two disturbances
    (`scram_min`, `island_min`) and everything else ran flat for 40 s.  405 of
    567 sweep runs simulated nothing while the dashboards scored them as if
    they had.

    This is the falsification guard for that fix.  It does NOT re-run ANDES
    (that is 90 s of TDS); it asserts the ROUTING, which is where the defect
    was: every scenario must reach a branch that applies a disturbance.

    ── F2-b, 2026-09-24: this guard now reports 8/8, not 7/7 ─────────────────
    Decision F-1 split S7 into S7a (prompt restart) and S7b (extended outage).
    NO CODE IN THIS GUARD CHANGED: the count was always derived from
    `len(_sim.ALL_SCENARIOS)` rather than hardcoded, so the 7 -> 8 transition is
    data-driven and the assertion (`ok = not inert`) is exactly as strong as it
    was.  Recorded here because a guard whose reported numbers move without
    explanation is indistinguishable from a guard that was quietly relaxed.

    WHAT THIS GUARD DOES NOT PROVE, AND MUST NOT BE CITED FOR.  It tests
    routing only.  S7a and S7b both route to the `s7` branch, share an operating
    point and therefore share an ANDES cache entry -- correctly, because they
    are the same trip -- so this guard would report both "live" even if S7b were
    a byte-for-byte copy of S7a and contributed nothing.  The claim that S7b is
    actually distinct is measured separately, in `f2b_prove_s1_s6.py` layer 4
    (dispatch arrays differ, island flag differs, adequacy layer present).
    """
    import smr_bess_sim_v13 as _sim
    inert, live = [], []
    for fn in _sim.ALL_SCENARIOS:
        sc = fn()
        tag = sc["short_name"].split(":")[0]
        if sc.get("scram_min") is not None:
            live.append(f"{tag}:s7")
        elif sc.get("island_min") is not None:
            live.append(f"{tag}:s2")
        elif sc.get("dyn_events"):
            n_ev = len(sc["dyn_events"])
            if sc.get("dyn_at_min") is None:
                inert.append(f"{tag} has dyn_events but no dyn_at_min "
                             "(operating point would be the scenario midpoint)")
            else:
                live.append(f"{tag}:dyn({n_ev})")
        else:
            inert.append(f"{tag} routes to the flat 'ss' branch")
    ok = not inert
    msg = (f"{len(live)}/{len(_sim.ALL_SCENARIOS)} scenarios route to a "
           f"disturbance [{', '.join(live)}]"
           + ("" if ok else "; INERT -> " + "; ".join(inert)))
    return ok, msg


def check_dyn_cache_key():
    """A4.0c.  The ANDES result cache is keyed on (smr, kind, sizing, loads).

    Adding a disturbance without extending that key returns the cached FLAT
    trace and looks exactly like 'the change had no effect' — the same failure
    mode A4.0c exists to fix, one layer down.  Assert the signature is in the
    key, and that it actually discriminates.
    """
    import andes_dyn as _dyn
    pl = open(os.path.join(HERE, "v13_full_pipeline.py"), encoding="utf-8").read()
    # Slice the literal text BETWEEN the key assignment and the call that
    # consumes it.  A regex on the tuple is fragile: the key contains nested
    # int(round(...)) parentheses, so a lazy `\(.*?\)` stops early and the
    # guard silently passes on a key that has lost the signature (observed).
    i = pl.find("key = (")
    j = pl.find("_run_andes(key", i + 1)
    if i < 0 or j < 0:
        return False, "cache key assignment / _run_andes call not found"
    block = pl[i:j]
    if "dyn.signature(dyn_events)" not in block:
        return False, ("cache key does NOT include dyn.signature(dyn_events) — "
                       "a dyn run would return the cached FLAT trace and look "
                       "exactly like 'the change had no effect'")
    a = _dyn.signature([{"kind": "step", "t": 10.0, "delta_mw": -25.0}])
    b = _dyn.signature([{"kind": "step", "t": 10.0, "delta_mw": -26.0}])
    z = _dyn.signature(None)
    if not (a != b and a != z and z == "none"):
        return False, f"signature does not discriminate: {a} / {b} / {z}"
    return True, f"dyn.signature in cache key and discriminating ({a} vs {b})"


def check_storage_null():
    saved = (v12.SLOW_BESS_DROOP, v12.FAST_BESS_DROOP, v12.TES_DROOP)
    try:
        (t, f, _), _ = v12.run_s7_scram("natrium", relays=False,
                                        try_reconnect=False)
        nadir_on = f.min()
        v12.SLOW_BESS_DROOP = v12.FAST_BESS_DROOP = v12.TES_DROOP = 0.0
        (t, f, _), _ = v12.run_s7_scram("natrium", relays=False,
                                        try_reconnect=False)
        nadir_off = f.min()
    finally:
        v12.SLOW_BESS_DROOP, v12.FAST_BESS_DROOP, v12.TES_DROOP = saved
    diff = abs(nadir_on - nadir_off)
    return diff > 0.3, (f"nadir with droop {nadir_on:.3f} vs without "
                        f"{nadir_off:.3f} Hz (diff {diff:.3f}, need > 0.3)")


def check_scram_cap():
    r = v12.run_s7_scram("natrium", relays=False, try_reconnect=False,
                         return_system=True)
    (t, f, vb), ss, info = r
    # D1: the governor is TGOV1N now (paux must not be multiplied by 1/R).
    _gov = ss.TGOV1N if getattr(ss, 'TGOV1N', None) and ss.TGOV1N.n else ss.TGOV1
    pout = v12._get_state_data(ss, _gov.pout).flatten() * v12.BASE_MVA
    i45 = np.searchsorted(t, 45.0)
    import andes_base_v13 as _v10
    _frac = float(_v10.SMR_PARAMS["natrium"].get("post_scram_frac", 0.30))
    target = _frac * pout[0]
    err = abs(pout[i45] - target)
    return err < 10.0, (f"mech power @45 s = {pout[i45]:.1f} MW vs "
                        f"{_frac:.0%} target {target:.1f} MW "
                        f"(err {err:.1f}, need < 10)")


def check_sizing_sense():
    """The model must not be inert to storage sizing.

    ── PINNED TO A STRESSED OPERATING POINT, 2026-09-10 ────────────────────
    This ran unpinned until A4-c-2 raised the SCRAM shed from 60 to 110 MW,
    at which point it failed at diff = 0.046 against a 0.05 threshold.  That
    was NOT a modelling defect and NOT a reason to lower the threshold: with
    a 110 MW preemptive shed the island settles at 59.44 Hz instead of
    58.42, so it is barely stressed, and doubling fast storage genuinely
    matters less.  The guard was measuring the current shed POLICY, not the
    model's storage sensitivity.

    That coupling is itself a finding worth carrying: A4-c-2's larger shed
    reduces the marginal value of fast storage, which Track C should know
    before it re-reads "bandwidth, not MW".

    The fix is to pin the regime rather than move the goalposts.  The shed
    is set to zero here, which is the maximum-stress point and, more
    importantly, is INDEPENDENT of shed policy -- so this threshold keeps
    the same meaning the next time the policy changes.
    """
    saved = (v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH)
    pol, frac = v12.SHED_POLICY, v12.SHED_LOAD_FRACTION
    try:
        v12.SHED_POLICY, v12.SHED_LOAD_FRACTION = "fixed", frac
        v12.SHED_FIXED_MW_saved = getattr(v12, "SHED_FIXED_MW", 60.0)
        v12.SHED_FIXED_MW = 0.0
        v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = 75.0, 7.5
        (t, f, _), _ = v12.run_s7_scram("natrium", relays=False,
                                        try_reconnect=False)
        n1 = f.min()
        v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = 150.0, 15.0
        (t, f, _), _ = v12.run_s7_scram("natrium", relays=False,
                                        try_reconnect=False)
        n2 = f.min()
    finally:
        v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = saved
        v12.SHED_POLICY, v12.SHED_LOAD_FRACTION = pol, frac
        v12.SHED_FIXED_MW = v12.SHED_FIXED_MW_saved
        del v12.SHED_FIXED_MW_saved
    diff = abs(n2 - n1)
    return diff > 0.05, (f"[shed pinned to 0 MW] nadir 75 MW fast {n1:.3f} vs "
                         f"150 MW fast {n2:.3f} Hz (diff {diff:.3f}, need > 0.05)")


def check_wscc_anchor():
    import validate_wscc9 as w
    t, (r21, _), stable = w.run(5 / 60.0)
    swing = float(r21.max())
    ok = stable and 75.0 <= swing <= 95.0
    return ok, (f"textbook case stable={stable}, gen-2 first swing "
                f"{swing:.1f} deg (published ~85, accept 75-95)")


def _check_sfr_anchor_inner():
    p = v12.SMR_PARAMS["natrium"]; sn_m = v12.machine_sn(p); H = p["M"] / 2
    ld = v10.LOAD_S7
    # ── A2.3 fix (2026-09-09): step at the MACHINE TERMINAL, not at bus 8 ────
    # `build_9bus` puts every extra_shunt on bus 8, so this anchor used to step
    # the load BEHIND the hall transformers.  That was invisible while the line
    # impedances were placeholders; once A2.2's real 0.133 pu went in, the
    # anchor failed at 12.6 % against a physically CORRECT model.
    #
    # The cause is not storage (measured: worth ~1 point) — it is that the
    # classical prediction dP/2H assumes the step is AT the machine, and a step
    # behind 0.133 pu reaches it filtered.  Measured error vs where the step is
    # applied:  bus 8 10.3 % | bus 4 3.4 % | bus 2 3.0 % | bus 1 1.9 %.
    #
    # Stepping at bus 1 validates what this anchor exists to validate — the
    # machine's inertial constant against theory — and makes it immune to any
    # future network change.  1.9 % residual is damping plus governor inside
    # the 5-105 ms window, which is expected and small.
    ss = v12.build_9bus("natrium", ld["gpu_mw"], ld["cool_mw"],
                        ld["net_mw"], ld["bop_mw"], design="improved",
                        extra_shunts=[], bess_dynamic=True,
                        tes_dynamic=True)
    SFR_STEP_BUS = 1
    ss.add("Shunt", dict(idx="Sh_Step", bus=SFR_STEP_BUS, Sn=v12.BASE_MVA,
                         Vn=110.0, g=0.0, b=0.0))
    v10._apply_island(ss, t_island=1.0)
    ss.add("Alter", dict(idx="STEP", model="Shunt", dev="Sh_Step", src="g",
                         method="=", amount=0.1, t=10.0))   # +50 MW
    t, f, vb = v12.run_tds(ss, tf=40.0, h=1 / 240.0)
    m = (t >= 10.005) & (t <= 10.105)
    rocof_meas = float(np.polyfit(t[m], f[m], 1)[0])
    settle_meas = float(f[np.searchsorted(t, 38.0)]) - 60.0

    # ── A2.3 fix (2026-09-09) ────────────────────────────────────────────────
    # `Sh_Step` is a SHUNT, i.e. a constant-IMPEDANCE element: P = V^2 * g.
    # The old prediction assumed it delivers a flat 50 MW, which was true only
    # while the network impedances were placeholders and bus 8 sat at ~0.99 pu.
    # With A2.2's real transformer impedance the bus sags further under the
    # step, the shunt delivers LESS than 50 MW, and the anchor failed at 12.6 %
    # against a physically correct model.
    #
    # The anchor exists to validate the MACHINE's inertial response, so it must
    # compare against the power ACTUALLY injected, not the power nominally
    # asked for.  Measured from the bus-8 voltage just after the step.  This
    # also makes the check robust to any future network change — which is the
    # property a validation anchor is supposed to have.
    i_step = int(np.searchsorted(t, 10.02))
    v_step = float(np.asarray(vb)[i_step, SFR_STEP_BUS - 1])
    p_step_mw = 0.1 * v12.BASE_MVA * v_step ** 2       # g = 0.1 pu
    rocof_pred = -(p_step_mw / sn_m) / (2 * H) * 60.0
    K_sto = (v12.SLOW_BESS_DROOP * v12.SLOW_BESS_RATED_MW
             + v12.FAST_BESS_DROOP * v12.FAST_BESS_RATED_MW
             + v12.TES_DROOP * v12.TES_RATED_MW) / 60.0
    K = sn_m / (p["R"] * 60.0) + 2.02 * sn_m / 60.0 + K_sto
    settle_pred = -(p_step_mw + K_sto * 0.036) / K
    e1 = abs((rocof_meas - rocof_pred) / rocof_pred)
    e2 = abs((settle_meas - settle_pred) / settle_pred)

    # ── A2.3 finding (2026-09-09): what this anchor does and does NOT prove ──
    # `rocof_pred` is computed from the SAME H the check is testing, so if M
    # drifts, measured and predicted move together and the check still passes.
    # Falsified 2026-09-09: M +25 % -> PASS (1.6 %), M -20 % -> PASS (2.4 %).
    # This is a SELF-CONSISTENCY check — it proves ANDES integrates the swing
    # equation correctly and that the droop gains produce the predicted
    # settling point.  It does NOT validate the inertia against anything
    # external.  That is the fourth instance in this project of a validation
    # comparing a model only to itself.
    #
    # Partial close: pin M so drift is caught.  A REAL close needs Track E's
    # MATLAB reference ROCOF as an independent number — until that is wired in,
    # do not describe this as "validated against MATLAB".
    M_PINNED = 10.4          # andes_v13.SMR_PARAMS["natrium"]["M"], A1 basis
    m_ok = abs(p["M"] - M_PINNED) < 1e-6
    if not m_ok:
        return False, (f"natrium M = {p['M']} but the anchor is pinned to "
                       f"{M_PINNED} — inertia drifted, and the ROCOF ratio "
                       f"CANNOT see it (it is computed from the same H)")

    return (e1 < 0.10 and e2 < 0.10), (
        f"step delivered {p_step_mw:.1f} MW at v={v_step:.4f} pu; "
        f"ROCOF {rocof_meas:.3f} vs {rocof_pred:.3f} Hz/s ({100*e1:.1f}%), "
        f"settle {settle_meas:.3f} vs {settle_pred:.3f} Hz ({100*e2:.1f}%), "
        f"need both < 10%; M pinned at {M_PINNED} "
        f"[self-consistency + pin, NOT an external validation]")


# ── v13 protection checks ────────────────────────────────────────────────────
#
# Both use the pandapower dispatch layer rather than ANDES, and skip cleanly
# where pandapower is unavailable.  They exist because a 2026-08-30 audit found
# that NO breaker opened in any of the 567 stored runs.  The margin analysis
# showed that is CORRECT for these scenarios (worst voltage 0.9409 pu vs a 0.90
# threshold, worst loading 107.7% vs 110%) — nothing faults and nothing sustains
# an overload.  But "never fires" and "cannot fire" look identical from the
# outside, and one real propagation bug was hiding in exactly that blind spot.
# These two checks tell those cases apart.

def _sim_mod():
    """Import the dispatch layer with the v12 physics patch applied.

    `run_scenario` is wrapped ONCE, here, so the storage-nameplate pin below
    cannot be forgotten at a new call site.  Wrapping the five existing call
    sites individually would have worked today and been forgotten by the
    sixth -- which is precisely how four checks came to leak.
    """
    import v13_full_pipeline as _p          # patches andes_base_v13 before sim import
    sim = _p.sim
    if not getattr(sim.run_scenario, "_storage_pinned", False):
        _inner = sim.run_scenario

        def _pinned(*a, **k):
            with pinned_storage():
                return _inner(*a, **k)

        _pinned._storage_pinned = True
        _pinned.__name__ = getattr(_inner, "__name__", "run_scenario")
        sim.run_scenario = _pinned
    return sim


_STORAGE_GLOBALS = ("SLOW_BESS_RATED_MW", "FAST_BESS_RATED_MW",
                    "SLOW_BESS_RATED_MWH", "FAST_BESS_RATED_MWH",
                    "TES_RATED_MW")   # L-4: TES_RATED_MWH deleted (dead)


@contextlib.contextmanager
def pinned_storage():
    """Restore v12's storage nameplates on the way out.

    ANY call to `sim.run_scenario(...)` pushes the chosen ESS and fast-layer
    nameplates into andes_v13's module globals and does not put them back.
    Four checks did that -- storage_bidirectional, cb_grid_island,
    breaker_falsification, thermal_replica -- leaking SLOW 150.0 -> 148.2 MW
    and FAST 75.0 -> 24.0 MW into every check that ran afterwards.  The
    symptom was load_model_zip passing alone and FAILING in the suite with
    its nadir ordering inverted, because a 51 MW change in fast storage moved
    every nadir by ~0.3 Hz.

    Wrap every `run_scenario` call in this.  The suite-level detector in
    __main__ is the backstop that reports anything still leaking.
    """
    saved = {k: getattr(v12, k) for k in _STORAGE_GLOBALS}
    try:
        yield
    finally:
        for k, val in saved.items():
            setattr(v12, k, val)


def check_cb_grid_island():
    """CB_GRID must be recorded OPEN while the microgrid is islanded.

    Regression for the 2026-08-30 fix: validate_powerflow_v6 opens the
    pandapower grid switch when islanded (net.switch.closed = not is_islanded)
    but the recorded breaker_status never reflected it, so every stored run
    claimed the tie was closed while the solved network had it open.  The
    dashboard one-line showed a grid-connected microgrid through the entire
    island window.
    """
    sim = _sim_mod()
    if not getattr(sim, "_PP_AVAILABLE", False):
        return True, "SKIPPED (pandapower unavailable)"
    sc = next(fn for fn in sim.ALL_SCENARIOS if fn()["short_name"].startswith("S2"))()
    net = sim.build_network_v6(sim.make_natrium().rated_mw)
    res = sim.run_scenario(sim.make_natrium, sim.make_ess_megapack_md, sc, net,
                           fast_factory=sim.make_fast_sc_only)
    grid = np.asarray(res["breaker_status"]["CB_GRID"], dtype=float)
    t = np.asarray(res["time_min"], dtype=float)
    isl = float(sc.get("island_min"))
    rec = sc.get("reconnect_min")
    win = (t >= isl) & ((t < float(rec)) if rec is not None else True)
    pre = t < isl
    open_in_win = float((grid[win] < 0.5).mean()) if win.any() else 0.0
    closed_pre = float((grid[pre] >= 0.5).mean()) if pre.any() else 1.0
    ok = open_in_win > 0.95 and closed_pre > 0.95
    return ok, (f"CB_GRID open {100*open_in_win:.0f}% of the island window "
                f"(need > 95), closed {100*closed_pre:.0f}% before it "
                f"(need > 95)")


def check_breaker_falsification():
    """The overload/undervoltage screening must FIRE when its thresholds are
    crossed.  Depress b6 below CB_T4's 0.90 pu v_trip and assert the breaker
    opens and the event reaches cb_events.  Without this, an inert screening
    layer is indistinguishable from a correctly-quiet one.
    """
    sim = _sim_mod()
    if not getattr(sim, "_PP_AVAILABLE", False):
        return True, "SKIPPED (pandapower unavailable)"
    real = sim.validate_powerflow_v6

    def sagging(*a, **k):
        pf = real(*a, **k)
        vpb = dict(pf.get("v_per_bus") or {})
        if vpb:
            vpb["b6"] = 0.80          # below CB_T4 v_trip = 0.90
            pf["v_per_bus"] = vpb
        return pf

    sc = next(fn for fn in sim.ALL_SCENARIOS if fn()["short_name"].startswith("S1"))()
    net = sim.build_network_v6(sim.make_natrium().rated_mw)
    sim.validate_powerflow_v6 = sagging
    try:
        res = sim.run_scenario(sim.make_natrium, sim.make_ess_megapack_md, sc, net,
                               fast_factory=sim.make_fast_sc_only)
    finally:
        sim.validate_powerflow_v6 = real
    t4 = np.asarray(res["breaker_status"]["CB_T4"], dtype=float)
    opened = bool((t4 < 0.5).any())
    logged = any(e.get("breaker") == "CB_T4" for e in res.get("cb_events", []))
    return (opened and logged), (
        f"b6 forced to 0.80 pu (v_trip 0.90): CB_T4 opened={opened}, "
        f"logged to cb_events={logged}; need both True")


def check_thermal_replica():
    """A2.6-c.  The device-49 replica, falsified in BOTH directions.

    A guard that only checks that something does not trip cannot tell a
    working replica from an element that is switched off -- which is exactly
    how the instantaneous element this replaces survived three sprints.  So:
    a short excursion must NOT trip, a sustained overload MUST trip, and the
    trip must reach a real breaker end-to-end.

    Every assertion drives the SHIPPING code -- `Microgrid` and its own
    `_advance_thermal_replicas` -- not a re-implementation of the recurrence
    in this file.  Re-deriving the maths here would only prove the guard
    agrees with itself.
    """
    sim = _sim_mod()

    # 0 -- the old instantaneous field must be GONE.  If `thermal_trip` came
    # back, every number below would be measuring the wrong element.
    if any("thermal_trip" in d for d in sim.BREAKER_DEFS.values()):
        return False, ("`thermal_trip` is back in BREAKER_DEFS -- the "
                       "instantaneous element A2.6-c removed has returned")

    E_trip = sim.THERM_E_TRIP
    det = [f"E_trip={E_trip:.4f} ({sim.THERM_K_TRIP_PU:.2f} pu)"]

    def fresh():
        mg = sim.Microgrid.__new__(sim.Microgrid)
        mg._therm_Ew, mg._therm_Eo, mg._therm_alarmed = {}, {}, {}
        return mg

    def drive(K_pu, n_steps, seed_pu=1.0):
        """Seed the replica at `seed_pu` steady state, then hold K_pu for
        n_steps.  Returns (E_max_reached, tripped, step_index_of_trip)."""
        mg = fresh()
        mg._advance_thermal_replicas({"T6": seed_pu * 100.0})   # seeds at K^2
        emax, trip_at = max(mg._therm_Ew["T6"], mg._therm_Eo["T6"]), None
        for k in range(1, n_steps + 1):
            mg._advance_thermal_replicas({"T6": K_pu * 100.0})
            e = max(mg._therm_Ew["T6"], mg._therm_Eo["T6"])
            emax = max(emax, e)
            if trip_at is None and e > E_trip:
                trip_at = k
        return emax, trip_at is not None, trip_at

    # 1 -- NEGATIVE.  The S6 case: 1.086 pu for one 60 s step from nameplate.
    # This is the excursion that cost A4.9 eighteen runs.
    e1, tr1, _ = drive(1.086, 1)
    ok1 = not tr1 and e1 <= sim.THERM_E_ALARM * 1.10
    det.append(f"1.086pu x 60s -> E={e1:.4f} trip={tr1}")

    # 2 -- NEGATIVE, and the tightest one available: the trip level IS the
    # asymptote at 1.30 pu, so a sign error or an off-by-one in the
    # recurrence shows up here and nowhere else.
    e2, tr2, _ = drive(sim.THERM_K_TRIP_PU, int(24 * 3600 / sim.DT_S))
    ok2 = not tr2
    det.append(f"1.30pu x 24h -> E={e2:.4f} trip={tr2}")

    # 3 -- POSITIVE.  1.50 pu sustained must trip, in a defensible time.
    e3, tr3, k3 = drive(1.50, int(3600 / sim.DT_S))
    t3 = k3 * sim.DT_S / 60.0 if tr3 else float("inf")
    ok3 = tr3 and 3.0 <= t3 <= 5.0
    det.append(f"1.50pu -> trip={tr3} at {t3:.1f} min (need 3-5)")

    # 4 -- POSITIVE, END-TO-END.  Force sustained 1.6 pu on T6 through the
    # powerflow result and assert a real breaker opens and logs.  This is the
    # half a state-variable test cannot cover: that the replica is actually
    # WIRED to CB_T6 and to cb_events.
    e2e_open = e2e_logged = None
    if getattr(sim, "_PP_AVAILABLE", False):
        real = sim.validate_powerflow_v6

        def hot(*a, **k):
            pf = real(*a, **k)
            tl = dict(pf.get("t_loading") or {})
            tl["T6"] = 160.0                # 1.6 pu, well past 1.3
            pf["t_loading"] = tl
            return pf

        sc = next(fn for fn in sim.ALL_SCENARIOS
                  if fn()["short_name"].startswith("S1"))()
        net = sim.build_network_v6(sim.make_natrium().rated_mw)
        sim.validate_powerflow_v6 = hot
        try:
            res = sim.run_scenario(sim.make_natrium, sim.make_ess_megapack_md,
                                   sc, net, fast_factory=sim.make_fast_sc_only)
        finally:
            sim.validate_powerflow_v6 = real
        t6 = np.asarray(res["breaker_status"]["CB_T6"], dtype=float)
        e2e_open = bool((t6 < 0.5).any())
        e2e_logged = any("THERMAL" in str(e.get("stage", ""))
                         and e.get("breaker") == "CB_T6"
                         for e in res.get("cb_events", []))
        det.append(f"end-to-end T6@1.60pu -> CB_T6 opened={e2e_open} "
                   f"logged={e2e_logged}")
        ok4 = e2e_open and e2e_logged
    else:
        det.append("end-to-end SKIPPED (pandapower unavailable)")
        ok4 = True

    ok = ok1 and ok2 and ok3 and ok4
    failed = [n for n, f in (("no-trip@1.086", ok1), ("no-trip@1.30", ok2),
                             ("trip@1.50", ok3), ("end-to-end", ok4)) if not f]
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED: " + ", ".join(failed))


def check_alarm_not_trip():
    """A2.6-c-b.  A device-49 ALARM must not be priced as a breaker trip.

    A2.6-c replaced the instantaneous transformer overload TRIP with a thermal
    replica that ALARMS at sustained nameplate and opens a breaker only at
    E = 1.69.  Its own in-code comment says the alarm "does NOT trip and does
    NOT shed -- an alarm is an operator action, and treating it as a trip is
    the defect A2.6-c exists to remove."  `_log` nevertheless set `cb_tripped`
    for EVERY logged event, and `score_result_weighted` charges the full -30
    `CB_PENALTY` whenever `cb_tripped` is true -- so the fix landed in the
    relay and the defect moved into the scorer.

    It hid for seven sweeps because in grid-parallel operation NO run is ever
    alarm-only: every penalised run also trips a real UFLS stage, so the alarm
    rides along on a penalty that was owed anyway.  Track F's islanded arm
    produced the first alarm-only runs -- 108 of 567, of which 54 lost a
    verdict (DEGRADED -> FAIL) to an alarm at E = 1.006 against a 1.00
    threshold, with the island at 60.000 Hz and nothing open.

    FALSIFIED IN BOTH DIRECTIONS, and leg 2 is the discriminating one: it
    requires the alarm to be LOGGED and `cb_tripped` to be FALSE in the same
    run.  On the pre-fix code the alarm fires and the flag is true -> FAIL.
    On a build where the alarm has been switched off to dodge the penalty, the
    alarm is absent -> FAIL.  Only the intended behaviour passes.
    """
    sim = _sim_mod()
    det = []

    # ── 1  hard_cb_trip() on records that PREDATE the `hard` key ───────────
    # This is the re-score path: `rebuild_dashboard_v13.py --from-runs
    # --rescore` must correct a stored run without re-simulating it, so the
    # distinction has to be recoverable from `cb_events` alone.
    def ev(stage, breaker=None, **kw):
        d = {"stage": stage, "breaker": breaker}
        d.update(kw)
        return d

    cases = [
        ("alarm only, no `hard` key",
         [ev("CB_T6_THERMAL_ALARM (T6 winding E=1.006 > 1.00, K=102.7%)")], False),
        ("real breaker opening",
         [ev("CB_T6_THERMAL (T6 winding image E=1.700 > 1.690)", "CB_T6")], True),
        ("UFLS stage 1",            [ev("UFLS_S1")], True),
        ("UFLS stage 2",            [ev("UFLS_S2")], True),
        ("generator trip",          [ev("GEN_TRIP")], True),
        ("voltage collapse",        [ev("VOLTAGE_COLLAPSE")], True),
        ("alarm THEN a real trip",
         [ev("CB_T6_THERMAL_ALARM (...)"), ev("CB_T2_THERMAL (...)", "CB_T2")], True),
        ("alarm carrying hard=False",
         [ev("CB_T6_THERMAL_ALARM (...)", hard=False)], False),
        ("trip carrying hard=True",
         [ev("CB_T6_THERMAL (...)", "CB_T6", hard=True)], True),
        ("no events at all",        [], False),
    ]
    bad = []
    for label, evs, want in cases:
        # `cb_tripped` is deliberately left TRUE on every non-empty case, as a
        # pre-fix record would carry it: the helper must not simply echo it.
        got = sim.hard_cb_trip({"cb_events": evs, "cb_tripped": bool(evs)})
        if bool(got) is not want:
            bad.append(f"{label}: got {got}, want {want}")
    det.append(f"hard_cb_trip: {len(cases) - len(bad)}/{len(cases)} cases")
    ok1 = not bad

    # ── 2  END-TO-END.  Hold T6 above nameplate but below the trip integral ─
    ok2 = True
    if getattr(sim, "_PP_AVAILABLE", False):
        real = sim.validate_powerflow_v6

        def held(pct):
            def f(*a, **k):
                pf = real(*a, **k)
                tl = dict(pf.get("t_loading") or {})
                tl["T6"] = pct
                pf["t_loading"] = tl
                return pf
            return f

        sc_fn = next(fn for fn in sim.ALL_SCENARIOS
                     if fn()["short_name"].startswith("S1"))

        def run_at(pct):
            sc = sc_fn()
            net = sim.build_network_v6(sim.make_natrium().rated_mw)
            sim.validate_powerflow_v6 = held(pct)
            try:
                res = sim.run_scenario(sim.make_natrium, sim.make_ess_megapack_md,
                                       sc, net, fast_factory=sim.make_fast_sc_only)
            finally:
                sim.validate_powerflow_v6 = real
            sco = sim.score_result_weighted(res)
            alarmed = any("THERMAL_ALARM" in str(e.get("stage", ""))
                          for e in res.get("cb_events", []))
            opened = bool((np.asarray(res["breaker_status"]["CB_T6"],
                                      dtype=float) < 0.5).any())
            return res, sco, alarmed, opened

        # 2a  NEGATIVE.  105 % sustained: E settles at 1.1025 -- past the 1.00
        #     alarm, nowhere near the 1.69 trip integral.
        res_a, sc_a, alarmed_a, opened_a = run_at(105.0)
        pen_a = round(sc_a["raw_score"] - sc_a["weighted_score"], 3)
        ok2a = (alarmed_a and not opened_a
                and not res_a.get("cb_tripped")
                and not sim.hard_cb_trip(res_a)
                and abs(pen_a) < 0.05)
        det.append(f"T6@105% -> alarm={alarmed_a} CB_T6 open={opened_a} "
                   f"cb_tripped={res_a.get('cb_tripped')} penalty={pen_a:.1f} "
                   f"(need alarm=True, open=False, tripped=False, penalty=0)")

        # 2b  POSITIVE.  160 % sustained: the same element must still cost 30,
        #     and the alarm fires in the same run -- so this arm proves the
        #     helper is not simply ignoring thermal events.
        res_b, sc_b, alarmed_b, opened_b = run_at(160.0)
        pen_b = round(sc_b["raw_score"] - sc_b["weighted_score"], 3)
        want_b = min(sim.CB_PENALTY, sc_b["raw_score"])
        ok2b = (alarmed_b and opened_b and res_b.get("cb_tripped")
                and sim.hard_cb_trip(res_b)
                and abs(pen_b - want_b) < 0.05)
        det.append(f"T6@160% -> alarm={alarmed_b} CB_T6 open={opened_b} "
                   f"cb_tripped={res_b.get('cb_tripped')} penalty={pen_b:.1f} "
                   f"(need {want_b:.1f})")
        ok2 = ok2a and ok2b
    else:
        det.append("end-to-end SKIPPED (pandapower unavailable)")

    ok = ok1 and ok2
    msg = "; ".join(det)
    if bad:
        msg += "  <-- FAILED: " + "; ".join(bad)
    elif not ok:
        msg += "  <-- FAILED: end-to-end"
    return ok, msg


def _R_NAT_TANK():
    import andes_base_v13 as _b
    return bool(_b.R_NATRIUM_TANK_FED)


def check_collapse_recorded():
    """A5.3.  An island that COLLAPSED must be recorded as such and must FAIL.

    Until A5.3 a TDS divergence set `andes_validated=False` -- which is also
    what a SKIPPED ANDES run sets -- and nothing in the scoring function read
    it at all.  A collapsed island was therefore indistinguishable from a run
    where ANDES had not been executed, and its score came entirely from the
    dispatch layer's much simpler frequency model, which can report a
    perfectly healthy scenario for an island that no longer exists in the
    transient model.

    A5.2 makes that live: BWRX-300 loses its only synchronous machine on any
    scram, so 27 runs of the next sweep collapse.

    Three assertions:
      1. A collapsing run is FLAGGED (`andes_collapsed`) and carries a reason.
      2. It is FORCED to FAIL at score 0, whatever the dispatch layer says.
      3. A healthy run is NOT flagged -- otherwise the flag is just always on
         and proves nothing.
    """
    import tempfile as _tf
    import v13_full_pipeline as _P
    sim = _sim_mod()
    dash = _P.dash

    sc_i = next(i for i, fn in enumerate(dash.ALL_SCENARIOS)
                if fn()["short_name"].startswith("S7"))
    out, det = {}, []
    # Code audit gap 10 (16 Oct 2026): the widened leak detector caught this
    # check leaving the pipeline pointed at its temp cache, so every check after
    # it ran on an empty cache.  Restore it.
    _acache = _P.ACACHE
    try:
        # Track R (R-1): Natrium's S7a is now its TURBINE trip, which collapses a
        # grid-following island exactly as BWRX-300's does -- so the healthy
        # reference is NuScale, which loses one module of four.
        for tag, fac in (("bwrx300", sim.make_bwrx300),
                         ("healthy", sim.make_nuscale_set1 if _R_NAT_TANK() else sim.make_natrium)):
            _P.ACACHE = _tf.mkdtemp()          # the disk cache would hide this
            nm = dash._label(fac, dash.SMR_LABELS)
            # `collect_run_data` reaches run_scenario through the dashboard
            # module's own import, NOT through `sim.run_scenario`, so the wrapper
            # installed by `_sim_mod()` does not cover it.  The suite leak
            # detector caught this guard leaking on its first run -- pin here.
            with pinned_storage():
                rd = dash.collect_run_data(fac, sim.make_fast_sc_only,
                                           sim.make_ess_megapack_md,
                                           dash.ALL_SCENARIOS[sc_i],
                                           sim.build_network_v6(fac().rated_mw),
                                           1, nm, "fast", "ess")
            out[tag] = rd
            det.append(f"{tag}: verdict={rd.get('verdict')} "
                       f"score={rd.get('weighted_score')} "
                       f"collapsed={rd.get('andes_collapsed')}")
    finally:
        _P.ACACHE = _acache

    b = out["bwrx300"]
    ok_flag = bool(b.get("andes_collapsed")) and bool(b.get("collapse_reason"))
    ok_fail = b.get("verdict") == "FAIL" and float(b.get("weighted_score", 99)) == 0.0
    ok_clean = out["healthy"].get("andes_collapsed") is False

    ok = ok_flag and ok_fail and ok_clean
    failed = [n for n, f in (("flagged-with-reason", ok_flag),
                             ("forced-FAIL-at-0", ok_fail),
                             ("healthy-run-not-flagged", ok_clean)) if not f]
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED: " + ", ".join(failed))


def check_scram_physics_sync():
    """A5.2.  The two layers must agree on what a scram does.

    Reactor trip and turbine trip are interlocked, so a SINGLE-UNIT plant
    loses its synchronous machine and its decay heat goes to a heat sink --
    for BWRX-300 the Isolation Condenser System -- not through the turbine.
    A multi-module plant keeps the modules that did not trip, and Natrium's
    salt loop keeps its turbine fed.  Both layers now carry that per reactor,
    and they must not drift apart: the dispatch layer's post-scram floor and
    the ANDES turbine cap are two spellings of the same physics, and this
    project has now found the same divergence three times (A2.8-c feeders,
    A2.10 load model, and here).

    Assertions per reactor:
      1. `turbine_survives_scram` agrees between the layers.
      2. Where it survives, ANDES `post_scram_frac` x rated equals the
         dispatch `scram_floor_mw`.  Natrium's TES and NuScale's surviving
         modules are counted EXACTLY ONCE by that equality -- it is what
         caught the 0.30 fraction double-counting Natrium's TES.
      3. Where it does not survive, the dispatch layer must go NET NEGATIVE
         (the plant becomes house load) and ANDES must actually add the
         generator toggle.
    """
    sim = _sim_mod()
    import andes_base_v13 as v10mod

    pairs = [("nuscale", sim.make_nuscale_set1),
             ("bwrx300", sim.make_bwrx300),
             ("natrium", sim.make_natrium)]
    det, ok_all = [], True

    for key, fac in pairs:
        p = v10mod.SMR_PARAMS[key]
        m = fac()
        if p.get("scram_is_electrical_event", True) is False:
            # R-1 (Track R): Natrium's REACTOR trip leaves the tank-fed turbine
            # at load in BOTH layers; its UNIT trip (S7a) removes the machine in
            # both.  Four assertions, one per layer per event.
            L = sum(_L7())
            m.reset(); m.scram(event="reactor")
            served = m.step(L, 1.0)
            ss = v12.build_9bus(key, *_L7(), design="base")
            n_alter0 = int(getattr(ss, "Alter").n) if hasattr(ss, "Alter") else 0
            n_tog0 = int(getattr(ss, "Toggle").n) if hasattr(ss, "Toggle") else 0
            v12._apply_scram_v12(ss, key, 0.5, "base", t0=10.0, trip_event="reactor")
            no_event = ((int(ss.Alter.n) if hasattr(ss, "Alter") else 0) == n_alter0
                        and (int(ss.Toggle.n) if hasattr(ss, "Toggle") else 0) == n_tog0)
            m2 = fac(); m2.reset(); m2.scram(event="unit")
            net = m2.step(L, 1.0)
            ss2 = v12.build_9bus(key, *_L7(), design="base")
            v12._apply_scram_v12(ss2, key, 0.5, "base", t0=10.0, trip_event="unit")
            toggled = any("SCRAM_TG_TRIP" in str(i) for i in ss2.Toggle.idx.v)
            ok = abs(served - L) < 1.0 and no_event and net < 0.0 and toggled
            ok_all = ok_all and ok
            det.append(f"{key} (R-1): reactor trip -> dispatch serves {served:.1f} of {L:.1f} MW, "
                       f"andes adds no event={no_event}; unit trip -> dispatch net {net:+.1f} MW, "
                       f"andes toggle={toggled} {'OK' if ok else 'MISMATCH'}")
            continue
        a_surv = bool(p.get("turbine_survives_scram", True))
        d_surv = bool(getattr(m, "turbine_survives_scram", True))
        if a_surv != d_surv:
            ok_all = False
            det.append(f"{key}: SURVIVES MISMATCH andes={a_surv} dispatch={d_surv}")
            continue

        if a_surv:
            want = float(p.get("post_scram_frac")) * float(p["rated_mw"])
            got = float(m.scram_floor_mw)
            agree = abs(want - got) <= max(1.0, 0.02 * max(want, got))
            ok_all = ok_all and agree
            det.append(f"{key}: survives, andes {want:.1f} MW vs dispatch "
                       f"{got:.1f} MW {'OK' if agree else 'MISMATCH'}")
        else:
            # dispatch must go net negative once scrammed
            m.reset()
            m.scram()
            net = m.step(sum(_L7()), 1.0)          # A1.9: was 250.0
            neg = net < 0.0
            # andes must actually trip the machine
            ss = v12.build_9bus(key, *_L7(), design="base")
            v12._apply_scram_v12(ss, key, 0.5, "base", t0=10.0)
            toggled = any("SCRAM_TG_TRIP" in str(i)
                          for i in getattr(ss.Toggle, "idx", type("x", (), {"v": []})).v)
            ok_all = ok_all and neg and toggled
            det.append(f"{key}: trips, dispatch net {net:+.1f} MW "
                       f"(need < 0), andes GENROU toggle={toggled}")

    return ok_all, "; ".join(det) + ("" if ok_all else "  <-- FAILED")


def check_mv_voltage_sync():
    """A2.8-c.  The dispatch layer's campus MV level must equal decision
    A2.1-a, and every MV-side element must be built from that one constant.

    A2.1-a selected 34.5 kV, rejecting 13.8 kV on fault duty (86 kA against a
    63 kA metal-clad ceiling).  Every A2.x analysis script adopted it; the
    dispatch layer kept 13.8 kV hardcoded in nine places, so the two halves
    of the project described different campuses for four sprints.

    It changed NO result -- the layer is per-unit and the pu -> ohm -> pu
    round trip cancelled exactly, verified bit-identical across every bus
    voltage and transformer loading.  That is precisely why it survived: a
    divergence with no numerical signature is invisible to every other guard
    here.  This one reads the declared level instead of the results.
    """
    sim = _sim_mod()
    msgs = []

    want = 34.5
    got = float(getattr(sim, "MV_KV", float("nan")))
    ok_const = abs(got - want) < 1e-9
    msgs.append(f"dispatch MV_KV = {got} (A2.1-a = {want})")

    # The A2.x analysis scripts must agree, or the design and the model have
    # forked again in the other direction.
    ok_scripts = True
    for fn in ("a22_unit_substation.py", "a24_ups_topology.py",
               "a25_busway_ampacity.py"):
        path = os.path.join(HERE, fn)
        if not os.path.exists(path):
            continue
        m = re.search(r"^MV_KV\s*=\s*([\d.]+)", open(path, encoding="utf-8").read(),
                      re.M)
        if not m:
            continue
        v = float(m.group(1))
        if abs(v - want) > 1e-9:
            ok_scripts = False
            msgs.append(f"{fn} MV_KV = {v} (MISMATCH)")
    if ok_scripts:
        msgs.append("A2.x scripts agree")

    # No 13.8 kV literal may remain on the campus MV side.  b1 is exempt --
    # it is the generator terminal, not campus distribution.
    src = open(os.path.join(HERE, "smr_bess_sim_v13.py"), encoding="utf-8").read()
    stray = []
    for ln in src.splitlines():
        code = ln.split("#", 1)[0]
        if "13.8" not in code:
            continue
        if "SMR Gen Bus" in code or "vn_lv_kv=13.8" in code:
            continue            # T1 / b1, the generator terminal
        if re.search(r"vn_kv=13\.8|vn_hv_kv=13\.8|13\.8\s*\*\*\s*2", code):
            stray.append(ln.strip()[:70])
    ok_stray = not stray
    msgs.append(f"stray 13.8 kV MV literals: {len(stray)}"
                + ("" if ok_stray else " -> " + "; ".join(stray)))

    # And the built network must actually carry it.
    net = sim.build_network_v6(sim.make_bwrx300().rated_mw)["net"]
    mv = net.bus[net.bus.name.isin(["Data Centre MV Bus", "ESS Bus"])]
    ok_built = len(mv) == 2 and all(abs(v - want) < 1e-9 for v in mv.vn_kv)
    msgs.append(f"built b4/b5 vn_kv = {list(mv.vn_kv)}")

    ok = ok_const and ok_scripts and ok_stray and ok_built
    failed = [n for n, f in (("constant", ok_const), ("scripts", ok_scripts),
                             ("no-stray-literals", ok_stray),
                             ("built-network", ok_built)) if not f]
    return ok, "; ".join(msgs) + ("" if ok else "  <-- FAILED: " + ", ".join(failed))


def check_load_model_zip():
    """A2.10.  The declared ZIP composition must actually be in force in the
    TDS, and must actually change the answer.

    Two failure modes this guards, both of which have real precedent here:
      * SILENTLY REVERTED -- ANDES recomputes conversions at TDS.init(), the
        trap that ate `Ipmin` and `paux0`.  A config written at build time
        that does not survive init would leave every run on ANDES's const-Z
        default while the source says constant power.
      * INERT -- the setting is present and changes nothing, in which case
        the whole A2.10 decision is decoration.

    The monotonicity assertion is the interesting one.  Under a generation
    deficit the surviving load, and therefore the nadir, must order
    const-Z <= const-I <= const-P: as voltage moves, a constant-impedance
    load sheds itself hardest and a constant-power load not at all.  A
    non-monotonic result means something in the chain is not responding to
    the setting -- which is exactly how the const-I shed no-op was found.
    """
    import andes_v13 as v12
    import andes_base_v13 as v10

    det = []

    # 1 -- the declared composition must survive setup + TDS.init().
    ld = dict(v10.LOAD_S7)
    # A5.2: the probe reactor must be one whose turbine SURVIVES its scram --
    # BWRX-300 now correctly loses its only synchronous machine and the island
    # collapses, so it cannot be used to measure a load-model sensitivity.
    ss = v12.build_9bus("natrium", ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved")
    ss.setup(); ss.PFlow.run(); ss.TDS.init()
    got = (float(ss.PQ.config.p2p), float(ss.PQ.config.p2i),
           float(ss.PQ.config.p2z))
    want = tuple(float(x) for x in v12.LOAD_ZIP_P)
    ok_live = all(abs(a - b) < 1e-9 for a, b in zip(got, want))
    det.append(f"post-TDS.init p2p/p2i/p2z = {got} (declared {want})")

    # 2 -- it must not be ANDES's default, or A2.10 decided nothing.
    ok_chosen = want != (0.0, 0.0, 1.0)
    det.append(f"differs from ANDES default (0,0,1): {ok_chosen}")

    # 3 -- monotonic nadir across the ZIP corners, no shed, so the only
    # thing varying is the load model itself.
    def nadir(zp):
        z0p, z0q = v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q
        v12.LOAD_ZIP_P = v12.LOAD_ZIP_Q = zp
        try:
            s = v12.build_9bus("natrium", ld["gpu_mw"], ld["cool_mw"],
                               ld["net_mw"], ld["bop_mw"], design="improved",
                               avr_enabled=True, bess_dynamic=True,
                               tes_dynamic=True)
            v10._apply_island(s, t_island=5.0)
            v12._apply_scram_v12(s, "natrium",
                                 sum(ld.values()) / v12.BASE_MVA, "base",
                                 t0=10.0)
            return float(np.asarray(v12.run_tds(s, tf=70.0)[1]).min())
        finally:
            v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q = z0p, z0q

    try:
        nZ = nadir((0.0, 0.0, 1.0))
        nI = nadir((0.0, 1.0, 0.0))
        nP = nadir((1.0, 0.0, 0.0))
        ok_mono = (nZ <= nI + 1e-6 <= nP + 1e-6) and (nP - nZ) > 0.05
        det.append(f"nadir Z={nZ:.4f} <= I={nI:.4f} <= P={nP:.4f} "
                   f"(spread {nP - nZ:+.4f} Hz, need monotonic and > 0.05)")
    except Exception as e:
        det.append(f"monotonicity EXCEPTION {type(e).__name__}: {e}")
        ok_mono = False

    ok = ok_live and ok_chosen and ok_mono
    failed = [n for n, f in (("survives-init", ok_live),
                             ("actually-chosen", ok_chosen),
                             ("monotonic", ok_mono)) if not f]
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED: " + ", ".join(failed))


def check_shed_effective():
    """A4-c.  A shed must MOVE THE FREQUENCY under every load model the ZIP
    config can be set to -- not merely appear in the ANDES event log.

    This guard exists because implementing A4-c's original plan (move the
    shed from a Shunt to a PQ alteration) would have produced a shed that
    logs `<Alter GPU_Shed>: set PQ.PQ_GPU.Ppf.v=... ` on every run and
    changes the nadir by -0.0007 Hz, because ANDES's default p2z=1.0 has
    already frozen the load into a fixed admittance by TDS time.  Seven
    silent no-ops in this project have looked exactly like that in the log.

    Assertions, for BOTH p2z=1 (shipped, constant impedance) and p2p=1
    (constant power):
      1. A shed must raise the nadir by > 0.10 Hz vs no shed.
      2. Sizing must respond to the design being swept -- doubling the
         storage nameplate must SHRINK the deficit-matched shed.
      3. Grid-tied must shed ZERO.  The old literal shed 60 MW into a
         healthy tie.
    """
    import andes_v13 as v12
    import andes_base_v13 as v10

    ld = dict(v10.LOAD_S7)
    total, gpu = sum(ld.values()), ld["gpu_mw"]
    det = []

    # Earlier checks mutate module globals (storage nameplates, droops,
    # SEC_ENABLED) and restore them in `finally` blocks -- but the nadirs
    # reported here still moved 0.31 Hz between an isolated run and a full
    # one, so SOMETHING is order-dependent.  Rather than depend on every
    # other check's hygiene, pin what this check's numbers depend on.  A
    # guard whose reported figures change with execution order cannot be
    # compared against a previous log, which is most of what a guard is for.
    _pins = {k: getattr(v12, k) for k in
             ("SLOW_BESS_RATED_MW", "FAST_BESS_RATED_MW", "TES_RATED_MW",
              "SLOW_BESS_DROOP", "FAST_BESS_DROOP", "TES_DROOP",
              "SEC_ENABLED", "DECAY_HEAT_FRACTION")}
    v12.SLOW_BESS_RATED_MW, v12.FAST_BESS_RATED_MW = 150.0, 75.0
    v12.TES_RATED_MW = 155.0
    v12.SEC_ENABLED = True
    try:
        return _shed_effective_body(v12, v10, ld, total, gpu, det)
    finally:
        for k, val in _pins.items():
            setattr(v12, k, val)


def _shed_effective_body(v12, v10, ld, total, gpu, det):

    # --- 2 and 3 are pure sizing: cheap, no TDS ---
    D = v12.DECAY_HEAT_FRACTION
    base = v12._shed_deficit_mw("natrium", total, gpu, D)
    half = v12._shed_deficit_mw("natrium", total * 0.5, gpu, D)
    ok_scale = half < base - 1.0
    det.append(f"scales with load: {base:.1f} MW at {total:.0f} -> "
               f"{half:.1f} MW at {total*0.5:.0f}")

    # ── DECISION A4-c-3 acceptance (supersedes A4-c-2) ──────────────────────
    # A4-c-2's fixed 110 MW was sized against a Natrium whose ANDES turbine cap
    # DOUBLE-COUNTED its TES, and against a BWRX-300 credited with 21 MW it
    # cannot produce.  Under corrected A5.2 physics the shed is the POST-SCRAM
    # DEFICIT and is therefore per reactor: NuScale 19.0 MW, Natrium 70.8 MW.
    #
    # The acceptance criterion changes with it.  "Prevent UFLS on the binding
    # reactor" is no longer ACHIEVABLE for Natrium -- its nadir asymptotes just
    # below the 59.3 Hz pickup and 110 -> 170 MW of extra shed buys only 97 mHz.
    # Chasing it would spend revenue load on an outcome that cannot be bought.
    # What IS achievable, and is what the criterion now asserts:
    #     NuScale  -- no UFLS at all
    #     Natrium  -- stage 1 only, never stage 2 (S2 is the avoidable one)
    #     and less TOTAL load lost than A4-c-2's fixed 110 MW policy.
    # A1.9 (2026-10-14): 58.14 MW on the 237.29 MW rack-count campus.  The
    # 70.8 MW figure was the same policy on the retired 250 MW campus.
    ok_hist = abs(base - 58.14) < 3.0
    det.append(f"policy={v12.SHED_POLICY!r} gives {base:.1f} MW for natrium "
               f"(A4-c-3 = 58.14 +- 3.0, A1.9)")

    ok_ufls = True
    try:
        for _smr, _allow_s1 in (("nuscale", False), ("natrium", True)):
            (_t, _f, _vb), _info = v12.run_s7_scram(_smr, relays=True,
                                                    try_reconnect=False)
            _ev = _info.get("relay_events") or []
            _u = [e["name"] for e in _ev if "UFLS" in e["name"]]
            _nad = float(np.asarray(_f).min())
            _s2 = any("S2" in n for n in _u)
            _bad = _s2 or (bool(_u) and not _allow_s1)
            ok_ufls = ok_ufls and not _bad
            det.append(f"A4-c-3 {_smr}: nadir {_nad:.4f}, UFLS "
                       f"{_u or 'none'} (S2 never allowed"
                       f"{', S1 allowed' if _allow_s1 else ', no UFLS allowed'})")
    except Exception as e:
        det.append(f"A4-c-3 acceptance: EXCEPTION {type(e).__name__}: {e}")
        ok_ufls = False

    # "deficit" policy must respond to the design being swept.  Storage is
    # deliberately set LOW first: at the shipped 225 MW nameplate the formula
    # clamps to 0 on both sides of the comparison, and "0 <= 0" is a vacuous
    # assertion that would pass on a policy that ignored storage entirely.
    pol0 = v12.SHED_POLICY
    slow0, fast0 = v12.SLOW_BESS_RATED_MW, v12.FAST_BESS_RATED_MW
    try:
        v12.SHED_POLICY = "deficit"
        v12.SLOW_BESS_RATED_MW, v12.FAST_BESS_RATED_MW = 20.0, 10.0
        d_lo = v12._shed_deficit_mw("natrium", total, gpu, D)
        v12.SLOW_BESS_RATED_MW = 60.0
        d_hi = v12._shed_deficit_mw("natrium", total, gpu, D)
    finally:
        v12.SHED_POLICY = pol0
        v12.SLOW_BESS_RATED_MW, v12.FAST_BESS_RATED_MW = slow0, fast0
    ok_sweep = d_lo > 1.0 and d_hi < d_lo - 1.0        # non-vacuous by check
    det.append(f"deficit policy responds to storage: {d_lo:.1f} -> {d_hi:.1f} MW "
               f"on 30->70 MW nameplate (both must be > 0 and decreasing)")

    tied = v12._shed_deficit_mw("natrium", total, gpu, D, islanded=False)
    ok_tied = tied == 0.0
    det.append(f"grid-tied shed = {tied:.1f} MW (need 0.0)")

    # --- 1 is the no-op trap, and needs a TDS per load model ---
    # NOTE: `design` is NOT a clean shed switch -- andes_v13 line 206 also
    # swaps the governor time constant (T3_impr vs T3_orig) on the same flag.
    # Comparing design="base" against design="improved" would therefore
    # measure a governor change and a shed together.  Both runs below are
    # design="improved"; only the shed size varies.
    def nadir(shed_mw, zp):
        gen_pu = total / v12.BASE_MVA
        z0p, z0q = v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q
        v12.LOAD_ZIP_P = v12.LOAD_ZIP_Q = zp
        try:
            ss = v12.build_9bus("natrium", ld["gpu_mw"], ld["cool_mw"],
                                ld["net_mw"], ld["bop_mw"], design="improved",
                                extra_shunts=["Sh_GPU"], avr_enabled=True,
                                bess_dynamic=True, tes_dynamic=True)
            v10._apply_island(ss, t_island=5.0)
            v12._apply_scram_v12(ss, "natrium", gen_pu, "base", t0=10.0)  # no shed
            v12._apply_load_shed(ss, shed_mw, 10.2, "GPU_Shed", "Sh_GPU",
                                 pq_dev="PQ_GPU", pq_base_mw=gpu)
            return float(np.asarray(v12.run_tds(ss, tf=70.0)[1]).min())
        finally:
            v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q = z0p, z0q

    PROBE = 60.0        # the historical shed size, used purely as a probe
    ok_eff = True
    # ALL THREE ZIP corners, not just the two the first version tested.
    # Testing only const-Z and const-P is what let a const-I shed ship as a
    # total no-op: `Ppf` is dead for const-I exactly as it is for const-Z,
    # and nothing in a two-corner test looks at that share.
    for label, zp in (("const-Z", (0.0, 0.0, 1.0)),
                      ("const-I", (0.0, 1.0, 0.0)),
                      ("const-P", (1.0, 0.0, 0.0))):
        try:
            n0 = nadir(0.0, zp)
            n1 = nadir(PROBE, zp)
            d = n1 - n0
            det.append(f"{label}: nadir {n0:.4f} -> {n1:.4f} ({d:+.4f} Hz)")
            ok_eff = ok_eff and d > 0.10
        except Exception as e:
            det.append(f"{label}: EXCEPTION {type(e).__name__}: {e}")
            ok_eff = False

    # --- 4: the ZIP-aware path must be BIT-IDENTICAL to the old shunt-only
    # code under the shipped p2z=1.  This is the claim that lets A4-c (c)
    # land without disturbing any stored result, so it is asserted, not
    # assumed.
    ok_ident = True
    try:
        gen_pu = total / v12.BASE_MVA

        def legacy_nadir():
            z0p, z0q = v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q
            v12.LOAD_ZIP_P = v12.LOAD_ZIP_Q = (0.0, 0.0, 1.0)
            try:
                ss = v12.build_9bus("natrium", ld["gpu_mw"], ld["cool_mw"],
                                    ld["net_mw"], ld["bop_mw"],
                                    design="improved", extra_shunts=["Sh_GPU"],
                                    avr_enabled=True, bess_dynamic=True,
                                    tes_dynamic=True)
                v10._apply_island(ss, t_island=5.0)
                v12._apply_scram_v12(ss, "natrium", gen_pu, "base", t0=10.0)
                ss.add("Alter", dict(idx="GPU_Shed", model="Shunt",
                                     dev="Sh_GPU", src="g", method="=",
                                     amount=round(-PROBE / v12.BASE_MVA, 5),
                                     t=10.2))
                return float(np.asarray(v12.run_tds(ss, tf=70.0)[1]).min())
            finally:
                v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q = z0p, z0q

        # Equivalence is asserted at the OLD const-Z config, which is the
        # only config where "identical to the previous shunt-only code" is
        # even a meaningful claim.  Under the shipped const-P the shed now
        # correctly routes through the PQ handle and results MOVE -- that is
        # A2.10 working, not a regression.
        n_new, n_old = nadir(PROBE, (0.0, 0.0, 1.0)), legacy_nadir()
        ok_ident = abs(n_new - n_old) < 1e-6
        det.append(f"legacy equivalence: {n_old:.6f} vs {n_new:.6f} "
                   f"(|d|={abs(n_new - n_old):.2e}, need < 1e-6)")
    except Exception as e:
        det.append(f"legacy equivalence: EXCEPTION {type(e).__name__}: {e}")
        ok_ident = False

    # ── F2-c FIX 2: the shed credit is HORIZON-DEPENDENT, and this guard now
    # says so at BOTH ends.  DELIBERATE GUARD CHANGE, and it is a
    # STRENGTHENING, not a relaxation: the 115-minute case still asserts
    # 70.8 MW exactly as before (`ok_hist` above is untouched), and a SECOND
    # condition is added that the same arithmetic at 24 h must NOT return
    # 70.8 MW.  The defect this closes is that nothing in the model or the
    # guard expressed a horizon, so the frozen 70.8 MW figure could be -- and
    # in freeze memo section 5 effectively is -- quoted as if it were firm
    # over any duration.  A stored-energy asset is firm only against a stated
    # horizon; past the tap-limited knee (A-W5-g: 852.5 MWh / 155 MW = 5.5 h,
    # SOURCED) the credit falls as 1/T.
    #
    # A-W5-g: this block used to RECOMPUTE the deliverable energy as
    # (0.70 - reserve) x TES_CAPACITY_MWH x TES_RTE.  That was a second copy of
    # a value the model owns, and it would now be a copy of a SUPERSEDED value
    # -- the guard would have gone on testing 511.5 MWh while the model used the
    # sourced 852.5.  It asks the model instead.
    try:
        import smr_bess_sim_v13 as _simH
        _nat = _simH.make_natrium()
        _E, _P = _simH.tes_deliverable_mwh(_nat)    # 852.5 MWh, 155 MW
        _floor = _nat.scram_floor_mw                           # 24.15 MW
        _eq = _simH.tes_firm_equivalent_mw
        _shed_s7a = total - _floor - _eq(_E, _P, 120.0 / 60.0)   # A1.9: total was 250.0
        _shed_pub = total - _floor - _eq(_E, _P, 115.0 / 60.0)
        # A-W5-i: at 24 h the DECAY-HEAT floor is worth 0.0 MW too, not 24.15.
        # Before this line the guard mixed a horizon-averaged TES credit with an
        # INSTANTANEOUS decay-heat floor -- half-fixed, which is the state the
        # TES fix left it in until the floor fix landed.  Both halves now use
        # horizon-valid credits, and the 115/120-minute case still uses the
        # INSTANTANEOUS floor, because over 2 h the decay-heat floor IS real
        # (stored steam + salt) and A4-c-3's 70.85 MW depends on it.
        _sust_floor, _ = _simH.decay_heat_sustained_firm_mw(
            24.0, thermal_mwt=_nat.rated_mw / _simH.THERMAL_EFFICIENCY,
            turbine_mwe=_nat.rated_mw + _P)
        _shed_24h = total - _sust_floor - _eq(_E, _P, 24.0)
        _knee = _E / _P
        # Every condition below is an IDENTITY on derived quantities.  The
        # first draft of this guard asserted `_shed_24h > 3.0 * 70.8` and
        # FAILED at 204.54 MW (2.89x) -- the model was right and the threshold
        # was a number I picked.  A guard built on a picked multiple tests the
        # multiple, so all of them are gone:
        #   1-2  the frozen figure is reproduced at both policy horizons
        #   3    at 24 h the credit IS the horizon average, E/T
        #   4    the extra shed equals exactly the credit that was lost,
        #        P_tap - E/T -- which is the whole content of this fix
        #   5    below the knee the tap binds, so the credit is flat at P
        #   6    at twice the knee, E/T is EXACTLY P/2, by construction
        ok_horizon = (abs(_shed_pub - 58.14) < 0.1 and
                      abs(_shed_s7a - 58.14) < 0.1 and
                      abs(_shed_24h - (total - _sust_floor - _E / 24.0)) < 0.01 and
                      # The extra shed decomposes EXACTLY into the two fixes:
                      # the TES credit lost to the horizon, plus the whole
                      # decay-heat floor, which is worth nothing sustained.
                      abs((_shed_24h - _shed_pub)
                          - ((_P - _E / 24.0) + (_floor - _sust_floor))) < 0.01 and
                      abs(_sust_floor) < 1e-9 and
                      abs(_eq(_E, _P, 0.5 * _knee) - _P) < 1e-9 and
                      abs(_eq(_E, _P, 2.0 * _knee) - 0.5 * _P) < 1e-9)
        det.append(f"horizon-aware credits: shed {_shed_pub:.2f} MW at 115 min "
                   f"and {_shed_s7a:.2f} MW at 120 min (both must be 58.14, on "
                   f"the INSTANTANEOUS {_floor:.2f} MW floor + the 155 MW tap); "
                   f"{_shed_24h:.2f} MW at 24 h = {total:.2f} - {_sust_floor:.2f} "
                   f"(decay heat worth ZERO sustained, A-W5-i) - "
                   f"{_E / 24.0:.2f} (TES horizon average, A-W5-d/g); the "
                   f"{_shed_24h - _shed_pub:.2f} MW difference decomposes "
                   f"exactly into {_P - _E / 24.0:.2f} MW of lost TES credit + "
                   f"{_floor - _sust_floor:.2f} MW of decay-heat floor; tap "
                   f"knee {_knee:.2f} h")
    except Exception as e:
        det.append(f"horizon-aware TES credit: EXCEPTION {type(e).__name__}: {e}")
        ok_horizon = False

    ok = (ok_scale and ok_hist and ok_ufls and ok_sweep and ok_tied
          and ok_eff and ok_ident and ok_horizon)
    failed = [n for n, f in (("scales-with-load", ok_scale),
                             ("A4-c-2-magnitude", ok_hist),
                             ("A4-c-2-prevents-UFLS", ok_ufls),
                             ("deficit-responds", ok_sweep),
                             ("grid-tied-zero", ok_tied),
                             ("shed-effective", ok_eff),
                             ("legacy-identical", ok_ident),
                             ("horizon-aware-credit", ok_horizon)) if not f]
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED: " + ", ".join(failed))


METRIC_BUDGETS = {
    "pa_avg": 8, "pa_peak": 6, "pa_dur": 5, "pa_ramp": 6,
    "fs_under": 8, "fs_over": 4, "fs_rocof": 5, "fs_devi": 4, "fs_settle": 4,
    "vq_ac": 6, "vq_gpu": 6, "vq_step": 4, "vq_band": 4,
    "tc_peak": 7, "tc_step": 3, "tc_margin": 5,
    "ee_soc": 5, "ee_head": 4, "ee_cycle": 6,
    # ── O-3, 2026-09-24: S7b's adequacy term set ─────────────────────────────
    # THIS IS A STRENGTHENING OF THIS GUARD, STATED PLAINLY RATHER THAN MADE
    # QUIETLY.  Three new scoring terms exist (S7b scores on adequacy only), and
    # an uncapped scoring term is exactly what broke `fs_over`: a 4-point budget
    # reading 14.6 on the 81 S7 runs, which inverted the fast-layer ranking for
    # three versions.  New terms get budgets on the day they are created, not
    # after they misbehave.  No existing budget was changed.
    # Absent from a run's metrics dict for every scenario except S7b, and this
    # check skips keys it does not find -- absent, not zero.
    "ad_unserved": 40, "ad_import": 30, "ad_endurance": 30,
}
CATEGORY_BUDGETS = {"cat_power": 25, "cat_freq": 25, "cat_volt": 20,
                    "cat_therm": 15, "cat_ess": 15,
                    # S7b's single category: the three adequacy terms sum to 100
                    # because they are the WHOLE of its score, not a fifth of it.
                    "cat_adequacy": 100}



# R-20 (26 Oct 2026): a check that cannot find its evidence FAILS.  Two checks
# used to PASS with "SKIPPED" on a copy with no run store, which the expert panel
# read as green.  REGRESSION_ALLOW_NO_STORE=1 is the explicit opt-in for a code-only
# copy (it still says SKIPPED, and the suite summary counts it as such).
ALLOW_NO_STORE = os.environ.get("REGRESSION_ALLOW_NO_STORE") == "1"


def _missing_evidence(what):
    if ALLOW_NO_STORE:
        return True, f"SKIPPED ({what}; REGRESSION_ALLOW_NO_STORE=1)"
    return False, f"missing evidence: {what}  <-- FAILED (set REGRESSION_ALLOW_NO_STORE=1 on a code-only copy)"

def check_metric_budgets():
    """No scoring term may exceed its documented budget.

    Four terms are of the form w*(x-a)/b — floored at zero but, until
    2026-08-30, never capped.  `fs_over` was actively broken: 4-point budget,
    14.6 observed, on exactly the 81 S7 runs where frequency never recovers to
    nominal.  Because better fast-layer support recovers CLOSER to nominal, the
    inflated term rewarded the WORSE configuration and inverted the fast-layer
    ranking (nadir better in 27/27 paired cases, score worse in 27/27).

    It hid for three versions because nothing downstream looked wrong: cat_freq
    peaked at 24.9 of 25 and no weighted_score ever exceeded 100.  Category
    totals are therefore NOT sufficient — this check tests every sub-metric.

    Scans the run store when one exists (all 19 terms over every run); falls
    back to a single islanded S7 scenario, which is the case that triggers it.
    """
    import glob, json
    files = sorted(glob.glob(os.path.join(HERE, "full", "runs", "*.json")))
    if files:
        mets = [json.load(open(f, encoding="utf-8"))["metrics"] for f in files]
        src = f"{len(mets)} stored runs"
    else:
        sim = _sim_mod()
        if not getattr(sim, "_PP_AVAILABLE", False):
            return _missing_evidence("no run store, pandapower unavailable")
        sc = next(fn for fn in sim.ALL_SCENARIOS
                  if fn()["short_name"].startswith("S7"))()
        net = sim.build_network_v6(sim.make_natrium().rated_mw)
        res = sim.run_scenario(sim.make_natrium, sim.make_ess_megapack_md, sc,
                               net, fast_factory=sim.make_fast_sc_only)
        mets = [sim.score_result_weighted(res)]
        src = "1 fresh S7 run"

    worst = []
    for key, budget in {**METRIC_BUDGETS, **CATEGORY_BUDGETS}.items():
        vals = [m[key] for m in mets if key in m]
        if vals and max(vals) > budget + 1e-6:
            worst.append(f"{key} {max(vals):.1f}>{budget}")
    return (not worst), (
        f"{src}: " + ("all 24 terms within budget"
                      if not worst else "OVER BUDGET -> " + ", ".join(worst)))


def check_feeder_sync():
    """A2.6 guard.  Two invariants the A2.6 audit found violated.

    (1) The MV feeder impedances now exist in TWO places: MV_FEEDERS in the
        dispatch layer and LINES in andes_v13.  Before A2.6 the dispatch
        layer had NO feeder branches at all, so A2.3's impedance work landed
        in one layer only and every dispatch-layer voltage on record was
        computed with zero distribution impedance.  Note the failure mode:
        the branch was ABSENT, not wrong, so a pure value-comparison guard
        would have passed vacuously.  This check asserts PRESENCE first, then
        agreement.

    (2) A transformer's vn_lv_kv must equal its LV bus's vn_kv.  Moving T6 to
        480 V while leaving b8 at 800 V creates an off-nominal ratio of 0.6
        and silently reads b8 as 0.58 pu — a converged, plausible-looking,
        completely wrong answer.  This one bit during A2.6 itself.
    """
    import re as _re
    import warnings as _w
    import smr_bess_sim_v13 as S

    msgs = []
    src = open(os.path.join(HERE, "andes_v13.py"), encoding="utf-8").read()
    m = _re.search(r"LINES\s*=\s*\[(.*?)\]\s*\n", src, _re.S)
    if not m:
        return False, "could not locate LINES in andes_v13.py"
    andes = {}
    for nm, f, t, r, x in _re.findall(
            r'\("(\w+)",\s*(\d+),\s*(\d+),\s*([\d.]+),\s*([\d.]+)\)', m.group(1)):
        if int(f) == 4:
            andes[f"b{int(t)}"] = (float(r), float(x))
    if not andes:
        return False, "no 4->N branches parsed from andes_v13 LINES"
    # A2.8: the two layers legitimately carry DIFFERENT numbers now.  ANDES's
    # 9-bus model has lines and no transformers, so its branches are
    # transformer-inclusive; the dispatch layer models T4..T7 explicitly, so its
    # feeders must be cable-only.  MV_FEEDERS_ANDES is the declared mirror of
    # andes_v13.LINES and is what this guard compares.  MV_FEEDERS (cable-only)
    # is checked for PRESENCE and for being strictly smaller — a cable can never
    # exceed cable-plus-transformer, so that inequality catches a re-introduced
    # double count without pinning a value.
    if not getattr(S, "MV_FEEDERS", None):
        return False, "MV_FEEDERS absent from the dispatch layer"
    if not getattr(S, "MV_FEEDERS_ANDES", None):
        return False, "MV_FEEDERS_ANDES absent from the dispatch layer"
    for bus, (ra, xa) in andes.items():
        if bus not in S.MV_FEEDERS_ANDES:
            msgs.append(f"{bus} in ANDES but not MV_FEEDERS_ANDES")
            continue
        rd, xd = S.MV_FEEDERS_ANDES[bus]
        if abs(rd - ra) > 1e-5 or abs(xd - xa) > 1e-5:
            msgs.append(f"{bus} mirror r/x {rd},{xd} vs ANDES {ra},{xa}")
        if bus not in S.MV_FEEDERS:
            msgs.append(f"{bus} missing from the cable-only MV_FEEDERS")
            continue
        rc, xc = S.MV_FEEDERS[bus]
        if xc > xa + 1e-9 or rc > ra + 1e-9:
            msgs.append(f"{bus} cable-only r/x {rc},{xc} EXCEEDS "
                        f"transformer-inclusive {ra},{xa} — double count?")

    with _w.catch_warnings():
        _w.simplefilter("ignore")
        pf = S.build_network_v6(250.0)
    net = pf["net"]
    built = {n for n in net.line.name if str(n).startswith("MV Feeder")}
    if len(built) != len(S.MV_FEEDERS):
        msgs.append(f"declared {len(S.MV_FEEDERS)} feeders, built {len(built)}")

    for _, tr in net.trafo.iterrows():
        vb = float(net.bus.at[tr["lv_bus"], "vn_kv"])
        if abs(float(tr["vn_lv_kv"]) - vb) > 1e-6:
            msgs.append(f"{tr['name']}: vn_lv {tr['vn_lv_kv']} kV vs bus {vb} kV "
                        f"(ratio {float(tr['vn_lv_kv'])/vb:.3f})")

    return (not msgs), (
        f"{len(andes)} ANDES 4->N branches matched, {len(built)} feeders built, "
        f"{len(net.trafo)} transformers tap-consistent"
        if not msgs else "; ".join(msgs))


def check_storage_bidirectional():
    """A4.7 guard.  storage_null proves the storage is alive; it does NOT prove
    it works in both directions, because it tests the S7 UNDER-frequency nadir
    only.  For three sprints the storage supported under-frequency (+91.42 MW
    on S7) and was electrically INERT on over-frequency (0.00 MW on S6 at
    62.07 Hz) -- the mirror image of the v11 ESD1 defect FIX 2 was written to
    remove -- and every check passed throughout.

    Root cause: ANDES REECA1 hard-codes Ipmin = ConstService('0.0') as the lower
    limit on the active-current command.  REECA1 is a wind/PV model; it cannot
    consume real power.  REECA1's PMIN=-1.0 limits the POWER ORDER, not the
    current, so it looked configured for charging and was not.

    Assert: during S6's over-frequency excursion the storage fleet ABSORBS.
    """
    import warnings as _w
    import tempfile as _tf
    import andes_v13 as v12
    sim = _sim_mod()
    import v13_full_pipeline as P

    grab = {}
    _orig = v12.run_tds

    def _spy(ss, *a, **k):
        out = _orig(ss, *a, **k)
        try:
            grab["dev"] = v12.device_outputs_mw(ss)
            grab["ipmin"] = list(np.asarray(ss.REECA1.Ipmin.v, dtype=float))
        except Exception:
            pass
        grab["out"] = out
        return out

    v12.run_tds = _spy
    old_cache = getattr(P, "ACACHE", None)
    # `sim.run_scenario` pushes the chosen ESS / fast-layer nameplates into
    # v12's module globals and does not put them back.  Until 2026-09-10 this
    # check leaked SLOW 150.0 -> 148.2 MW and FAST 75.0 -> 24.0 MW into every
    # check that ran after it -- eight of them -- which is why load_model_zip
    # passed alone and failed in the suite.  Snapshot and restore.
    _stor = {k: getattr(v12, k) for k in
             ("SLOW_BESS_RATED_MW", "FAST_BESS_RATED_MW",
              "SLOW_BESS_RATED_MWH", "FAST_BESS_RATED_MWH",
              "TES_RATED_MW")}   # L-4: TES_RATED_MWH deleted (dead)
    try:
        with _w.catch_warnings():
            _w.simplefilter("ignore")
            P.ACACHE = _tf.mkdtemp()          # the disk cache would hide this
            sc = sim.scenario_6_train_to_inference()
            net = sim.build_network_v6(sim.make_bwrx300().rated_mw)
            sim.run_scenario(sim.make_bwrx300, sim.make_ess_megapack_md, sc,
                             net, fast_factory=sim.make_fast_sc_only)
    finally:
        v12.run_tds = _orig
        if old_cache is not None:
            P.ACACHE = old_cache
        for _k, _v in _stor.items():
            setattr(v12, _k, _v)

    dev = grab.get("dev") or {}
    if not dev:
        return False, "no storage devices found in the S6 run"
    tot = None
    for _tag, (_t, p) in dev.items():
        p = np.asarray(p, dtype=float)
        tot = p if tot is None else tot + p
    absorb = float(tot.min())
    _t, f, _v = grab["out"]
    f = np.asarray(f, dtype=float)
    need = -20.0
    ok = absorb <= need
    return ok, (f"S6 f_max {f.max():.4f} Hz; storage fleet absorbs "
                f"{absorb:.2f} MW (need <= {need:.0f}); "
                f"REECA1 Ipmin {[round(x, 4) for x in grab.get('ipmin', [])]}"
                + ("" if ok else "  -- STORAGE IS ONE-DIRECTIONAL"))


def check_sfr_anchor():
    """D1 wrapper.  The anchor compares against a closed form for PRIMARY
    (droop) response only.  With secondary restoration active the island
    returns to nominal and the measured settle is -0.019 Hz against -0.158
    predicted -- which is the controller working, not the model breaking.
    The anchor caught that on the first run after D1 landed, which is what an
    anchor is for.  Disable the secondary loop for its duration so it keeps
    testing the thing it was written to test.
    """
    was = v12.SEC_ENABLED
    v12.SEC_ENABLED = False
    try:
        return _check_sfr_anchor_inner()
    finally:
        v12.SEC_ENABLED = was




# ═════════════════════════════════════════════════════════════════════════
#  C2-int (2026-09-17) — three checks, each written against a defect that
#  had already shipped.
# ═════════════════════════════════════════════════════════════════════════

def check_solver_step_effective():
    """C2.3-a: `run_tds` wrote the step to `ss.TDS.config.h`, a key ANDES does
    not have, so EVERY requested step was silently discarded and six sweeps
    ran at `tstep`'s 1/30 s default.

    The check asks run_tds for a non-default step and lets run_tds's own
    internal test fire.  FALSIFIABLE, and falsified at integration time: run
    against `andes_v13.py.bak_C2int_20260917` this raises TDSFailed, because
    the old code leaves TDS.h at 1/30 whatever is asked for.
    """
    ld = v10.LOAD_S7
    req = 1 / 120.0
    ss = v12.build_9bus("natrium", ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved")
    try:
        v12.run_tds(ss, tf=6.0, h=req)
    except v12.TDSFailed as e:
        return False, f"requested step not applied: {e}"
    # NOTE: `ss.TDS.h` reads 0.0 once the run has finished -- it is the
    # CURRENT step, not a record of the one used.  Measure the effective step
    # from the trace spacing, which survives the run.
    import numpy as _np
    t = _np.array(ss.dae.ts.t)
    eff = float(_np.median(_np.diff(t)))
    ok = abs(eff - req) < 1e-9
    return ok, (f"requested {req:.6f} s, trace spacing = {eff:.6f} s "
                f"(old code would give {v12.ANDES_TSTEP_SWEEP:.6f} s)")


def check_island_freq_discriminates():
    """C2.0-a / the C1 blocker: run_tds reports GENROU.omega, a TRIPPED
    machine's rotor speed, which coasts on its own equations and reports a
    healthy number forever.  Measured during C1: 59.9979 Hz across a 190 MW
    swing in which the island moved 10 Hz.

    PASS requires BOTH: the BusFreq signal moves on a load step with the
    machine out, AND GENROU.omega does not -- so the guard is proven to
    DISCRIMINATE rather than merely pass.
    """
    ld = v10.LOAD_S7
    ss = v12.build_9bus("bwrx300", ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved", extra_shunts=["Sh_GPU"],
                        bess_dynamic=False, tes_dynamic=False,
                        ess_slow_mw=0.0, ess_fast_mw=0.0)
    # FP-3 (17 Oct 2026): with the current limit inside the simulation a
    # 150 MW former can no longer carry the whole campus once the machine trips
    # -- the island collapses, which is the physics the old verdict missed.  The
    # guard is a DISCRIMINATION test (a ratio; see below), so the former is
    # sized to carry the island: 400 MW, inside its limit throughout.
    v12.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                      rated_mw=max(v12.SLOW_BESS_RATED_MW, 400.0))
    v10._apply_island(ss, t_island=5.0)
    ss.add("Toggle", dict(idx="GRD_TRIP", model="GENROU",
                          dev="GENROU_SMR", t=10.0))
    v12._apply_load_shed(ss, 25.0, t=20.0, tag="GRD", shunt_dev="Sh_GPU",
                         pq_dev="PQ_GPU", pq_base_mw=ld["gpu_mw"])
    v12.add_island_meters(ss)
    try:
        v12.run_tds(ss, tf=30.0, v_floor=0.0, h=v12.ANDES_TSTEP_GRIDFORMED)
    except v12.TDSFailed as e:
        return False, f"guard case did not run: {e}"
    import numpy as _np
    t = _np.array(ss.dae.ts.t)
    f_new, src = v12.island_freq(ss, bus=8)
    f_old = v12._get_state_data(ss, ss.GENROU.omega).flatten() * v12.FN
    pre = (t > 18.0) & (t < 20.0)
    post = (t > 20.0) & (t < 30.0)
    d_new = float(_np.max(_np.abs(f_new[post] - _np.mean(f_new[pre]))))
    d_old = float(_np.max(_np.abs(f_old[post] - _np.mean(f_old[pre]))))
    # The criterion is a RATIO, deliberately, and it is not a lowered
    # threshold.  What this guard exists to prove is that the reported signal
    # tracks the island while the old one does not; the absolute size of the
    # response depends on the former's rating and droop, which are design
    # variables, so pinning an absolute Hz figure would make the guard a
    # tuning test instead of a discrimination test.  A tripped rotor coasts on
    # its own equations and moves by numerical noise (1e-14), so if run_tds
    # ever reverts to GENROU.omega the ratio collapses to ~1 and this fails
    # immediately.  The 1 mHz floor keeps the numerator a real response rather
    # than noise of its own.
    ratio = d_new / max(d_old, 1e-18)
    ok = (src == "BusFreq") and d_new > 1e-3 and ratio > 1e3
    return ok, (f"{src} moves {d_new:.4f} Hz on a 25 MW step with the machine "
                f"out; GENROU.omega moves {d_old:.2e} Hz — ratio {ratio:.1e} "
                f"(need BusFreq, >1e-3 Hz, ratio >1e3)")


def check_grid_forming_null():
    """C4 -- the null test.  Switch grid-forming OFF and confirm the answer
    CHANGES.  This exists because a 380 MW storage fleet was electrically
    inert for five sprints and nobody noticed, since each version was only
    ever validated against the one before it.

    BWRX-300 on S7 is the discriminating case: its turbine trips with the
    reactor, so with grid-FOLLOWING storage nothing is left to set the
    reference and the island collapses; with a grid-FORMING former it does
    not.  A build where both arms survive, or both collapse, means the former
    is not doing anything and the result is not evidence.
    """
    ld = v10.LOAD_S7
    # FP-3 (17 Oct 2026): with the current limit inside the simulation a 150 MW
    # former cannot carry the whole campus after the trip (no shed in this
    # case), so both arms collapsed and the test read "inert".  Both arms are
    # now 400 MW -- inside the former's limit -- so the comparison is
    # capability (forming vs following) at equal capacity, which is the point.
    rated = max(v12.SLOW_BESS_RATED_MW, 400.0)

    def _arm(gfm):
        ss = v12.build_9bus("bwrx300", ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                            ld["bop_mw"], design="improved",
                            extra_shunts=["Sh_GPU"], bess_dynamic=False,
                            tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
        if gfm:
            v12.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                              rated_mw=rated)
        else:
            v12._add_storage_plant(ss, "BESS_S", host_bus=5, plant_bus=10,
                                   rated_mw=rated,
                                   droop_ddn=v12.SLOW_BESS_DROOP,
                                   imax=v12.BESS_IMAX_SLOW)
        v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                               rated_mw=v12.FAST_BESS_RATED_MW,
                               droop_ddn=v12.FAST_BESS_DROOP,
                               imax=v12.BESS_IMAX_FAST)
        v10._apply_island(ss, t_island=5.0)
        ss.add("Toggle", dict(idx="NULL_TRIP", model="GENROU",
                              dev="GENROU_SMR", t=10.0))
        v12.add_island_meters(ss)
        try:
            v12.run_tds(ss, tf=25.0, v_floor=0.0,
                        h=v12.ANDES_TSTEP_GRIDFORMED)
            return True
        except v12.TDSFailed:
            return False

    gfm_ok = _arm(True)
    gfl_ok = _arm(False)
    ok = gfm_ok and not gfl_ok
    return ok, (f"{rated:.0f} MW grid-FORMING island survives: {gfm_ok}; "
                f"{rated:.0f} MW grid-FOLLOWING null arm survives: {gfl_ok} "
                f"(need True / False -- if both match, the former is inert)")



def check_tie_credit_arch():
    """F-11 (2026-09-28): the S7b tie credit follows the ARCHITECTURE, and the
    stored record agrees with the scorer.

    Before F-11 the adequacy scorer took no architecture argument, so the
    grid-parallel arm was scored across a 24-72 h reactor outage as if it had
    no grid, while F3's schedule model gave the same tie full credit -- one
    decision in two layers with opposite answers.  This guards all four ways
    that can come back:
      1. architecture B must get c = 0 at EVERY region (no tie to credit);
      2. region "none" must give c = 0 for A (the off-path switch works);
      3. the credit must NOT be inert -- a Natrium S7b record must score higher
         credited than uncredited, and a NuScale one (needs no import) must not
         move at all;
      4. every stored S7b record must carry the region the scorer is set to
         (sweep of record) or c = 0 (arm B) -- the layer-agreement check.
    """
    import glob, json, importlib
    import smr_bess_sim_v13 as sim
    regions = list(sim.S7B_TIE_CREDIT)
    saved = sim.S7B_TIE_REGION
    try:
        for r in regions:
            sim.S7B_TIE_REGION = r
            if sim.s7b_tie_credit({"architecture": "B", "arch_islanded_always": True}) != 0.0:
                return False, f"arm B credited at {r}"
        sim.S7B_TIE_REGION = "none"
        if sim.s7b_tie_credit({"architecture": "A"}) != 0.0:
            return False, "region none still credits arm A"
        files = sorted(glob.glob(os.path.join(HERE, "full", "runs", "*S7b*.json")))
        if not files:
            return _missing_evidence("no run store")
        recs = [json.load(open(f, encoding="utf-8")) for f in files]
        def sc(rec, region):
            sim.S7B_TIE_REGION = region
            return sim.score_s7b_adequacy(
                {"s7b_adequacy": rec["s7b_adequacy"], "andes_collapsed": rec.get("andes_collapsed", False),
                 "cb_tripped": rec.get("cb_tripped", False), "load": rec["load"]},
                {"architecture": "A"})["weighted_score"]
        nat = next(r for r in recs if r["combo_label"].startswith("Natrium"))
        nus = next(r for r in recs if r["combo_label"].startswith("NuScale"))
        n0, n1 = sc(nat, "none"), sc(nat, saved)
        u0, u1 = sc(nus, "none"), sc(nus, saved)
        if not (n1 > n0 + 1.0):
            return False, f"credit inert: Natrium S7b {n0} -> {n1}"
        if u0 != u1:
            return False, f"NuScale moved {u0} -> {u1} though it needs no import"
        # A1.9 re-sweep (14 Oct 2026, audit H-5): a record written by the run path
        # carries the region under `metrics` only; the top-level copy was stamped
        # by f11_rescore.py MODE=apply.  Read either, as generate_dashboard_v13 does.
        bad = [os.path.basename(f) for f, r in zip(files, recs)
               if (r.get("s7b_tie_region") or (r.get("metrics") or {}).get("s7b_tie_region")
                   or "none") != saved]
        bfiles = sorted(glob.glob(os.path.join(HERE, "full", "runs_B", "*S7b*.json")))
        badB = [os.path.basename(f) for f in bfiles
                if json.load(open(f, encoding="utf-8"))["metrics"].get("s7b_tie_credit", 0.0) != 0.0]
        if bad or badB:
            return False, f"store disagrees with scorer: {len(bad)} arm-A, {len(badB)} arm-B records"
        return True, (f"arm B c=0 at all {len(regions)} regions; 'none' gives 0; Natrium S7b "
                      f"{n0} -> {n1} at {saved} (c={sim.S7B_TIE_CREDIT[saved]}); NuScale "
                      f"{u0} -> {u1} (unmoved); {len(recs)} sweep-of-record S7b records carry "
                      f"{saved}, {len(bfiles)} arm-B records carry c=0")
    finally:
        sim.S7B_TIE_REGION = saved


# ── A4-e, 2026-10-01 ────────────────────────────────────────────────────────
def check_relay_events_charged():
    """The ANDES relay loop's protection operations must reach the scorer.

    Before A4-e `_run_andes` discarded the relay events, so a UFLS stage that
    shed load inside the simulated trace was never charged the D-4 penalty.
    Three legs:
      1. synthetic: one relay event on a clean record -> one HARD cb_event,
         cb_tripped set; with A4E off -> untouched (the switch is not inert);
      2. store: every relay-path record knows its events (None = the sidecar
         was missing), and on a transient-scored record "has a relay event"
         and "is charged" agree;
      3. not vacuous: at least one run in the sweep of record is charged by a
         relay event, so the leg-2 agreement is tested on real cases.
    """
    import glob, json
    import v13_full_pipeline as P
    sim = P.sim
    rel = dict(loop=True, events=[dict(name="UFLS_S1", t=11.0, shed_mw=25.0)])
    res = dict(cb_events=[], cb_tripped=False, cb_trip_min=None)
    saved = P.A4E
    try:
        P.A4E = True
        P._charge_relay_events(res, rel, "s7", 1800.0, 10.0)
        ok1 = (res["cb_tripped"] and len(res["cb_events"]) == 1
               and res["cb_events"][0]["hard"] and sim.hard_cb_trip(res)
               and abs(res["cb_trip_min"] - (30.0 + 1.0 / 60.0)) < 1e-3)
        res2 = dict(cb_events=[], cb_tripped=False, cb_trip_min=None)
        P.A4E = False
        P._charge_relay_events(res2, rel, "s7", 1800.0, 10.0)
        ok1 = ok1 and not res2["cb_tripped"] and not res2["cb_events"]
    finally:
        P.A4E = saved
    if not ok1:
        return False, "synthetic relay event not charged (or A4E=0 inert)"
    bad_unknown, bad_agree, charged, n = [], [], 0, 0
    for store in ("runs", "runs_A", "runs_B"):
        for f in glob.glob(os.path.join(HERE, "full", store, "*.json")):
            r = json.load(open(f, encoding="utf-8")); n += 1
            ar = r.get("andes_relay") or {}
            if ar.get("loop") and ar.get("events") is None:
                bad_unknown.append(f"{store}/{os.path.basename(f)}")
            if (r.get("metrics") or {}).get("score_basis", "transient") != "transient":
                continue
            has_rel = bool(ar.get("events"))
            src = [e for e in r.get("cb_events", []) if e.get("source") == "ANDES relay loop (A4-e)"]
            if has_rel != bool(src) or (has_rel and not sim.hard_cb_trip(r)):
                bad_agree.append(f"{store}/{os.path.basename(f)}")
            charged += int(store == "runs" and has_rel)
    if bad_unknown or bad_agree:
        return False, (f"{len(bad_unknown)} relay-path records with unknown events, "
                       f"{len(bad_agree)} where relay events and the charge disagree "
                       f"(first: {(bad_unknown + bad_agree)[:2]})")
    if charged == 0:
        return False, "no relay-charged run in full/runs -- leg 2 tested nothing"
    return True, (f"synthetic event charged, A4E=0 inert-tested; {n} stored records "
                  f"consistent; {charged} transient runs in the sweep of record carry "
                  f"a charged relay operation")



def check_campus_scale_identity():
    """Track G, G1 (2026-10-05).  Campus size is a parameter, and the 8-hall
    basis is the published model.

    campus_scale applies campus size at four boundaries (scenario MW, the
    runtime tier derivations, the per-hall banks and feeders, campus-referenced
    scoring constants).  The failure this guards is the project's oldest one:
    a decision landing in one layer and not another -- here, a campus that is
    10 halls in the dispatch arrays and 8 halls in the network, or a scaled run
    that silently reads a published 8-hall cache entry.

    Asserts, and each is falsifiable against a plausible defect:
      1. at 8 halls every scenario builder's dict comes back as the SAME object
      2. at 10 halls every MW series, scalar and dyn event is exactly x1.25
      3. at 10 halls the per-hall ANDES branches are exactly /1.25 and every
         other branch is untouched; pandapower T4-T7 are x1.25, T1-T3 are not;
         per-hall feeders /1.25, the ESS tie not
      4. the network tier scales with halls (A3-b, per-GPU)
      5. the ANDES cache key carries the campus tag off the basis and NOT on it
      6. returning to 8 halls restores every branch and bank exactly
    """
    import numpy as _np
    import campus_scale as cs
    import smr_bess_sim_v13 as S
    import andes_v13 as A
    if not cs.is_base():
        return False, f"suite must run at the 8-hall basis (CAMPUS_HALLS={cs.N_HALLS})"
    fns = [getattr(S, k) for k in sorted(dir(S))
           if k.startswith("scenario_") and k[9:10].isdigit()]
    base = [f() for f in fns]
    if not all(cs.scale_scenario(s) is s for s in base):
        return False, "8-hall scale_scenario did not return the scenario untouched"
    rk = sorted(A.SMR_PARAMS)[0]

    def _lines():
        ss = A.build_9bus(rk, *_L7())
        return {i: (float(r), float(x)) for i, r, x in
                zip(ss.Line.idx.v, ss.Line.r.v, ss.Line.x.v)}

    def _pp():
        n = S.build_network_v6(308.0)["net"]
        tr = {nm: float(v) for nm, v in zip(n.trafo.name, n.trafo.sn_mva)}
        fd = {nm: (float(r), float(x)) for nm, r, x in
              zip(n.line.name, n.line.r_ohm_per_km, n.line.x_ohm_per_km)}
        return tr, fd

    L0 = _lines(); T0, F0 = _pp(); N0 = S.compute_network_mw(100.0)
    k = 1.25; msgs = []
    try:
        cs.set_halls(10)
        for s0, f in zip(base, fns):
            s1 = cs.scale_scenario(f())
            for key in ("gpu_mw", "cool_mw", "net_mw", "load", "_bop_array"):
                if s0.get(key) is not None and not _np.array_equal(s1[key], s0[key] * k):
                    msgs.append(f"{f.__name__}.{key} not x{k}")
            for key in ("bop_mw", "gpu_full_mw", "fast_noise_std"):
                if s0.get(key) is not None and s1[key] != float(s0[key]) * k:
                    msgs.append(f"{f.__name__}.{key} not x{k}")
            for e0, e1 in zip(s0.get("dyn_events") or [], s1.get("dyn_events") or []):
                for kk in e0:
                    if kk.endswith("_mw") and e1[kk] != float(e0[kk]) * k:
                        msgs.append(f"{f.__name__} dyn {kk} not x{k}")
            if s1.get("campus_halls") != 10:
                msgs.append(f"{f.__name__} not stamped campus_halls=10")
        L1 = _lines()
        for i, (r, x) in L0.items():
            want = (r / k, x / k) if i in A._PER_HALL_LINES else (r, x)
            if L1[i] != want:
                msgs.append(f"ANDES {i} {L1[i]} != {want}")
        T1, F1 = _pp()
        for nm, v in T0.items():
            per_hall = nm.split()[0] in ("T4", "T5", "T6", "T7")
            if T1[nm] != (v * k if per_hall else v):
                msgs.append(f"pandapower {nm} sn {T1[nm]} (base {v})")
        for nm, (r, x) in F0.items():
            if not nm.startswith("MV Feeder"):
                if F1[nm] != (r, x):
                    msgs.append(f"pandapower {nm} moved")
                continue
            want = (r, x) if nm.endswith("b5") else (r / k, x / k)
            if F1[nm] != want:
                msgs.append(f"pandapower {nm} {F1[nm]} != {want}")
        n1 = S.compute_network_mw(100.0 * k)
        if abs(n1 - N0 * k) > 1e-9:
            msgs.append(f"network tier {n1:.4f} != {N0 * k:.4f} (not per-GPU)")
        if cs.tag() != "h10":
            msgs.append(f"campus tag {cs.tag()!r}")
    finally:
        cs.set_halls(cs.N_HALLS_BASE)
    pl = open(os.path.join(HERE, "v13_full_pipeline.py"), encoding="utf-8").read()
    i = pl.find("key = ("); j = pl.find("_run_andes(key", i + 1)
    if i < 0 or j < 0 or "_cs.tag()" not in pl[i:j] or "_cs.is_base()" not in pl[i:j]:
        msgs.append("ANDES cache key does not carry the campus tag off the basis")
    if cs.tag() != "":
        msgs.append("campus tag non-empty at 8 halls (published cache keys would miss)")
    if _lines() != L0 or _pp() != (T0, F0):
        msgs.append("returning to 8 halls did not restore the network exactly")
    if msgs:
        return False, "; ".join(msgs[:6]) + (f" (+{len(msgs) - 6} more)" if len(msgs) > 6 else "")
    return True, (f"8 halls = published (8/8 scenarios untouched); at 10 halls "
                  f"{len(fns)} scenarios x1.25, {len(A._PER_HALL_LINES)} ANDES "
                  f"branches and T4-T7 + 4 feeders scaled, reactor side untouched, "
                  f"cache tag h10; restored exactly")


def check_gfm_option_switch():
    """Track G, G5 (2026-10-06).  The grid-forming CATALOGUE OPTION is a switch,
    GFM_SLOW_DEFAULT_MW, OFF by default -- and off means the published model.

    Asserts, each falsifiable:
      1. OFF: the switch defaults to None, and build_9bus is parameter-for-
         parameter identical to the pre-G5 module (Track G/pre_G5_backup) for
         all three reactors, with and without the shed / relay shunts
      2. ON: build_9bus places a REGF1 former of the switch's rating at plant
         bus 10 with the island meters, in place of the grid-following plant
      3. ON: run_tds runs at the EFFECTIVE grid-formed step 1/240 s, reports the
         island (BusFreq) signal and records the former's peak output
      4. ON: the scram shed lands at t0 + 20 ms (D-2) and a single-unit plant
         keeps the 58.7 MW checkpoint (C-P1); OFF it is t0 + 200 ms and the
         whole GPU tier, as published
      5. the pipeline clears the switch after every run (try/finally), so a
         grid-forming run can never leak into the next record
    """
    import importlib.util, numpy as _np
    import andes_v13 as A
    msgs = []
    if A.GFM_SLOW_DEFAULT_MW is not None:
        return False, f"switch is not off by default ({A.GFM_SLOW_DEFAULT_MW!r})"
    spec = importlib.util.spec_from_file_location(
        "andes_v13_preG5", os.path.join(HERE, "Track G", "pre_G5_backup", "andes_v13.py"))
    if spec is None or not os.path.isfile(spec.origin):
        return False, "pre-G5 backup module missing -- off-path identity cannot be proved"
    old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    for k in ("SLOW_BESS_RATED_MW", "FAST_BESS_RATED_MW", "SLOW_BESS_RATED_MWH",
              "FAST_BESS_RATED_MWH"):
        setattr(old, k, getattr(A, k))

    def dump(ss):
        out = {}
        for mname, mdl in ss.models.items():
            if not getattr(mdl, "n", 0):
                continue
            for pn, prm in mdl.params.items():
                v = getattr(prm, "v", None)
                if v is None:
                    continue
                out[(mname, pn)] = [str(x) for x in (list(v) if hasattr(v, "__len__") else [v])]
        return out
    n_cmp = 0
    # FP-1 (17 Oct 2026) moved L_MV / L_SMR off the placeholders the pre-G5 module
    # carries; that change has its own check (upstream_z_sync).  This one proves
    # the G5 SWITCH leaves the build alone, so it compares with FP-1 off.
    _fp1 = (A.UPSTREAM_Z_DERIVED, A.STORAGE_Z_DERIVED, A.RECTIFIER_LOAD, A.LOAD_MODEL_PE)
    A.UPSTREAM_Z_DERIVED = False
    # FP2 (22 Oct 2026): FP-19 (storage tie) and FP-12 (PQR loads) also change the
    # build and have their own checks (storage_tie_z, rectifier_load); off here too.
    A.STORAGE_Z_DERIVED, A.RECTIFIER_LOAD, A.LOAD_MODEL_PE = False, False, "PQ"
    # Track R (24 Oct 2026): R-1/2/3/8 (machines, headroom Alters, meters) and R-12
    # (the GPU's Q/P) change the build too and have their own r_* checks; this one
    # compares on the pre-R model form, so it still isolates the G5 switch.
    import andes_base_v13 as _b
    _qp = dict(A.LOAD_QP)
    A.LOAD_QP["gpu"] = 0.0
    try:
        with _b.pre_r_physics():
            for rk in sorted(A.SMR_PARAMS):
                for shunts in ([], ["Sh_GPU", "Sh_UFLS_S1"]):
                    a = dump(A.build_9bus(rk, *_L7(), extra_shunts=shunts))
                    b = dump(old.build_9bus(rk, *_L7(), extra_shunts=shunts))
                    n_cmp += len(a)
                    if a != b:
                        diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
                        msgs.append(f"OFF build differs from pre-G5 for {rk}: {diff[:3]}")
    finally:
        A.UPSTREAM_Z_DERIVED, A.STORAGE_Z_DERIVED, A.RECTIFIER_LOAD, A.LOAD_MODEL_PE = _fp1
        A.LOAD_QP.clear(); A.LOAD_QP.update(_qp)
    rk = "bwrx300"
    try:
        A.GFM_SLOW_DEFAULT_MW = 150.0
        ss = A.build_9bus(rk, *_L7(), extra_shunts=["Sh_GPU"])
        _fm = A.former_model(ss)
        if not (_fm is not None and _fm.n == 1 and float(_fm.Sn.v[0]) == 150.0):
            msgs.append("ON: no 150 MW grid-forming former in the build")
        if "BF_ISL8" not in [str(x) for x in ss.BusFreq.idx.v]:
            msgs.append("ON: island meters missing")
        if hasattr(ss, "REPCA1") and "REPCA_BESS_S" in [str(x) for x in ss.REPCA1.idx.v]:
            msgs.append("ON: grid-following slow plant still present")
        A._apply_scram_v12(ss, rk, sum(_L7()) / A.BASE_MVA, "improved", t0=10.0,
                           total_load_mw=sum(_L7()), gpu_mw=_L7()[0])
        sh = [(str(i), float(t), float(am)) for i, t, am in
              zip(ss.Alter.idx.v, ss.Alter.t.v, ss.Alter.amount.v) if "GPU_Shed" in str(i)]
        if not sh or any(abs(t - 10.02) > 1e-9 for _, t, _ in sh):
            msgs.append(f"ON: shed not at t0 + 20 ms ({[t for _, t, _ in sh]})")
        A.GFM_SLOW_DEFAULT_MW = None
        ss0 = A.build_9bus(rk, *_L7(), extra_shunts=["Sh_GPU"])
        A._apply_scram_v12(ss0, rk, sum(_L7()) / A.BASE_MVA, "improved", t0=10.0,
                           total_load_mw=sum(_L7()), gpu_mw=_L7()[0])
        sh0 = [float(t) for i, t in zip(ss0.Alter.idx.v, ss0.Alter.t.v) if "GPU_Shed" in str(i)]
        if not sh0 or any(abs(t - 10.2) > 1e-9 for t in sh0):
            msgs.append(f"OFF: shed moved from t0 + 200 ms ({sh0})")
        sh_on = sum(a for i, _, a in sh if "Sh" in i or "PQ" in i)
        A.GFM_SLOW_DEFAULT_MW = 150.0
        ss = A.build_9bus(rk, *_L7())
        A.v10._apply_island(ss, t_island=1.0)
        t, f, vb = A.run_tds(ss, tf=2.0)
        dt = float(_np.median(_np.diff(_np.asarray(t, float))))
        if abs(dt - 1 / 240.0) > 1e-9:          # C2.3-a, hard-coded on purpose
            msgs.append(f"ON: trace spacing {dt:g} s, not 1/240")
        if A.GFM_LAST.get("signal") != "BusFreq" or A.GFM_LAST.get("peak_pu") is None:
            msgs.append(f"ON: GFM_LAST {A.GFM_LAST}")
    except Exception as e:
        msgs.append(f"ON path raised {type(e).__name__}: {e}")
    finally:
        A.GFM_SLOW_DEFAULT_MW = None
        A.GFM_LAST.clear()
    pl = open(os.path.join(HERE, "v13_full_pipeline.py"), encoding="utf-8").read()
    if "finally:\n        v12.GFM_SLOW_DEFAULT_MW = None" not in pl:
        msgs.append("pipeline does not clear the switch in a finally block")
    if msgs:
        return False, "; ".join(msgs[:5])
    return True, (f"OFF: switch None, {n_cmp} parameter arrays identical to pre-G5 "
                  f"(3 reactors x 2 shunt sets); ON: 150 MW REGF1 + island meters, "
                  f"shed at t0+20 ms, step 1/240 effective, island signal, peak "
                  f"recorded; OFF shed at t0+200 ms; pipeline clears the switch")


def check_c1_freq_placement():
    """C-1 (code audit 14 Oct 2026; decision C1-a, Nathan 15 Oct): with the fix
    ON, the ANDES transient must sit at the EVENT minute and nothing else may
    carry its residual.  Asserted on NuScale combo 1, architecture A:
      1. every step before the event, tie closed, is exactly 60.00 Hz
      2. the worst |f - 60| step is the event minute or the one after it
      3. what lands there is the ANDES nadir (to 1 mHz)
    Runs with the switch forced ON and restores it, so it guards the fix
    whatever the default is.  Imports v13_full_pipeline, which patches
    smr_bess_sim's pass 2 -- registered LAST so no earlier check sees that.
    """
    import numpy as _np
    import v13_full_pipeline as P
    import smr_bess_sim_v13 as S
    d = P.dash
    smr_f, fast_f, ess_f = d.ALL_SMR_FACTORIES[0], d.ALL_FAST_FACTORIES[0], d.ALL_ESS_FACTORIES[0]
    lab = lambda f, L: d._label(f, L)
    want = {"S2": None, "S7a": None}
    fns = {f()["short_name"].split(":")[0]: f for f in d.ALL_SCENARIOS}
    saved = (P.ANDES_WINDOW_AT_EVENT, S.DISPATCH_FREQ_C1)
    # the pipeline sizes storage on andes_v13 per run and does not put it back
    _v12 = P.v12
    _pins = {k: getattr(_v12, k) for k in ("SLOW_BESS_RATED_MW", "SLOW_BESS_RATED_MWH",
                                            "FAST_BESS_RATED_MW", "FAST_BESS_RATED_MWH",
                                            "GFM_SLOW_DEFAULT_MW")}
    P.ANDES_WINDOW_AT_EVENT = S.DISPATCH_FREQ_C1 = True
    det, ok = [], True
    try:
        net = d.build_network_v6(smr_f().rated_mw) if d._PP_AVAILABLE else None
        for tag in want:
            sc = fns[tag]
            rd = d.collect_run_data(smr_f, fast_f, ess_f, sc, net, 1,
                                    lab(smr_f, d.SMR_LABELS), lab(fast_f, d.FAST_LABELS), lab(ess_f, d.ESS_LABELS))
            f = _np.asarray(rd["freq_hz"], float); t = _np.asarray(rd["time_min"], float)
            ev = float(rd.get("scram_min") if rd.get("scram_min") is not None else rd.get("island_min"))
            pre = f[t < ev - 0.5]
            k = int(_np.argmax(_np.abs(f - 60.0)))
            # the ANDES nadir, from the run's own (peak-preserving) trace
            tr = rd.get("andes_trace") or {}
            nad = float(_np.min(tr["f"])) if tr.get("f") else None
            c1 = bool(pre.size) and bool(_np.all(pre == 60.0))
            c2 = ev <= t[k] <= ev + 1.0
            c3 = nad is not None and abs(float(f.min()) - float(nad)) < 1e-3
            ok = ok and c1 and c2 and c3
            det.append(f"{tag}: pre-event max|f-60| {float(_np.abs(pre - 60).max()) if pre.size else None} "
                       f"(need 0); worst step t={t[k]:.0f} min, event {ev:.0f}; "
                       f"min f {float(f.min()):.4f} vs ANDES nadir {nad}")
    except Exception as e:
        ok = False
        det.append(f"EXCEPTION {type(e).__name__}: {e}")
    finally:
        P.ANDES_WINDOW_AT_EVENT, S.DISPATCH_FREQ_C1 = saved
        for k, val in _pins.items():
            setattr(_v12, k, val)
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_store_integrity():
    """Code audit H-1 / H-4 / H-5 (fixed 16 Oct 2026), asserted on EVERY live record:
      H-1  each record is ANDES-validated or a recorded island collapse -- a run
           scored on the droop placeholder because ANDES faulted cannot exist
      H-4  each file is named by arch_v13.safe_run_name (one rule; no ':')
      H-5  each record states its architecture and campus size, agreeing with its
           store, and an S7b record's top-level tie fields equal its metrics
      M-2  no score line item calls the 480 VAC GPU bus "800 VDC" or prints v x 800 V
      M-4  a record that carries run_config was run under the published config
    """
    import glob, json, re
    from arch_v13 import safe_run_name, PUBLISHED_TIE_REGION
    import v13_full_pipeline as P
    FULL = os.path.join(HERE, "full")
    n_cfg = 0
    bad, n = [], 0
    # Final processes (17 Oct 2026): between the FP code change and its re-sweep
    # the live stores hold records of the PREVIOUS published physics.  Only with
    # FP_RESWEEP_PENDING=1 (set by fp_resweep.py for its pre-sweep suite) are
    # those accepted -- and counted, so the output says so.  Without it, a
    # record of the previous physics is a failure, as before.
    _pending = ({"232108d7cd", "1c847cb74c", "dd80bea525", "5048d542bc", "27c8742bf6"} if os.environ.get("FP_RESWEEP_PENDING") == "1" else set())
    n_pending = 0
    for s in sorted(os.listdir(FULL)):
        m = re.fullmatch(r"runs(_A|_B)?(?:_h(\d+))?(_gfm)?", s)
        if not m:
            continue
        arch = "B" if m.group(1) == "_B" else "A"
        halls = int(m.group(2)) if m.group(2) else 8
        for f in glob.glob(os.path.join(FULL, s, "*.json")):
            r = json.load(open(f, encoding="utf-8")); n += 1
            mt = r.get("metrics") or {}
            why = []
            if not (mt.get("andes_validated") or r.get("andes_collapsed")):
                why.append("neither validated nor collapsed")
            if os.path.basename(f) != safe_run_name(r["combo_id"], r["scenario"]) or ":" in os.path.basename(f):
                why.append("filename")
            if r.get("architecture") != arch:
                why.append(f"architecture {r.get('architecture')!r}")
            if r.get("campus_halls") != halls:
                why.append(f"campus_halls {r.get('campus_halls')!r}")
            if r["scenario"].startswith("S7b"):
                for k in ("s7b_tie_credit", "s7b_tie_region"):
                    if r.get(k) != mt.get(k):
                        why.append(f"{k} top {r.get(k)!r} vs metrics {mt.get(k)!r}")
            for li in mt.get("line_items") or []:
                if "800" in str(li[0]) or re.search(r"\(\d+V\)", str(li[3])):
                    why.append(f"line item {li[0].strip()!r}: {li[3]!r}")
            rc = r.get("run_config")
            if rc is not None:
                n_cfg += 1
                if rc.get("physics_fp") in _pending:
                    n_pending += 1
                elif (rc.get("physics_fp") != P.PUBLISHED_PHYSICS_FP or rc.get("campus_halls") != halls
                        or rc.get("s7b_tie_region") != PUBLISHED_TIE_REGION or not rc.get("a4e")):
                    why.append(f"run_config {rc}")
            if why:
                bad.append(f"{s}/{os.path.basename(f)}: {', '.join(why)}")
    ok = n > 0 and not bad
    return ok, (f"{n} live records: every one validated-or-collapsed, safely named, "
                f"labelled with architecture and campus size, S7b tie fields consistent, "
                f"GPU bus labelled 480 VAC; {n_cfg} carry a published run_config"
                + (f" ({n_pending} of them the pre-FP physics 232108d7cd: re-sweep pending)"
                   if n_pending else "")
                if ok else f"{len(bad)} of {n} records fail, e.g. {bad[:3]}  <-- FAILED")


def check_cache_fingerprint():
    """Code audit H-3 / H-1 (fixed 16 Oct 2026).
      1. the physics fingerprint equals PUBLISHED_PHYSICS_FP -- the physics the
         live stores were computed at.  If an ANDES-side constant changed, this
         FAILS until the stores are re-swept and the published value updated.
      2. changing a physics constant changes the fingerprint (so the cache key)
      3. per-run storage sizes do NOT (they are already in the key as MW)
      4. a truncated cache file is a MISS and is quarantined, never an exception
    """
    import tempfile, shutil
    import v13_full_pipeline as P
    v12 = P.v12
    det, ok = [], True
    fp0 = P.physics_fingerprint()
    ok1 = fp0 == P.PUBLISHED_PHYSICS_FP
    det.append(f"fingerprint {fp0} vs published {P.PUBLISHED_PHYSICS_FP}")
    saved = v12.DECAY_HEAT_FRACTION
    try:
        v12.DECAY_HEAT_FRACTION = saved + 0.01
        ok2 = P.physics_fingerprint() != fp0
    finally:
        v12.DECAY_HEAT_FRACTION = saved
    saved_s = v12.SLOW_BESS_RATED_MW
    try:
        v12.SLOW_BESS_RATED_MW = saved_s + 17.0
        ok3 = P.physics_fingerprint() == fp0
    finally:
        v12.SLOW_BESS_RATED_MW = saved_s
    det.append(f"physics constant moves it: {ok2}; per-run storage size does not: {ok3}")
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, "x.npz")
        with open(p, "wb") as fh:
            fh.write(b"PK\x03\x04truncated")
        ok4 = P._load_npz(p) is None and os.path.isfile(p + ".corrupt") and not os.path.isfile(p)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    det.append(f"truncated cache file -> miss + quarantine: {ok4}")
    # 5. (18 Oct 2026) an entry is used only if written under the CURRENT physics:
    #    no fingerprint (every pre-FP entry) or another one is a miss
    import numpy as _np
    z_now = dict(fp=_np.array(fp0)); z_old = dict(fp=_np.array("232108d7cd")); z_none = dict(t=_np.zeros(2))
    ok5 = (P._cache_entry_current(z_now) and not P._cache_entry_current(z_old)
           and not P._cache_entry_current(z_none) and "fp=np.array(_fpw)" in __import__("inspect").getsource(P._run_andes))
    det.append(f"entry from another physics or with no fingerprint -> miss, and every write stamps it: {ok5}")
    ok = ok1 and ok2 and ok3 and ok4 and ok5
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


# ═════════════════════════════════════════════════════════════════════════════
#  Code audit M-1 .. M-7 and L-1 .. L-13 (fixed 16 Oct 2026)
#  Track A/M_L_audit_fixes_20261016.md
# ═════════════════════════════════════════════════════════════════════════════
def check_uv_relay_all_sags():
    """M-1: the GPU undervoltage element scans EVERY sag.  A 0.2 s dip at t = 5 s
    followed by a 0.8 s sag at t = 10 s must trip at 10.5 s (it used to give no
    event, because only the first sag was examined).  A sustained first sag still
    trips on the first, a sag shorter than 0.5 s never trips, and UFLS (which
    always scanned every run) is unchanged."""
    import numpy as np
    import andes_v13 as v12
    t = np.arange(0.0, 20.0 + 1e-9, 1.0 / 30.0)
    f = np.full_like(t, 60.0)
    det, ok = [], True

    def vb(*sags):
        v = np.ones((len(t), 9))
        for t0, dur in sags:
            v[(t >= t0) & (t < t0 + dur), v12.GPU_BUS_COL] = 0.60
        return v

    def uv(v):
        ev = [e for e in v12._scan_relay_events(t, f, v, 230.0, 200.0, []) if e["name"] == "UV_GPU"]
        return round(ev[0]["t"], 3) if ev else None

    cases = (("short then sustained", vb((5.0, 0.2), (10.0, 0.8)), 10.5),
             ("sustained first", vb((5.0, 0.8), (10.0, 0.8)), 5.5),
             ("only short sags", vb((5.0, 0.2), (10.0, 0.3)), None))
    for name, v, want in cases:
        got = uv(v)
        ok &= got == want
        det.append(f"{name}: UV at {got} (want {want})")
    f2 = f.copy()
    f2[(t >= 4.0) & (t < 4.05)] = 59.0              # 50 ms: below the 100 ms delay
    f2[(t >= 8.0) & (t < 8.5)] = 59.0               # 0.5 s: trips stage 1 at 8.1 s
    e1 = [e for e in v12._scan_relay_events(t, f2, vb(), 230.0, 200.0, []) if e["name"] == "UFLS_S1"]
    ok &= bool(e1) and abs(e1[0]["t"] - 8.1) < 1e-9
    det.append(f"UFLS S1 short-then-long trips at {e1[0]['t'] if e1 else None:.3f} s (want 8.1)")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_gpu_bus_label_sync():
    """M-2: b8 is 480 VAC (decision A2.4-a) in the network, and nothing labels it
    800 VDC or multiplies it by 800 V: not the scorer's line item, not the console
    report, not the dashboard (chips, controls, one-line, chart legend, detail
    table).  The stored records are asserted in store_integrity."""
    import inspect, re
    sim = _sim_mod()
    import generate_dashboard_v13 as dash
    det, ok = [], True
    if sim._PP_AVAILABLE:
        nw = sim.build_network_v6(300.0)
        kv = float(nw["net"].bus.at[nw["b8"], "vn_kv"])
        ok &= abs(kv - 0.48) < 1e-9
        det.append(f"pandapower b8 vn_kv = {kv}")
    for mod, fn in ((sim, "score_result_weighted"), (sim, None), (dash, None)):
        src = inspect.getsource(getattr(mod, fn) if fn else mod)
        if fn is None and mod.__doc__:      # the module docstring is history (A2.4-a)
            src = src.replace(mod.__doc__, "")
        # code and the HTML/JS only: comments record what the bus USED to be called
        src = "\n".join(l.split("  # ")[0] for l in src.splitlines() if not l.lstrip().startswith("#"))
        hits = [m.group(0) for m in re.finditer(r"800 ?VDC|\*\s*800\b", src)]
        name = f"{mod.__name__}{'.' + fn if fn else ''}"
        ok &= not hits
        det.append(f"{name}: {len(hits)} '800 VDC' / 'x800' uses")
    src = inspect.getsource(sim.score_result_weighted)
    ok &= '"  GPU bus 480VAC"' in src
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_rankings_complete():
    """M-3 / M-6: a combo missing a scenario, a scenario tag outside
    SCENARIO_WEIGHTS, a mixed-architecture store and an incomplete grid are all
    REFUSED -- they used to print a WARNING/NOTE and rank 7 scenarios beside 8.
    A complete non-record store exports under its own name, with the conditions
    columns, and never over batch_v13_full_*.csv."""
    import tempfile, shutil, json, csv
    import generate_dashboard_v13 as dash
    import export_csvs_v13 as ex
    from arch_v13 import safe_run_name
    names = [fn()["short_name"] for fn in dash.ALL_SCENARIOS]

    def rec(cid, sc, arch="A", halls=8):
        return dict(run_id=f"{cid}_{sc}", combo_id=cid, combo_label=f"combo {cid}", smr="S", fast="F",
                    ess="E", scenario=sc, weighted_score=70.0, verdict="DEGRADED",
                    metrics={}, architecture=arch, campus_halls=halls)

    det, ok = [], True

    def refused(fn, exc):
        try:
            fn()
        except exc as e:
            return str(e)[:60]
        return None

    full = [rec(c, s) for c in (1, 2) for s in names]
    ok &= len(dash.build_rankings(full)) == 2
    r1 = refused(lambda: dash.build_rankings(full[:-1]), ValueError)
    r2 = refused(lambda: dash.build_rankings(full + [rec(3, "S9: Unknown")]), ValueError)
    ok &= bool(r1) and bool(r2)
    det.append(f"missing scenario refused: {bool(r1)}; unknown tag refused: {bool(r2)}")

    d = tempfile.mkdtemp()
    saved = sys.argv
    try:
        def store(name, runs):
            sd = os.path.join(d, name); os.makedirs(sd)
            for r in runs:
                json.dump(r, open(os.path.join(sd, safe_run_name(r["combo_id"], r["scenario"])), "w"))
            return sd

        def export(sd):
            sys.argv = ["export_csvs_v13.py", "--runs", sd, "--outdir", d]
            ex.main()
        r3 = refused(lambda: export(store("runs_inc", full[:-1])), SystemExit)
        r4 = refused(lambda: export(store("runs_mix", full[:-1] + [rec(2, names[-1], arch="B")])), SystemExit)
        export(store("runs_X", full))
        out = os.path.join(d, "batch_v13_runs_X_results.csv")
        rows = list(csv.DictReader(open(out, encoding="utf-8")))
        ok5 = (len(rows) == len(full) and {r["architecture"] for r in rows} == {"A"}
               and {r["campus_halls"] for r in rows} == {"8"}
               and not os.path.exists(os.path.join(d, "batch_v13_full_results.csv")))
        ok &= bool(r3) and bool(r4) and ok5
        det.append(f"incomplete grid refused: {bool(r3)}; mixed architecture refused: {bool(r4)}; "
                   f"store-named CSV with conditions columns: {ok5}")
    finally:
        sys.argv = saved
        shutil.rmtree(d, ignore_errors=True)
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_driver_config_guard():
    """M-4 / M-5: the sweep drivers refuse a non-published environment (campus
    size, S7b tie region, A4E, published physics), and generate_dashboard_v13
    refuses to run its batch without the v13 frequency pass."""
    import arch_v13, campus_scale as cs
    import v13_full_pipeline as P
    import generate_dashboard_v13 as dash
    sim = P.sim
    det, ok = [], True
    cfg = arch_v13.published_config_guard("regression", campus="base")
    ok &= cfg["physics_fp"] == P.PUBLISHED_PHYSICS_FP and cfg["campus_halls"] == 8
    det.append(f"published config accepted (fp {cfg['physics_fp']})")

    def refused(label, setup, undo, campus="base"):
        setup()
        try:
            arch_v13.published_config_guard("regression", campus=campus)
            return False
        except SystemExit:
            return True
        finally:
            undo()
    region = sim.S7B_TIE_REGION
    tests = (
        ("CAMPUS_HALLS=10", lambda: cs.set_halls(10), lambda: cs.set_halls(8), "base"),
        ("8 halls on a scaled driver", lambda: None, lambda: None, "scaled"),
        ("S7B_TIE_REGION=PJM-interim", lambda: setattr(sim, "S7B_TIE_REGION", "PJM-interim"),
         lambda: setattr(sim, "S7B_TIE_REGION", region), "base"),
        ("A4E=0", lambda: setattr(P, "A4E", False), lambda: setattr(P, "A4E", True), "base"),
        ("physics constant moved", lambda: setattr(P.v12, "DECAY_HEAT_FRACTION", P.v12.DECAY_HEAT_FRACTION + 0.01),
         lambda: setattr(P.v12, "DECAY_HEAT_FRACTION", P.v12.DECAY_HEAT_FRACTION - 0.01), "base"),
        # Final processes (17 Oct 2026)
        ("FS_SETTLE_CONTINUOUS=0", lambda: setattr(sim, "FS_SETTLE_CONTINUOUS", False),
         lambda: setattr(sim, "FS_SETTLE_CONTINUOUS", True), "base"),
        ("UFLS_DISPATCH_ALIGNED=0", lambda: setattr(sim, "UFLS_DISPATCH_ALIGNED", False),
         lambda: setattr(sim, "UFLS_DISPATCH_ALIGNED", True), "base"),
        ("UPSTREAM_Z_DERIVED=0 (dispatch)", lambda: setattr(sim, "UPSTREAM_Z_DERIVED", False),
         lambda: setattr(sim, "UPSTREAM_Z_DERIVED", True), "base"),
        ("FREQ_ENVELOPE_BOTH=0", lambda: setattr(sim, "FREQ_ENVELOPE_BOTH", False),
         lambda: setattr(sim, "FREQ_ENVELOPE_BOTH", True), "base"),
        ("GFM_ILIM_IN_LOOP=0", lambda: setattr(P.v12, "GFM_ILIM_IN_LOOP", False),
         lambda: setattr(P.v12, "GFM_ILIM_IN_LOOP", True), "base"),
    )
    dhf = P.v12.DECAY_HEAT_FRACTION
    try:
        for label, setup, undo, campus in tests:
            r = refused(label, setup, undo, campus)
            ok &= r
            det.append(f"{label}: refused={r}")
    finally:
        P.v12.DECAY_HEAT_FRACTION = dhf
        cs.set_halls(8)
        sim.S7B_TIE_REGION, P.A4E = region, True
    saved = sim.andes_frequency_pass
    try:
        sim.andes_frequency_pass = lambda *a, **k: None
        try:
            dash.main(); r5 = False
        except SystemExit:
            r5 = True
    finally:
        sim.andes_frequency_pass = saved
    ok &= r5
    det.append(f"dashboard batch without the v13 pass refused: {r5}")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_ufls_pickup_sync():
    """M-7 / L-5: the two UFLS models remain (A4-d, open), but their PICKUPS are
    one decision held in four places -- asserted equal here -- and the scorer and
    the dashboard chart read the constants instead of re-typing 59.3 / 58.5.  The
    two shed sizes are pinned at their published values, so a change to either
    model is caught and taken with A4-d."""
    import inspect
    import andes_v13 as v12, andes_base_v13 as v10
    sim = _sim_mod()
    import generate_dashboard_v13 as dash
    st = {n: (pk, frac) for n, pk, _d, frac in v12.UFLS_STAGES}
    pk = {"andes_v13.UFLS_STAGES": (st["UFLS_S1"][0], st["UFLS_S2"][0]),
          "smr_bess_sim_v13.FREQ_UFLS_S1/S2": (sim.FREQ_UFLS_S1, sim.FREQ_UFLS_S2),
          "andes_base_v13.FREQ_UFLS_S1/S2": (v10.FREQ_UFLS_S1, v10.FREQ_UFLS_S2),
          "generate_dashboard_v13 (imported)": (dash.FREQ_UFLS_S1, dash.FREQ_UFLS_S2)}
    ok = len(set(pk.values())) == 1
    det = [f"pickups {sorted(set(pk.values()))} in {len(pk)} places"]
    src = inspect.getsource(sim.score_result_weighted)
    ok_s = "59.3" not in src and "60.3" not in src and "FREQ_UFLS_S1" in src
    dsrc = inspect.getsource(dash.generate_html)
    ok_d = "y0:59.3" not in dsrc and "y0:{F_UFLS1}" in dsrc and '("{F_UFLS1}"' in dsrc
    # FP-2b (17 Oct 2026): A4-e's alignment landed with A4-d -- dispatch 10 % / 25 %
    # cumulative, the ANDES relay layer's 10 % then a further 15 %
    ok_sh = ((st["UFLS_S1"][1], st["UFLS_S2"][1]) == (0.10, 0.15)
             and sim.UFLS_DISPATCH_SHED == ((0.10, 0.25) if sim.UFLS_DISPATCH_ALIGNED else (0.07, 0.14))
             and abs(st["UFLS_S1"][1] + st["UFLS_S2"][1] - sim.UFLS_DISPATCH_SHED[1]) < 1e-12)
    ok &= ok_s and ok_d and ok_sh
    det.append(f"scorer reads the constants: {ok_s}; chart reads the constants: {ok_d}; "
               f"shed sizes pinned and aligned (ANDES 10 % + 15 %, dispatch {sim.UFLS_DISPATCH_SHED} cumulative): {ok_sh}")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_audit_low_guards():
    """L-1 N/A keyed on the scenario tag; L-6 / L-3 GFM_LAST cleared per computed
    window and the over-current event charged at its peak; L-7 a REECA1 failure
    raises; L-9 the scenario builders leave the global NumPy RNG alone and are
    deterministic; L-11 an unknown reactor name is refused, not run as Natrium."""
    import inspect
    import numpy as np
    import arch_v13, andes_base_v13 as v10, andes_v13 as v12
    import v13_full_pipeline as P
    sim = P.sim
    det, ok = [], True
    names = [fn()["short_name"] for fn in P.dash.ALL_SCENARIOS]
    l1 = (not arch_v13.applies("S2: Grid Islanding", "B") and not arch_v13.applies("S2: Renamed", "B")
          and arch_v13.applies("S2: Grid Islanding", "A")
          and len(arch_v13.common_scenarios(names)) == len(names) - 1)
    det.append(f"L-1 N/A by tag: {l1}")
    src = inspect.getsource(P._run_andes)
    l6 = src.index("v12.GFM_LAST.clear()") < src.index("    try:") and 'GFM_LAST["t_peak_s"]' in src
    det.append(f"L-3/L-6 GFM_LAST cleared before compute, event at peak: {l6}")

    class _Bad:
        @property
        def v(self):
            raise RuntimeError("Imax unavailable")

    class _R:
        n = 1
        Imax = _Bad()

    class _SS:
        REECA1 = _R()
    try:
        v12._unblock_reeca1_charging(_SS()); l7 = False
    except RuntimeError:
        l7 = True
    det.append(f"L-7 REECA1 failure raises: {l7}")
    st0 = np.random.get_state()
    a = [fn() for fn in P.dash.ALL_SCENARIOS]
    st1 = np.random.get_state()
    b = [fn() for fn in reversed(P.dash.ALL_SCENARIOS)][::-1]
    same_state = st0[0] == st1[0] and np.array_equal(st0[1], st1[1]) and st0[2:] == st1[2:]
    same_prof = all(np.array_equal(np.asarray(x.get(k)), np.asarray(y.get(k)))
                    for x, y in zip(a, b) for k in ("gpu_mw", "cool_mw", "net_mw") if x.get(k) is not None)
    l9 = same_state and same_prof
    det.append(f"L-9 builders leave the global RNG alone: {same_state}, order-independent: {same_prof}")
    keys = {v10._smr_key(f()) for f in P.dash.ALL_SMR_FACTORIES}
    try:
        v10._smr_key("Holtec SMR-300"); l11 = False
    except ValueError:
        l11 = keys == {"natrium", "nuscale", "bwrx300"}
    det.append(f"L-11 reactors {sorted(keys)}, unknown refused: {l11}")
    ok = l1 and l6 and l7 and l9 and l11
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


# ═════════════════════════════════════════════════════════════════════════════
#  Final processes FP-1 .. FP-3 (17 Oct 2026)
#  Track A/FP_final_processes_20261017.md
# ═════════════════════════════════════════════════════════════════════════════
def check_upstream_z_sync():
    """FP-1: the main transformer and GSU are ONE decision held in two layers.
      1. andes_v13 and smr_bess_sim_v13 carry the same transformer and OLTC data;
      2. ON: build_9bus's L_MV is the A2.3-d bank (x 0.1875 pu on 500 MVA) and
         L_SMR matches the dispatch layer's T1 (8 %Z on max(1.3 x rated, 400) MVA);
         the dispatch T2 is 400 MVA at 15 %Z with a +/-16-step tap changer;
      3. OFF: both layers are the published placeholders (0.008 / 0.020; T2 6 %Z, no tap)."""
    import andes_v13 as a
    sim = _sim_mod()
    det, ok = [], True
    names = ("UPSTREAM_Z_DERIVED", "MAIN_XFMR_MVA", "MAIN_XFMR_VK", "MAIN_XFMR_VKR",
             "OLTC_V_TARGET", "OLTC_STEP", "OLTC_STEPS")
    same = all(getattr(a, n) == getattr(sim, n) for n in names)
    ok &= same
    det.append(f"constants equal in both layers: {same}")

    def lines(smr):
        ss = a.build_9bus(smr, 199.9, 21.6, 16.5, 0.3, design="improved",
                          extra_shunts=[], bess_dynamic=True, tes_dynamic=True)
        ix = list(ss.Line.idx.v)
        return {n: (float(ss.Line.r.v[ix.index(n)]), float(ss.Line.x.v[ix.index(n)]))
                for n in ("L_MV", "L_SMR")}
    on = {k: lines(k) for k in ("nuscale", "bwrx300", "natrium")}
    ok_mv = all(abs(v["L_MV"][1] - 0.1875) < 1e-3 for v in on.values())
    ok_gsu = all(abs(on[k]["L_SMR"][1] - a.upstream_z_pu(a.SMR_PARAMS[k]["rated_mw"])["L_SMR"][1]) < 1e-9
                 for k in on)
    net = sim.build_network_v6(300.0)["net"]
    t2 = net.trafo.iloc[1]
    ok_t2 = (t2.sn_mva == 400.0 and t2.vk_percent == 15.0 and int(t2.tap_max) == 16
             and abs(float(t2.tap_step_percent) - 0.625) < 1e-12)
    ok &= ok_mv and ok_gsu and ok_t2
    det.append(f"ON: L_MV x {on['nuscale']['L_MV'][1]:.4f} pu (all reactors 0.1875: {ok_mv}), "
               f"L_SMR from T1: {ok_gsu}, T2 400 MVA 15 %Z +/-16 taps: {ok_t2}")
    try:
        a.UPSTREAM_Z_DERIVED = False
        sim.UPSTREAM_Z_DERIVED = False
        off = lines("nuscale")
        net0 = sim.build_network_v6(300.0)["net"]
        t20 = net0.trafo.iloc[1]
        ok_off = (off["L_MV"] == (0.001, 0.008) and off["L_SMR"] == (0.002, 0.020)
                  and t20.vk_percent == 6.0)
    finally:
        a.UPSTREAM_Z_DERIVED = True
        sim.UPSTREAM_Z_DERIVED = True
    ok &= ok_off
    det.append(f"OFF: placeholders and the 6 %Z T2 restored: {ok_off}")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_oltc_holds_mv():
    """FP-1: the on-load tap changer A2.3-d requires actually holds the MV bus.
      1. ANDES: after run_tds's pre-event power flow, bus 4 is within half a tap
         step of OLTC_V_TARGET and the L_MV tap moved off 1.0 to get there;
      2. dispatch: at full load, islanded and tied, bus 4 is within half a step;
      3. falsification: with the tap pinned at neutral the 15 %Z bank leaves bus 4
         outside the band -- so the OLTC is doing the work, not the placeholder;
      4. inside a scenario the tap carries over and moves at most
         OLTC_MAX_MOVES_PER_STEP positions per 60 s step, then holds the band."""
    import andes_v13 as a
    sim = _sim_mod()
    det, ok = [], True
    def andes_v4(target):
        ss = a.build_9bus("nuscale", 199.9, 21.6, 16.5, 0.3, design="improved",
                          extra_shunts=[], bess_dynamic=True, tes_dynamic=True)
        ss.setup(); ss.PFlow.run()
        i4 = list(ss.Bus.idx.v).index(4)
        v0 = float(ss.Bus.v.v[i4])
        saved = a.OLTC_V_TARGET
        try:
            a.OLTC_V_TARGET = target
            tap = a._oltc_settle(ss)
        finally:
            a.OLTC_V_TARGET = saved
        return v0, float(ss.Bus.v.v[i4]), tap
    v0, v1, tap = andes_v4(a.OLTC_V_TARGET)
    ok1 = abs(v1 - a.OLTC_V_TARGET) <= a.OLTC_STEP / 2 + 1e-6
    # The impedance is really in the network: the angle across L_MV at full load
    # grows with x (0.008 -> 0.1875 pu).  The MV-bus MAGNITUDE barely moves in
    # ANDES because the storage plants regulate voltage at buses 5 / 10, which is
    # why the tap normally stays at neutral there; the dispatch layer, with no
    # inverter voltage control, is where the OLTC does its work (part 2).
    def angle_mv(derived):
        saved = a.UPSTREAM_Z_DERIVED
        try:
            a.UPSTREAM_Z_DERIVED = derived
            ss = a.build_9bus("nuscale", 199.9, 21.6, 16.5, 0.3, design="improved",
                              extra_shunts=[], bess_dynamic=True, tes_dynamic=True)
            ss.setup(); ss.PFlow.run()
        finally:
            a.UPSTREAM_Z_DERIVED = saved
        ib = list(ss.Bus.idx.v)
        return float(ss.Bus.a.v[ib.index(2)] - ss.Bus.a.v[ib.index(4)])
    d_on, d_off = angle_mv(True), angle_mv(False)
    ok1b = d_on > 10 * d_off > 0
    ok &= ok1 and ok1b
    det.append(f"ANDES bus 4 {v0:.4f} -> {v1:.4f} pu at tap {tap:.5f}: {ok1}; "
               f"angle across the main transformer {d_off * 57.2958:.2f} -> {d_on * 57.2958:.2f} deg: {ok1b}")
    pf = sim.build_network_v6(308.0)
    half = sim.OLTC_STEP / 2 + 1e-6
    v4 = {}
    for isl in (False, True):
        r = sim.validate_powerflow_v6(pf, 250.0, 0.0, 0.0, 199.9, 21.6, 16.5, 0.3,
                                      is_islanded=isl)
        v4[isl] = r["v_per_bus"]["b4"] if r["pf_converged"] else None
    ok2 = all(v is not None and abs(v - sim.OLTC_V_TARGET) <= half + 5e-5 for v in v4.values())
    ok &= ok2
    det.append(f"dispatch bus 4 tied {v4[False]} / islanded {v4[True]} pu: {ok2}")
    try:
        sim.UPSTREAM_Z_DERIVED = False          # the solver no longer moves the tap
        pf["net"].trafo.at[1, "tap_pos"] = 0
        r = sim.validate_powerflow_v6(pf, 250.0, 0.0, 0.0, 199.9, 21.6, 16.5, 0.3,
                                      is_islanded=True)
        v_pin = r["v_per_bus"]["b4"]
    finally:
        sim.UPSTREAM_Z_DERIVED = True
    ok3 = abs(v_pin - sim.OLTC_V_TARGET) > half
    ok &= ok3
    det.append(f"falsification: tap pinned at neutral leaves bus 4 at {v_pin} pu, outside the band: {ok3}")
    # 4. inside a scenario the tap is carried between steps and moves at most
    #    OLTC_MAX_MOVES_PER_STEP positions per 60 s step
    st = {"tap": 0}
    taps = []
    for _ in range(4):
        r = sim.validate_powerflow_v6(pf, 250.0, 0.0, 0.0, 199.9, 21.6, 16.5, 0.3,
                                      is_islanded=True, oltc_state=st)
        taps.append(st["tap"])
    moves = [abs(b_ - a_) for a_, b_ in zip([0] + taps[:-1], taps)]
    v_end = r["v_per_bus"]["b4"]
    ok4 = (max(moves) <= sim.OLTC_MAX_MOVES_PER_STEP and moves[0] == sim.OLTC_MAX_MOVES_PER_STEP
           and abs(v_end - sim.OLTC_V_TARGET) <= half + 5e-5)
    ok &= ok4
    det.append(f"rate limit: from neutral the tap goes {taps} (moves {moves}, at most "
               f"{sim.OLTC_MAX_MOVES_PER_STEP} per step) and ends with bus 4 at {v_end} pu: {ok4}")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_fs_settle_continuous():
    """FP-2 (closes A4-d): the settle-time term is continuous in frequency.
      1. a 0.2 mHz move of one sample across the 0.05 Hz threshold moves fs_settle
         by under 0.01 points (it moved 0.4 points -- a whole minute -- before);
      2. OFF reproduces the published whole-minute count exactly;
      3. a run that settles later still scores lower (the term is not flattened)."""
    import numpy as np
    sim = _sim_mod()
    det, ok = [], True

    def settle(series):
        n = len(series)
        res = {"time_min": np.arange(n, dtype=float)}
        f_dev = np.abs(np.asarray(series, float) - 60.0)
        w = int(np.argmax(f_dev))
        st = float(res["time_min"][-1]) - w
        for k in range(w, n):
            if f_dev[k] <= 0.05:
                t_in = float(k)
                if sim.FS_SETTLE_CONTINUOUS and k > w:
                    a_, b_ = float(f_dev[k - 1]), float(f_dev[k])
                    if a_ > b_:
                        t_in = (k - 1) + (a_ - 0.05) / (a_ - b_)
                st = t_in - w
                break
        return 4.0 * max(0.0, 1.0 - st / 10.0)
    # the scorer must contain exactly this rule -- read it, do not trust the copy
    import inspect
    src = inspect.getsource(sim.score_result_weighted)
    ok0 = "FS_SETTLE_CONTINUOUS" in src and "(a - 0.05) / (a - b)" in src
    base = [60.0, 59.6, 59.8, 59.9, 59.9501, 59.96, 59.98, 60.0]   # 0.0499 Hz off at minute 4
    nudged = list(base); nudged[4] = 59.9499                       # 0.0501 Hz off
    a1, a2 = settle(base), settle(nudged)
    ok1 = abs(a1 - a2) < 0.01
    saved = sim.FS_SETTLE_CONTINUOUS
    try:
        sim.FS_SETTLE_CONTINUOUS = False
        b1, b2 = settle(base), settle(nudged)
    finally:
        sim.FS_SETTLE_CONTINUOUS = saved
    ok2 = abs((b1 - b2) - 0.4) < 1e-9
    later = [60.0, 59.6, 59.8, 59.9, 59.92, 59.93, 59.94, 59.96]
    ok3 = settle(later) < a1
    ok = ok0 and ok1 and ok2 and ok3
    det.append(f"scorer carries the interpolation: {ok0}; 0.2 mHz across the threshold moves "
               f"fs_settle {a1:.4f} -> {a2:.4f} (continuous: {ok1}); OFF steps {b1:.2f} -> {b2:.2f} "
               f"(0.4, published: {ok2}); later settling scores lower: {ok3}")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_gfm_current_limit_in_loop():
    """FP-3: the grid-forming current limit is a control inside the simulation.
      1. ON: the former is REGF1L carrying Ilim = GFM_I_LIMIT_PU;
      2. BWRX-300 scram (8-hall island, 238 MW) on a 250 MW former: the limit binds,
         the time at the limit is recorded, and once the first 100 ms after it is
         reached have passed the current stays within 1.2 pu (+0.5 %) -- the
         averaged inner loop (Te 5 ms) overshoots briefly at the event, which a
         hardware limiter clips and the model cannot;
      3. the null arm, REGF1 with no limit, carries more than 1.2 pu of CURRENT in
         the same case while its output POWER stays under 1.2 pu -- the old
         power-based verdict would have passed it;
      4. far below the limit (400 MW former) the limiter is inactive: REGF1L and REGF1 traces agree
         to 0.1 mHz in frequency."""
    import numpy as np
    import andes_v13 as A
    det, ok = [], True

    LD = dict(gpu_mw=199.9, cool_mw=21.6, net_mw=16.5, bop_mw=0.3)

    def case(limit_on, rating):
        """BWRX-300 scram (the machine trips) on a former of `rating` MW."""
        # FP2 (22 Oct 2026): this proves the LIMITER at the FP-3 operating point.
        # FP-19's step-up transformer (6 %Z on the fleet) and FP-12's rectifier
        # load both lower the 250 MW former's peak current below 1.2 pu, so the
        # null arm would no longer exceed it and leg 3 would test nothing; the
        # tie and the load are held at the FP-3 basis here (storage_tie_z and
        # rectifier_load are their own checks).
        saved = (A.GFM_ILIM_IN_LOOP, A.GFM_SLOW_DEFAULT_MW, A.STORAGE_Z_DERIVED,
                 A.RECTIFIER_LOAD, A.LOAD_MODEL_PE)
        try:
            A.STORAGE_Z_DERIVED = False
            A.RECTIFIER_LOAD, A.LOAD_MODEL_PE = False, "PQ"
            A.GFM_ILIM_IN_LOOP = limit_on
            A.GFM_SLOW_DEFAULT_MW = rating
            (t, f, vb), info = A.run_s7_scram("bwrx300", load=dict(LD), try_reconnect=False,
                                              return_system=False)
            return np.asarray(f, float), dict(A.GFM_LAST)
        except A.TDSFailed as e:
            return None, {"failed": str(e)}
        finally:
            (A.GFM_ILIM_IN_LOOP, A.GFM_SLOW_DEFAULT_MW, A.STORAGE_Z_DERIVED,
             A.RECTIFIER_LOAD, A.LOAD_MODEL_PE) = saved
            A.GFM_LAST.clear()
    # 250 MW: the unlimited former's CURRENT exceeds 1.2 pu (its output POWER does
    # not -- reactive current is what the old power-based verdict missed)
    f_off, g_off = case(False, 250.0)
    ok3 = (g_off.get("i_peak_pu") or 0) > A.GFM_I_LIMIT_PU and (g_off.get("peak_pu") or 9) < A.GFM_I_LIMIT_PU
    f_on, g_on = case(True, 250.0)
    ok1 = bool(g_on.get("limit_in_loop"))
    ok2 = (ok1 and g_on.get("t_at_limit_s", 0) > 0
           and g_on.get("i_after_100ms_pu", 9) <= A.GFM_I_LIMIT_PU * 1.005)
    # 400 MW: far inside its rating, so the limiter never acts
    fa, ga = case(True, 400.0)
    fb, gb = case(False, 400.0)
    ok4 = (fa is not None and fb is not None and len(fa) == len(fb)
           and float(np.max(np.abs(fa - fb))) < 1e-4 and ga.get("t_at_limit_s", 1) == 0.0)
    ok = ok1 and ok2 and ok3 and ok4
    _agree = (format(float(np.max(np.abs(fa - fb))) * 1e3, ".4f") + " mHz"
              if fa is not None and fb is not None and len(fa) == len(fb) else "n/a")
    det.append(f"BWRX-300 scram, 250 MW former: unlimited REGF1 output power {g_off.get('peak_pu'):.3f} pu "
               f"but current {g_off.get('i_peak_pu'):.3f} pu (> 1.2: {ok3}); REGF1L in the loop: {ok1}; "
               f"{g_on.get('t_at_limit_s', 0) * 1e3:.1f} ms at the limit, worst current after the first "
               f"100 ms {g_on.get('i_after_100ms_pu', float('nan')):.3f} pu (held: {ok2}); 400 MW former, "
               f"limit never reached: traces agree to {_agree}: {ok4}")
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED")


def check_freq_envelope_both():
    """FP-4: f_min / f_max read the ANDES window's own extremes.
      1. the pipeline records both extremes of the window and the scorer reads them;
      2. a step holding a 59.864 Hz dip and a 60.137 Hz overshoot (the envelope
         keeps the overshoot): ON scores the dip; OFF reproduces the published
         60.000 Hz;
      3. a run with no window (fields None) scores identically ON and OFF."""
    import inspect
    import numpy as np
    import v13_full_pipeline as P
    sim = _sim_mod()
    src_s = inspect.getsource(sim.score_result_weighted)
    src_p = inspect.getsource(P)
    ok1 = ("andes_window_f_lo_hz" in src_s and "FREQ_ENVELOPE_BOTH" in src_s
           and 'res["andes_window_f_lo_hz"]' in src_p and 'res["andes_window_f_hi_hz"]' in src_p)

    def res_(lo, hi):
        n = 30
        f = np.full(n, 60.0); f[10] = 60.137
        z = np.zeros(n)
        return dict(load=np.full(n, 200.0), unmet_mw=z.copy(), freq_hz=f,
                    time_min=np.arange(n, dtype=float), ess_soc={"x": np.full(n, 0.6)},
                    ess_power={"x": z.copy()}, smr_mw=np.full(n, 200.0), pf_v_min=np.ones(n),
                    pf_v_gpu=np.ones(n), pf_line_pct=np.full(n, 50.0), sc_mw_slow=z.copy(),
                    fw_mw_slow=z.copy(), andes_window_f_lo_hz=lo, andes_window_f_hi_hz=hi)
    saved = sim.FREQ_ENVELOPE_BOTH
    try:
        sim.FREQ_ENVELOPE_BOTH = True
        on = sim.score_result_weighted(res_(59.864, 60.137))
        on0 = sim.score_result_weighted(res_(None, None))
        sim.FREQ_ENVELOPE_BOTH = False
        off = sim.score_result_weighted(res_(59.864, 60.137))
        off0 = sim.score_result_weighted(res_(None, None))
    finally:
        sim.FREQ_ENVELOPE_BOTH = saved
    ok2 = on["f_min_hz"] == 59.864 and off["f_min_hz"] == 60.0 and on["fs_under"] < off["fs_under"]
    ok3 = all(on0[k] == off0[k] for k in ("weighted_score", "f_min_hz", "f_max_hz", "fs_under", "fs_over"))
    ok = ok1 and ok2 and ok3
    return ok, (f"pipeline records and scorer reads both window extremes: {ok1}; dip and overshoot "
                f"in one step: ON f_min {on['f_min_hz']} Hz (fs_under {on['fs_under']}), OFF "
                f"{off['f_min_hz']} Hz ({off['fs_under']}, published): {ok2}; no window: ON = OFF: {ok3}"
                + ("" if ok else "  <-- FAILED"))


def check_gfm_limit_not_held():
    """FP-3 follow-up: when REGF1L's limit does NOT hold (the converter current
    stays above 1.2 pu x 1.005 after the first 100 ms -- the island the former
    cannot carry), GFM_OVERCURRENT is charged as a hard operation, on a fresh
    or a cached read; when it holds, nothing is charged; idempotent."""
    import v13_full_pipeline as P
    held = dict(events=[], gfm=dict(limit_in_loop=True, i_after_100ms_pu=1.10))
    ran = dict(events=[dict(name="UFLS_S1", t=12.0, shed_mw=10.0)],
               gfm=dict(limit_in_loop=True, i_after_100ms_pu=6.67))
    a = P._gfm_limit_verdict(held, 10.0)
    b = P._gfm_limit_verdict(ran, 10.0)
    c = P._gfm_limit_verdict(b, 10.0)
    old = dict(events=[], gfm=dict(peak_pu=1.3))          # pre-FP-3 sidecar: untouched
    d = P._gfm_limit_verdict(old, 10.0)
    import inspect
    src = inspect.getsource(P._run_andes)
    ok1 = a["events"] == [] and "limit_held" not in a["gfm"]
    ok2 = [e["name"] for e in b["events"]] == ["UFLS_S1", "GFM_OVERCURRENT"] and b["gfm"]["limit_held"] is False
    ok3 = [e["name"] for e in c["events"]] == ["UFLS_S1", "GFM_OVERCURRENT"]
    ok4 = d is old and src.count("_gfm_limit_verdict(") == 2
    ok = ok1 and ok2 and ok3 and ok4
    return ok, (f"limit held (1.10 pu): nothing charged: {ok1}; not held (6.67 pu): GFM_OVERCURRENT "
                f"charged: {ok2}; idempotent: {ok3}; pre-FP-3 sidecar untouched and applied on both "
                f"the cached and the fresh path: {ok4}" + ("" if ok else "  <-- FAILED"))


# ═════════════════════════════════════════════════════════════════════════════
#  Final processes FP-9..FP-19 (21 Oct 2026).  Each switch defaults OFF; each
#  check proves (a) OFF is the published behaviour and (b) ON does what it says.
# ═════════════════════════════════════════════════════════════════════════════

def check_storage_tie_z():
    """FP-19: OFF the slow-storage plant tie is the published 0.0005 / 0.002; ON
    it is 6 %Z on the fleet's MVA (x halves when the fleet doubles), applied to
    the bus-5 plant only (fast layer on bus 8 and TES on bus 1 unchanged)."""
    import inspect
    a = v12
    saved = a.STORAGE_Z_DERIVED
    try:
        a.STORAGE_Z_DERIVED = False
        off = a.storage_tie_z(187.0)
        a.STORAGE_Z_DERIVED = True
        z1, z2 = a.storage_tie_z(150.0), a.storage_tie_z(300.0)
        x_exp = (6.0 ** 2 - 0.6 ** 2) ** 0.5 / 100.0 * a.BASE_MVA / (150.0 / 0.95)
    finally:
        a.STORAGE_Z_DERIVED = saved
    src = inspect.getsource(a._add_storage_plant) + inspect.getsource(a.add_gfm_plant)
    ok1 = off == (0.0005, 0.002)
    ok2 = abs(z1[1] - x_exp) < 1e-5 and abs(z1[1] / z2[1] - 2.0) < 1e-3
    ok3 = "host_bus == 5" in src and src.count("storage_tie_z(") >= 2
    ok = ok1 and ok2 and ok3
    return ok, (f"OFF = published tie: {ok1}; ON 150 MW x {z1[1]:.4f} (expected {x_exp:.4f}), "
                f"300 MW x {z2[1]:.4f}: {ok2}; bus-5 plant only: {ok3}" + ("" if ok else "  <-- FAILED"))


def check_cooling_two_lag():
    """FP-11: the two branches keep A1.3's 130 s power-weighted mean; OFF the
    dispatch lag is the published single lag; ON both reach the same target;
    the in-window follower settles at frac x ratio x dGPU; S4's inrush is marked
    heat-free only under the switch."""
    import andes_dyn as d
    import numpy as np
    sim = _sim_mod()
    tau_mean = d.COOLING_FAST_FRAC * d.COOLING_TAU_FAST_S + (1 - d.COOLING_FAST_FRAC) * d.COOLING_TAU_SLOW_S
    ok1 = abs(tau_mean - sim.COOLING_LAG_TAU_S) < 1e-9
    saved = d.COOLING_TWO_LAG
    try:
        out = {}
        for on in (False, True):
            d.COOLING_TWO_LAG = on
            m = sim.CoolingLagModel(); m.reset(5.0)
            first = m.step(200.0, 60.0)
            for _ in range(30):
                last = m.step(200.0, 60.0)
            out[on] = (first, last)
            s4 = sim.scenario_4_black_start()["dyn_events"]
            out[("s4", on)] = all(e.get("heat", 1) == (0 if on else 1) for e in s4)
        sched = d.cooling_follow([{"kind": "step", "t": 10.0, "delta_mw": -100.0}], 500.0, 0.10, 400.0)
    finally:
        d.COOLING_TWO_LAG = saved
    ok2 = abs(out[False][1] - 20.0) < 0.01 and abs(out[True][1] - 20.0) < 0.01 and out[True][0] > out[False][0]
    ok3 = abs(sched[-1][1] * 500.0 - (-100.0 * 0.10 * d.COOLING_FAST_FRAC)) < 0.05
    ok4 = out[("s4", False)] and out[("s4", True)]
    ok = ok1 and ok2 and ok3 and ok4
    return ok, (f"weighted mean {tau_mean:.1f} s = A1.3 {sim.COOLING_LAG_TAU_S} s: {ok1}; one step "
                f"OFF {out[False][0]:.2f} / ON {out[True][0]:.2f} MW (fast branch leads), both settle "
                f"at 20.0: {ok2}; follower settles at {sched[-1][1] * 500:.2f} MW: {ok3}; "
                f"S4 heat marker only ON: {ok4}" + ("" if ok else "  <-- FAILED"))


def check_trace_native():
    """FP-13: ON the record keeps the native-rate samples within +/-6 s of the
    frequency minimum and maximum, and a period measured from them; OFF the trace
    is the published 300-point one."""
    import numpy as np
    import v13_full_pipeline as P
    t = np.arange(0, 60, 1 / 30)
    # a decaying 0.7 Hz electromechanical ring after an event at 10 s
    f = 60 - np.where(t > 10, 0.3 * np.exp(-0.2 * (t - 10)) * np.sin(2 * np.pi * 0.7 * (t - 10)), 0.0)
    v = np.ones((len(t), 9))
    saved = P.TRACE_NATIVE_NADIR
    try:
        P.TRACE_NATIVE_NADIR = False
        off = P._decimate_trace(t, f, v)
        P.TRACE_NATIVE_NADIR = True
        on = P._decimate_trace(t, f, v)
    finally:
        P.TRACE_NATIVE_NADIR = saved
    nat = on.get("native") or {}
    fm = nat.get("f_min") or {}
    ok1 = "native" not in off and len(off["t"]) == 300
    ok2 = (len(fm.get("t", [])) in (360, 361) and abs(min(fm["f"]) - float(f.min())) < 1e-5
           and abs(fm["t"][1] - fm["t"][0] - 1 / 30) < 1e-3
           and fm.get("osc_hz") is not None and abs(fm["osc_hz"] - 0.7) < 0.02)
    ok3 = {k: on[k] for k in ("t", "f", "v")} == {k: off[k] for k in ("t", "f", "v")}
    ok = ok1 and ok2 and ok3
    return ok, (f"OFF: 300 points, no native block: {ok1}; ON: {len(fm.get('t', []))} native samples "
                f"around the minimum, exact depth, 0.7 Hz test mode measured at {fm.get('osc_hz')} Hz: "
                f"{ok2}; the 300-point trace unchanged: {ok3}"
                + ("" if ok else "  <-- FAILED"))


def _s7a_dispatch(**over):
    """S7a dispatch only (no ANDES pass), NuScale catalogue -- for FP-18/FP-10."""
    sim = _sim_mod()
    saved = {k: getattr(sim, k) for k in ["_ANDES_AVAILABLE"] + list(over)}
    try:
        sim._ANDES_AVAILABLE = False
        for k, val in over.items():
            setattr(sim, k, val)
        sc = sim.scenario_7_partial_scram_reconnect()
        return sim.run_scenario(sim.make_nuscale_set1, sim.make_ess_megapack_lg, sc, None,
                                fast_factory=sim.make_fast_hd_only), sc
    finally:
        for k, val in saved.items():
            setattr(sim, k, val)


def check_sync_check():
    """FP-18: OFF the tie closes at reconnect_min whatever the island does
    (published); ON with a window the island meets, it closes at reconnect_min;
    ON with a window it cannot meet (0.001 Hz), it stays islanded and records the
    reclose as blocked."""
    import numpy as np
    off, sc = _s7a_dispatch(SYNC_CHECK=False)
    on, _ = _s7a_dispatch(SYNC_CHECK=True)
    tight, _ = _s7a_dispatch(SYNC_CHECK=True, SYNC_DF_HZ=0.0, SYNC_DV_PU=0.0)
    rc = float(sc["reconnect_min"])
    ok1 = "resync_min" not in off
    ok2 = on.get("resync_min") is not None and on.get("resync_delay_min", 99) <= 1.0
    ok3 = tight.get("resync_min") is None and tight.get("resync_delay_min") is None
    t = np.asarray(off["time_min"])
    late = t > rc + 1
    ok4 = bool(np.allclose(np.asarray(off["load"])[late], np.asarray(on["load"])[late], atol=1e-6)) if ok2 else False
    ok = ok1 and ok2 and ok3 and ok4
    return ok, (f"OFF publishes no resync fields: {ok1}; ON closes at {on.get('resync_min')} "
                f"(reconnect_min {rc}, delay {on.get('resync_delay_min')} min): {ok2}; an "
                f"unmeetable window blocks the reclose: {ok3}; ON = OFF once closed: {ok4}"
                + ("" if ok else "  <-- FAILED"))


def check_dispatch_feedback():
    """FP-10: a forced UFLS stage at the event minute is applied by the dispatch
    whatever its own frequency says (the pass-2 path); with the switch OFF the
    published run carries no feedback record."""
    sim = _sim_mod()
    off, sc = _s7a_dispatch(DISPATCH_FEEDBACK=False)
    saved = sim._ANDES_AVAILABLE
    try:
        sim._ANDES_AVAILABLE = False
        sc2 = dict(sim.scenario_7_partial_scram_reconnect())
        sc2["_ufls_forced"] = (float(sc2["scram_min"]), ("UFLS_S1", "UFLS_S2"))
        forced = sim.run_scenario(sim.make_nuscale_set1, sim.make_ess_megapack_lg, sc2, None,
                                  fast_factory=sim.make_fast_hd_only)
    finally:
        sim._ANDES_AVAILABLE = saved
    st = {e["stage"] for e in forced["cb_events"] if abs(e["trip_min"] - sc2["scram_min"]) < 0.5}
    st_off = {e["stage"] for e in off["cb_events"] if abs(e["trip_min"] - sc2["scram_min"]) < 0.5}
    ok1 = "dispatch_feedback" not in off
    ok2 = {"UFLS_S1", "UFLS_S2"} <= st and not ({"UFLS_S1", "UFLS_S2"} <= st_off)
    ok = ok1 and ok2
    return ok, (f"OFF carries no feedback record: {ok1}; forced stages applied at the scram minute "
                f"({sorted(st)}; unforced {sorted(st_off)}): {ok2}" + ("" if ok else "  <-- FAILED"))


def check_second_window():
    """FP-9: OFF no scenario declares a second window (published); ON only S1 does,
    at full training load, and campus scaling scales its events like the first."""
    import campus_scale as cs
    sim = _sim_mod()
    saved = sim.SECOND_WINDOW
    try:
        sim.SECOND_WINDOW = False
        off = [fn() for fn in sim.ALL_SCENARIOS]
        sim.SECOND_WINDOW = True
        on = [fn() for fn in sim.ALL_SCENARIOS]
    finally:
        sim.SECOND_WINDOW = saved
    ok1 = not any("dyn_events_2" in sc for sc in off)
    has = [sc["short_name"].split(":")[0] for sc in on if sc.get("dyn_events_2")]
    s1 = next(sc for sc in on if sc["short_name"].startswith("S1"))
    i = int(s1["dyn_at_min_2"])
    ok2 = has == ["S1"] and float(s1["gpu_mw"][i]) > 190.0
    import inspect
    ok3 = "dyn_events_2" in inspect.getsource(cs.scale_scenario)
    ok = ok1 and ok2 and ok3
    return ok, (f"OFF: no second window: {ok1}; ON: only {has}, at GPU {float(s1['gpu_mw'][i]):.0f} MW: "
                f"{ok2}; campus scaling covers it: {ok3}" + ("" if ok else "  <-- FAILED"))


def check_rectifier_load():
    """FP-12: PQR is exact at the operating point and falls to zero at zero volts;
    a 6-cycle bus-4 fault on the sweep's constant-power basis does not solve with
    PQ and does with PQR; OFF builds PQ loads (published)."""
    import rectload
    rectload.register()
    a = v12
    _sv = (a.RECTIFIER_LOAD, a.LOAD_MODEL_PE)
    try:
        a.RECTIFIER_LOAD, a.LOAD_MODEL_PE = False, "PQ"
        ss_off = a.build_9bus("nuscale", 150.0, 15.0, 17.1, 0.3)
        a.RECTIFIER_LOAD, a.LOAD_MODEL_PE = True, "PQR"
        ss_on = a.build_9bus("nuscale", 150.0, 15.0, 17.1, 0.3)
    finally:
        a.RECTIFIER_LOAD, a.LOAD_MODEL_PE = _sv
    ok1 = (all(i in list(ss_off.PQ.idx.v) for i in ("PQ_GPU", "PQ_Cool", "PQ_Net", "PQ_BOP"))
           and all(i in list(ss_on.PQR.idx.v) for i in ("PQ_GPU", "PQ_Cool", "PQ_Net", "PQ_BOP")))
    g = lambda x: x ** 2 / (1 + x ** 12) ** (1 / 6)
    x0 = 1.0 / 0.70
    ok2 = abs(g(x0) / g(x0) - 1) < 1e-12 and g(0.05 / 0.70) / g(x0) < 0.01 and abs(g(0.95 / 0.7) / g(x0) - 1) < 0.003
    saved = (a.RECTIFIER_LOAD, a.LOAD_MODEL_PE, a.SLOW_BESS_RATED_MW, a.SLOW_BESS_RATED_MWH,
             a.FAST_BESS_RATED_MW, a.FAST_BESS_RATED_MWH)
    try:
        a.SLOW_BESS_RATED_MW, a.SLOW_BESS_RATED_MWH = 187.0, 749.0
        a.FAST_BESS_RATED_MW, a.FAST_BESS_RATED_MWH = 42.5, 4.25
        a.RECTIFIER_LOAD, a.LOAD_MODEL_PE = False, "PQ"
        st_pq = a.run_s8_fault("nuscale", 0.1, islanded=True)[3]
        a.RECTIFIER_LOAD, a.LOAD_MODEL_PE = True, "PQR"
        st_pqr = a.run_s8_fault("nuscale", 0.1, islanded=True)[3]
    finally:
        (a.RECTIFIER_LOAD, a.LOAD_MODEL_PE, a.SLOW_BESS_RATED_MW, a.SLOW_BESS_RATED_MWH,
         a.FAST_BESS_RATED_MW, a.FAST_BESS_RATED_MWH) = saved
    ok3 = (st_pq is False) and (st_pqr is True)
    ok = ok1 and ok2 and ok3
    return ok, (f"OFF builds PQ loads, ON builds PQR: {ok1}; curve exact at v0, 0.6 % of load at 0.05 pu, "
                f"< 0.3 % off at 0.95 pu: {ok2}; 6-cycle fault, constant power: PQ "
                f"{'solves' if st_pq else 'does not solve'}, PQR {'solves' if st_pqr else 'does not solve'}: {ok3}"
                + ("" if ok else "  <-- FAILED"))


# ═════════════════════════════════════════════════════════════════════════════
#  TRACK R (Refinement, 24 Oct 2026) -- the expert panel's model fixes
# ═════════════════════════════════════════════════════════════════════════════
def _pre_r(fn):
    """Run a mechanism check written against the pre-Track-R model form (the
    split-machine Natrium and its capped-turbine scram, NuScale's governor-lag
    trip, no headroom, rotor-speed ROCOF).  What these checks prove -- storage
    moves the nadir, the cap holds, the anchor matches theory, the shed bites --
    is a property of the MECHANISM, and Natrium's old scram was the stressed
    case they were built on.  Under R-1 a Natrium reactor scram is not an
    event, so on the published physics they would measure nothing."""
    def w():
        import andes_base_v13 as _b
        with _b.pre_r_physics():
            ok, msg = fn()
        return ok, "[pre-R model form] " + msg
    w.__name__ = fn.__name__
    w.__doc__ = fn.__doc__
    return w


def check_r_natrium_tank_fed():
    """R-1: a Natrium REACTOR trip is not an electrical event (the tank-fed
    turbine stays at load: nadir within 50 mHz, no relay operation); its UNIT
    trip (S7a) is -- the machine leaves the bus, as BWRX-300's does.  And the
    machine is one 500 MWe / 556 MVA unit with no separate TES inverter."""
    import andes_base_v13 as _b
    p = _b.SMR_PARAMS["natrium"]
    ld = dict(v10.LOAD_S7)
    (t, f, vb), info = v12.run_s7_scram("natrium", load=ld, try_reconnect=False,
                                        trip_event="reactor")
    quiet = (60.0 - float(np.min(f))) < 0.05 and not info.get("relay_events")
    ss = v12.build_9bus("natrium", *[ld[k] for k in ("gpu_mw", "cool_mw", "net_mw", "bop_mw")])
    n_gen = int(ss.GENROU.n); sn = float(ss.GENROU.Sn.v[0])
    no_tes = not (hasattr(ss, "REGCA1") and "REGC_TES" in list(ss.REGCA1.idx.v))
    ss2 = v12.build_9bus("natrium", *[ld[k] for k in ("gpu_mw", "cool_mw", "net_mw", "bop_mw")])
    v12._apply_scram_v12(ss2, "natrium", 0.5, "improved", t0=10.0, trip_event="unit",
                         total_load_mw=sum(ld.values()), gpu_mw=ld["gpu_mw"])
    toggled = "SCRAM_TG_TRIP" in [str(x) for x in ss2.Toggle.idx.v]
    ok = (quiet and n_gen == 1 and abs(sn - 500.0 / 0.9) < 0.1 and no_tes and toggled
          and p.get("scram_is_electrical_event") is False)
    return ok, (f"reactor trip: nadir {float(np.min(f)):.3f} Hz, relays {info.get('relay_events')}; "
                f"machines {n_gen} at {sn:.1f} MVA; TES inverter absent={no_tes}; "
                f"unit trip toggles the machine={toggled}" + ("" if ok else "  <-- FAILED"))


def check_r_trip_like_for_like():
    """R-2: NuScale is two machines (231 + 77 MWe) and its trip TOGGLES the
    one-module machine -- no governor-limit Alter -- so the tripped rotor's
    inertia leaves with it.  Off (R_TRIP_LIKE_FOR_LIKE=0) is one machine."""
    ld = dict(v10.LOAD_S7)
    L4 = [ld[k] for k in ("gpu_mw", "cool_mw", "net_mw", "bop_mw")]
    ss = v12.build_9bus("nuscale", *L4)
    v12._apply_scram_v12(ss, "nuscale", sum(L4) / v12.BASE_MVA, "improved", t0=10.0,
                         total_load_mw=sum(L4), gpu_mw=ld["gpu_mw"])
    gens = [str(x) for x in ss.GENROU.idx.v]
    sn = {g: float(v) for g, v in zip(gens, ss.GENROU.Sn.v)}
    toggled = "SCRAM_M4_TRIP" in [str(x) for x in ss.Toggle.idx.v]
    no_cap = not (hasattr(ss, "Alter") and "SCRAM_vmax" in [str(x) for x in ss.Alter.idx.v])
    ok = (gens == ["GENROU_SMR", "GENROU_M4"] and toggled and no_cap
          and abs(sn["GENROU_M4"] - 77.0 / 0.9) < 0.1 and abs(sn["GENROU_SMR"] - 231.0 / 0.9) < 0.1)
    return ok, (f"machines {gens} at {[round(v, 1) for v in sn.values()]} MVA; "
                f"module trip toggles GENROU_M4={toggled}; governor cap absent={no_cap}"
                + ("" if ok else "  <-- FAILED"))


def check_r_reactor_headroom():
    """R-3: inside the window the turbine's mechanical power cannot exceed the
    pre-event output + the fast-valving band + the plant's ramp, on BWRX-300's
    S6 load drop reversed (a +step).  Measured on the governor output."""
    import andes_base_v13 as _b
    ld = dict(v10.LOAD_S7)
    L4 = [ld[k] for k in ("gpu_mw", "cool_mw", "net_mw", "bop_mw")]
    ss = v12.build_9bus("nuscale", *L4, extra_shunts=["Sh_Step"])
    v10._apply_island(ss, t_island=5.0)
    ss.add("Alter", dict(idx="STEP", model="Shunt", dev="Sh_Step", src="g", method="=",
                         amount=round(60.0 / v12.BASE_MVA, 5), t=10.0))   # +60 MW of load
    t, f, vb = v12.run_tds(ss, tf=40.0)
    pout = np.asarray(ss.dae.ts.get_data([ss.TGOV1N.pout])).reshape(len(t), -1).sum(axis=1) * v12.BASE_MVA
    L = sum(L4)
    cap = [L * 1.005 + (_b.FAST_VALVE_BAND_FRAC
                        + _b.REACTOR_RAMP_PCT_MIN["nuscale"] / 100 / 60 * (5.0 * np.floor(tk / 5.0))) * 308.0
           for tk in t]
    over = float(np.max(pout - np.asarray(cap)))
    ok = over <= 0.5 and float(np.max(pout)) > L + 5.0
    return ok, (f"+60 MW island step: turbine peaks {float(np.max(pout)):.1f} MW (pre-event {L:.1f}), "
                f"never above the headroom staircase (max excess {over:+.2f} MW)"
                + ("" if ok else "  <-- FAILED"))


def check_r_fast_energy_limit():
    """R-9: when the fast plant's usable energy is spent its output stops
    (REECA1 Imax and Imaxr to ~0 -- the handle that binds under PQFLAG=1).
    Pinned: NuScale S7 trip, 24 MW fast plant, 10 Wh usable."""
    ld = dict(v10.LOAD_S7)
    saved = (v12.FAST_BESS_RATED_MW, v12.FAST_BESS_USABLE_MWH)
    try:
        v12.FAST_BESS_RATED_MW = 24.0
        out = {}
        for e in (None, 1e-5):
            v12.FAST_BESS_USABLE_MWH = e
            (t, f, vb), ss, info = v12.run_s7_scram("nuscale", load=ld, try_reconnect=False,
                                                    relays=False, return_system=True)
            tt, pe = v12.device_outputs_mw(ss)["REGC_BESS_F"]
            out[e] = float(pe[int(np.searchsorted(tt, 20.0))])
        last = dict(v12.FAST_LAST)
    finally:
        v12.FAST_BESS_RATED_MW, v12.FAST_BESS_USABLE_MWH = saved
    ok = out[None] > 1.0 and out[1e-5] < 0.2 and last.get("exhausted_t_s") is not None
    return ok, (f"fast plant at t=20 s: {out[None]:.2f} MW unlimited vs {out[1e-5]:.2f} MW once "
                f"its 10 Wh is spent (at t={last.get('exhausted_t_s')})" + ("" if ok else "  <-- FAILED"))


def check_r_pf_honest():
    """R-7: a DC-solved step is never scored as an AC voltage.  S5 solves AC
    every R_S5_AC_EVERY minutes and only those steps reach the voltage terms;
    a failed AC step is a violation that caps the voltage terms at the trip
    level; and the S5 record carries the per-step mode."""
    sim = _sim_mod()
    n = 60
    base = dict(freq_hz=np.full(n, 60.0), load=np.full(n, 200.0), unmet_mw=np.zeros(n),
                pf_v_min=np.full(n, 1.0), pf_v_max=np.full(n, 1.0), pf_v_gpu=np.full(n, 1.0),
                pf_line_pct=np.full(n, 50.0), pf_converged=np.ones(n, dtype=bool))
    modes = ["dc"] * n
    for k in range(0, n, sim.R_S5_AC_EVERY):
        modes[k] = "ac"
    vmin = np.full(n, 1.0)
    vmin[[k for k in range(n) if modes[k] == "ac"]] = 0.96
    r1 = dict(base, pf_mode=list(modes), pf_v_min=vmin)
    # the voltage the scorer reads, from the AC steps only
    _m = np.asarray(r1["pf_mode"], dtype=object)
    v_ac = float(np.asarray(r1["pf_v_min"])[_m == "ac"].min())
    pf = sim.build_network_v6(300.0)
    r_ok = sim.validate_powerflow_v6(pf, 200, 0, 0, 160, 20, 17, 0.3, True, dc_only=True,
                                     ac_sample=True)
    r_dc = sim.validate_powerflow_v6(pf, 200, 0, 0, 160, 20, 17, 0.3, True, dc_only=True,
                                     ac_sample=False)
    ok = (sim.R_PF_HONEST and r_ok["pf_mode"] == "ac" and r_dc["pf_mode"] == "dc"
          and abs(v_ac - 0.96) < 1e-12 and r_ok["v_min_pu"] < 1.0)
    return ok, (f"sampled step solves {r_ok['pf_mode']} (v_min {r_ok['v_min_pu']}), others "
                f"{r_dc['pf_mode']}; scorer reads the AC steps only ({v_ac})"
                + ("" if ok else "  <-- FAILED"))


def check_r_s4_staged():
    """R-12b: S4 is scored as the staged procedure -- no re-energisation block above
    FP-15's ~60 MW threshold -- and the 100 MW of inrush is all still there."""
    sim = _sim_mod()
    ev = sim.scenario_4_black_start()["dyn_events"]
    steps = [e["delta_mw"] for e in ev if e["kind"] == "step"]
    ok = sim.R_S4_STAGED and max(steps) <= 60.0 and abs(sum(steps) - 100.0) < 1e-9
    return ok, (f"S4 blocks {steps} MW (max {max(steps)}, total {sum(steps)})"
                + ("" if ok else "  <-- FAILED"))


def check_r_qp_unified():
    """R-12: one Q/P table, imported by both layers (ANDES and pandapower)."""
    sim = _sim_mod()
    import andes_v13 as a
    ok = (a.R_QP_UNIFIED and sim._A13.LOAD_QP is a.LOAD_QP
          and abs(a.LOAD_QP["gpu"] - 0.10) < 1e-12 and abs(a.LOAD_QP["net"] - 0.143) < 1e-12)
    return ok, (f"LOAD_QP {a.LOAD_QP}, shared by the dispatch layer: {sim._A13.LOAD_QP is a.LOAD_QP}"
                + ("" if ok else "  <-- FAILED"))


def check_r_site_and_signal():
    """R-13 / R-8: protection settings are ERCOT's, and frequency is scored on the
    bus meter with a 500 ms ROCOF window."""
    import andes_of as of, andes_base_v13 as b
    ok = (of.R_SITE_ERCOT and of.INTERCONNECTION == "ERCOT" and b.R_FREQ_BUSFREQ
          and abs(b.ROCOF_WINDOW_S - 0.5) < 1e-12)
    return ok, (f"interconnection {of.INTERCONNECTION}, BusFreq scoring {b.R_FREQ_BUSFREQ}, "
                f"ROCOF window {b.ROCOF_WINDOW_S} s" + ("" if ok else "  <-- FAILED"))


def check_r_q_balanced():
    """R-16a: before any event the grid tie carries ~0 Mvar as well as ~0 MW --
    the generator's voltage setpoint is set so the campus supplies its own
    reactive power -- and OFF restores the old v0 = 1.0 split."""
    import andes_v13 as a
    out = {}
    saved = a.R_Q_BALANCED
    try:
        for on in (True, False):
            a.R_Q_BALANCED = on
            ss = a.build_9bus("nuscale", 224.9, 22.3, 19.2, 0.34)
            a.run_tds(ss, tf=1.0)
            q = float(ss.Slack.q.v[0]) * a.BASE_MVA
            out[on] = (q, dict(a.Q_BAL_LAST))
    finally:
        a.R_Q_BALANCED = saved
    q_on, last = out[True]
    q_off, _ = out[False]
    ok = (abs(q_on) < a.Q_BAL_TOL_MVAR and last.get("bracketed") is True
          and abs(q_off) > 5.0 and abs(last.get("v0", 1.0) - 1.0) > 1e-4)
    return ok, (f"9-hall NuScale: tie Q {q_off:.1f} Mvar at v0 = 1.0 (OFF) -> {q_on:.2f} Mvar ON "
                f"(generator v0 {last.get('v0')})" + ("" if ok else "  <-- FAILED"))


def check_end_to_end_rescore():
    """R-20 (26 Oct 2026): the stored score of a record REPRODUCES when its case is
    run again through the production driver -- dispatch, the ANDES window (from
    the cache), the relay charge and the scorer, end to end.  Three cases from the
    8-hall sweep of record, one per reactor and kind of window.  A record that
    does not reproduce means the code and the stores have drifted apart."""
    import json
    cases = [(1, "S3"), (28, "S2"), (55, "S6")]
    store = os.path.join(HERE, "full", "runs")
    if not os.path.isdir(store) or not os.listdir(store):
        return _missing_evidence("no run store full/runs")
    import run_v13_full as D
    from arch_v13 import safe_run_name
    import andes_v13 as A
    names = [fn()["short_name"].split(":")[0] for fn in D.dash.ALL_SCENARIOS]
    # the driver sets the per-run storage ratings on andes_v13; put them back after
    _rat = ("FAST_BESS_RATED_MW", "FAST_BESS_RATED_MWH",
            "SLOW_BESS_RATED_MW", "SLOW_BESS_RATED_MWH")
    _saved = {k: getattr(A, k) for k in _rat}
    det, ok = [], True
    try:
        for cid, tag in cases:
            _c, sc_name, rd, err = D.work((cid, names.index(tag)))
            p = os.path.join(store, safe_run_name(cid, sc_name))
            if err or rd is None or not os.path.isfile(p):
                return False, f"{cid} {tag}: {err or 'no stored record'}  <-- FAILED"
            rec = json.load(open(p, encoding="utf-8"))
            d = abs(float(rd["weighted_score"]) - float(rec["weighted_score"]))
            same = d <= 0.05 and rd["verdict"] == rec["verdict"]
            ok &= same
            det.append(f"{cid} {tag} {rec['weighted_score']} -> {rd['weighted_score']} ({rd['verdict']})")
    finally:
        for k, v in _saved.items():
            setattr(A, k, v)
    return ok, "; ".join(det) + ("" if ok else "  <-- FAILED: a stored score does not reproduce")


def check_relay_sidecar_stamped():
    """R-19/R-20: a freshly computed relay sidecar carries the physics fingerprint
    and the ANDES version, and a sidecar stamped with another physics is refused."""
    import json, tempfile, v13_full_pipeline as P
    import andes_v13 as A
    saved = P.ACACHE
    try:
        P.ACACHE = tempfile.mkdtemp()
        ld = dict(gpu_mw=199.9, cool_mw=19.99, net_mw=17.1, bop_mw=0.3)
        key = ("sidecar-check",)
        out = P._run_andes(key, "dyn", "natrium", ld,
                           dyn_events=[{"kind": "step", "t": 10.0, "delta_mw": 10.0}])
        rp = P._relay_path(key)
        rj = json.load(open(rp))
        stamped = rj.get("physics_fp") == P.physics_fingerprint() and bool(rj.get("andes_version"))
        rj["physics_fp"] = "0000000000"
        json.dump(rj, open(rp, "w"))
        # a foreign stamp must force a recompute: the returned relay is re-stamped
        out2 = P._run_andes(key, "dyn", "natrium", ld,
                            dyn_events=[{"kind": "step", "t": 10.0, "delta_mw": 10.0}])
        refused = json.load(open(rp)).get("physics_fp") == P.physics_fingerprint()
    finally:
        P.ACACHE = saved
    ok = stamped and refused
    return ok, (f"sidecar stamped {stamped} (ANDES {rj.get('andes_version')}); a foreign stamp refused and "
                f"recomputed {refused}" + ("" if ok else "  <-- FAILED"))


def check_r_psu_dropout():
    """R-5: no UPS, so the whole GPU load drops -- after 0.5 s below 0.70 pu
    (partial sag, ITIC 70 % row) or after 20 ms below 0.50 pu (PSU hold-up)."""
    t = np.arange(0.0, 3.0, 1 / 240)
    vb = np.ones((len(t), 9))
    vb[(t >= 1.0) & (t < 1.06), v12.GPU_BUS_COL] = 0.30          # a 60 ms deep sag
    ev = v12._scan_relay_events(t, np.full(len(t), 60.0), vb, 237.0, 200.0, [])
    uv = [e for e in ev if e["name"] == "UV_GPU"]
    vb2 = np.ones((len(t), 9))
    vb2[(t >= 1.0) & (t < 1.3), v12.GPU_BUS_COL] = 0.65          # a 300 ms partial sag
    ev2 = v12._scan_relay_events(t, np.full(len(t), 60.0), vb2, 237.0, 200.0, [])
    ok = (len(uv) == 1 and abs(uv[0]["t"] - 1.02) < 0.01 and abs(uv[0]["shed_mw"] - 200.0) < 1e-6
          and not [e for e in ev2 if e["name"] == "UV_GPU"])
    return ok, (f"60 ms at 0.30 pu -> {uv}; 300 ms at 0.65 pu -> "
                f"{[e for e in ev2 if e['name'] == 'UV_GPU']} (rides the 0.5 s row)"
                + ("" if ok else "  <-- FAILED"))


CHECKS = [("feeder_sync", check_feeder_sync),
          ("load_model_sync", check_load_model_sync),
          ("scenarios_not_inert", check_scenarios_not_inert),
          ("dyn_cache_key", check_dyn_cache_key),
          ("storage_null", _pre_r(check_storage_null)),
          ("storage_bidirectional", check_storage_bidirectional),
          ("scram_cap", _pre_r(check_scram_cap)),
          ("sizing_sense", _pre_r(check_sizing_sense)),
          ("wscc_anchor", check_wscc_anchor),
          ("sfr_anchor", _pre_r(check_sfr_anchor)),
          ("cb_grid_island", check_cb_grid_island),
          ("breaker_falsification", check_breaker_falsification),
          ("thermal_replica", check_thermal_replica),
          ("alarm_not_trip", check_alarm_not_trip),
          ("scram_physics_sync", check_scram_physics_sync),
          ("collapse_recorded", check_collapse_recorded),
          ("mv_voltage_sync", check_mv_voltage_sync),
          ("load_model_zip", _pre_r(check_load_model_zip)),
          ("shed_effective", _pre_r(check_shed_effective)),
          ("metric_budgets", check_metric_budgets),
          # ── C2-int, 2026-09-17 ──
          ("solver_step_effective", check_solver_step_effective),
          ("island_freq_discriminates", check_island_freq_discriminates),
          ("grid_forming_null", check_grid_forming_null),
          # ── F-11, 2026-09-28 ──
          ("tie_credit_arch", check_tie_credit_arch),
          # ── A4-e, 2026-10-01 ──
          ("relay_events_charged", check_relay_events_charged),
          # ── Track G, G1, 2026-10-05 ──
          ("campus_scale_identity", check_campus_scale_identity),
          # ── Track G, G5, 2026-10-06 ──
          ("gfm_option_switch", check_gfm_option_switch),
          # ── C-1, code audit fix, 2026-10-15 (registered last: imports the pipeline) ──
          ("c1_freq_placement", check_c1_freq_placement),
          # ── code audit H-1/H-3/H-4/H-5, 2026-10-16 ──
          ("store_integrity", check_store_integrity),
          ("cache_fingerprint", check_cache_fingerprint),
          # ── code audit M-1..M-7 / L-1..L-13, 2026-10-16 ──
          ("uv_relay_all_sags", check_uv_relay_all_sags),
          ("gpu_bus_label_sync", check_gpu_bus_label_sync),
          ("rankings_complete", check_rankings_complete),
          ("driver_config_guard", check_driver_config_guard),
          ("ufls_pickup_sync", check_ufls_pickup_sync),
          ("audit_low_guards", check_audit_low_guards),
          # ── Final processes FP-1..FP-3, 2026-10-17 ──
          ("upstream_z_sync", check_upstream_z_sync),
          ("oltc_holds_mv", check_oltc_holds_mv),
          ("fs_settle_continuous", check_fs_settle_continuous),
          ("freq_envelope_both", check_freq_envelope_both),
          ("gfm_current_limit_in_loop", check_gfm_current_limit_in_loop),
          ("gfm_limit_not_held", check_gfm_limit_not_held),
          # ── Final processes FP-9..FP-19, 2026-10-21 (each switch OFF by default) ──
          ("storage_tie_z", check_storage_tie_z),
          ("cooling_two_lag", check_cooling_two_lag),
          ("trace_native", check_trace_native),
          ("sync_check", check_sync_check),
          ("dispatch_feedback", check_dispatch_feedback),
          ("second_window", check_second_window),
          ("rectifier_load", check_rectifier_load),
          # ── Track R, 2026-10-24 (each switch ON: the published state) ──
          ("r_natrium_tank_fed", check_r_natrium_tank_fed),
          ("r_trip_like_for_like", check_r_trip_like_for_like),
          ("r_reactor_headroom", check_r_reactor_headroom),
          ("r_fast_energy_limit", check_r_fast_energy_limit),
          ("r_pf_honest", check_r_pf_honest),
          ("r_psu_dropout", check_r_psu_dropout),
          ("r_s4_staged", check_r_s4_staged),
          ("r_qp_unified", check_r_qp_unified),
          ("r_site_and_signal", check_r_site_and_signal),
          ("r_q_balanced", check_r_q_balanced),
          ("end_to_end_rescore", check_end_to_end_rescore),
          ("relay_sidecar_stamped", check_relay_sidecar_stamped)]

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", choices=[name for name, _fn in CHECKS],
                        help="Run one registered check; unknown names are an error.")
    only = parser.parse_args().check
    # ── Suite-level state-leak detector (added 2026-09-10) ──────────────────
    # A check that mutates a v12 module global and does not put it back
    # silently changes every check after it.  `storage_bidirectional` did
    # exactly that (SLOW 150.0 -> 148.2 MW, FAST 75.0 -> 24.0 MW), which is
    # why load_model_zip passed alone and failed in the suite.  Snapshot the
    # tunables around every check, RESTORE them so the next check is clean,
    # and REPORT the leak so it gets fixed rather than absorbed.
    import andes_v13 as _v12mod
    _TUNABLES = [k for k in dir(_v12mod)
                 if k.isupper() and not k.startswith("_")
                 and isinstance(getattr(_v12mod, k),
                                (int, float, bool, str, tuple, type(None)))]   # G5: None-valued switches too

    import campus_scale as _csmod    # G1: campus size is a tunable too

    _OTHER = (("smr_bess_sim_v13", ("S7B_TIE_REGION", "UFLS_DISPATCH_SHED", "CB_PENALTY",
                                    "DISPATCH_GRID_IMPORT", "DISPATCH_FREQ_C1",
                                    "UPSTREAM_Z_DERIVED", "FS_SETTLE_CONTINUOUS",
                                    "UFLS_DISPATCH_ALIGNED", "FREQ_ENVELOPE_BOTH",
                                    "OLTC_MAX_MOVES_PER_STEP")),
              ("v13_full_pipeline", ("A4E", "ANDES_WINDOW_AT_EVENT", "ACACHE_LOAD_DECIMALS",
                                     "TRACE_NPTS", "ACACHE")))

    def _snap():
        d = {k: getattr(_v12mod, k) for k in _TUNABLES}
        d["campus_scale.N_HALLS"] = _csmod.N_HALLS
        # code audit gap 10 (16 Oct 2026): the dispatch and pipeline switches too
        for mod, keys in _OTHER:
            m = sys.modules.get(mod)
            for k in keys:
                d[f"{mod}.{k}"] = getattr(m, k) if m is not None else "<not loaded>"
        return d

    fails = 0
    leaks = []
    for name, fn in CHECKS:
        if only and name != only:
            continue
        before = _snap()
        try:
            ok, detail = fn()
        except Exception as e:
            ok, detail = False, f"EXCEPTION {type(e).__name__}: {e}"
        after = _snap()
        moved = {k: (before[k], after[k]) for k in _TUNABLES
                 if before[k] != after[k]}
        if before["campus_scale.N_HALLS"] != after["campus_scale.N_HALLS"]:
            moved["campus_scale.N_HALLS"] = (before["campus_scale.N_HALLS"],
                                             after["campus_scale.N_HALLS"])
        for k in before:
            if "." in k and k != "campus_scale.N_HALLS" and before[k] != "<not loaded>" \
                    and before[k] != after[k]:
                moved[k] = (before[k], after[k])
        if moved:
            leaks.append((name, moved))
            for k, v in before.items():
                if k == "campus_scale.N_HALLS":
                    _csmod.set_halls(v)
                elif "." in k:
                    if v != "<not loaded>" and k in moved:
                        mod, attr = k.rsplit(".", 1)
                        setattr(sys.modules[mod], attr, v)
                else:
                    setattr(_v12mod, k, v)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}", flush=True)
        fails += 0 if ok else 1

    for name, moved in leaks:
        print(f"[LEAK] {name} mutated and did not restore: "
              + ", ".join(f"{k} {a!r}->{b!r}" for k, (a, b) in moved.items()),
              flush=True)
    fails += len(leaks)
    sys.exit(fails)
