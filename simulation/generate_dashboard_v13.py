#!/usr/bin/env python3
"""
generate_dashboard_v13.py
========================
Runs the full v10 batch (or reads cached results) and generates a
self-contained HTML scenario dashboard with:

  1. Live interactive one-line diagram (9-bus microgrid)
     - Power flow values update per timestep
     - CB status (red + dashed on trip)
     - Bus voltage coloring (green/yellow/red)
     - Time slider + play/pause button
  2. Score breakdown bar chart (5 categories, earned vs max)
  3. Radar chart for combo comparison
  4. 4 time-series plots (power, load breakdown, frequency, voltage/thermal)
  5. SOC trajectory plot (per-bank)
  6. v10 metric cards (16 sub-scores + raw measurements)
  7. ANDES coverage indicator
  8. Switchable heatmap (overall score or per-category)
  9. Full 36-combo rankings table with sorting
  10. CSV export (per-run + full batch + rankings)

Usage:
  python generate_dashboard_v13.py                  # full batch + dashboard
  python generate_dashboard_v13.py --from-csv       # skip sim, read CSVs
  python generate_dashboard_v13.py --quick           # 4 combos x S1 only

Output:
  scenario_dashboard_v10.html  (self-contained, ~2-10 MB depending on data)
"""

import sys, os, time, json, csv
import numpy as np

# Version label — override from outside; the runners set this explicitly.
DASHBOARD_VERSION = "v13"

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from smr_bess_sim_v13 import (
    ALL_SMR_FACTORIES, ALL_FAST_FACTORIES, ALL_ESS_FACTORIES, ALL_SCENARIOS,
    make_nuscale_set1, make_bwrx300, make_natrium,
    make_fast_sc_only, make_fast_hd_only, make_fast_sc_hd,
    make_ess_megapack_sm,  make_ess_megapack_md,  make_ess_megapack_lg,
    make_ess_tener_sm,     make_ess_tener_md,     make_ess_tener_lg,
    make_ess_naion_sm,     make_ess_naion_md,     make_ess_naion_lg,
    build_network_v6, run_scenario, score_result_weighted, print_score_breakdown,
    # O-3 / O-7 (2026-09-24): the scorer DISPATCH and the scenario weight
    # map are imported, never redefined.  Two copies of a weight map is
    # frozen copy #7, and this project has found six.
    score_run, scenario_weight, weighted_avg_score, scenario_weight_audit,
    SCENARIO_WEIGHTS,
    scenario_1_training_surge,
    _PP_AVAILABLE, _ANDES_AVAILABLE,
    FREQ_NOMINAL, FREQ_NERC_ALERT, FREQ_UFLS_S1, FREQ_UFLS_S2, FREQ_GEN_TRIP,
    V_LOW_PU, V_TRIP_PU,
)

# ── Output directory ──────────────────────────────────────────────────────────
# v9: portable output resolution — no hardcoded Windows paths
# L-8 (code audit, 16 Oct 2026): this switched SILENTLY to /mnt/user-data/outputs
# whenever that path existed.  The redirect is now explicit: set V13_OUTPUT_DIR.
OUTPUT = os.environ.get("V13_OUTPUT_DIR") or _HERE

# ── Labels ────────────────────────────────────────────────────────────────────
SMR_LABELS = {
    "make_nuscale_set1": "NuScale 4x77 MWe",
    "make_bwrx300":      "BWRX-300 300 MWe",
    "make_natrium":      "Natrium 345+155 MWe",
}
FAST_LABELS = {
    # Skeleton SkelGrid 2.0 supercapacitor: 8 cabinets x 3 MW / 0.578 MWh, <1 ms, 97% RTE
    "make_fast_sc_only": "Skeleton SkelGrid supercapacitor 24 MW",
    # Active Power CleanSource HD flywheel UPS: 9 groups x 7 units x 0.675 MW, 50 ms, 98% RTE
    "make_fast_hd_only": "Active Power CleanSource flywheel 42.5 MW",
    "make_fast_sc_hd":   "Supercapacitor + flywheel 66.5 MW",
}
ESS_LABELS = {
    # Tesla Megapack 2XL — LFP 93.5% RTE (3.9 MW / 15.6 MWh per unit)
    "make_ess_megapack_sm": "Megapack 30u 117MW/468MWh",
    "make_ess_megapack_md": "Megapack 38u 148MW/593MWh",
    "make_ess_megapack_lg": "Megapack 48u 187MW/749MWh",
    # CATL TENER — LFP 95.0% RTE (3.125 MW / 6.25 MWh per container)
    "make_ess_tener_sm":    "TENER 36u   113MW/225MWh",
    "make_ess_tener_md":    "TENER 48u   150MW/300MWh",
    "make_ess_tener_lg":    "TENER 64u   200MW/400MWh",
    # CATL Naxtra Na-ion — 92.0% RTE (2.0 MW / 3.5 MWh per container)
    "make_ess_naion_sm":    "Na-ion 56u  112MW/196MWh",
    "make_ess_naion_md":    "Na-ion 75u  150MW/263MWh",
    "make_ess_naion_lg":    "Na-ion 100u 200MW/350MWh",
}

def _label(factory, label_dict):
    return label_dict.get(factory.__name__, factory.__name__)


# ═══════════════════════════════════════════════════════════════════════════════
#  DATA COLLECTION
# ═══════════════════════════════════════════════════════════════════════════════

def downsample(arr, max_pts=300):
    """Downsample array for JSON size — keep every Nth point."""
    arr = np.asarray(arr, dtype=float)
    if len(arr) <= max_pts:
        return arr.tolist()
    step = max(1, len(arr) // max_pts)
    return arr[::step].tolist()


def collect_run_data(smr_f, fast_f, ess_f, sc_fn, net, combo_id,
                     smr_name, fast_name, ess_name):
    """Run one scenario and collect all data needed for the dashboard."""
    sc = sc_fn()
    sc_name = sc["short_name"]
    combo_label = f"{smr_name} | {fast_name} | {ess_name}"
    run_id = f"{combo_id}__{sc_name}"

    start = time.time()
    r = run_scenario(smr_f, ess_f, sc, net, fast_factory=fast_f)
    # O-3: S7b scores on ADEQUACY terms only; everything else on the
    # transient term set.  `score_run` carries `score_basis` either way.
    s = score_run(r, sc)
    # The badge and the detail table read `metrics.andes_validated`, but nothing
    # ever put it there: `v12_frequency_pass` sets it on the sim result while the
    # score dict is built separately, so every run rendered as "ANDES: droop
    # fallback" even though ANDES had driven it.  Carry it across.  Fall back to
    # the presence of a trace, which is written only on the TDS success path.
    s["andes_validated"] = bool(r.get("andes_validated",
                                      bool(r.get("andes_trace"))))
    s["andes_n_tds_ok"] = r.get("andes_n_tds_ok")
    # A4.0d: same carry-across for the over-frequency element.  Without these
    # the sweep can report f_max but NOT whether an over-frequency stage was
    # crossed or by how much - which, given that the largest excursions in the
    # project are over-frequency, is the question the sweep most needs to
    # answer.  Note `andes_of_trips` reads 0 almost everywhere even when the
    # margin is negative: the crossed stages carry 180 s / 300 s timers and the
    # ANDES window is 40-120 s.  **The MARGIN is the useful field, not the trip
    # count** - a negative margin means the plant is sitting above a stage that
    # would fire if nothing restored frequency.
    s["andes_f_max_hz"] = r.get("andes_f_max_hz")
    s["andes_of_margin_hz"] = r.get("andes_of_margin_hz")
    s["andes_of_trips"] = r.get("andes_of_trips")
    s["andes_of_first_stage"] = r.get("andes_of_first_stage")
    elapsed = time.time() - start

    # Time series (downsampled for JSON)
    n = len(r["time_min"])
    max_pts = 300 if n > 400 else n

    # ESS power and SOC per bank
    ess_power_banks = {}
    ess_soc_banks = {}
    final_soc_banks = {}
    for k, v in r.get("ess_power", {}).items():
        short_k = k.split("\n")[0]
        ess_power_banks[short_k] = downsample(v, max_pts)
    for k, v in r.get("ess_soc", {}).items():
        short_k = k.split("\n")[0]
        ess_soc_banks[short_k] = downsample(v, max_pts)
        final_soc_banks[short_k] = float(v[-1])

    total_ess = np.zeros(n)
    for v in r.get("ess_power", {}).values():
        total_ess += np.clip(v, 0, None)

    # CB events
    cb_events = []
    for ev in r.get("cb_events", []):
        cb_events.append({
            "trip_min": ev.get("trip_min"),
            "stage": ev.get("stage", ""),
            "breaker": ev.get("breaker"),
            "freq_hz": ev.get("freq_hz", 60.0),
            "v_min_pu": ev.get("v_min_pu", 1.0),
        })
        # A4-e: keep what a stored record needs to re-score itself.  Without
        # `hard`, hard_cb_trip() falls back to the stage name and would miss a
        # relay stage that is not in _HARD_CB_STAGES (UV_GPU).
        for _k in ("hard", "source", "shed_mw", "t_after_event_s", "freq_basis"):
            if _k in ev:
                cb_events[-1][_k] = ev[_k]

    # v7: per-breaker status time series (downsampled bool→int for JSON)
    breaker_ts = {}
    for cb_id, arr in r.get("breaker_status", {}).items():
        breaker_ts[cb_id] = downsample(arr.astype(float), max_pts)

    # v7: per-bus voltage time series
    v_per_bus_ts = {}
    for bk, arr in r.get("v_per_bus", {}).items():
        v_per_bus_ts[bk] = downsample(arr, max_pts)

    # v7: per-transformer loading time series
    t_loading_ts = {}
    for tk, arr in r.get("t_loading", {}).items():
        t_loading_ts[tk] = downsample(arr, max_pts)

    # Scenario event times (for timeline annotations)
    events = []
    if sc.get("island_min") is not None:
        events.append(f"Island @ {sc['island_min']} min")
    if sc.get("scram_min") is not None:
        events.append(f"SCRAM @ {sc['scram_min']} min")
    if sc.get("reconnect_min") is not None:
        events.append(f"Reconnect @ {sc['reconnect_min']} min")
    if sc.get("black_start"):
        events.append("Black start")

    run_data = {
        "run_id": run_id,
        "combo_id": combo_id,
        "combo_label": combo_label,
        "smr": smr_name,
        "fast": fast_name,
        "ess": ess_name,
        "scenario": sc_name,
        "title": sc.get("title", sc_name),
        "desc": sc.get("desc", ""),
        "events": events,
        "island_min": sc.get("island_min"),
        "scram_min": sc.get("scram_min"),
        "reconnect_min": sc.get("reconnect_min"),
        # FP-18: present only under SYNC_CHECK (absent, not None, otherwise)
        **({k: r[k] for k in ("resync_min", "resync_delay_min", "dispatch_feedback", "andes_window2") if k in r}),   # FP-18, FP-10
        # ── F2-b: the S7 split ────────────────────────────────────────────
        # S7b's weighted_score covers the FIRST THREE HOURS of a 24-72 h
        # outage.  Carrying the adequacy result and the scoring caveats into
        # the stored run is what stops that score being read as an adequacy
        # verdict later, when the scenario dict is no longer in front of the
        # reader.  None for every scenario that has no adequacy layer --
        # ABSENT, not zero.
        "outage_mode": sc.get("outage_mode"),
        "mass_share_pct": sc.get("mass_share_pct"),
        "mass_share_kind": sc.get("mass_share_kind"),
        "scoring_note": sc.get("scoring_note"),
        "metrics_window_truncated": sc.get("metrics_window_truncated"),
        "metrics_absent": sc.get("metrics_absent"),
        "s7b_adequacy": r.get("s7b_adequacy"),
        # Time series
        "time_min":     downsample(r["time_min"], max_pts),
        "load":         downsample(r["load"], max_pts),
        "gpu_mw":       downsample(r["gpu_mw"], max_pts),
        "cool_mw":      downsample(r["cool_mw"], max_pts),
        "net_mw":       downsample(r["net_mw"], max_pts),
        "bop_mw":       downsample(r["bop_mw"], max_pts),
        "smr_mw":       downsample(r["smr_mw"], max_pts),
        "total_ess_mw": downsample(total_ess, max_pts),
        "fast_sc_mw":   downsample(r["sc_mw_slow"], max_pts),
        "fast_hd_mw":   downsample(r["fw_mw_slow"], max_pts),
        "unmet_mw":     downsample(r["unmet_mw"], max_pts),
        # Decision A-imp: grid import while tied (only present when the switch is on)
        **({"grid_import_mw": downsample(r["grid_import_mw"], max_pts)}
           if r.get("grid_import_mw") is not None else {}),
        "freq_hz":      downsample(r["freq_hz"], max_pts),
        "pf_v_min":     downsample(r["pf_v_min"], max_pts),
        "pf_v_gpu":     downsample(r["pf_v_gpu"], max_pts),
        "pf_line_pct":  downsample(r["pf_line_pct"], max_pts),
        # ESS per-bank
        "ess_power_banks": ess_power_banks,
        "ess_soc_banks":   ess_soc_banks,
        "final_soc_banks": final_soc_banks,
        # CB events
        "cb_events": cb_events,
        # v13: decimated sub-second ANDES trace (None when ANDES is unavailable)
        "andes_trace": r.get("andes_trace"),
        # A4-e: the relay loop's own record (events, signal, reproduction check)
        "andes_relay": r.get("andes_relay"),
        # FP-4: the ANDES window's extremes (the scorer reads them with freq_hz)
        "andes_window_f_lo_hz": r.get("andes_window_f_lo_hz"),
        "andes_window_f_hi_hz": r.get("andes_window_f_hi_hz"),
        "cb_tripped": r.get("cb_tripped", False),
        "cb_alarmed": r.get("cb_alarmed", False),
        "cb_trip_min": r.get("cb_trip_min"),
        # v7: per-breaker, per-bus, per-transformer time series
        "breaker_status": breaker_ts,
        "v_per_bus": v_per_bus_ts,
        "t_loading": t_loading_ts,
        # Scoring
        "weighted_score": s["weighted_score"],
        "verdict": s["verdict"],
        # O-3: which term set produced that number.  "transient" for S1-S7a,
        # "adequacy" for S7b.  A reader comparing the two without this field
        # is comparing different quantities.
        "score_basis": s.get("score_basis", "transient"),
        "score_basis_note": s.get("score_basis_note"),
        "adequacy_branch": s.get("adequacy_branch"),
        # ── A-W5-f (Nathan, 2026-09-25) ────────────────────────────────────
        # The branch is now a CHOSEN design basis whose provenance is
        # `assumed`, so the tag has to travel INTO the stored run record --
        # not just live in a comment and a score dict.  A stored number whose
        # provenance is only recorded elsewhere is a number that will be
        # quoted without it.  The band travels with it so the width of the
        # assumption is visible in the record itself.
        "adequacy_branch_provenance": s.get("adequacy_branch_provenance"),
        "adequacy_branch_basis": s.get("adequacy_branch_basis"),
        "adequacy_branch_departs_from_freeze_memo_6":
            s.get("adequacy_branch_departs_from_freeze_memo_6"),
        "adequacy_score_band": s.get("adequacy_score_band"),
        "adequacy_score_conservative": s.get("adequacy_score_conservative"),
        "weighted_score_optimistic": s.get("weighted_score_optimistic"),
        "scenario_weight": scenario_weight(sc_name),
        # A5.3: carry the ISLAND COLLAPSE flag into the stored run.  Without
        # it the sweep record cannot tell a collapsed island from a run where
        # ANDES was simply not executed -- `andes_validated` is False for
        # both.  This is the same carry-across defect noted a few lines above
        # for `andes_validated` itself, and it would have hidden the failure
        # mode A5.2 introduced in 27 runs of the next sweep.
        "andes_collapsed": bool(s.get("andes_collapsed", False)),
        "collapse_reason": s.get("collapse_reason"),
        "metrics": s,  # full score dict
        "elapsed_s": round(elapsed, 1),
    }
    # ── H-5 (code audit, fixed 16 Oct 2026): conditions travel at the top level ─
    # The tie region/credit lived only under `metrics` in fresh records, and in
    # the old sweep of record only because f11_rescore.py stamped them on later;
    # readers disagreed about where to look.  The campus size is written here too
    # (g3_catalogue / g5_gfm re-stamp the same values).  The ARCHITECTURE is not
    # known here -- every driver stamps it, and every reader refuses a record
    # without it (AGENTS.md rules 4 and 5: absent is not "A").
    import campus_scale as _cs_h5
    run_data["campus_halls"] = _cs_h5.N_HALLS
    run_data["campus_mw"] = round(_cs_h5.campus_mw(), 2)
    for _k in ("s7b_tie_credit", "s7b_tie_region"):
        if s.get(_k) is not None:
            run_data[_k] = s[_k]

    return run_data


def run_all(quick=False):
    """Run all combos × scenarios and return list of run dicts."""
    combos = []
    for smr_f in ALL_SMR_FACTORIES:
        for fast_f in ALL_FAST_FACTORIES:
            for ess_f in ALL_ESS_FACTORIES:
                combos.append((smr_f, fast_f, ess_f))

    if quick:
        combos = combos[:4]
        scenario_fns = [scenario_1_training_surge]
    else:
        scenario_fns = ALL_SCENARIOS

    total = len(combos) * len(scenario_fns)
    print(f"\n{'='*100}")
    print(f"  Dashboard Generator {DASHBOARD_VERSION}")
    print(f"  {len(combos)} combos × {len(scenario_fns)} scenarios = {total} runs")
    print(f"  pandapower: {'ON' if _PP_AVAILABLE else 'OFF'}  "
          f"ANDES: {'ON' if _ANDES_AVAILABLE else 'OFF (droop fallback)'}")
    print(f"{'='*100}")

    # Pre-build networks
    net_cache = {}
    for smr_f in ALL_SMR_FACTORIES:
        smr_name = _label(smr_f, SMR_LABELS)
        net_cache[smr_name] = build_network_v6(smr_f().rated_mw) if _PP_AVAILABLE else None

    all_runs = []
    errors = []
    batch_start = time.time()
    run_count = 0

    for combo_idx, (smr_f, fast_f, ess_f) in enumerate(combos):
        combo_id = combo_idx + 1
        smr_name = _label(smr_f, SMR_LABELS)
        fast_name = _label(fast_f, FAST_LABELS)
        ess_name = _label(ess_f, ESS_LABELS)
        net = net_cache[smr_name]

        print(f"\n  [{combo_id:02d}/{len(combos)}]  {smr_name}  |  {fast_name}  |  {ess_name}")

        for sc_fn in scenario_fns:
            run_count += 1
            try:
                rd = collect_run_data(
                    smr_f, fast_f, ess_f, sc_fn, net, combo_id,
                    smr_name, fast_name, ess_name
                )
                all_runs.append(rd)

                eta_s = (time.time() - batch_start) / run_count * (total - run_count)
                print(f"    {rd['scenario']:<30}  {rd['weighted_score']:>5.1f} "
                      f"{rd['verdict']:<10}  {rd['elapsed_s']:.1f}s  "
                      f"[{run_count}/{total}  ETA {eta_s/60:.0f}m]")
            except Exception as e:
                print(f"    {sc_fn().__class__.__name__:<30}  ERROR: {e}")
                import traceback; traceback.print_exc()
                errors.append((combo_id, getattr(sc_fn, "__name__", "?"), f"{type(e).__name__}: {e}"))

    elapsed_total = time.time() - batch_start
    print(f"\n  Batch complete: {run_count} runs in {elapsed_total/60:.1f} min")
    # M-3 (code audit, 16 Oct 2026): an errored run used to drop silently out of
    # the means, ranking its combo on 7 scenarios beside combos ranked on 8.
    if errors:
        raise RuntimeError(f"{len(errors)} run(s) errored; refusing to rank an incomplete "
                           f"grid: {errors[:5]}")
    return all_runs


_CATEGORY_KEYS = (("avg_power", "cat_power"), ("avg_freq", "cat_freq"),
                  ("avg_volt", "cat_volt"), ("avg_therm", "cat_therm"),
                  ("avg_ess", "cat_ess"))


def _category_averages(runs):
    """Per-category means over the runs that CARRY each term.

    S7b is scored on the adequacy term set and omits the transient categories
    entirely (O-3: absent, not zero).  Averaging with a 0.0 substituted would
    understate every category by the share of scenarios that do not report it,
    and averaging with `r["metrics"][key]` raises KeyError.  Both are wrong in
    different directions; skipping is right, and the count is carried so a
    reviewer can see the denominator.
    """
    out = {}
    counts = {}
    for out_key, m_key in _CATEGORY_KEYS:
        vals = [r["metrics"][m_key] for r in runs
                if isinstance(r.get("metrics"), dict) and m_key in r["metrics"]
                and isinstance(r["metrics"][m_key], (int, float))]
        out[out_key] = round(float(np.mean(vals)), 1) if vals else None
        counts[out_key] = len(vals)
    out["n_category_scored"] = counts
    return out


def build_rankings(all_runs):
    """Build per-combo rankings from run data."""
    from collections import defaultdict
    groups = defaultdict(list)
    for rd in all_runs:
        key = rd["combo_label"]
        groups[key].append(rd)

    # M-3 (code audit, 16 Oct 2026): every combo must be ranked on the SAME
    # scenario set.  A run that errored is simply absent, and its combo used to
    # be ranked on the weighted mean of 7 scenarios beside combos ranked on 8.
    _sets = {}
    for combo_label, runs in groups.items():
        names = [r["scenario"] for r in runs]
        if len(names) != len(set(names)):
            raise ValueError(f"build_rankings: {combo_label} has a scenario twice: {sorted(names)}")
        _sets.setdefault(frozenset(names), []).append(combo_label)
    if len(_sets) > 1:
        _full = max(_sets, key=len)
        _short = {c: sorted(_full - s) for s, cs in _sets.items() if s != _full for c in cs}
        raise ValueError(f"build_rankings: combos are not ranked on the same scenario set; "
                         f"{len(_short)} combo(s) are missing scenarios, e.g. "
                         f"{dict(list(_short.items())[:3])}")

    rankings = []
    for combo_label, runs in groups.items():
        scores = [r["weighted_score"] for r in runs]
        verdicts = [r["verdict"] for r in runs]
        names = [r["scenario"] for r in runs]
        r0 = runs[0]
        # ── O-7 (Nathan, 24 Sep): avg_score is a WEIGHTED mean ──────────────
        # It was np.mean(scores).  Splitting S7 would have taken the scram
        # family from 1-of-7 (14.3 %) to 2-of-8 (25 %) of every ranking on
        # arithmetic alone.  Weights: S1-S6 = 1.0 baseline, S7a = S7b = 0.75,
        # total 7.5, scram family 20 %.  The map is SCENARIO_WEIGHTS in
        # smr_bess_sim_v13 -- imported, not redefined.
        _wtot, _unknown = scenario_weight_audit(names)
        if _unknown:
            # M-3: was a printed WARNING, and the run took the 1.0 baseline weight
            raise ValueError(f"build_rankings: scenario(s) {_unknown} are not in "
                             f"SCENARIO_WEIGHTS; add the tag before ranking")
        rankings.append({
            "combo_label": combo_label,
            "smr": r0["smr"],
            "fast": r0["fast"],
            "ess": r0["ess"],
            "avg_score": round(weighted_avg_score(names, scores), 1),
            "avg_score_basis": "weighted mean, O-7 (S1-S6=1.0, S7a=S7b=0.75)",
            "weight_total": round(_wtot, 2),
            # Not like-for-like: S7b's score is built from the adequacy term
            # set, the rest from the transient term set.  Carried so the
            # rankings table cannot imply the columns mean the same thing.
            "n_adequacy_scored": sum(
                1 for r in runs if r.get("score_basis") == "adequacy"),
            "min_score": round(np.min(scores), 1),
            "std_score": round(np.std(scores), 1),
            "n_scenarios": len(runs),
            "n_pass": sum(1 for v in verdicts if v == "PASS"),
            "n_degraded": sum(1 for v in verdicts if v == "DEGRADED"),
            "n_fail": sum(1 for v in verdicts if v == "FAIL"),
            # 2026-09-26: these averaged `r["metrics"][key]` directly and raised
            # KeyError once S7b landed.  S7b scores on the ADEQUACY term set and
            # deliberately OMITS the transient categories (decision O-3: a term
            # that does not apply is absent, not zero).  So the category average
            # is taken over the runs that actually carry the term, and
            # `n_category_scored` records how many did -- treating an absent
            # term as 0.0 would drag every category average down by 1/8 for
            # reasons that are bookkeeping, not physics.
            **_category_averages(runs),
        })

    rankings.sort(key=lambda r: r["avg_score"], reverse=True)
    for i, r in enumerate(rankings):
        r["rank"] = i + 1
    return rankings


def build_summary(all_runs):
    """Build summary list for heatmap (one entry per run)."""
    summary = []
    for rd in all_runs:
        summary.append({
            "run_id": rd["run_id"],
            "combo_label": rd["combo_label"],
            "scenario": rd["scenario"],
            "weighted_score": rd["weighted_score"],
            "verdict": rd["verdict"],
            # 2026-09-26: `.get(...)` not `[...]`.  S7b is scored on the
            # adequacy term set and omits the transient categories (O-3:
            # absent, not zero), so these are None for S7b runs and the
            # heatmap must render a gap rather than a cold-coloured cell that
            # reads as "scored badly".  `score_basis` says which term set
            # produced the score.
            "score_basis": rd.get("score_basis"),
            "cat_power": rd["metrics"].get("cat_power"),
            "cat_freq": rd["metrics"].get("cat_freq"),
            "cat_volt": rd["metrics"].get("cat_volt"),
            "cat_therm": rd["metrics"].get("cat_therm"),
            "cat_ess": rd["metrics"].get("cat_ess"),
        })
    return summary


# ═══════════════════════════════════════════════════════════════════════════════
#  HTML GENERATION
# ═══════════════════════════════════════════════════════════════════════════════

# ── F-6 / F-int (2026-09-28): the page states its OWN architecture ─────────
#  The template used to hard-code "grid-parallel", so the islanded dashboard
#  decision F-6 requires could not be rendered from it without mislabelling
#  itself.  The label now comes from the run records (`architecture`, stamped by
#  run_v13_arch.py) -- a figure whose grid mode is not in its own data cannot be
#  checked later.  The sweep of record predates the stamp and is arm A.
ARCH_TEXT = {
    "A": dict(
        short="grid-parallel", chip="grid-parallel (BTM + islanding)",
        banner=("<b>Architecture A: GRID-PARALLEL</b> — behind-the-meter with islanding "
                "capability (decision A4-a, 2026-09-03). Every result on this page is "
                "grid-parallel. Its islanded counterpart (architecture B, decision F-6) is a "
                "separate dashboard; the two are compared on the <b>seven common scenarios, "
                "weight 6.50</b> — this page's 8-scenario mean (weight 7.50) is not comparable "
                "with any architecture-B figure.<br>"
                "<b>S7b credits the grid tie</b> (decision F-11, 2026-09-28) at region "
                "<b>{TIE_REGION}</b>, c = {TIE_C} — an expected-energy credit, derived on "
                "assumed inputs (f11_tie_credit.py). The <b>transient layer never had a tie in "
                "either architecture</b> (A4-a): every ANDES trace here is an islanded transient.")),
    "B": dict(
        short="islanded", chip="permanently islanded (no tie)",
        banner=("<b>Architecture B: PERMANENTLY ISLANDED</b> — no grid tie, ever (decision F-6). "
                "The SMR is the slack bus for the whole run. <b>S2 Grid Islanding is NOT "
                "APPLICABLE</b> — absent, not zero — so the mean here is over <b>seven scenarios, "
                "weight 6.50</b>, and is comparable only with architecture A's 7-scenario mean, "
                "never its 8-scenario one. S7b gets <b>no tie credit</b> (c = 0, decision F-11).<br>"
                "<b>Scope limit — travels with every figure:</b> the ANDES transient layer never had "
                "a tie in either architecture (A4-a), so this page compares two <b>dispatch-layer</b> "
                "architectures sharing one islanded transient. Outside S7b the measured islanding "
                "penalty is grid <b>voltage support</b> (plus a trace of transformer thermal) — not "
                "frequency; in S7b it is the <b>import the tie would have supplied</b> across a "
                "24–72 h reactor outage (F-11), which is why it falls hardest on Natrium.")),
}


def generate_html(all_runs, rankings, summary, output_path):
    """Generate the self-contained dashboard HTML file."""
    # H-5 (code audit, 16 Oct 2026): a record without an architecture is refused,
    # not labelled "A"; and mixed tie regions are refused, not labelled "none".
    _missing = [r.get("run_id") for r in all_runs if not r.get("architecture")]
    if _missing:
        raise ValueError(f"{len(_missing)} record(s) carry no architecture "
                         f"(e.g. {_missing[:3]}) -- stamp the store, do not assume A")
    _archs = {r["architecture"] for r in all_runs}
    if len(_archs) != 1:
        raise ValueError(f"one dashboard, one architecture -- got {_archs}")
    _arch = _archs.pop()
    _tie = [r.get("s7b_tie_region") or (r.get("metrics") or {}).get("s7b_tie_region")
            for r in all_runs if str(r.get("scenario", "")).startswith("S7b")]
    _tie_c = [r.get("s7b_tie_credit", (r.get("metrics") or {}).get("s7b_tie_credit"))
              for r in all_runs if str(r.get("scenario", "")).startswith("S7b")]
    if len(set(_tie)) > 1 or len(set(_tie_c)) > 1:
        raise ValueError(f"mixed S7b tie regions/credits in one dashboard: "
                         f"{sorted(set(map(str, _tie)))} / {sorted(set(map(str, _tie_c)))}")
    _tie_region = (_tie[0] if _tie and _tie[0] else "none")
    _tie_cval = (f"{_tie_c[0]:.4f}" if _tie_c and _tie_c[0] is not None else "0")

    # Build data structures for JS
    runs_dict = {}
    for rd in all_runs:
        # Strip large nested dicts from metrics to save space
        m = dict(rd["metrics"])
        # Remove line_items (large, display-only)
        m.pop("line_items", None)
        m.pop("ess_peaks", None)
        m.pop("cb_events", None)
        rd_clean = dict(rd)
        rd_clean["metrics"] = m
        # v13: the full 9-bus trace stays in full/runs/*.json for analysis;
        # the page only needs frequency, the GPU bus and the worst bus.
        tr = rd.get("andes_trace")
        if tr and tr.get("t"):
            vb = tr.get("v") or {}
            cols = [vb[k] for k in sorted(vb)] or []
            vmin = [round(min(col), 4) for col in zip(*cols)] if cols else []
            rd_clean["andes_trace"] = {
                "t": tr["t"], "f": tr["f"],
                "v_gpu": vb.get("b8", []), "v_min": vmin,
                "t_event": tr.get("t_event"), "dt_native": tr.get("dt_native"),
            }
        else:
            rd_clean.pop("andes_trace", None)
        runs_dict[rd["run_id"]] = rd_clean

    # Unique combos and scenarios
    combos_seen = {}
    scenarios_list = []
    for rd in all_runs:
        cl = rd["combo_label"]
        if cl not in combos_seen:
            combos_seen[cl] = {
                "combo_label": cl,
                "smr": rd["smr"],
                "fast": rd["fast"],
                "ess": rd["ess"],
            }
        if rd["scenario"] not in scenarios_list:
            scenarios_list.append(rd["scenario"])

    combos_list = list(combos_seen.values())

    # Unique SMR/Fast/ESS for dropdowns
    smr_options = sorted(set(r["smr"] for r in all_runs))
    fast_options = sorted(set(r["fast"] for r in all_runs))
    ess_options = sorted(set(r["ess"] for r in all_runs))

    # JSON-encode data
    def jdump(obj):
        return json.dumps(obj, separators=(',', ':'), default=str)

    # ── Build HTML ────────────────────────────────────────────────────────
    html = []
    html.append("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMR / BESS AI Data Center Microgrid — {DASHBOARD_VERSION} · {ARCH_SHORT}</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #0a0e17;
    --surface: #111827;
    --surface2: #1a2236;
    --surface3: #232e47;
    --border: #263354;
    --border2: #334670;
    --text: #e4e8f1;
    --text2: #94a3c0;
    --text3: #5e6e8a;
    --accent: #6c8cff;
    --accent2: #3b5bdb;
    --good: #34d399;
    --good-bg: rgba(52,211,153,.08);
    --warn: #fbbf24;
    --warn-bg: rgba(251,191,36,.08);
    --bad: #f87171;
    --bad-bg: rgba(248,113,113,.08);
    --blue: #60a5fa;
    --purple: #a78bfa;
    --cyan: #22d3ee;
    --pink: #f472b6;
    --radius: 12px;
    --radius-sm: 8px;
    --radius-xs: 6px;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'DM Sans', sans-serif;
    color: var(--text);
    background: var(--bg);
    min-height: 100vh;
    line-height: 1.5;
  }
  .mono { font-family: 'JetBrains Mono', monospace; }
  .wrap { max-width: 1520px; margin: 0 auto; padding: 24px 20px; }

  /* Cards */
  .header, .panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    position: relative;
    overflow: hidden;
  }
  .panel::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(108,140,255,.3), transparent);
  }
  .header { padding: 24px 24px; margin-bottom: 20px; }
  .header h1 { font-size: 26px; font-weight: 700; letter-spacing: -.5px; margin-bottom: 6px; }
  .header h1 span { color: var(--accent); }
  .sub { color: var(--text2); margin-bottom: 14px; line-height: 1.5; font-size: 14px; }
  .chipbar { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
  .chip {
    font-size: 11px; font-weight: 500;
    color: var(--text3);
    padding: 5px 12px;
    border: 1px solid var(--border);
    border-radius: 99px;
    background: var(--surface2);
  }
  .grid { display: grid; gap: 16px; }
  .controls { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  .metrics-grid { grid-template-columns: repeat(5, minmax(0, 1fr)); }
  .sub-metrics-grid { grid-template-columns: repeat(6, minmax(0, 1fr)); }
  .twocol { grid-template-columns: 1.1fr 1fr; align-items: start; }
  .threecol { grid-template-columns: 1fr 1fr 1fr; align-items: start; }
  .panel { padding: 20px; }
  label {
    display: block;
    font-size: 11px; font-weight: 600;
    color: var(--text3);
    text-transform: uppercase;
    letter-spacing: .5px;
    margin-bottom: 6px;
  }
  select, button {
    width: 100%;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--surface2);
    color: var(--text);
    padding: 10px 14px;
    font-size: 13px;
    font-family: 'DM Sans', sans-serif;
    cursor: pointer;
    appearance: none;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' stroke='%235e6e8a' fill='none' stroke-width='1.5'/%3E%3C/svg%3E");
    background-repeat: no-repeat;
    background-position: right 12px center;
  }
  select:hover, button:hover { border-color: var(--accent); }
  button { transition: border-color 0.15s; background-image: none; text-align: center; }

  .metric-card {
    padding: 16px;
    border-radius: var(--radius);
    background: var(--surface2);
    border: 1px solid var(--border);
    text-align: center;
  }
  .metric-card .k {
    font-size: 11px; color: var(--text3); margin-bottom: 4px;
    text-transform: uppercase; letter-spacing: .8px;
  }
  .metric-card .v {
    font-size: 28px; font-weight: 700; line-height: 1.1;
    font-family: 'JetBrains Mono', monospace;
  }
  .metric-card .sub-v { font-size: 12px; color: var(--text2); margin-top: 4px; }
  .plot { min-height: 400px; }
  .howto summary { cursor: pointer; color: var(--text2); font-size: 13px; }
  .howto[open] summary { margin-bottom: 10px; }
  .howto-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 6px 22px; }
  .howto h4 { margin: 10px 0 4px; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--text2); }
  .howto p { margin: 0 0 6px; font-size: 12.5px; line-height: 1.55; color: var(--text2); }
  .howto b { color: var(--text); }
  .chart-note { color: var(--text3); font-size: 11px; line-height: 1.45; padding: 2px 2px 0; }
  .section-title {
    font-size: 13px; font-weight: 600;
    color: var(--text2);
    text-transform: uppercase;
    letter-spacing: .8px;
    margin-bottom: 12px;
  }
  .small { color: var(--text2); font-size: 13px; line-height: 1.45; }

  /* One-line diagram */
  .diagram-wrap {
    position: relative;
    background: rgba(6, 16, 31, 0.7);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    padding: 12px;
  }
  .diagram-wrap svg text { font-family: 'DM Sans', sans-serif; }
  /* open breaker: pulsing halo so a trip is visible, not just a colour change */
  @keyframes cbPulse {
    0%,100% { opacity: .20; stroke-width: 1; }
    50%     { opacity: .95; stroke-width: 2.6; }
  }
  @keyframes cbFlash {
    0%   { opacity: 1; stroke-width: 5; }
    100% { opacity: .25; stroke-width: 1.2; }
  }
  .cb-halo  { animation: cbPulse 1.4s ease-in-out infinite; }
  .cb-flash { animation: cbFlash .55s ease-out 3; }
  .bus-dead-label { font-size: 8px; font-weight: 700; letter-spacing: .04em; }
  .diagram-legend {
    display:flex; gap:16px; flex-wrap:wrap; justify-content:center;
    font-size:10px; color:var(--text3); padding:6px 0 2px;
  }
  .diagram-legend b { color: var(--text2); font-weight:600; }
  .time-controls {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 0 0 0;
  }
  .time-controls input[type=range] { flex: 1; }
  .time-controls button {
    width: 44px; height: 36px; font-size: 18px;
    display: flex; align-items: center; justify-content: center;
    padding: 0; border-radius: var(--radius-sm);
    background-image: none;
  }
  .time-label { font-size: 13px; color: var(--text2); min-width: 80px; text-align: right; font-family: 'JetBrains Mono', monospace; }
  .andes-badge {
    display: inline-block; padding: 4px 10px; border-radius: 99px;
    font-size: 12px; font-weight: 600; margin-left: 8px;
  }
  .andes-on { background: rgba(52,211,153,0.15); color: var(--good); border: 1px solid rgba(52,211,153,0.3); }
  .andes-off { background: rgba(248,113,113,0.15); color: var(--bad); border: 1px solid rgba(248,113,113,0.3); }

  /* Heatmap */
  .heatmap-html-wrap { overflow-x: auto; overflow-y: visible; padding: 6px 0 0 0; }
  .heatmap-grid { display: grid; gap: 4px; align-items: stretch; }
  .heatmap-corner, .heatmap-colhdr, .heatmap-rowhdr, .heatmap-cell {
    border-radius: var(--radius-xs);
    border: 1px solid var(--border);
  }
  .heatmap-corner, .heatmap-colhdr, .heatmap-rowhdr {
    background: var(--surface2); color: var(--text);
  }
  .heatmap-corner {
    display: flex; align-items: center; justify-content: center;
    min-height: 50px; padding: 8px; text-align: center;
    font-size: 11px; font-weight: 700;
  }
  .heatmap-colhdr {
    display: flex; flex-direction: column; justify-content: center; align-items: center;
    min-height: 50px; padding: 6px 8px; text-align: center; font-size: 11px; line-height: 1.2;
  }
  .heatmap-colhdr .sub-label { color: var(--text3); font-size: 10px; }
  .heatmap-rowhdr {
    display: flex; align-items: center; padding: 6px 10px;
    font-size: 11px; line-height: 1.25; white-space: normal; word-break: break-word;
  }
  .heatmap-cell {
    min-height: 40px; display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; cursor: pointer;
    font-family: 'JetBrains Mono', monospace;
    transition: transform 0.12s ease, outline-color 0.15s;
    outline: 2px solid transparent; outline-offset: 1px;
  }
  .heatmap-cell:hover { transform: translateY(-1px); outline-color: rgba(255,255,255,0.4); }
  .heatmap-cell.selected { outline-color: #fff; }
  .heatmap-legend {
    display: flex; align-items: center; gap: 10px;
    margin-top: 10px; color: var(--text3); font-size: 12px;
  }
  .heatmap-legend-bar {
    flex: 1; height: 8px; border-radius: 99px;
    background: linear-gradient(90deg, #dc2626, #f59e0b 40%, #fde68a 55%, #34d399 85%, #059669);
  }

  /* Rankings table */
  .table { width: 100%; border-collapse: collapse; font-size: 12px; }
  .table th, .table td { border-bottom: 1px solid var(--border); padding: 8px 6px; text-align: left; }
  .table th { color: var(--text3); font-weight: 600; cursor: pointer; user-select: none; text-transform: uppercase; font-size: 10px; letter-spacing: .5px; }
  .table th:hover { color: var(--text); }
  .table tr:hover { background: rgba(108,140,255,0.05); }

  .good { color: var(--good); }
  .warn { color: var(--warn); }
  .bad { color: var(--bad); }
  .button-row { display: flex; gap: 10px; }
  .button-row button { flex: 1; }
  .heatmap-metric-select {
    display: inline-block; margin-left: 12px;
    background: var(--surface2); border: 1px solid var(--border); border-radius: var(--radius-sm);
    color: var(--text); padding: 4px 8px; font-size: 12px;
    font-family: 'DM Sans', sans-serif;
  }

  /* Score breakdown bar */
  .score-bar-row { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
  .score-bar-label { width: 60px; font-size: 12px; color: var(--text2); text-align: right; }
  .score-bar-track {
    flex: 1; height: 20px; background: var(--surface3); border-radius: 4px;
    overflow: hidden; position: relative;
  }
  .score-bar-fill { height: 100%; border-radius: 4px; transition: width 0.3s ease; }
  .score-bar-value { width: 50px; font-size: 12px; text-align: left; font-family: 'JetBrains Mono', monospace; }

  @media (max-width: 1200px) {
    .metrics-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .sub-metrics-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .twocol, .threecol { grid-template-columns: 1fr; }
  }
  @media (max-width: 820px) {
    .controls { grid-template-columns: 1fr 1fr; }
    .metrics-grid { grid-template-columns: 1fr 1fr; }
  }
</style>
</head>
<body>
<div class="wrap">

<!-- ═══ HEADER ═══ -->
<div class="header">
  <h1>SMR / BESS Microgrid Dashboard <span>{DASHBOARD_VERSION}</span> <span style="font-size:0.62em;letter-spacing:.06em;opacity:.85">{ARCH_SHORT_UC}</span></h1>
  <div class="sub">
    9-bus AI data center microgrid — 3 SMRs × 3 fast ESS × 9 slow ESS × {N_SCEN} scenarios = {N_RUNS} runs<br>
    {DASHBOARD_VERSION}: 9 commercial battery fleets (manufacturer specs) | ramp-limited dispatch | battery wear scored in equivalent full cycles (EFC)<br>
    {ARCH_BANNER}<br>
    <b style="color:#ffb454">S7a and S7b scores are NOT comparable to each other.</b>
    S7a is scored on the transient term set; <b>S7b is scored on adequacy terms only</b>
    (unserved energy, required import, endurance) because a 24&ndash;72 h outage has no
    meaningful frequency nadir. Terms that do not apply are <b>absent, not zero</b>, so
    when S7b is selected the cards show <b>its own three adequacy terms</b> (energy served /40,
    required import /30, endurance /30) and the <b>all-modules-lost case</b> beside the design-basis
    score (A-W5-f). Its per-scenario mean cannot be read against S7a's. Compare each scenario across <i>combos</i>, never S7a against S7b.
  </div>
  <div class="chipbar">
    <span class="chip">pandapower AC power flow, 1-minute steps</span>
    <span class="chip">ANDES GENROU + TGOV1N transient window at each scenario's fastest event</span>
    <span class="chip">480 VAC GPU bus</span>
    <span class="chip">cooling lag: 40 % in τ = 40 s, 60 % in τ = 190 s</span>
    <span class="chip">16 scored terms / 5 categories / 100 points</span>
    <span class="chip">{ARCH_CHIP}</span>
    <span class="chip">{DASHBOARD_VERSION} — Senior Design</span>
  </div>
</div>

<!-- ═══ HOW TO READ (presentation audit, 23 Oct 2026) ═══ -->
<details class="panel howto" style="margin-bottom:16px;">
  <summary><b>How to read this page</b> &mdash; what a run is, how it is scored, units, sign conventions and abbreviations</summary>
  <div class="howto-grid">
    <div>
      <h4>What you are looking at</h4>
      <p>A <b>configuration</b> is one reactor + one fast storage layer + one slow storage fleet (or a grid-forming inverter, combinations 82&ndash;93). A <b>run</b> is one configuration through one scenario. Choose with the four drop-downs, or click any heatmap cell. Each run is a minute-by-minute power flow (pandapower) plus a sub-second dynamic simulation (ANDES) of the scenario&rsquo;s fastest event.</p>
      <h4>Score (points)</h4>
      <p>Every run is scored out of <b>100 points</b>: Power 25 &middot; Frequency 25 &middot; Voltage 20 &middot; Thermal 15 &middot; Storage (ESS) 15. <b>PASS</b> &ge; 75 &middot; <b>DEGRADED</b> 45&ndash;74.9 &middot; <b>FAIL</b> &lt; 45. A protection operation (under-frequency shedding or a GPU undervoltage trip) costs 30 points; an island that collapses scores 0. A configuration&rsquo;s <b>Avg</b> is the weighted mean over its scenarios (S1&ndash;S6 weigh 1.0, S7a and S7b 0.75). S7b is scored on adequacy only: energy served /40, grid import needed /30, endurance /30.</p>
      <h4>Scenarios</h4>
      <p><b>S1</b> AI training surge (+75&nbsp;MW in 2&nbsp;s, then &plusmn;22.5&nbsp;MW at 0.2&nbsp;Hz) &middot; <b>S2</b> grid islanding (tie opens) &middot; <b>S3</b> cooling failure (one hall throttles 12.5&nbsp;MW) &middot; <b>S4</b> black start (+100&nbsp;MW power-on surge) &middot; <b>S5</b> 24&nbsp;h inference day (&plusmn;9&nbsp;MW every 4&nbsp;s) &middot; <b>S6</b> training &rarr; inference (&minus;154&nbsp;MW in 4&nbsp;s) &middot; <b>S7a</b> reactor scram, prompt restart &middot; <b>S7b</b> reactor scram, 24&ndash;72&nbsp;h outage.</p>
    </div>
    <div>
      <h4>Units</h4>
      <p><b>MW</b> power &middot; <b>MWh</b> energy &middot; <b>MWe</b> reactor electrical output &middot; <b>Hz</b> frequency (nominal 60) &middot; <b>mHz</b> thousandths of a hertz &middot; <b>Hz/s</b> rate of change of frequency &middot; <b>Hz&middot;min</b> accumulated frequency error over the run &middot; <b>pu</b> per unit: voltage as a fraction of nominal (1.00&nbsp;pu = 34.5&nbsp;kV on the campus bus, 480&nbsp;V on the GPU bus) &middot; <b>% loading</b> transformer or line current as a % of its rating &middot; <b>SOC</b> battery state of charge, % of its energy &middot; <b>EFC</b> equivalent full cycles = energy discharged &divide; battery capacity &middot; <b>min</b> the dispatch time axis (1-minute steps; &ldquo;MW/step&rdquo; = MW per minute) &middot; <b>s</b> the transient chart&rsquo;s time axis &middot; <b>cycle</b> 1/60&nbsp;s = 16.7&nbsp;ms.</p>
      <h4>Sign convention</h4>
      <p>Storage MW: <b>+ = discharging</b> (supplying the campus), <b>&minus; = charging</b>. Unmet = load the plant could not serve.</p>
      <h4>Lines on the frequency chart</h4>
      <p>59.5&nbsp;Hz NERC alert (a warning, not a trip) &middot; 59.3&nbsp;Hz UFLS stage 1 (sheds 10&nbsp;% of load after 6 cycles) &middot; 58.5&nbsp;Hz UFLS stage 2 (sheds 15&nbsp;%) &middot; 57.0&nbsp;Hz generator under-frequency trip. GPU undervoltage trip: below 0.70&nbsp;pu for 0.5&nbsp;s.</p>
    </div>
    <div>
      <h4>Abbreviations</h4>
      <p><b>SMR</b> small modular reactor &middot; <b>ESS / BESS</b> (battery) energy storage system &middot; <b>fast layer</b> supercapacitor (24&nbsp;MW), flywheel (42.5&nbsp;MW) or both (66.5&nbsp;MW): catches the first seconds &middot; <b>slow ESS</b> the battery fleet on the 34.5&nbsp;kV bus &middot; <b>grid-forming</b> an inverter that sets voltage and frequency itself, like a generator &middot; <b>G2 min</b> the smallest grid-forming inverter that passes the reactor-trip test at this campus size (battery = 2&nbsp;h &times; its rating) &middot; <b>UFLS</b> under-frequency load shedding &middot; <b>ROCOF</b> rate of change of frequency &middot; <b>CB</b> circuit breaker &middot; <b>BOP</b> balance of plant &middot; <b>BTM</b> behind the meter &middot; <b>ANDES</b> the dynamic simulator.</p>
      <h4>Decision codes in the banners</h4>
      <p><b>A4-a</b> the sub-second simulation is islanded in both architectures &middot; <b>D-5</b> the grid tie imports only, never exports &middot; <b>F-6</b> architecture B, permanently islanded &middot; <b>F-11</b> the grid-tie availability credit c used in S7b &middot; <b>A-W5-f</b> three of NuScale&rsquo;s four modules keep running through a trip &middot; <b>O-3</b> S7b scored on adequacy &middot; <b>O-7</b> the scenario weights &middot; <b>G2 / G5</b> Track&nbsp;G&rsquo;s inverter sizing and full sweep. Every code is defined on the project map&rsquo;s <i>Start here</i> tab.</p>
    </div>
  </div>
</details>

<!-- ═══ CONTROLS ═══ -->
<div class="grid controls" style="margin-bottom:16px;">
  <div class="panel">
    <label>SMR reactor (MWe)</label>
    <select id="smrSelect"></select>
  </div>
  <div class="panel">
    <label>Fast storage layer (480 VAC GPU bus)</label>
    <select id="fastSelect"></select>
  </div>
  <div class="panel">
    <label>Slow storage fleet (34.5 kV), MW / MWh</label>
    <select id="essSelect"></select>
  </div>
  <div class="panel">
    <label>Scenario</label>
    <select id="scenarioSelect"></select>
  </div>
</div>

<!-- ═══ SCORE + VERDICT ROW ═══ -->
<div class="grid metrics-grid" style="margin-bottom:16px;" id="categoryCards"></div>

<!-- ═══ ONE-LINE DIAGRAM + SCORE BREAKDOWN ═══ -->
<div class="grid twocol" style="margin-bottom:16px;">
  <div class="panel diagram-wrap">
    <div class="section-title">Live one-line diagram
      <span id="andesBadge" class="andes-badge andes-off">ANDES: —</span>
    </div>
    <div id="diagramSvg"></div>
    <div class="diagram-legend">
      <span><b style="color:#6b7f9e">CB</b> closed</span>
      <span><b style="color:#ff6b6b">CB</b> open / tripped (pulsing, slashed)</span>
      <span><b style="color:#ff6b6b">DE-ENERGIZED</b> no path to a live source</span>
      <span>Loads in MW; storage MW <b>+</b> discharging, <b>&minus;</b> charging; b1&hellip;b9 = bus numbers; T1&hellip;T7 = transformers</span>
    </div>
    <div class="time-controls">
      <button id="playBtn" title="Play/Pause">▶</button>
      <input type="range" id="timeSlider" min="0" max="100" value="0">
      <span class="time-label" id="timeLabel">0.0 min</span>
      <span class="small" style="color:var(--text3)">dispatch time, 1-minute steps</span>
    </div>
  </div>
  <div class="panel">
    <div class="section-title">Score breakdown</div>
    <div id="scoreBreakdown"></div>
    <div style="margin-top:16px;">
      <div class="section-title" style="font-size:14px;">Detail</div>
      <div id="selectedText" class="small"></div>
      <table class="table" style="margin-top:8px;"><tbody id="detailTable"></tbody></table>
    </div>
  </div>
</div>

<!-- ═══ v10 SUB-METRICS ═══ -->
<div class="grid sub-metrics-grid" style="margin-bottom:16px;" id="subMetricCards"></div>

<!-- ═══ TIME SERIES PLOTS ═══ -->
<div class="grid twocol" style="margin-bottom:16px;">
  <div class="panel plot" id="powerPlot"></div>
  <div class="panel plot" id="breakdownPlot"></div>
</div>
<div class="grid twocol" style="margin-bottom:16px;">
  <div class="panel plot" id="freqPlot"></div>
  <div class="panel plot" id="qualityPlot"></div>
</div>
<div class="grid twocol" style="margin-bottom:16px;">
  <div class="panel plot" id="socPlot"></div>
  <div class="panel plot" id="transientPanel">
    <div id="transientPlot" style="height:340px;"></div>
    <div class="small" id="transientNote"
         style="color:var(--text3);font-size:11px;line-height:1.45;padding:2px 2px 0;">
      Depth is exact (peak-preserving decimation); duration resolves only to ~0.2 s.
    </div>
  </div>
</div>

<!-- ═══ HEATMAP ═══ -->
<div class="panel" style="margin-bottom:16px;">
  <div class="section-title">
    Score heatmap
    <select class="heatmap-metric-select" id="heatmapMetric">
      <option value="weighted_score">Overall score (points of 100)</option>
      <option value="cat_power">Power adequacy (points of 25)</option>
      <option value="cat_freq">Frequency stability (points of 25)</option>
      <option value="cat_volt">Voltage quality (points of 20)</option>
      <option value="cat_therm">Thermal compliance (points of 15)</option>
      <option value="cat_ess">Storage endurance (points of 15)</option>
    </select>
  </div>
  <div id="heatmapPlot"></div>
</div>

<!-- ═══ RANKINGS ═══ -->
<div class="panel" style="margin-bottom:16px;">
  <div class="section-title">Rankings — all <span id="rankCount">—</span> combos</div>
  <div id="rankingTable"></div>
</div>

<!-- ═══ EXPORT ═══ -->
<div class="grid" style="grid-template-columns: repeat(3, 1fr); margin-bottom:16px;">
  <div class="panel" style="text-align:center;">
    <button id="downloadRunCsv">Download current run CSV</button>
  </div>
  <div class="panel" style="text-align:center;">
    <button id="downloadAllCsv">Download all results CSV</button>
  </div>
  <div class="panel" style="text-align:center;">
    <button id="downloadRankCsv">Download rankings CSV</button>
  </div>
</div>

<div class="small" style="text-align:center; padding:20px 0; color: var(--text3);">
  SMR/BESS Microgrid Simulation {DASHBOARD_VERSION} — <b>{ARCH_SHORT} architecture</b> — Senior Design Project<br>
  ANDES transient window at each scenario's fastest event | pandapower AC power flow every minute | 16 scored terms, 100 points<br>
  <span style="font-family:'JetBrains Mono',monospace;font-size:11px;color:var(--text3);">
    manufacturer storage specs | ramp-limited dispatch | battery wear in equivalent full cycles (EFC)
  </span>
</div>

</div><!-- .wrap -->
""")

    # ── Plotly CDN ────────────────────────────────────────────────────────
    html.append('<script src="https://cdn.jsdelivr.net/npm/plotly.js@2.35.2/dist/plotly.min.js"></script>\n')

    # ── Inline data ──────────────────────────────────────────────────────
    html.append("<script>\n")
    html.append(f"const runs = {jdump(runs_dict)};\n")
    html.append(f"const combos = {jdump(combos_list)};\n")
    html.append(f"const scenarios = {jdump(scenarios_list)};\n")
    html.append(f"const rankings = {jdump(rankings)};\n")
    html.append(f"const summary = {jdump(summary)};\n")
    html.append(f"const smrOptions = {jdump(smr_options)};\n")
    html.append(f"const fastOptions = {jdump(fast_options)};\n")
    html.append(f"const essOptions = {jdump(ess_options)};\n")

    # ── JavaScript application ───────────────────────────────────────────
    html.append(r"""
const smrSelect = document.getElementById('smrSelect');
const fastSelect = document.getElementById('fastSelect');
const essSelect = document.getElementById('essSelect');
const scenarioSelect = document.getElementById('scenarioSelect');
const timeSlider = document.getElementById('timeSlider');
const timeLabel = document.getElementById('timeLabel');
const playBtn = document.getElementById('playBtn');

smrOptions.forEach(s => smrSelect.add(new Option(s, s)));
fastOptions.forEach(s => fastSelect.add(new Option(s, s)));
essOptions.forEach(s => essSelect.add(new Option(s, s)));
scenarios.forEach(s => scenarioSelect.add(new Option(s, s)));

function getRunId() {
  const combo = combos.find(c => c.smr === smrSelect.value && c.fast === fastSelect.value && c.ess === essSelect.value);
  if (!combo) return null;
  return `${combo.combo_label}__${scenarioSelect.value}`.replace(/[^a-zA-Z0-9|: _+\-\/]/g, '');
}

function findRun() {
  const key = combos.find(c => c.smr === smrSelect.value && c.fast === fastSelect.value && c.ess === essSelect.value);
  if (!key) return null;
  const rid = Object.keys(runs).find(k => {
    const r = runs[k];
    return r.smr === smrSelect.value && r.fast === fastSelect.value &&
           r.ess === essSelect.value && r.scenario === scenarioSelect.value;
  });
  return rid ? runs[rid] : null;
}

function fmt(v, d) {
  if (v === null || v === undefined) return '—';
  return Number(v).toFixed(d);
}

function setFromRun(run) {
  smrSelect.value = run.smr;
  fastSelect.value = run.fast;
  essSelect.value = run.ess;
  scenarioSelect.value = run.scenario;
}

function verdictColor(v) {
  return v === 'PASS' ? 'var(--good)' : v === 'DEGRADED' ? 'var(--warn)' : 'var(--bad)';
}

function scoreColor(score) {
  if (score === null || score === undefined || isNaN(score)) return '#555';
  const s = Math.max(0, Math.min(100, score));
  if (s <= 50) {
    const t = s / 50;
    return `rgb(${Math.round(204 + (255-204)*t)}, ${Math.round(31 + (255-31)*t)}, ${Math.round(31 + (153-31)*t)})`;
  }
  const t = (s - 50) / 50;
  return `rgb(${Math.round(255 - (255-31)*t)}, ${Math.round(255 - (255-157)*t)}, ${Math.round(153 - (153-85)*t)})`;
}

function scoreTextColor(score) {
  if (score === null || score === undefined || isNaN(score)) return '#eee';
  return (score >= 38 && score <= 82) ? '#08111f' : '#edf2ff';
}

// ═══ CATEGORY CARDS ═══
function renderCategoryCards(run) {
  const m = run.metrics;
  const cats = [
    { label: 'Overall, points of 100', value: m.weighted_score, max: 100, color: verdictColor(m.verdict), sub: `${m.verdict} · PASS ≥ 75, DEGRADED ≥ 45` },
    { label: 'Power, points', value: m.cat_power, max: 25, color: '#62a0ff', sub: `${fmt(m.cat_power,1)} of 25 · load served` },
    { label: 'Frequency, points', value: m.cat_freq, max: 25, color: '#62a0ff', sub: `${fmt(m.cat_freq,1)} of 25 · nadir, ROCOF, recovery` },
    { label: 'Voltage, points', value: m.cat_volt, max: 20, color: '#62a0ff', sub: `${fmt(m.cat_volt,1)} of 20 · bus voltages, pu` },
    { label: 'Thermal, points', value: m.cat_therm, max: 15, color: '#62a0ff', sub: `${fmt(m.cat_therm,1)} of 15 · transformer loading` },
  ];
  // Note: ESS removed from top row to keep 5 cards; shown in sub-metrics
  document.getElementById('categoryCards').innerHTML = cats.map(c => `
    <div class="metric-card">
      <div class="k">${c.label}</div>
      <div class="v" style="color:${c.color}">${fmt(c.value, 1)}</div>
      <div class="sub-v">${c.sub}</div>
    </div>
  `).join('');
}

// ═══ SUB-METRIC CARDS ═══
function renderSubMetrics(run) {
  const m = run.metrics;
  const items = [
    { k: 'Ramp tracking, points', v: `${fmt(m.pa_ramp,1)} / 6`, sub: `average gap between load and generation change: ${fmt(m.ramp_err_avg_mw,1)} MW per minute (0 = full marks, 20 = none)` },
    { k: 'Frequency deviation, points', v: `${fmt(m.fs_devi,1)} / 4`, sub: `accumulated |f − 60 Hz| over the run: ${fmt(m.f_dev_integral,1)} Hz·min (0 = full marks, 50 = none)` },
    { k: 'Settling time, points', v: `${fmt(m.fs_settle,1)} / 4`, sub: `${fmt(m.settle_min,1)} min to stay within ±0.05 Hz after the worst excursion (10 min = none)` },
    { k: 'Voltage band, points', v: `${fmt(m.vq_band,1)} / 4`, sub: `highest minus lowest bus voltage: ${fmt(m.v_band_pu,4)} pu (0.08 pu = none)` },
    { k: 'Thermal headroom, points', v: `${fmt(m.tc_margin,1)} / 5`, sub: `average headroom below transformer/line rating: ${fmt(m.avg_therm_margin,1)} %` },
    { k: 'Battery wear, points', v: `${fmt(m.ee_cycle,1)} / 6`, sub: (m.efc_per_scenario != null ? `${fmt(m.efc_per_scenario,3)} equivalent full cycles in this run (1.0 = none) · ` : '') + `largest SOC swing ${fmt((m.cycling_depth||0)*100,1)} %` },
  ];
  document.getElementById('subMetricCards').innerHTML = items.map(i => `
    <div class="metric-card">
      <div class="k">${i.k}</div>
      <div class="v">${i.v}</div>
      <div class="sub-v">${i.sub}</div>
    </div>
  `).join('');
}

// ═══ SCORE BREAKDOWN BARS ═══
function renderScoreBreakdown(run) {
  const m = run.metrics;
  const cats = [
    { label: 'Power', earned: m.cat_power, max: 25, color: '#62a0ff' },
    { label: 'Freq', earned: m.cat_freq, max: 25, color: '#3ddc97' },
    { label: 'Voltage', earned: m.cat_volt, max: 20, color: '#f5b74f' },
    { label: 'Thermal', earned: m.cat_therm, max: 15, color: '#ff6b6b' },
    { label: 'ESS', earned: m.cat_ess, max: 15, color: '#c084fc' },
  ];
  document.getElementById('scoreBreakdown').innerHTML = cats.map(c => {
    const pct = (c.earned / c.max * 100).toFixed(0);
    return `<div class="score-bar-row">
      <span class="score-bar-label">${c.label}</span>
      <div class="score-bar-track">
        <div class="score-bar-fill" style="width:${pct}%; background:${c.color};"></div>
      </div>
      <span class="score-bar-value">${fmt(c.earned,1)}/${c.max}</span>
    </div>`;
  }).join('') + `<div class="score-bar-row" style="margin-top:6px;">
    <span class="score-bar-label" style="font-weight:700;">Total</span>
    <div class="score-bar-track">
      <div class="score-bar-fill" style="width:${m.weighted_score}%; background:${verdictColor(m.verdict)};"></div>
    </div>
    <span class="score-bar-value" style="font-weight:700;">${fmt(m.weighted_score,1)}/100</span>
  </div>`;
}

// ═══ DETAIL TEXT ═══
// Presentation audit (23 Oct 2026): plain-language scenario lines with units.
const SCEN_DESC = {
  S1: 'GPU load 80 → 200 MW training ramp from t = 30 min | fast event: +75 MW in 2 s, then ±22.5 MW at 0.2 Hz | cooling follows on two lags (40 % in 40 s, 60 % in 190 s) | 180 min',
  S2: 'The utility tie opens at t = 20 min while GPU inference load swings ±30 % | the campus rides through on its own plant | 120 min (grid-parallel only)',
  S3: 'One hall’s coolant loop trips (−1.75 MW of pumps and fans); 19 s later its GPUs throttle to idle (−12.5 MW over 5 s) | GPU load ~140 MW | 90 min',
  S4: 'Staged restart after an outage: plant loads, network, GPU boot | fast event: +100 MW power-on surge at 15 min, decaying with a 30 s time constant | 180 min',
  S5: '24-hour inference day, GPU 100–140 MW with three training bursts | fast event: ±9 MW every 4 s | 1,440 min',
  S6: 'Training at 200 MW ends at t = 50 min | fast event: −154 MW in about 4 s, the largest step in the set (over-frequency side) | 180 min',
};
function renderDetailText(run) {
  const events = (run.events || []).length ? run.events.join(', ') : 'No events';
  const m = run.metrics;
  document.getElementById('selectedText').innerHTML = `
    <strong>${run.title}</strong><br>${run.combo_label}<br><br>${SCEN_DESC[(run.scenario || '').split(':')[0]] || run.desc}<br><br>
    <strong>Events:</strong> ${events}
  `;
  const bankRows = Object.entries(run.final_soc_banks || {}).map(([k,v]) =>
    `<tr><td>${k}</td><td>${fmt(v*100,1)} %</td></tr>`).join('') || '<tr><td colspan="2">—</td></tr>';
  document.getElementById('detailTable').innerHTML = `
    <tr><th>Measured quantity</th><th>Value</th></tr>
    <tr><td>Peak ROCOF (rate of change of frequency)</td><td>${fmt(m.peak_rocof_hz_s,4)} Hz/s</td></tr>
    <tr><td>Frequency min / max</td><td>${fmt(m.f_min_hz,3)} / ${fmt(m.f_max_hz,3)} Hz</td></tr>
    <tr><td>Average unmet load</td><td>${fmt(m.avg_unmet_pct,3)} % of load</td></tr>
    <tr><td>Time with unmet load &gt; 1 %</td><td>${m.unmet_minutes} min</td></tr>
    <tr><td>Lowest AC bus voltage</td><td>${fmt(m.v_min_pu,4)} pu</td></tr>
    <tr><td>Lowest GPU bus voltage</td><td>${fmt(m.v_gpu_min_pu,4)} pu (${fmt(m.v_gpu_min_pu*480,0)} V on 480 VAC)</td></tr>
    ${protectionRow(run)}
    <tr><td>Peak transformer / line loading</td><td>${fmt(m.peak_loading_pct,1)} % of rating</td></tr>
    <tr><td>Fast event simulated in ANDES</td><td>${m.andes_validated ? 'Yes' : 'No'}</td></tr>
    <tr><th colspan="2">Battery state of charge at the end (% of energy)</th></tr>
    ${bankRows}
  `;
}

// L-13 (code audit, 16 Oct 2026): S7b carries the relay operations of the shared
// S7 transient but is scored on adequacy, with no CB penalty (O-3), so a
// tripped breaker can sit beside a PASS.  Say so instead of leaving it to look
// like a contradiction.
function protectionRow(run) {
  if (!run.cb_tripped) return '<tr><td>Protection</td><td>No trip</td></tr>';
  const at = (run.cb_trip_min != null) ? ` at t = ${fmt(run.cb_trip_min,1)} min` : '';
  if (run.metrics && run.metrics.score_basis === 'adequacy')
    return `<tr><td>Protection</td><td>Relay trip${at} in the shared S7 transient: `
         + `<b>not scored</b> for S7b (S7b is scored on energy adequacy, so no breaker penalty; decision O-3)</td></tr>`;
  return `<tr><td>Protection</td><td>Breaker trip${at}: 30-point protection penalty applied</td></tr>`;
}

// ═══ ANDES BADGE ═══
function renderAndesBadge(run) {
  const m = run.metrics;
  const badge = document.getElementById('andesBadge');
  if (m.andes_validated) {
    badge.className = 'andes-badge andes-on';
    badge.textContent = 'ANDES: validated';
  } else {
    badge.className = 'andes-badge andes-off';
    badge.textContent = 'ANDES: droop fallback';
  }
}

// ═══ ONE-LINE DIAGRAM (SVG) ═══
function buildDiagramSvg() {
  return `<svg width="100%" viewBox="0 0 680 520" style="display:block;">
  <defs>
    <marker id="darr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <!-- b3 Grid Tie -->
  <rect id="d-b3" x="30" y="30" width="115" height="48" rx="6" fill="#16243d" stroke="#26385b" stroke-width="0.5"/>
  <text x="88" y="48" text-anchor="middle" fill="#a9b7d0" font-size="11" font-weight="600">b3 Grid tie</text>
  <text x="88" y="64" text-anchor="middle" fill="#6b7f9e" font-size="10">138 kV</text>

  <!-- b1 SMR Gen -->
  <rect id="d-b1" x="530" y="30" width="115" height="48" rx="6" fill="#3a1520" stroke="#ff4488" stroke-width="0.5"/>
  <text x="588" y="48" text-anchor="middle" fill="#ff8ab0" font-size="11" font-weight="600">b1 SMR gen</text>
  <text id="d-b1-v" x="588" y="64" text-anchor="middle" fill="#cc6688" font-size="10">13.8 kV</text>

  <!-- Grid tie line to b2 -->
  <line x1="88" y1="78" x2="88" y2="130" stroke="#6b7f9e" stroke-width="1"/>
  <line id="d-line-grid" x1="88" y1="130" x2="218" y2="130" stroke="#6b7f9e" stroke-width="1"/>
  <!-- CB_GRID -->
  <rect id="d-CB_GRID" x="78" y="98" width="20" height="14" rx="3" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_GRID-t" x="88" y="108" text-anchor="middle" fill="#6b7f9e" font-size="8" font-weight="600">CB</text>

  <!-- SMR line to b2 via T1 -->
  <line id="d-line-T1" x1="588" y1="78" x2="588" y2="130" stroke="#6b7f9e" stroke-width="1"/>
  <line id="d-line-T1b" x1="588" y1="130" x2="398" y2="130" stroke="#6b7f9e" stroke-width="1"/>
  <circle cx="480" cy="130" r="6" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <circle cx="468" cy="130" r="6" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <text x="474" y="122" text-anchor="middle" fill="#6b7f9e" font-size="9">T1</text>
  <!-- CB_T1 -->
  <rect id="d-CB_T1" x="578" y="84" width="20" height="12" rx="2" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_T1-t" x="588" y="93" text-anchor="middle" fill="#6b7f9e" font-size="7">CB</text>

  <!-- b2 Main Substation -->
  <rect id="d-b2" x="218" y="108" width="180" height="48" rx="6" fill="#1a1a3a" stroke="#7f77dd" stroke-width="0.5"/>
  <text x="308" y="126" text-anchor="middle" fill="#afa9ec" font-size="11" font-weight="600">b2 Main substation</text>
  <text x="308" y="142" text-anchor="middle" fill="#8882bb" font-size="10">138 kV</text>

  <!-- T2 b2 to b4 -->
  <line id="d-line-T2" x1="308" y1="156" x2="308" y2="212" stroke="#6b7f9e" stroke-width="1"/>
  <circle cx="308" cy="182" r="6" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <circle cx="308" cy="194" r="6" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <text x="320" y="190" fill="#6b7f9e" font-size="9">T2</text>
  <!-- CB_T2 -->
  <rect id="d-CB_T2" x="298" y="162" width="20" height="12" rx="2" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_T2-t" x="308" y="171" text-anchor="middle" fill="#6b7f9e" font-size="7">CB</text>

  <!-- b4 Data Centre MV -->
  <rect id="d-b4" x="198" y="212" width="220" height="48" rx="6" fill="#0c2240" stroke="#378add" stroke-width="0.5"/>
  <text x="308" y="230" text-anchor="middle" fill="#85b7eb" font-size="11" font-weight="600">b4 Data centre MV</text>
  <!-- 2026-09-28 (F-int): b4/b5 read 13.8 kV here since v9; the model moved the campus MV to 34.5 kV under A2.1-a and this one-line never followed. Tenth instance of one decision landing in one layer only. -->
  <text id="d-b4-v" x="308" y="246" text-anchor="middle" fill="#5590cc" font-size="10">34.5 kV</text>

  <!-- Horizontal bus bar from b4 -->
  <line x1="80" y1="236" x2="196" y2="236" stroke="#3a5a8a" stroke-width="1"/>
  <line x1="420" y1="236" x2="640" y2="236" stroke="#3a5a8a" stroke-width="1"/>

  <!-- b5 ESS Bus -->
  <line id="d-line-T3" x1="60" y1="236" x2="60" y2="330" stroke="#6b7f9e" stroke-width="1"/>
  <line x1="80" y1="236" x2="60" y2="236" stroke="#6b7f9e" stroke-width="0.8"/>
  <circle cx="60" cy="294" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <circle cx="60" cy="304" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <text x="72" y="300" fill="#6b7f9e" font-size="9">T3</text>
  <!-- CB_T3 -->
  <rect id="d-CB_T3" x="50" y="270" width="20" height="12" rx="2" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_T3-t" x="60" y="279" text-anchor="middle" fill="#6b7f9e" font-size="7">CB</text>
  <rect id="d-b5" x="14" y="330" width="92" height="60" rx="6" fill="#08321e" stroke="#1d9e75" stroke-width="0.5"/>
  <text x="60" y="348" text-anchor="middle" fill="#5dcaa5" font-size="11" font-weight="600">b5 ESS</text>
  <text x="60" y="362" text-anchor="middle" fill="#3a7a5a" font-size="10">34.5 kV</text>
  <text id="d-b5-mw" x="60" y="378" text-anchor="middle" fill="#5dcaa5" font-size="9">0 MW</text>

  <!-- b6 Cooling -->
  <line id="d-line-T4" x1="170" y1="236" x2="170" y2="330" stroke="#6b7f9e" stroke-width="1"/>
  <circle cx="170" cy="294" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <circle cx="170" cy="304" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <text x="182" y="300" fill="#6b7f9e" font-size="9">T4</text>
  <!-- CB_T4 -->
  <rect id="d-CB_T4" x="160" y="270" width="20" height="12" rx="2" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_T4-t" x="170" y="279" text-anchor="middle" fill="#6b7f9e" font-size="7">CB</text>
  <rect id="d-b6" x="124" y="330" width="92" height="60" rx="6" fill="#0c2240" stroke="#378add" stroke-width="0.5"/>
  <text x="170" y="348" text-anchor="middle" fill="#85b7eb" font-size="11" font-weight="600">b6 Cooling</text>
  <text x="170" y="362" text-anchor="middle" fill="#5590cc" font-size="10">4.16 kV</text>
  <text id="d-b6-mw" x="170" y="378" text-anchor="middle" fill="#85b7eb" font-size="9">0 MW</text>

  <!-- b8 GPU (center, emphasized) -->
  <line id="d-line-T6" x1="308" y1="260" x2="308" y2="330" stroke="#ba7517" stroke-width="1.5"/>
  <circle cx="308" cy="294" r="5" fill="none" stroke="#ba7517" stroke-width="0.5"/>
  <circle cx="308" cy="304" r="5" fill="none" stroke="#ba7517" stroke-width="0.5"/>
  <text x="320" y="300" fill="#ba7517" font-size="9">T6</text>
  <!-- CB_T6 -->
  <rect id="d-CB_T6" x="298" y="268" width="20" height="12" rx="2" fill="#16243d" stroke="#ba7517" stroke-width="0.5"/>
  <text id="d-CB_T6-t" x="308" y="277" text-anchor="middle" fill="#ba7517" font-size="7">CB</text>
  <rect id="d-b8" x="256" y="330" width="104" height="60" rx="6" fill="#3a2800" stroke="#ef9f27" stroke-width="0.5"/>
  <text x="308" y="348" text-anchor="middle" fill="#fac775" font-size="11" font-weight="600">b8 GPU</text>
  <text x="308" y="362" text-anchor="middle" fill="#ba7517" font-size="10">480 VAC</text>
  <text id="d-b8-mw" x="308" y="378" text-anchor="middle" fill="#fac775" font-size="9">0 MW</text>

  <!-- b7 IT/Network -->
  <line id="d-line-T5" x1="450" y1="236" x2="450" y2="330" stroke="#6b7f9e" stroke-width="1"/>
  <circle cx="450" cy="294" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <circle cx="450" cy="304" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <text x="462" y="300" fill="#6b7f9e" font-size="9">T5</text>
  <!-- CB_T5 -->
  <rect id="d-CB_T5" x="440" y="270" width="20" height="12" rx="2" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_T5-t" x="450" y="279" text-anchor="middle" fill="#6b7f9e" font-size="7">CB</text>
  <rect id="d-b7" x="404" y="330" width="92" height="60" rx="6" fill="#0a2810" stroke="#639922" stroke-width="0.5"/>
  <text x="450" y="348" text-anchor="middle" fill="#97c459" font-size="11" font-weight="600">b7 Network</text>
  <text x="450" y="362" text-anchor="middle" fill="#4a7a22" font-size="10">480 VAC</text>
  <text id="d-b7-mw" x="450" y="378" text-anchor="middle" fill="#97c459" font-size="9">0 MW</text>

  <!-- b9 BOP -->
  <line id="d-line-T7" x1="580" y1="236" x2="580" y2="330" stroke="#6b7f9e" stroke-width="1"/>
  <circle cx="580" cy="294" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <circle cx="580" cy="304" r="5" fill="none" stroke="#6b7f9e" stroke-width="0.5"/>
  <text x="592" y="300" fill="#6b7f9e" font-size="9">T7</text>
  <!-- CB_T7 -->
  <rect id="d-CB_T7" x="570" y="270" width="20" height="12" rx="2" fill="#16243d" stroke="#6b7f9e" stroke-width="0.5"/>
  <text id="d-CB_T7-t" x="580" y="279" text-anchor="middle" fill="#6b7f9e" font-size="7">CB</text>
  <rect id="d-b9" x="534" y="330" width="92" height="60" rx="6" fill="#16243d" stroke="#5f5e5a" stroke-width="0.5"/>
  <text x="580" y="348" text-anchor="middle" fill="#b4b2a9" font-size="11" font-weight="600">b9 BOP</text>
  <text x="580" y="362" text-anchor="middle" fill="#6b6b60" font-size="10">480 VAC</text>
  <text id="d-b9-mw" x="580" y="378" text-anchor="middle" fill="#b4b2a9" font-size="9">0 MW</text>

  <!-- Fast ESS on GPU bus -->
  <line x1="308" y1="390" x2="308" y2="420" stroke="#ba7517" stroke-width="1"/>
  <rect id="d-fast" x="262" y="420" width="92" height="46" rx="6" fill="#2a1030" stroke="#d4537e" stroke-width="0.5"/>
  <text x="308" y="438" text-anchor="middle" fill="#ed93b1" font-size="11" font-weight="600">Fast ESS</text>
  <text id="d-fast-mw" x="308" y="454" text-anchor="middle" fill="#d4537e" font-size="9">supercap + flywheel</text>

  <!-- SMR output label -->
  <text id="d-smr-mw" x="565" y="95" text-anchor="end" fill="#ff8ab0" font-size="10" font-weight="600">0 MW</text>

  <!-- Freq readout -->
  <text id="d-freq" x="308" y="490" text-anchor="middle" fill="#62a0ff" font-size="12" font-weight="600">60.000 Hz</text>
  <text x="308" y="506" text-anchor="middle" fill="#6b7f9e" font-size="10">System frequency</text>
  </svg>`;
}

// CB id → the SVG line segments it controls
const cbLineMap = {
  CB_GRID: ['d-line-grid'],
  CB_T1:   ['d-line-T1', 'd-line-T1b'],
  CB_T2:   ['d-line-T2'],
  CB_T3:   ['d-line-T3'],
  CB_T4:   ['d-line-T4'],
  CB_T5:   ['d-line-T5'],
  CB_T6:   ['d-line-T6'],
  CB_T7:   ['d-line-T7'],
};
const CB_IDS = Object.keys(cbLineMap);
// which bus each breaker feeds (used to grey out what it isolates)
const cbBus = { CB_GRID:'b2', CB_T1:'b2', CB_T2:'b4', CB_T3:'b5',
                CB_T4:'b6', CB_T5:'b7', CB_T6:'b8', CB_T7:'b9' };
const BUS_IDS = ['b1','b2','b3','b4','b5','b6','b7','b8','b9'];
const BUS_MW_LABEL = { b5:'d-b5-mw', b6:'d-b6-mw', b7:'d-b7-mw', b8:'d-b8-mw', b9:'d-b9-mw' };
const NS = 'http://www.w3.org/2000/svg';

// Build the open-breaker indicators and the de-energized overlays once, from the
// geometry already in the SVG, so the diagram markup stays untouched.
function installDiagramOverlays() {
  const svg = document.querySelector('#diagramSvg svg');
  if (!svg) return;
  for (const cbId of CB_IDS) {
    const r = document.getElementById('d-' + cbId);
    if (!r || document.getElementById('d-' + cbId + '-halo')) continue;
    const x = +r.getAttribute('x'), y = +r.getAttribute('y');
    const w = +r.getAttribute('width'), h = +r.getAttribute('height');
    const halo = document.createElementNS(NS, 'rect');
    halo.setAttribute('id', 'd-' + cbId + '-halo');
    halo.setAttribute('x', x - 4); halo.setAttribute('y', y - 4);
    halo.setAttribute('width', w + 8); halo.setAttribute('height', h + 8);
    halo.setAttribute('rx', 5); halo.setAttribute('fill', 'none');
    halo.setAttribute('stroke', '#ff6b6b'); halo.setAttribute('stroke-width', '1.5');
    halo.setAttribute('class', 'cb-halo');
    halo.style.display = 'none';
    r.parentNode.insertBefore(halo, r);
    // open-contact slash across the breaker body
    const sl = document.createElementNS(NS, 'line');
    sl.setAttribute('id', 'd-' + cbId + '-slash');
    sl.setAttribute('x1', x - 3); sl.setAttribute('y1', y + h + 3);
    sl.setAttribute('x2', x + w + 3); sl.setAttribute('y2', y - 3);
    sl.setAttribute('stroke', '#ff6b6b'); sl.setAttribute('stroke-width', '1.8');
    sl.setAttribute('stroke-linecap', 'round');
    sl.style.display = 'none';
    r.parentNode.appendChild(sl);
  }
  for (const b of BUS_IDS) {
    const r = document.getElementById('d-' + b);
    if (!r || document.getElementById('d-' + b + '-dead')) continue;
    const x = +r.getAttribute('x'), y = +r.getAttribute('y');
    const w = +r.getAttribute('width'), h = +r.getAttribute('height');
    const ov = document.createElementNS(NS, 'rect');
    ov.setAttribute('id', 'd-' + b + '-dead');
    ov.setAttribute('x', x); ov.setAttribute('y', y);
    ov.setAttribute('width', w); ov.setAttribute('height', h);
    ov.setAttribute('rx', 6); ov.setAttribute('fill', 'rgba(10,14,23,.74)');
    ov.setAttribute('stroke', '#ff6b6b'); ov.setAttribute('stroke-width', '1');
    ov.setAttribute('stroke-dasharray', '4 3');
    ov.style.display = 'none';
    r.parentNode.appendChild(ov);
    const tx = document.createElementNS(NS, 'text');
    tx.setAttribute('id', 'd-' + b + '-deadtxt');
    tx.setAttribute('x', x + w / 2); tx.setAttribute('y', y + h / 2 + 3);
    tx.setAttribute('text-anchor', 'middle'); tx.setAttribute('fill', '#ff6b6b');
    tx.setAttribute('class', 'bus-dead-label');
    tx.textContent = 'DE-ENERGIZED';
    tx.style.display = 'none';
    r.parentNode.appendChild(tx);
  }
}

// Breaker state at step i.
//
// NOTE: the dispatch layer opens the pandapower grid switch when a scenario
// islands (`net.switch.closed = not is_islanded`) but never writes that back
// into `breaker_status`, so every stored run reports CB_GRID closed even while
// the tie is physically open.  Where the recorded trace never opens, derive
// CB_GRID from the scenario's island/reconnect times, which are recorded.
// Recorded openings always win.
function cbStates(run, i) {
  const bs = run.breaker_status || {};
  const st = {};
  for (const id of CB_IDS) st[id] = bs[id] ? (bs[id][i] >= 0.5) : true;
  const gridArr = bs.CB_GRID;
  const recorded = gridArr && gridArr.some(v => v < 0.5);
  if (!recorded && run.island_min != null) {
    const t = run.time_min[i];
    if (t >= run.island_min && (run.reconnect_min == null || t < run.reconnect_min)) {
      st.CB_GRID = false;
    }
  }
  return st;
}

// Which buses still have a path to a live source, given the breaker states.
// A bus stays energized if ANY source reaches it — that is what makes the
// second-source cases (SMR behind T1, ESS back-feeding through T3, the fast
// ESS sitting directly on the GPU bus) show up as still-alive.
function energizedBuses(run, i, cb) {
  const smr  = run.smr_mw[i] || 0;
  const ess  = run.total_ess_mw[i] || 0;
  const fast = (run.fast_sc_mw[i] || 0) + (run.fast_hd_mw[i] || 0);
  const e = {};
  e.b3 = true;                 // utility side of the tie breaker
  e.b1 = smr > 0.5;            // SMR is a source while it is producing
  e.b2 = (e.b3 && cb.CB_GRID) || (e.b1 && cb.CB_T1);
  const essSource = ess > 0.5; // slow ESS discharging back through T3
  e.b4 = (e.b2 && cb.CB_T2) || (essSource && cb.CB_T3);
  e.b5 = (e.b4 && cb.CB_T3) || essSource;
  e.b6 = e.b4 && cb.CB_T4;
  e.b7 = e.b4 && cb.CB_T5;
  e.b9 = e.b4 && cb.CB_T7;
  e.b8 = (e.b4 && cb.CB_T6) || (fast > 0.5);   // fast ESS is on the GPU bus
  return e;
}

function updateDiagram(run, stepIdx) {
  const i = Math.min(stepIdx, run.time_min.length - 1);
  const gpu = run.gpu_mw[i] || 0;
  const cool = run.cool_mw[i] || 0;
  const net = run.net_mw[i] || 0;
  const bop = run.bop_mw[i] || 0;
  const smr = run.smr_mw[i] || 0;
  const ess = run.total_ess_mw[i] || 0;
  const fast = (run.fast_sc_mw[i]||0) + (run.fast_hd_mw[i]||0);
  const freq = run.freq_hz[i] || 60;
  const tMin = run.time_min[i] || 0;

  const s = id => document.getElementById(id);
  if (s('d-smr-mw')) s('d-smr-mw').textContent = `SMR ${smr.toFixed(1)} MW`;
  if (s('d-b5-mw')) s('d-b5-mw').textContent = `${ess >= 0 ? '+' : ''}${ess.toFixed(1)} MW`;
  if (s('d-b6-mw')) s('d-b6-mw').textContent = `${cool.toFixed(1)} MW`;
  if (s('d-b8-mw')) s('d-b8-mw').textContent = `${gpu.toFixed(1)} MW`;
  if (s('d-b7-mw')) s('d-b7-mw').textContent = `${net.toFixed(1)} MW`;
  if (s('d-b9-mw')) s('d-b9-mw').textContent = `${bop.toFixed(1)} MW`;
  if (s('d-fast-mw')) s('d-fast-mw').textContent = `${fast >= 0 ? '+' : ''}${fast.toFixed(1)} MW`;
  if (s('d-freq')) {
    s('d-freq').textContent = `${freq.toFixed(3)} Hz`;
    s('d-freq').setAttribute('fill', freq < 59.5 ? '#ff6b6b' : freq < 59.8 ? '#f5b74f' : '#62a0ff');
  }

  const cb = cbStates(run, i);
  const cbPrev = i > 0 ? cbStates(run, i - 1) : cb;
  const live = energizedBuses(run, i, cb);

  for (const cbId of CB_IDS) {
    const closed = cb[cbId];
    const justTripped = cbPrev[cbId] && !closed;
    const cbRect = s('d-' + cbId), cbText = s('d-' + cbId + '-t');
    const halo = s('d-' + cbId + '-halo'), slash = s('d-' + cbId + '-slash');
    if (cbRect) {
      cbRect.setAttribute('fill', closed ? '#16243d' : '#5a1010');
      cbRect.setAttribute('stroke', closed ? '#6b7f9e' : '#ff6b6b');
      cbRect.setAttribute('stroke-width', closed ? '0.5' : '1.4');
    }
    if (cbText) cbText.setAttribute('fill', closed ? '#6b7f9e' : '#ff6b6b');
    if (slash) slash.style.display = closed ? 'none' : '';
    if (halo) {
      halo.style.display = closed ? 'none' : '';
      // restart the one-shot flash on the step where it opens
      halo.classList.remove('cb-flash');
      if (justTripped) { void halo.getBoundingClientRect(); halo.classList.add('cb-flash'); }
    }
    // the segments this breaker controls: red-dashed when open, dead-grey when
    // the bus beyond it has no source at all, normal otherwise
    const dead = !live[cbBus[cbId]];
    for (const lineId of cbLineMap[cbId]) {
      const line = s(lineId);
      if (!line) continue;
      if (!closed) {
        line.setAttribute('stroke-dasharray', '6 4');
        line.setAttribute('stroke', '#ff6b6b');
      } else if (dead) {
        line.setAttribute('stroke-dasharray', '2 4');
        line.setAttribute('stroke', '#3a4356');
      } else {
        line.setAttribute('stroke-dasharray', 'none');
        line.setAttribute('stroke', cbId === 'CB_T6' ? '#ba7517' : '#6b7f9e');
      }
    }
  }

  for (const b of BUS_IDS) {
    const on = live[b];
    const ov = s('d-' + b + '-dead'), tx = s('d-' + b + '-deadtxt');
    if (ov) ov.style.display = on ? 'none' : '';
    if (tx) tx.style.display = on ? 'none' : '';
    const lbl = s(BUS_MW_LABEL[b]);
    if (lbl) lbl.setAttribute('opacity', on ? '1' : '0.25');
  }

  timeLabel.textContent = `${tMin.toFixed(1)} min`;
}

// ═══ PLOTS ═══
function baseLayout(title, ytitle) {
  return {
    title: { text: title, x: 0.02, font: { size: 14, color: '#e4e8f1' } },
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: '#e4e8f1', size: 11, family: 'DM Sans, sans-serif' },
    margin: { l: 62, r: 62, t: 42, b: 96 },
    xaxis: { title: { text: 'Time since scenario start (min)', standoff: 6 }, gridcolor: '#263354', zerolinecolor: '#263354' },
    yaxis: { title: { text: ytitle }, gridcolor: '#263354', zerolinecolor: '#263354' },
    legend: { orientation: 'h', yanchor: 'top', y: -0.2, x: 0, font: { size: 10 } },
  };
}

function eventShapes(run, ymin, ymax) {
  const shapes = [];
  if (run.island_min != null) shapes.push({ type:'line', x0:run.island_min, x1:run.island_min, y0:ymin, y1:ymax, line:{color:'#62a0ff',width:1,dash:'dot'} });
  if (run.scram_min != null) shapes.push({ type:'line', x0:run.scram_min, x1:run.scram_min, y0:ymin, y1:ymax, line:{color:'#ff6b6b',width:1,dash:'dot'} });
  if (run.reconnect_min != null) shapes.push({ type:'line', x0:run.reconnect_min, x1:run.reconnect_min, y0:ymin, y1:ymax, line:{color:'#3ddc97',width:1,dash:'dot'} });
  return shapes;
}

function eventAnnotations(run) {
  const ann = [];
  if (run.island_min != null) ann.push({ x:run.island_min, y:1, yref:'paper', yanchor:'bottom', text:'Island', showarrow:false, font:{size:10,color:'#62a0ff'} });
  if (run.scram_min != null) ann.push({ x:run.scram_min, y:1, yref:'paper', yanchor:'bottom', text:'Reactor scram', showarrow:false, font:{size:10,color:'#ff6b6b'} });
  if (run.reconnect_min != null) ann.push({ x:run.reconnect_min, y:1, yref:'paper', yanchor:'bottom', text:'Reconnect', showarrow:false, font:{size:10,color:'#3ddc97'} });
  return ann;
}

function renderPlots(run) {
  const x = run.time_min;
  const pCfg = { responsive: true, displaylogo: false };

  // Power balance
  const pLayout = baseLayout('Generation and demand balance', 'Power (MW); storage + = discharging');
  pLayout.shapes = eventShapes(run, 0, 350);
  pLayout.annotations = eventAnnotations(run);
  Plotly.react('powerPlot', [
    { x, y: run.load, mode:'lines', name:'Total load', line:{color:'#edf2ff',width:1.5} },
    { x, y: run.smr_mw, mode:'lines', name:'SMR output', line:{color:'#ff4488',width:1.5} },
    { x, y: run.total_ess_mw, mode:'lines', name:'Slow storage', line:{color:'#3ddc97'} },
    { x, y: run.fast_sc_mw, mode:'lines', name:'Supercapacitor (fast)', line:{color:'#ffee00'} },
    { x, y: run.fast_hd_mw, mode:'lines', name:'Flywheel (fast)', line:{color:'#ff9900'} },
    { x, y: run.unmet_mw, mode:'lines', name:'Unmet load', line:{color:'#ff6b6b',width:2} },
  ], pLayout, pCfg);

  // v13: sub-second transient on its own seconds axis
  const tr = run.andes_trace;
  const tPanel = document.getElementById('transientPanel');
  const tNote = document.getElementById('transientNote');
  if (tPanel) {
    if (tr && tr.t && tr.t.length) {
      if (tNote) tNote.innerHTML = 'Depth is exact (peak-preserving decimation); '
        + 'duration resolves only to ~0.2 s.';
      const tLayout = baseLayout('Sub-second transient — ANDES window', 'Frequency (Hz)');
      tLayout.xaxis.title = { text: 'Time since the transient window opened (s)', standoff: 6 };
      tLayout.yaxis2 = { title: 'Voltage (pu)', overlaying: 'y', side: 'right',
                         gridcolor: 'rgba(0,0,0,0)', zerolinecolor: '#263354',
                         tickformat: '.3f', tickfont: { size: 10 } };
      // legend below the axes: baseLayout floats it at y=1.02, where it lands on the title
      tLayout.legend = { orientation: 'h', yanchor: 'top', y: -0.24, x: 0, font: { size: 10 } };
      tLayout.margin = { l: 62, r: 66, t: 42, b: 72 };
      if (tr.t_event != null) {
        tLayout.shapes = [{ type:'line', x0:tr.t_event, x1:tr.t_event, y0:0, y1:1,
                            yref:'paper', line:{color:'#ff6b6b',width:1,dash:'dot'} }];
        tLayout.annotations = [{ x:tr.t_event, y:1, yref:'paper', yanchor:'bottom', text:'disturbance',
                                 showarrow:false, font:{size:10,color:'#ff6b6b'} }];
      }
      Plotly.react('transientPlot', [
        { x:tr.t, y:tr.f, mode:'lines', name:'Frequency', line:{color:'#62a0ff',width:1.6} },
        { x:tr.t, y:tr.v_gpu, mode:'lines', name:'GPU bus voltage (b8), pu', yaxis:'y2', line:{color:'#fac775',width:1.2} },
        { x:tr.t, y:tr.v_min, mode:'lines', name:'Lowest bus voltage, pu', yaxis:'y2', line:{color:'#ff6b6b',width:1,dash:'dot'} },
      ], tLayout, pCfg);
    } else {
      // no trace on this record — keep the tile so the grid stays consistent
      Plotly.purge('transientPlot');
      document.getElementById('transientPlot').innerHTML =
        '<div style="display:flex;align-items:center;justify-content:center;'
        + 'height:340px;color:var(--text3);font-size:12px;text-align:center;padding:0 24px;">'
        + 'No sub-second trace on this record.<br>Re-run it with the current pipeline to capture one.</div>';
      if (tNote) tNote.innerHTML = '&nbsp;';
    }
  }

  // Load breakdown
  const bLayout = baseLayout('Facility load breakdown', 'Power (MW)');
  bLayout.shapes = eventShapes(run, 0, 250);
  Plotly.react('breakdownPlot', [
    { x, y: run.gpu_mw, mode:'lines', name:'GPU (480 VAC)', line:{color:'#fac775'} },
    { x, y: run.cool_mw, mode:'lines', name:'Cooling (4.16 kV)', line:{color:'#62a0ff'} },
    { x, y: run.net_mw, mode:'lines', name:'Network (480 V)', line:{color:'#97c459'} },
    { x, y: run.bop_mw, mode:'lines', name:'Balance of plant (480 V)', line:{color:'#b4b2a9'} },
  ], bLayout, pCfg);

  // Frequency with threshold lines
  // v10 fix: compute y-axis range from actual data but always show all thresholds
  const fMin = Math.min(...run.freq_hz.filter(v => v > 0));
  const fMax = Math.max(...run.freq_hz);
  const fYmin = Math.min(fMin - 0.5, 56.5);
  const fYmax = Math.max(fMax + 0.3, 60.8);
  const fLayout = baseLayout('System frequency, 1-minute values', 'Frequency (Hz)');
  fLayout.yaxis.range = [fYmin, fYmax];
  fLayout.shapes = [
    ...eventShapes(run, fYmin, fYmax),
    { type:'line', x0:x[0], x1:x[x.length-1], y0:{F_NOM}, y1:{F_NOM}, line:{color:'#ffffff',width:0.5,dash:'dot'} },
    { type:'line', x0:x[0], x1:x[x.length-1], y0:{F_NERC}, y1:{F_NERC}, line:{color:'#f5b74f',width:0.7,dash:'dash'} },
    { type:'line', x0:x[0], x1:x[x.length-1], y0:{F_UFLS1}, y1:{F_UFLS1}, line:{color:'#ff9944',width:0.7,dash:'dot'} },
    { type:'line', x0:x[0], x1:x[x.length-1], y0:{F_UFLS2}, y1:{F_UFLS2}, line:{color:'#ff6b6b',width:0.7,dash:'dot'} },
    { type:'line', x0:x[0], x1:x[x.length-1], y0:{F_GENTRIP}, y1:{F_GENTRIP}, line:{color:'#ff0000',width:0.9,dash:'dashdot'} },
    // v10: add light red shaded band for UFLS danger zone (gen trip to UFLS S1)
    { type:'rect', x0:x[0], x1:x[x.length-1], y0:{F_GENTRIP}, y1:{F_UFLS1}, fillcolor:'rgba(255,0,0,0.03)', line:{width:0} },
  ];
  const fAnn = [
    ...eventAnnotations(run),
    { x:x[x.length-1], y:{F_NOM}, text:'{F_NOM} Hz nominal', showarrow:false, xanchor:'right', yanchor:'bottom', font:{size:9,color:'#fff'} },
    { x:x[x.length-1], y:{F_NERC}, text:'{F_NERC} Hz NERC alert', showarrow:false, xanchor:'right', yanchor:'bottom', font:{size:9,color:'#f5b74f'} },
    { x:x[x.length-1], y:{F_UFLS1}, text:'{F_UFLS1} Hz UFLS stage 1', showarrow:false, xanchor:'right', yanchor:'top', font:{size:9,color:'#ff9944'} },
    { x:x[x.length-1], y:{F_UFLS2}, text:'{F_UFLS2} Hz UFLS stage 2', showarrow:false, xanchor:'right', yanchor:'bottom', font:{size:9,color:'#ff6b6b'} },
    { x:x[x.length-1], y:{F_GENTRIP}, text:'{F_GENTRIP} Hz generator trip', showarrow:false, xanchor:'right', yanchor:'bottom', font:{size:9,color:'#ff0000'} },
  ];
  fLayout.annotations = fAnn;
  // v10: plot frequency with nadir marker
  const fNadirIdx = run.freq_hz.indexOf(Math.min(...run.freq_hz.filter(v => v > 0)));
  const fTraces = [
    { x, y: run.freq_hz, mode:'lines', name:'Frequency', line:{color:'#62a0ff',width:1.8} },
  ];
  // Add nadir marker if frequency dipped below 59.8
  if (fMin < 59.8 && fNadirIdx >= 0) {
    fTraces.push({
      x: [x[fNadirIdx]], y: [run.freq_hz[fNadirIdx]],
      mode: 'markers+text', name: 'Nadir',
      marker: { color: '#ff6b6b', size: 8, symbol: 'triangle-down' },
      text: [run.freq_hz[fNadirIdx].toFixed(3) + ' Hz'],
      textposition: 'bottom center',
      textfont: { size: 10, color: '#ff6b6b' },
      showlegend: false,
    });
  }
  Plotly.react('freqPlot', fTraces, fLayout, pCfg);

  // Voltage + thermal
  const qLayout = baseLayout('Voltage and transformer/line loading', 'Voltage (pu of nominal)');
  qLayout.margin.r = 84;
  qLayout.yaxis2 = { title:{ text:'Loading (% of rating)' }, overlaying:'y', side:'right', gridcolor:'#26385b' };
  qLayout.shapes = eventShapes(run, 0.85, 1.1);
  Plotly.react('qualityPlot', [
    { x, y: run.pf_v_min, mode:'lines', name:'Lowest AC bus voltage, pu', line:{color:'#62a0ff'} },
    { x, y: run.pf_v_gpu, mode:'lines', name:'GPU bus voltage, pu', line:{color:'#fac775'} },
    { x, y: run.pf_line_pct, mode:'lines', name:'Highest loading, % (right axis)', yaxis:'y2', line:{color:'#ff6b6b'} },
  ], qLayout, pCfg);

  // SOC trajectories
  const socTraces = Object.entries(run.ess_soc_banks || {}).map(([k,v],i) => ({
    x, y: v.map(s => s*100), mode:'lines', name: k,
    line: { color: ['#3ddc97','#62a0ff','#ff9900','#c084fc'][i%4] }
  }));
  const sLayout = baseLayout('Battery state of charge', 'State of charge (% of energy)');
  sLayout.shapes = eventShapes(run, 0, 100);
  sLayout.yaxis.range = [0, 100];
  Plotly.react('socPlot', socTraces, sLayout, pCfg);

}

// ═══ HEATMAP ═══
function renderHeatmap() {
  const container = document.getElementById('heatmapPlot');
  const metricKey = document.getElementById('heatmapMetric').value;
  const maxVals = { weighted_score: 100, cat_power: 25, cat_freq: 25, cat_volt: 20, cat_therm: 15, cat_ess: 15 };
  const maxV = maxVals[metricKey] || 100;
  const summaryIndex = new Map(summary.map(r => [`${r.combo_label}__${r.scenario}`, r]));

  let html = `<div class="heatmap-html-wrap">
    <div class="heatmap-grid" style="grid-template-columns: 280px repeat(${scenarios.length}, minmax(70px, 1fr));">
    <div class="heatmap-corner">Combo / Scenario</div>`;

  scenarios.forEach(sc => {
    const parts = sc.split(':');
    html += `<div class="heatmap-colhdr"><div>${parts[0]}</div><div class="sub-label">${(parts[1]||'').trim()}</div></div>`;
  });

  combos.forEach(combo => {
    html += `<div class="heatmap-rowhdr">${combo.combo_label}</div>`;
    scenarios.forEach(sc => {
      const row = summaryIndex.get(`${combo.combo_label}__${sc}`);
      const val = row ? row[metricKey] : null;
      const score = val !== null ? (val / maxV * 100) : null;
      const label = val !== null ? Math.round(val) : '—';
      const bg = scoreColor(score);
      const fg = scoreTextColor(score);
      const runId = row ? row.run_id : '';
      html += `<button class="heatmap-cell" data-run-id="${runId}" style="background:${bg};color:${fg};" title="${combo.combo_label} | ${sc} | ${metricKey}: ${val !== null ? val.toFixed(1) : '—'}">${label}</button>`;
    });
  });

  html += `</div>
    <div class="heatmap-legend"><span>0 points</span><div class="heatmap-legend-bar"></div><span>${maxV} points</span></div>
    <div class="chart-note">Each cell is one run&rsquo;s score in points (of ${maxV}); rows are configurations, columns scenarios. Click a cell to open that run.${maxV === 100 ? ' PASS &ge; 75, DEGRADED 45&ndash;74.9, FAIL &lt; 45.' : ''}</div>
  </div>`;

  container.innerHTML = html;
  container.querySelectorAll('.heatmap-cell[data-run-id]').forEach(btn => {
    btn.addEventListener('click', () => {
      const rid = btn.getAttribute('data-run-id');
      const r = Object.values(runs).find(r => r.run_id === rid);
      if (r) { setFromRun(r); updateDashboard(); }
    });
  });
}

// ═══ RANKINGS TABLE ═══
let rankSort = { key: 'rank', asc: true };
function renderRankings() {
  const sorted = [...rankings].sort((a,b) => {
    const av = a[rankSort.key], bv = b[rankSort.key];
    return rankSort.asc ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
  });
  const cols = [
    { key:'rank', label:'#' },
    { key:'combo_label', label:'Configuration' },
    { key:'avg_score', label:'Avg' },
    { key:'min_score', label:'Min' },
    { key:'std_score', label:'Std' },
    { key:'n_pass', label:'Pass' },
    { key:'n_degraded', label:'Deg' },
    { key:'n_fail', label:'Fail' },
    { key:'avg_power', label:'Pwr' },
    { key:'avg_freq', label:'Frq' },
    { key:'avg_volt', label:'Vlt' },
    { key:'avg_therm', label:'Thm' },
    { key:'avg_ess', label:'ESS' },
  ];
  const th = cols.map(c => `<th data-key="${c.key}">${c.label}${rankSort.key===c.key ? (rankSort.asc?' ↑':' ↓') : ''}</th>`).join('');
  const rows = sorted.map(r => {
    const vc = v => v === 'PASS' ? 'good' : v === 'DEGRADED' ? 'warn' : 'bad';
    return `<tr>
      <td>${r.rank}</td>
      <td>${r.combo_label}</td>
      <td><strong>${r.avg_score}</strong></td>
      <td>${r.min_score}</td>
      <td>${r.std_score}</td>
      <td class="good">${r.n_pass}</td>
      <td class="warn">${r.n_degraded}</td>
      <td class="bad">${r.n_fail}</td>
      <td>${r.avg_power}</td><td>${r.avg_freq}</td><td>${r.avg_volt}</td>
      <td>${r.avg_therm}</td><td>${r.avg_ess}</td>
    </tr>`;
  }).join('');
  document.getElementById('rankingTable').innerHTML = `<div class="chart-note" style="margin:0 0 8px">Click a column to sort. <b>Avg</b> weighted mean score over the scenarios, points of 100 &middot; <b>Min</b> worst single scenario, points &middot; <b>Std</b> standard deviation across scenarios, points &middot; <b>Pass / Deg / Fail</b> number of scenarios with each verdict &middot; <b>Pwr / Frq / Vlt / Thm / ESS</b> average category points (of 25 / 25 / 20 / 15 / 15).</div><table class="table"><tr>${th}</tr>${rows}</table>`;
  const rc = document.getElementById('rankCount');
  if (rc) rc.textContent = rankings.length;
  document.querySelectorAll('#rankingTable th').forEach(th => {
    th.addEventListener('click', () => {
      const k = th.dataset.key;
      if (rankSort.key === k) rankSort.asc = !rankSort.asc;
      else { rankSort.key = k; rankSort.asc = k === 'rank' || k === 'combo_label'; }
      renderRankings();
    });
  });
}

// ═══ PLAYBACK ═══
let playing = false;
let playInterval = null;

playBtn.addEventListener('click', () => {
  playing = !playing;
  playBtn.textContent = playing ? '⏸' : '▶';
  if (playing) {
    playInterval = setInterval(() => {
      let v = parseInt(timeSlider.value) + 1;
      if (v > parseInt(timeSlider.max)) { v = 0; }
      timeSlider.value = v;
      const run = findRun();
      if (run) updateDiagram(run, v);
    }, 120);
  } else {
    clearInterval(playInterval);
  }
});

timeSlider.addEventListener('input', () => {
  const run = findRun();
  if (run) updateDiagram(run, parseInt(timeSlider.value));
});

// ═══ CSV EXPORTS ═══
function downloadCsv(filename, content) {
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

document.getElementById('downloadRunCsv').addEventListener('click', () => {
  const run = findRun();
  if (!run) return;
  const headers = ['time_min','load','gpu_mw','cool_mw','net_mw','bop_mw','smr_mw','total_ess_mw','fast_sc_mw','fast_hd_mw','unmet_mw','freq_hz','pf_v_min','pf_v_gpu','pf_line_pct'];
  const rows = [headers.join(',')];
  for (let i = 0; i < run.time_min.length; i++) rows.push(headers.map(h => run[h][i]).join(','));
  downloadCsv(`${run.scenario.replace(/[^a-z0-9]/gi,'_')}__${run.combo_label.replace(/[^a-z0-9]/gi,'_')}.csv`, rows.join('\n'));
});

document.getElementById('downloadAllCsv').addEventListener('click', () => {
  const headers = ['run_id','combo_label','smr','fast','ess','scenario','weighted_score','verdict'];
  const rows = [headers.join(',')];
  Object.values(runs).forEach(r => rows.push(headers.map(h => r[h]).join(',')));
  downloadCsv('batch_{DASHBOARD_VERSION}_all_results.csv', rows.join('\\n'));
});

document.getElementById('downloadRankCsv').addEventListener('click', () => {
  const headers = ['rank','combo_label','avg_score','min_score','std_score','n_pass','n_degraded','n_fail','avg_power','avg_freq','avg_volt','avg_therm','avg_ess'];
  const rows = [headers.join(',')];
  rankings.forEach(r => rows.push(headers.map(h => r[h]).join(',')));
  downloadCsv('batch_{DASHBOARD_VERSION}_rankings.csv', rows.join('\\n'));
});

// ═══ MAIN UPDATE ═══
function updateDashboard() {
  const run = findRun();
  if (!run) return;
  renderCategoryCards(run);
  renderSubMetrics(run);
  renderScoreBreakdown(run);
  renderDetailText(run);
  renderAndesBadge(run);
  // Setup diagram
  document.getElementById('diagramSvg').innerHTML = buildDiagramSvg();
  installDiagramOverlays();
  timeSlider.max = run.time_min.length - 1;
  timeSlider.value = 0;
  updateDiagram(run, 0);
  renderPlots(run);
  renderHeatmap();
}

document.getElementById('heatmapMetric').addEventListener('change', renderHeatmap);
smrSelect.addEventListener('change', updateDashboard);
fastSelect.addEventListener('change', updateDashboard);
essSelect.addEventListener('change', updateDashboard);
scenarioSelect.addEventListener('change', updateDashboard);

// ═══ S7b ADEQUACY DISPLAY (2026-10-05) ═══
// S7b is scored on three adequacy terms (decision O-3), not on the five
// transient categories.  Before this block the page only knew the transient
// categories, so S7b showed dashes and "not scored" next to a real score.
// This block shows what S7b IS scored on, and the conservative-case band
// (A-W5-f design basis vs all modules lost), whenever S7b is selected.
function isAdequacy(run) { return !!(run && run.metrics && run.metrics.score_basis === 'adequacy'); }
function adqCons(m) {
  const b = m.adequacy_score_band || {};
  const v = (b.common_cause_0mw != null) ? b.common_cause_0mw : m.adequacy_score_conservative;
  if (v == null) return null;
  return m.andes_collapsed ? 0 : v;
}
function adqEndurance(m) {
  return (m.adequacy_endurance_h == null) ? 'indefinite' : fmt(m.adequacy_endurance_h, 1) + ' h';
}
function adqMulti(run) { return String((run && run.smr) || '').startsWith('NuScale'); }
function adqBasisNote(m, run) {
  const tie = m.s7b_tie_credit ? ('grid tie covers ' + fmt(m.s7b_tie_credit * 100, 2) + '% of the shortfall (' + m.s7b_tie_region + ', F-11)') : 'no grid tie credit';
  const coll = m.andes_collapsed ? ' <b style="color:var(--bad)">Island collapsed in the transient &mdash; score forced to 0 (A5.3); the terms show what the energy balance alone would give.</b>' : '';
  const basis = adqMulti(run)
    ? ('Design basis: <b>' + (m.adequacy_branch || '?') + '</b> branch (assumed, A-W5-f: 3 of 4 NuScale modules keep running). Conservative case, all 4 modules lost: <b>' + fmt(adqCons(m), 1) + '</b>. ')
    : 'Single-unit reactor: the A-W5-f module assumption does not apply, so the conservative case equals the design basis. ';
  return basis + tie + '.' + coll;
}
(function installAdequacyDisplay() {
  const baseCards = renderCategoryCards, baseSub = renderSubMetrics,
        baseBars = renderScoreBreakdown, baseDetail = renderDetailText;

  renderCategoryCards = function (run) {
    if (!isAdequacy(run)) return baseCards(run);
    const m = run.metrics;
    const cats = [
      { label: 'Overall (S7b adequacy)', value: m.weighted_score, color: verdictColor(m.verdict), sub: m.verdict + ' &middot; design basis' },
      { label: 'Energy served', value: m.ad_unserved, color: '#62a0ff', sub: fmt(m.ad_unserved, 1) + ' / 40' },
      { label: 'Required import', value: m.ad_import, color: '#62a0ff', sub: fmt(m.ad_import, 1) + ' / 30' },
      { label: 'Endurance', value: m.ad_endurance, color: '#62a0ff', sub: fmt(m.ad_endurance, 1) + ' / 30' },
      { label: 'Conservative case', value: adqCons(m), color: 'var(--warn)', sub: adqMulti(run) ? 'all 4 modules lost / 100' : 'single unit &mdash; same as design' },
    ];
    document.getElementById('categoryCards').innerHTML = cats.map(c => `
      <div class="metric-card">
        <div class="k">${c.label}</div>
        <div class="v" style="color:${c.color}">${fmt(c.value, 1)}</div>
        <div class="sub-v">${c.sub}</div>
      </div>`).join('');
  };

  renderSubMetrics = function (run) {
    if (!isAdequacy(run)) return baseSub(run);
    const m = run.metrics;
    const items = [
      { k: 'Demand served', v: fmt((m.adequacy_served_frac || 0) * 100, 1) + '%', sub: 'mean over 24 / 48 / 72 h' },
      { k: 'Import needed', v: fmt(m.adequacy_required_import_mw, 1) + ' MW', sub: 'after tie credit' },
      { k: 'Import before tie', v: fmt(m.adequacy_required_import_before_tie_mw, 1) + ' MW', sub: 'firm shortfall, island alone' },
      { k: 'Held-fabric endurance', v: adqEndurance(m), sub: '18.4 MW site-alive load' },
      { k: 'Grid tie credit', v: m.s7b_tie_credit ? fmt(m.s7b_tie_credit, 4) : '0', sub: m.s7b_tie_region || 'no tie (islanded)' },
      { k: 'Assumption band', v: fmt(adqCons(m), 1) + ' – ' + fmt(m.weighted_score, 1), sub: adqMulti(run) ? 'all 4 lost → 3 of 4 survive' : 'no module assumption' },
    ];
    document.getElementById('subMetricCards').innerHTML = items.map(i => `
      <div class="metric-card">
        <div class="k">${i.k}</div>
        <div class="v">${i.v}</div>
        <div class="sub-v">${i.sub}</div>
      </div>`).join('');
  };

  renderScoreBreakdown = function (run) {
    if (!isAdequacy(run)) return baseBars(run);
    const m = run.metrics;
    const cats = [
      { label: 'Served', earned: m.ad_unserved, max: 40, color: '#62a0ff' },
      { label: 'Import', earned: m.ad_import, max: 30, color: '#3ddc97' },
      { label: 'Endure', earned: m.ad_endurance, max: 30, color: '#c084fc' },
    ];
    const cons = adqCons(m);
    document.getElementById('scoreBreakdown').innerHTML = cats.map(c => {
      const pct = ((c.earned || 0) / c.max * 100).toFixed(0);
      return `<div class="score-bar-row">
        <span class="score-bar-label">${c.label}</span>
        <div class="score-bar-track"><div class="score-bar-fill" style="width:${pct}%; background:${c.color};"></div></div>
        <span class="score-bar-value">${fmt(c.earned,1)}/${c.max}</span>
      </div>`;
    }).join('') + `<div class="score-bar-row" style="margin-top:6px;">
      <span class="score-bar-label" style="font-weight:700;">Total</span>
      <div class="score-bar-track"><div class="score-bar-fill" style="width:${m.weighted_score}%; background:${verdictColor(m.verdict)};"></div></div>
      <span class="score-bar-value" style="font-weight:700;">${fmt(m.weighted_score,1)}/100</span>
    </div>
    <div class="score-bar-row">
      <span class="score-bar-label">Conserv.</span>
      <div class="score-bar-track"><div class="score-bar-fill" style="width:${cons || 0}%; background:var(--warn);"></div></div>
      <span class="score-bar-value">${fmt(cons,1)}/100</span>
    </div>
    <div class="small" style="color:var(--text3);margin-top:8px;line-height:1.45;">S7b is scored on adequacy only (O-3), not on the transient
      categories &mdash; those are scored once, under S7a. ${adqBasisNote(m, run)}</div>`;
  };

  renderDetailText = function (run) {
    baseDetail(run);
    if (!isAdequacy(run)) return;
    const m = run.metrics;
    const bankRows = Object.entries(run.final_soc_banks || {}).map(([k,v]) =>
      `<tr><td>${k}</td><td>${fmt(v*100,1)} %</td></tr>`).join('') || '<tr><td colspan="2">—</td></tr>';
    document.getElementById('detailTable').innerHTML = `
      <tr><th>S7b adequacy</th><th>Value</th></tr>
      <tr><td>Score basis</td><td>adequacy (O-3)</td></tr>
      <tr><td>Demand served (24/48/72 h mean)</td><td>${fmt((m.adequacy_served_frac||0)*100,2)}%</td></tr>
      <tr><td>Firm shortfall, island alone</td><td>${fmt(m.adequacy_required_import_before_tie_mw,1)} MW</td></tr>
      <tr><td>Import not covered by tie</td><td>${fmt(m.adequacy_required_import_mw,1)} MW</td></tr>
      <tr><td>Held-fabric endurance</td><td>${adqEndurance(m)}</td></tr>
      <tr><td>Design basis (A-W5-f, assumed)</td><td>${fmt(m.weighted_score,1)} &middot; ${m.adequacy_branch}</td></tr>
      <tr><td>Conservative case (all modules lost)</td><td>${fmt(adqCons(m),1)}</td></tr>
      <tr><td>Island collapsed (A5.3)</td><td>${m.andes_collapsed ? 'Yes &mdash; score 0' : 'No'}</td></tr>
      <tr><td>ANDES validated</td><td>${m.andes_validated ? 'Yes' : 'No'}</td></tr>
      <tr><th colspan="2">Final bank SOC</th></tr>
      ${bankRows}`;
  };

  if (typeof renderArchDiff === 'function') {
    const baseDiff = renderArchDiff;
    renderArchDiff = function (run) {
      baseDiff(run);
      if (!isAdequacy(run)) return;
      const A = ARCH === 'A' ? run : INDEX.A[run.combo_label + '__' + run.scenario];
      const B = ARCH === 'B' ? run : INDEX.B[run.combo_label + '__' + run.scenario];
      const grid = document.querySelector('#archDiff .ad-grid');
      if (!A || !B || !grid) return;
      const cells = [['Overall', m => m.weighted_score], ['Served /40', m => m.ad_unserved],
                     ['Import /30', m => m.ad_import], ['Endurance /30', m => m.ad_endurance],
                     ['Conservative', m => adqCons(m)]];
      grid.innerHTML = cells.map(([lab, f]) => {
        const a = f(A.metrics), b = f(B.metrics);
        if (a == null || b == null) return `<div class="ad-cell"><span>${lab}</span><em>n/a</em><b class="eq">—</b></div>`;
        const d = b - a, cls = Math.abs(d) < 0.05 ? 'eq' : (d > 0 ? 'up' : 'dn');
        return `<div class="ad-cell"><span>${lab}</span><em>A ${fmt(a,1)} · B ${fmt(b,1)}</em>
          <b class="${cls}">${d > 0.049 ? '+' : ''}${fmt(d,1)}</b></div>`;
      }).join('');
    };
  }

  // Heatmap: two S7b adequacy views.  Other scenarios show a gap (absent, not zero).
  const addAdq = (rows, runsObj) => rows.forEach(r => {
    const x = runsObj[r.run_id];
    const ok = x && isAdequacy(x);
    r.adq_design = ok ? x.metrics.weighted_score : null;
    r.adq_cons = ok ? adqCons(x.metrics) : null;
  });
  if (typeof DATA !== 'undefined') { for (const a in DATA) addAdq(DATA[a].summary, DATA[a].runs); }
  else addAdq(summary, runs);
  const sel = document.getElementById('heatmapMetric');
  if (sel && !sel.querySelector('option[value="adq_design"]')) {
    sel.insertAdjacentHTML('beforeend',
      '<option value="adq_design">S7b adequacy, design basis (/100)</option>' +
      '<option value="adq_cons">S7b adequacy, conservative case (/100)</option>');
  }
})();

// Init
renderRankings();
renderHeatmap();
if (combos.length) {
  smrSelect.value = combos[0].smr;
  fastSelect.value = combos[0].fast;
  essSelect.value = combos[0].ess;
}
if (scenarios.length) scenarioSelect.value = scenarios[0];
updateDashboard();
""")

    html.append("</script>\n</body>\n</html>")

    # Write output
    html_str = "\n".join(html)
    _at = ARCH_TEXT[_arch]
    for _k, _v in (("{ARCH_BANNER}", _at["banner"]), ("{ARCH_SHORT_UC}", _at["short"].upper()),
                   ("{ARCH_SHORT}", _at["short"]), ("{ARCH_CHIP}", _at["chip"]),
                   ("{TIE_REGION}", _tie_region), ("{TIE_C}", _tie_cval),
                   ("{N_SCEN}", str(len(scenarios_list))), ("{N_RUNS}", str(len(all_runs))),
                   # L-5: the chart's threshold lines come from the model's constants
                   ("{F_NOM}", f"{FREQ_NOMINAL:.1f}"), ("{F_NERC}", f"{FREQ_NERC_ALERT:.1f}"),
                   ("{F_UFLS1}", f"{FREQ_UFLS_S1:.1f}"), ("{F_UFLS2}", f"{FREQ_UFLS_S2:.1f}"),
                   ("{F_GENTRIP}", f"{FREQ_GEN_TRIP:.1f}")):
        html_str = html_str.replace(_k, _v)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_str)

    size_mb = len(html_str.encode("utf-8")) / 1024 / 1024
    print(f"\n  Dashboard saved: {output_path}")
    print(f"  Size: {size_mb:.1f} MB")
    return output_path


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    # M-5 (code audit, 16 Oct 2026): run directly, this module used to sweep on
    # andes_base_v13's v10 frequency pass (no v12 physics, no relay charging, no
    # acache) and label the page v13.  The v13 pipeline patches the pass in;
    # import it first and refuse to run if the patch is not in place.
    import v13_full_pipeline as _pipe
    import smr_bess_sim_v13 as _sim
    if _sim.andes_frequency_pass is not _pipe.v12_frequency_pass:
        raise SystemExit("generate_dashboard_v13: the v13 frequency pass is not installed; "
                         "refusing to run a v13-labelled batch on the v10 engine")
    quick = "--quick" in sys.argv
    from_csv = "--from-csv" in sys.argv
    parallel = "--parallel" in sys.argv

    if parallel:
        for arg in sys.argv:
            if arg.startswith("--parallel="):
                try:
                    workers = int(arg.split("=")[1])
                except ValueError:
                    workers = None
                break
        else:
            workers = None
        from andes_base_v13 import enable_parallel
        enable_parallel(workers)

    if from_csv:
        print("  --from-csv mode not yet implemented; run full batch")
        return

    all_runs = run_all(quick=quick)
    rankings = build_rankings(all_runs)
    summary_data = build_summary(all_runs)

    output_path = os.path.join(OUTPUT, f"scenario_dashboard_{DASHBOARD_VERSION}.html")
    generate_html(all_runs, rankings, summary_data, output_path)

    print(f"\n{'='*100}")
    print(f"  Done! Open {output_path} in a browser.")
    print(f"{'='*100}\n")


if __name__ == "__main__":
    main()
