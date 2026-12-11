#!/usr/bin/env python3
"""
arch_v13.py — make the ARCHITECTURE a first-class run parameter.

WHY THIS EXISTS
    The 648-run sweep of record is ONE architecture, and until now that fact
    lived only in prose.  F-lbl could label the dashboards but could not put the
    architecture in the data, so every figure the project has published carries
    its architecture in a caption rather than in a field.  This module makes it
    a parameter, writes it into every run record, and lets the same 81 combos x
    8 scenarios be swept twice -- once per architecture -- so the comparison
    Track F exists to make can be made from measured data instead of argued.

THE TWO ARMS
    A  GRID-PARALLEL BTM, islanding capable  -- the project base case since
       3 Sep.  The utility is present in the pandapower dispatch layer and is
       the slack bus, EXCEPT where a scenario's own physics opens the tie
       (S2 from t=20 min, S7a 35-155 min, S7b from t=35 min).
       *** This is exactly the sweep of record.  Arm A re-run is the CONTROL. ***

    B  PERMANENTLY ISLANDED -- no tie, ever.  `is_islanded` is True from t=0 in
       every scenario: the external grid is out of service and the SMR is the
       slack bus for the whole run.

WHAT IS *NOT* DIFFERENT BETWEEN THE ARMS, AND WHY THAT MATTERS
    1. The ANDES transient layer.  There is no external grid in the 9-bus
       dynamic model at all, so EVERY transient in the project has always been
       an islanded transient (decision A4-a).  The tie exists only in the
       pandapower dispatch layer.  So arm B does not make the dynamics islanded
       -- they already were.  It makes the DISPATCH islanded.

    2. The S7b adequacy layer.  It computes
           unserved = max(0, (D - firm)*T - E_store)
       and credits no grid energy anywhere; `required_import_or_backup_mw` only
       REPORTS the deficit that would have to be imported.  The adequacy layer
       has therefore always been island-truthful.

    >>> FALSIFICATION CHECK, stated before the sweep runs.  Arm B must differ
    >>> from arm A on S1, S3, S4, S5, S6 (dispatch layer only) and on S7a (the
    >>> reconnect is removed).  It must be essentially IDENTICAL on S7b.  If
    >>> S7b moves materially between arms, the plumbing is wrong and the arm B
    >>> result must not be quoted until it is explained.

SCENARIO DISPOSITIONS IN ARM B
    S2 Grid Islanding -- NOT APPLICABLE.  The scenario *is* "open the tie at
      t = 20 min".  In a permanently islanded plant the tie is already open, so
      the event is null.  Nathan's call, 27 Sep: mark it N/A rather than run it
      as a null event, because a null event scores WELL and would inflate arm
      B's mean for a reason that is bookkeeping rather than performance.  The
      headline comparison is therefore made on the SEVEN COMMON SCENARIOS
      (weight 6.50), with each arm's full-set mean reported separately.
      S2 remains an arm-A-only result: it is the cost of HAVING a tie to lose.

    S7a Prompt Restart -- no reconnection.  There is nothing to reconnect to.
      `reconnect_min` is LEFT in the scenario (it is an event timestamp, see
      arch_scenario); `detect_events` suppresses the reconnection event when
      `arch_islanded_always` is set (andes_base_v13).  (L-1, code audit 16 Oct
      2026: this paragraph used to say the field was removed.)  Note the
      consequence: arm B's S7a becomes a SHORT version of S7b, and the two are
      no longer distinguished by reconnection but by duration alone.

    S4 Black Start -- flips cleanly, and gets MORE honest.  In arm A its
      dispatch layer runs grid-connected for all 180 min despite the scenario's
      own comment reading "a black start has no utility by definition".  In arm
      B the SMR starts at 5 % of rated and is the only source.  Expect this one
      to move hard, possibly to pandapower non-convergence -- which is a
      RESULT, not a defect, and must be reported as one.

    S1, S3, S5, S6 -- flip cleanly.  Per A4-a their transients reproduce, so
      any movement is dispatch-layer only and should be small.  They are run
      anyway rather than asserted: A4-a is the reason to EXPECT reproduction,
      not a licence to skip the measurement.
"""
import os

ARCH_ENV = "ARCHITECTURE"
VALID = ("A", "B")

LABELS = {
    "A": "grid-parallel BTM, islanding capable",
    "B": "permanently islanded, no tie",
}
SHORT = {"A": "grid-parallel", "B": "islanded"}

# Scenarios that do not exist in an architecture.  Keyed by arch -> scenario TAG.
# L-1 (code audit, 16 Oct 2026): this was keyed on the full display name
# "S2: Grid Islanding" while the weights are keyed on the tag, so a label edit
# would silently have made S2 applicable in arm B.  The tag is the stable key.
NOT_APPLICABLE = {
    "A": frozenset(),
    "B": frozenset({"S2"}),
}


def _tag(sc_short_name):
    from smr_bess_sim_v13 import scenario_tag      # the one tag rule
    return scenario_tag(sc_short_name)


# The scenario set common to both arms -- the basis for the headline comparison.
def common_scenarios(all_short_names):
    na = set().union(*NOT_APPLICABLE.values())
    return [s for s in all_short_names if _tag(s) not in na]


def current():
    a = os.environ.get(ARCH_ENV, "A").strip().upper()
    if a not in VALID:
        raise SystemExit(f"{ARCH_ENV}={a!r} is not one of {VALID}")
    return a


def runs_dirname(arch):
    """Per-arm run store.  `full/runs` is LEFT ALONE -- it is the sweep of
    record and arm A's control is compared against it, not written over it."""
    return f"full/runs_{arch}"


def applies(sc_short_name, arch):
    return _tag(sc_short_name) not in NOT_APPLICABLE[arch]


def arch_scenario(sc_fn, arch):
    """Wrap a scenario factory so it yields the architecture's variant.

    Wrapping the FACTORY rather than editing the scenario definitions is
    deliberate: `collect_run_data` calls `sc_fn()` once and hands the dict to
    `run_scenario`, so this is the whole change surface.  The scenario
    definitions, the dispatch layer, the scoring and the ANDES model are all
    untouched, which is what makes arm A's control run meaningful -- if arm A
    reproduces the stored records, this wrapper is proven inert.
    """
    def factory():
        sc = dict(sc_fn())          # copy; never mutate the module-level dict
        sc["architecture"] = arch
        sc["architecture_label"] = LABELS[arch]
        if arch == "B":
            # 2026-09-27 FIX.  The first implementation set island_min = 0.0 to
            # mean "islanded from t=0".  That was WRONG and it invalidated the
            # whole of arm B's first run.  `island_min` carries TWO meanings in
            # this codebase:
            #   (1) the architectural state boundary -- after it, is_islanded
            #   (2) the TIMESTAMP OF THE ISLANDING DISTURBANCE, which
            #       `detect_events` turns into an ANDES event window
            # Forcing it to 0.0 moved every islanding event to t = 0, where the
            # plant is at its initial operating point and nothing is happening,
            # and DELETED the real disturbance.  Measured consequences:
            #   * S7a lost its island@35 entirely -- the separation five minutes
            #     after the scram, which is the event S7a exists to test
            #   * S4 gained island@0, which SORTS BEFORE black_start@0 and so
            #     displaced it: step 0's window was built as an islanding event
            #     instead of a cold start, and S4's peak ROCOF fell 1.51 ->
            #     0.074 Hz/s with f_min never going below nominal.  A black
            #     start that never dips is not a result, it is a missing event.
            #   * every other scenario gained a spurious island@0
            # The state is now a SEPARATE FLAG and island_min is left alone, so
            # it keeps its one original meaning and the S7b adequacy layer --
            # which uses island_min + 25 min to locate the reduced-ops window --
            # still works.
            sc["arch_islanded_always"] = True
            sc["arch_note"] = (
                "Arm B: permanently islanded. `arch_islanded_always` makes "
                "is_islanded True for every step in both the dispatch layer and "
                "the ANDES per-step state, so the external grid is out of "
                "service and the SMR is the pandapower slack bus throughout. "
                "island_min and reconnect_min are left UNMODIFIED -- they are "
                "event timestamps, and a plant with no tie has neither a "
                "tie-opening nor a reconnection disturbance, so detect_events "
                "suppresses both. The ANDES transient layer is otherwise "
                "unchanged: it never had a utility (A4-a).")
        else:
            sc["arch_note"] = (
                "Arm A: grid-parallel BTM. The scenario's own island_min / "
                "reconnect_min are used unmodified, so this arm reproduces the "
                "sweep of record.")
        return sc
    factory.__name__ = f"{getattr(sc_fn, '__name__', 'scenario')}__arch{arch}"
    return factory


def describe(arch):
    na = sorted(NOT_APPLICABLE[arch])
    return (f"ARCHITECTURE {arch} — {LABELS[arch]}\n"
            f"  run store: {runs_dirname(arch)}\n"
            f"  not applicable: {', '.join(na) if na else '(none)'}")


if __name__ == "__main__":
    for a in VALID:
        print(describe(a)); print()


# ── H-4 (code audit, 16 Oct 2026): ONE run-file name for every driver ────────
# Windows forbids  \ / : * ? " < > |  in filenames, and the scenario short names
# contain a colon ("S1: AI Training Surge").  Five drivers each carried a copy of
# this sanitiser; rebuild_dashboard_v13 --emit-runs had drifted from the other
# four and kept the colon (an NTFS alternate data stream on Windows, a second
# file beside the real one on Linux).  Every writer and checker imports this.
_BAD_FS_CHARS = '\\/:*?"<>|'


def safe_run_name(combo_id, sc_name):
    """Filesystem-safe run filename, identical on Windows, Linux and macOS."""
    stem = f"{combo_id:03d}__{sc_name}"
    for ch in _BAD_FS_CHARS:
        stem = stem.replace(ch, "-" if ch == "/" else "")
    return stem.replace(" ", "_").rstrip(". ") + ".json"


def resume_record_exists(path, combo_id, scenario, architecture, run_config):
    """Only count a complete, matching result as done; preserve bad evidence.

    Historical records may lack a solver-version stamp. This check does not
    invent one or certify cross-version reproducibility. A corrupt or stale file
    fails loudly instead of being skipped or silently overwritten.
    """
    import json
    import math
    if not os.path.isfile(path):
        return False
    try:
        def reject_constant(value):
            raise ValueError(f"non-finite JSON value {value}")
        with open(path, encoding="utf-8") as fh:
            record = json.load(fh, parse_constant=reject_constant)
        cfg = record.get("run_config") or {}
        metrics = record.get("metrics") or {}
        score = record.get("weighted_score")
        checks = {
            "combo": record.get("combo_id") == combo_id,
            "scenario": record.get("scenario") == scenario,
            "architecture": record.get("architecture") == architecture,
            "campus": record.get("campus_halls") == run_config["campus_halls"],
            "physics": cfg.get("physics_fp") == run_config["physics_fp"],
            "configuration campus": cfg.get("campus_halls") == run_config["campus_halls"],
            "tie region": cfg.get("s7b_tie_region") == run_config["s7b_tie_region"],
            "relay scoring": cfg.get("a4e") == run_config["a4e"],
            "published switches": all(cfg.get(key) == value for key, value in run_config.items()
                                      if key != "andes_version"),
            "score": (isinstance(score, (int, float)) and not isinstance(score, bool)
                      and math.isfinite(score) and 0 <= score <= 100),
            "verdict": record.get("verdict") in ("PASS", "DEGRADED", "FAIL"),
            "transient evidence": bool(metrics.get("andes_validated") or record.get("andes_collapsed")),
        }
        failures = [name for name, ok in checks.items() if not ok]
        if failures:
            raise ValueError(", ".join(failures))
    except (ValueError, TypeError, AttributeError, KeyError, OSError) as exc:
        raise RuntimeError(f"Cannot resume from {path}: {exc}. "
                           "The existing file was preserved; inspect it before re-running.") from exc
    return True


# ── M-4 (code audit, 16 Oct 2026): the drivers guard their environment ──────
# A shell left with CAMPUS_HALLS=10, S7B_TIE_REGION=PJM-interim or A4E=0, or a
# venv without pandapower, used to sweep quietly into a record store: power flow
# off scores full voltage marks, a droop fallback stands in for ANDES, and the
# records did not say so.  Every driver that writes a record store calls this at
# import -- in the parent and in every worker -- and refuses to run otherwise.
PUBLISHED_TIE_REGION = "ERCOT"


def published_config_guard(driver, campus="base"):
    """Refuse a record-store sweep under anything but the published configuration.

    campus: "base" (the 8-hall stores), "scaled" (must NOT be 8 halls) or "any".
    Returns the run_config dict that the driver stamps on every record."""
    import campus_scale as _cs
    import smr_bess_sim_v13 as sim
    import v13_full_pipeline as P
    bad = []
    if campus == "base" and not _cs.is_base():
        bad.append(f"CAMPUS_HALLS={_cs.N_HALLS}: this driver writes an 8-hall store")
    if campus == "scaled" and _cs.is_base():
        bad.append("CAMPUS_HALLS must be set and != 8: the 8-hall stores are the record")
    if not sim._PP_AVAILABLE:
        bad.append("pandapower is not importable: power flow would be OFF and pf_v_* would "
                   "default to 1.0 (full voltage marks)")
    if not sim._ANDES_AVAILABLE:
        bad.append("ANDES is not available: the frequency pass would fall back to droop")
    if sim.S7B_TIE_REGION != PUBLISHED_TIE_REGION:
        bad.append(f"S7B_TIE_REGION={sim.S7B_TIE_REGION!r}: the record stores are {PUBLISHED_TIE_REGION}")
    if not P.A4E:
        bad.append("A4E=0: ANDES relay events would not reach the scorer")
    if not (P.ANDES_WINDOW_AT_EVENT and sim.DISPATCH_FREQ_C1):
        bad.append("ANDES_WINDOW_AT_EVENT=0: the pre-C-1 frequency placement")
    if not sim.DISPATCH_GRID_IMPORT:
        bad.append("DISPATCH_GRID_IMPORT=0: the pre-A-imp dispatch")
    # Final processes (17 Oct 2026): the three limitation fixes are the published state
    import andes_v13 as _a
    if not (_a.UPSTREAM_Z_DERIVED and sim.UPSTREAM_Z_DERIVED):
        bad.append("UPSTREAM_Z_DERIVED=0: the pre-FP-1 placeholder main transformer and GSU")
    if not sim.FS_SETTLE_CONTINUOUS:
        bad.append("FS_SETTLE_CONTINUOUS=0: the pre-FP-2 whole-minute settle time")
    if not sim.UFLS_DISPATCH_ALIGNED:
        bad.append("UFLS_DISPATCH_ALIGNED=0: the pre-FP-2 dispatch shed fractions")
    if not sim.FREQ_ENVELOPE_BOTH:
        bad.append("FREQ_ENVELOPE_BOTH=0: the pre-FP-4 one-extreme-per-step frequency envelope")
    if not _a.GFM_ILIM_IN_LOOP:
        bad.append("GFM_ILIM_IN_LOOP=0: the pre-FP-3 current-limit verdict")
    # Final processes, batch 2 (22 Oct 2026): FP-9..FP-19 are the published state
    import andes_dyn as _d
    for _name, _on in (("STORAGE_Z_DERIVED (FP-19)", _a.STORAGE_Z_DERIVED),
                       ("RECTIFIER_LOAD (FP-12)", _a.RECTIFIER_LOAD),
                       ("COOLING_TWO_LAG (FP-11)", _d.COOLING_TWO_LAG),
                       ("SYNC_CHECK (FP-18)", sim.SYNC_CHECK),
                       ("DISPATCH_FEEDBACK (FP-10)", sim.DISPATCH_FEEDBACK),
                       ("SECOND_WINDOW (FP-9)", sim.SECOND_WINDOW),
                       ("TRACE_NATIVE_NADIR (FP-13)", P.TRACE_NATIVE_NADIR)):
        if not _on:
            bad.append(f"{_name} = 0: the pre-FP2 state")
    # Track R (24 Oct 2026): the refinement switches are the published state
    import andes_base_v13 as _b
    import andes_of as _of
    for _name, _on in (("R_NATRIUM_TANK_FED (R-1)", _b.R_NATRIUM_TANK_FED),
                       ("R_TRIP_LIKE_FOR_LIKE (R-2)", _b.R_TRIP_LIKE_FOR_LIKE),
                       ("R_REACTOR_HEADROOM (R-3)", _b.R_REACTOR_HEADROOM),
                       ("R_PSU_DROPOUT (R-5)", _a.R_PSU_DROPOUT),
                       ("R_PF_HONEST (R-7)", sim.R_PF_HONEST),
                       ("R_FREQ_BUSFREQ (R-8)", _b.R_FREQ_BUSFREQ),
                       ("R_SUPERCAP_WH (R-9)", sim.R_SUPERCAP_WH),
                       ("R_FAST_ENERGY_LIMIT (R-9)", _a.R_FAST_ENERGY_LIMIT),
                       ("R_QP_UNIFIED (R-12)", _a.R_QP_UNIFIED),
                       ("R_S4_STAGED (R-12b)", sim.R_S4_STAGED),
                       ("R_Q_BALANCED (R-16a)", _a.R_Q_BALANCED),
                       ("R_SITE_ERCOT (R-13)", _of.R_SITE_ERCOT)):
        if not _on:
            bad.append(f"{_name} = 0: the pre-Track-R state")
    if _b.R_NO_PFR:
        bad.append("R_NO_PFR=1: a sensitivity (no reactor frequency response), not the published state")
    if P.ACACHE_LOAD_DECIMALS != 0:
        bad.append(f"ACACHE_LOAD_DECIMALS={P.ACACHE_LOAD_DECIMALS}: a measurement setting (L-2)")
    if P.TRACE_NPTS != 300:
        bad.append(f"TRACE_NPTS={P.TRACE_NPTS}: the stored traces use 300 points")
    fp = P.physics_fingerprint()
    if fp != P.PUBLISHED_PHYSICS_FP:
        bad.append(f"physics fingerprint {fp} != published {P.PUBLISHED_PHYSICS_FP}: an ANDES "
                   "constant differs from the one the live stores were computed with "
                   "(re-sweeping on purpose? update PUBLISHED_PHYSICS_FP with the change)")
    if bad:
        raise SystemExit(f"{driver}: refusing to write a record store under a non-published "
                         "configuration:\n  - " + "\n  - ".join(bad))
    try:                                            # R-19: the solver version travels too
        import andes as _andes
        _andes_v = str(_andes.__version__)
    except Exception:
        _andes_v = "unknown"
    return dict(physics_fp=fp, andes_version=_andes_v, campus_halls=_cs.N_HALLS, s7b_tie_region=sim.S7B_TIE_REGION,
                a4e=True, andes_window_at_event=True, dispatch_grid_import=True,
                upstream_z_derived=True, fs_settle_continuous=True,
                ufls_dispatch_aligned=True, gfm_ilim_in_loop=True,
                freq_envelope_both=True,
                storage_z_derived=True, rectifier_load=True, cooling_two_lag=True,
                sync_check=True, dispatch_feedback=True, second_window=True,
                trace_native_nadir=True,
                r_natrium_tank_fed=True, r_trip_like_for_like=True, r_reactor_headroom=True,
                r_psu_dropout=True, r_pf_honest=True, r_freq_busfreq=True,
                r_supercap_wh=True, r_fast_energy_limit=True, r_qp_unified=True, r_s4_staged=True, r_q_balanced=True,
                r_site_ercot=True,
                pandapower=True, andes=True)


# ── shared by every driver (L-14: there were five copies of _conv) ───────────
def _conv(o):
    import numpy as _np
    if isinstance(o, (_np.floating, _np.integer)): return float(o)
    if isinstance(o, _np.ndarray): return o.tolist()
    if isinstance(o, _np.bool_): return bool(o)
    return str(o)


def robust_replace(tmp, path, tries=25):
    """os.replace with retries.  On a OneDrive-synced folder the sync client
    briefly opens a file it is uploading, and a rename onto it then fails with
    PermissionError (WinError 5 / 32) -- this stopped fp_ladders on 17 Oct.
    Retry with backoff (~40 s in all) before giving up; the write stays atomic."""
    import time as _t
    for k in range(tries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if k == tries - 1:
                raise
            _t.sleep(min(0.05 * 2 ** k, 3.0))


def write_record(path, rd):
    """Write a run record atomically.  A worker killed mid-write (T_BUDGET ->
    pool.terminate) used to leave a truncated JSON that resume counted as done."""
    import json
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as fh:
        json.dump(_finite(rd), fh, default=_conv, allow_nan=False)
    robust_replace(tmp, path)


def _finite(o):
    """R-19 (Track R): bare NaN / Infinity is not JSON -- strict parsers (and the
    browser's JSON.parse) reject it, and 243 records carried it.  Write null."""
    import math
    import numpy as _np
    if isinstance(o, dict):
        return {k: _finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_finite(v) for v in o]
    if isinstance(o, _np.ndarray):
        return _finite(o.tolist())
    if isinstance(o, (float, _np.floating)):
        return float(o) if math.isfinite(float(o)) else None
    if isinstance(o, _np.integer):
        return int(o)
    if isinstance(o, _np.bool_):
        return bool(o)
    return o
