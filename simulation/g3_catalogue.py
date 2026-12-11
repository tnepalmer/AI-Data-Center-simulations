#!/usr/bin/env python3
"""
g3_catalogue.py — Track G G3 (5 Oct 2026): the 81-combination catalogue at one
campus size, one architecture arm.  A copy of run_v13_arch.py with two changes:
the run store is full/runs_{ARCH}_h{N} (CAMPUS_HALLS=N, never 8 -- the 8-hall
stores already exist and are not written to), and every record is stamped with
campus_halls / campus_mw.  Original docstring follows.

run_v13_arch.py — sweep one ARCHITECTURE arm.  Resume-capable, parallel.

  ARCHITECTURE=A  python run_v13_arch.py     -> full/runs_A   (the CONTROL)
  ARCHITECTURE=B  python run_v13_arch.py     -> full/runs_B   (the new data)

A SIBLING OF run_v13_full.py, NOT A REPLACEMENT.  `run_v13_full.py` produced
the 648-run sweep of record and is left byte-identical so that record stays
auditable.  This driver differs from it in exactly three ways:

  1. the scenario factory is wrapped by `arch_v13.arch_scenario`
  2. the run store is per-arm (`full/runs_A` / `full/runs_B`), so `full/runs`
     -- the sweep of record -- is never written to
  3. scenarios the architecture does not have are skipped, not run as nulls

WHY ARM A IS WORTH 66 MINUTES OF MACHINE TIME
  Arm A is the control.  The wrapper is designed to be inert for arm A, and
  `verify_arch_control.py` checks that claim by comparing full/runs_A against
  the stored full/runs record by record.  If arm A reproduces, the architecture
  plumbing is PROVEN not to have changed anything, and every difference in arm
  B is physics.  Without the control, arm B's numbers are unfalsifiable -- there
  would be no way to tell a real islanding penalty from a plumbing artefact.
  Arm A should also be the CHEAP run: `acache` already holds the ANDES windows
  it needs, so most of its cost is cache hits.  Arm B will mostly miss.

ENV
  ARCHITECTURE  A or B          (default A)
  WORKERS       int             (default cpu_count - 1)
  T_BUDGET      seconds         (default unlimited)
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
if _cs.is_base():
    raise SystemExit("g3_catalogue: CAMPUS_HALLS must be set and != 8 (the 8-hall stores are the record)")
from v13_full_pipeline import sim, dash
RUN_CONFIG = arch_v13.published_config_guard("g3_catalogue", campus="scaled")   # M-4

ARCH = arch_v13.current()
RUNS_DIR = _os_.path.join(_HERE_, *(arch_v13.runs_dirname(ARCH) + "_" + _cs.tag()).split("/"))
os.makedirs(RUNS_DIR, exist_ok=True)

COMBOS = []
for smr_f in dash.ALL_SMR_FACTORIES:
    for fast_f in dash.ALL_FAST_FACTORIES:
        for ess_f in dash.ALL_ESS_FACTORIES:
            COMBOS.append((smr_f, fast_f, ess_f))

# Scenario list for THIS arm, with the architecture wrapper applied and the
# not-applicable ones dropped.  Index into this list, not into ALL_SCENARIOS.
SCENARIOS = []
SKIPPED = []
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

# Same Windows filename rule as run_v13_full.py -- scenario short names contain
# a colon, which NTFS turns into an alternate data stream instead of a file.
# H-4 (code audit, 16 Oct 2026): the one sanitiser lives in arch_v13; this
# driver used to carry its own copy (one of five, and one had drifted).
from arch_v13 import safe_run_name, _BAD_FS_CHARS   # noqa: E402


def _fp(combo_id, sc_name):
    return os.path.join(RUNS_DIR, safe_run_name(combo_id, sc_name))


def work(task):
    combo_id, sc_i = task
    smr_f, fast_f, ess_f = COMBOS[combo_id - 1]
    sc_fn, sc_name = SCENARIOS[sc_i]
    smr_name = dash._label(smr_f, dash.SMR_LABELS)
    fast_name = dash._label(fast_f, dash.FAST_LABELS)
    ess_name = dash._label(ess_f, dash.ESS_LABELS)
    try:
        rd = dash.collect_run_data(smr_f, fast_f, ess_f, sc_fn,
                                   _get_net(smr_f, smr_name), combo_id,
                                   smr_name, fast_name, ess_name)
        # Stamp the architecture onto the record.  Until now the architecture
        # lived only in prose and captions; a figure whose conditions are not in
        # its own data cannot be checked later.
        rd["architecture"] = ARCH
        rd["architecture_label"] = arch_v13.LABELS[ARCH]
        rd["campus_halls"] = _cs.N_HALLS
        rd["campus_mw"] = round(_cs.campus_mw(), 2)
        rd["run_config"] = RUN_CONFIG          # M-4
        return combo_id, sc_name, rd, None
    except Exception as e:
        import traceback
        return combo_id, sc_name, None, f"{type(e).__name__}: {e}\n" + \
                                        traceback.format_exc(limit=6)


def main():
    print("=" * 78, flush=True)
    print(arch_v13.describe(ARCH), flush=True)
    print(f"  campus: {_cs.N_HALLS} halls = {_cs.campus_mw():.2f} MW  -> {RUNS_DIR}", flush=True)
    print(f"  combos: {len(COMBOS)}   scenarios this arm: {len(SCENARIOS)}"
          f"   -> {len(COMBOS) * len(SCENARIOS)} runs", flush=True)
    if SKIPPED:
        print(f"  SKIPPED (not applicable to arm {ARCH}): {', '.join(SKIPPED)}",
              flush=True)
    print(f"  workers: {WORKERS}", flush=True)
    print("=" * 78, flush=True)

    todo, done = [], 0
    for combo_id in range(1, len(COMBOS) + 1):
        for sc_i, (_fn, sc_name) in enumerate(SCENARIOS):
            if os.path.isfile(_fp(combo_id, sc_name)):
                done += 1
            else:
                todo.append((combo_id, sc_i))

    _TOTAL = done + len(todo)
    print(f"done={done} todo={len(todo)} total={_TOTAL}", flush=True)
    if not todo:
        print("ALL RUNS COMPLETE", flush=True); sys.exit(0)

    errs = 0
    with mp.Pool(WORKERS) as pool:
        for combo_id, sc_name, rd, err in pool.imap_unordered(work, todo):
            if err:
                errs += 1
                print(f"ERR {combo_id} {sc_name}: {err}", flush=True)
            else:
                arch_v13.write_record(_fp(combo_id, sc_name), rd)
                done += 1
                print(f"[{done}/{_TOTAL}] {combo_id:03d} {sc_name}: "
                      f"{rd.get('weighted_score')} {rd.get('verdict')}",
                      flush=True)
            if time.monotonic() - T0 > T_BUDGET:
                pool.terminate()
                print(f"BUDGET ({done} done)", flush=True)
                break
    print(f"\narm {ARCH}: {done}/{_TOTAL} written, {errs} errors, "
          f"{(time.monotonic()-T0)/60:.1f} min", flush=True)
    if errs:
        print("  NON-CONVERGENCE OR ERRORS ARE A RESULT, NOT NECESSARILY A BUG "
              "-- arm B's S4 black start at 5 % rated with no utility is the "
              "expected candidate.  Read the traces before re-running.",
              flush=True)
    # M-3 (code audit, 16 Oct 2026): an errored run is ABSENT from the store, and
    # the driver used to exit 0 regardless.  Exit non-zero so a script cannot
    # carry on to rankings over an incomplete grid.
    if errs:
        sys.exit(1)


if __name__ == "__main__":
    mp.freeze_support()
    main()
