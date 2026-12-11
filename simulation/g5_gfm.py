#!/usr/bin/env python3
"""
g5_gfm.py -- Track G, G5 (6 Oct 2026): the grid-forming catalogue option at one
campus size, one architecture arm.

Nathan: "a full run of both architectures, all SMR/ESS iterations, all campus
sizes", with the G2 minimum grid-forming inverter added as a 10th slow-storage
option.  The 81 grid-following combinations run through g3_catalogue.py; this
driver runs the 12 grid-forming ones:

    3 reactors x {SkelGrid 24 MW, CleanSource 42.5 MW, both, NO fast layer}
    x the G2 minimum grid-forming inverter for that reactor and campus size
    (battery energy = 2 h x inverter, the 0.5 C floor that governed every G2 point)

Combo ids 82-93 (82 + 4*reactor + fast), so they never collide with 1-81.
Store: full/runs_{ARCH}_h{N}_gfm -- a store of its own at every size,
including 8 halls, so the sweep of record (full/runs, full/runs_B) is never
written to.  Every record carries campus_halls, campus_mw, architecture,
gfm_mw and gfm_peak_pu.

The switch (andes_v13.GFM_SLOW_DEFAULT_MW) is set per run by the pipeline from
the ESS object's `gfm` flag and cleared in a finally block; regression check
`gfm_option_switch` guards it.  Grid-formed runs use the 1/240 s step, ~6x the
cost of a catalogue run.

ENV  ARCHITECTURE A|B   CAMPUS_HALLS 6..11   WORKERS   T_BUDGET   ONLY=combo,scen (debug)
"""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, json, time
import multiprocessing as mp

T_BUDGET = float(os.environ.get("T_BUDGET", "1e18"))
WORKERS = int(os.environ.get("WORKERS", str(max(1, mp.cpu_count() - 1))))
T0 = time.monotonic()
sys.path.insert(0, _HERE_)
import arch_v13
import campus_scale as _cs
from v13_full_pipeline import sim, dash
RUN_CONFIG = arch_v13.published_config_guard("g5_gfm", campus="any")   # M-4

# G2 minimum grid-forming inverter, MW of power conversion (never a reactor rating).
# 6-10 / 7-11 from Track G/G2_size_ladders.md section 2; the three G5 points
# (NuScale and BWRX-300 at 11 halls, Natrium at 6) from Track G/G5_ladders.md.
G2_MIN = {
    # A1.9 re-run (15 Oct 2026, GPU 199.9 MW / 8 halls = 237.29 MW, checkpoint 58.7 MW).
    # Was BWRX-300 200/250/275/300/300 (5 Oct), then 225/250/275/325/325 (audit, 62.1 MW
    # checkpoint, withdrawn); Natrium 225/200/200/175/175 at 7-11 (5 Oct).
    "make_nuscale_set1": {6: 50, 7: 50, 8: 50, 9: 50, 10: 50, 11: None},
    "make_bwrx300":      {6: 200, 7: 250, 8: 275, 9: 300, 10: 350, 11: None},
    "make_natrium":      {6: None, 7: 225, 8: 225, 9: 200, 10: 200, 11: 175},
}
_g5 = os.path.join(_HERE_, "Track G", "g5_minima.json")
if os.path.isfile(_g5):
    for k, v in json.load(open(_g5)).items():
        r, h = k.split("|"); G2_MIN[r][int(h)] = v

# Final processes (18 Oct 2026): a DESIGN-VALUE study beside the minimum.
#   G5_DESIGN_MW="make_nuscale_set1=50"  runs only that reactor's four combos with the
#   given inverter rating, into full/runs_{A,B}_h{N}_gfm_design (the stores of record
#   are not touched).  Used when the G2 minimum passes its ladder but not the
#   scenarios of record (NuScale 6-8 halls, 25 MW).
_DESIGN = dict(kv.split("=") for kv in os.environ.get("G5_DESIGN_MW", "").split(",") if kv)
_DESIGN = {k: float(v) for k, v in _DESIGN.items()}

ARCH = arch_v13.current()
N = _cs.N_HALLS
RUNS_DIR = _os_.path.join(_HERE_, "full", f"runs_{ARCH}_h{N}_gfm" + ("_design" if _DESIGN else ""))
os.makedirs(RUNS_DIR, exist_ok=True)


def make_fast_none():
    """No fast layer -- the G2 design (finding 1)."""
    return None, None


dash.FAST_LABELS["make_fast_none"] = "No fast layer"
FASTS = list(dash.ALL_FAST_FACTORIES) + [make_fast_none]


def make_gfm_factory(mw, tag="G2 min"):
    def f():
        e = sim.ESS(f"Grid-forming inverter (G2 minimum)\n{mw:.0f} MW / {2 * mw:.0f} MWh",
                    "medium", float(mw), 2.0 * float(mw), 20.0, 0.935, "#3fb950")
        e.gfm = True
        return [e]
    f.__name__ = f"make_ess_gfm_{int(mw)}"
    dash.ESS_LABELS[f.__name__] = f"Grid-forming {mw:.0f} MW / {2 * mw:.0f} MWh ({tag})"
    return f


COMBOS = {}
for i, smr_f in enumerate(dash.ALL_SMR_FACTORIES):
    if _DESIGN and smr_f.__name__ not in _DESIGN:
        continue
    mw = _DESIGN.get(smr_f.__name__) or G2_MIN[smr_f.__name__].get(N)
    if mw is None:
        raise SystemExit(f"no G2 minimum for {smr_f.__name__} at {N} halls -- run the ladder first")
    for j, fast_f in enumerate(FASTS):
        COMBOS[82 + 4 * i + j] = (smr_f, fast_f,
                                  make_gfm_factory(mw, "design" if _DESIGN else "G2 min"), mw)

SCENARIOS, SKIPPED = [], []
for _fn in dash.ALL_SCENARIOS:
    _name = _fn()["short_name"]
    if arch_v13.applies(_name, ARCH):
        SCENARIOS.append((arch_v13.arch_scenario(_fn, ARCH), _name))
    else:
        SKIPPED.append(_name)

_net_cache = {}
def _get_net(smr_f, smr_name):
    if smr_name not in _net_cache:
        _net_cache[smr_name] = (dash.build_network_v6(smr_f().rated_mw)
                                if dash._PP_AVAILABLE else None)
    return _net_cache[smr_name]

# H-4 (code audit, 16 Oct 2026): the one sanitiser lives in arch_v13; this
# driver used to carry its own copy (one of five, and one had drifted).
from arch_v13 import safe_run_name, _BAD_FS_CHARS   # noqa: E402
def _fp(combo_id, sc_name):
    return os.path.join(RUNS_DIR, safe_run_name(combo_id, sc_name))


def work(task):
    combo_id, sc_i = task
    smr_f, fast_f, ess_f, mw = COMBOS[combo_id]
    sc_fn, sc_name = SCENARIOS[sc_i]
    smr_name = dash._label(smr_f, dash.SMR_LABELS)
    fast_name = dash._label(fast_f, dash.FAST_LABELS)
    ess_name = dash._label(ess_f, dash.ESS_LABELS)
    try:
        rd = dash.collect_run_data(smr_f, fast_f, ess_f, sc_fn,
                                   _get_net(smr_f, smr_name), combo_id,
                                   smr_name, fast_name, ess_name)
        rd["architecture"] = ARCH
        rd["architecture_label"] = arch_v13.LABELS[ARCH]
        rd["campus_halls"] = N
        rd["campus_mw"] = round(_cs.campus_mw(), 2)
        g = (rd.get("andes_relay") or {}).get("gfm") or {}
        rd["gfm_mw"] = float(mw)
        rd["gfm_peak_pu"] = g.get("peak_pu")
        rd["gfm_option"] = "G5"
        rd["run_config"] = RUN_CONFIG          # M-4
        return combo_id, sc_name, rd, None
    except Exception as e:
        import traceback
        return combo_id, sc_name, None, f"{type(e).__name__}: {e}\n" + traceback.format_exc(limit=6)


def main():
    print("=" * 78, flush=True)
    print(f"G5 grid-forming option | arch {ARCH} | {N} halls = {_cs.campus_mw():.2f} MW -> {RUNS_DIR}", flush=True)
    print("  " + "; ".join(f"{dash._label(c[0], dash.SMR_LABELS)}: {c[3]} MW" for k, c in COMBOS.items() if k % 4 == 2), flush=True)
    print(f"  combos {len(COMBOS)} x scenarios {len(SCENARIOS)} = {len(COMBOS) * len(SCENARIOS)} runs; workers {WORKERS}", flush=True)
    only = os.environ.get("ONLY")
    todo, done = [], 0
    for cid in COMBOS:
        for sc_i, (_fn, sc_name) in enumerate(SCENARIOS):
            if only and only != f"{cid},{sc_name.split(':')[0]}":
                continue
            if os.path.isfile(_fp(cid, sc_name)):
                done += 1
            else:
                todo.append((cid, sc_i))
    total = done + len(todo)
    print(f"done={done} todo={len(todo)} total={total}", flush=True)
    errs = 0
    if todo:
        with mp.Pool(WORKERS) as pool:
            for cid, sc_name, rd, err in pool.imap_unordered(work, todo):
                if err:
                    errs += 1; print(f"ERR {cid} {sc_name}: {err}", flush=True)
                else:
                    arch_v13.write_record(_fp(cid, sc_name), rd)
                    done += 1
                    print(f"[{done}/{total}] {cid:03d} {sc_name}: {rd.get('weighted_score')} "
                          f"{rd.get('verdict')} peak={rd.get('gfm_peak_pu')}", flush=True)
                if time.monotonic() - T0 > T_BUDGET:
                    pool.terminate(); print(f"BUDGET ({done} done)", flush=True); break
    print(f"\nG5 arm {ARCH} {N} halls: {done}/{total} written, {errs} errors, "
          f"{(time.monotonic() - T0) / 60:.1f} min", flush=True)
    # M-3 (code audit, 16 Oct 2026): an errored run is ABSENT from the store, and
    # the driver used to exit 0 regardless.  Exit non-zero so a script cannot
    # carry on to rankings over an incomplete grid.
    if errs:
        sys.exit(1)


if __name__ == "__main__":
    mp.freeze_support()
    main()
