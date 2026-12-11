#!/usr/bin/env python3
"""Resume-capable parallel runner for the full 567-run v12 batch."""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, json, time
import multiprocessing as mp
T_BUDGET = float(os.environ.get("T_BUDGET", "1e18"))  # unlimited unless set
WORKERS = int(os.environ.get("WORKERS", str(max(1, mp.cpu_count() - 1))))
T0 = time.monotonic()

from v13_full_pipeline import sim, dash
import arch_v13
# M-4 (code audit, 16 Oct 2026): refuse a non-published environment (8 halls,
# ERCOT, A4E, pandapower + ANDES, published physics).  This driver is arm A only.
if arch_v13.current() != "A":
    raise SystemExit("run_v13_full writes the architecture-A sweep of record; "
                     "unset ARCHITECTURE, or use run_v13_arch.py for arm B")
RUN_CONFIG = arch_v13.published_config_guard("run_v13_full", campus="base")
RUNS_DIR = _os_.path.join(_HERE_, "full/runs")
os.makedirs(RUNS_DIR, exist_ok=True)

COMBOS = []
for smr_f in dash.ALL_SMR_FACTORIES:
    for fast_f in dash.ALL_FAST_FACTORIES:
        for ess_f in dash.ALL_ESS_FACTORIES:
            COMBOS.append((smr_f, fast_f, ess_f))

_net_cache = {}
def _get_net(smr_f, smr_name):
    if smr_name not in _net_cache:
        _net_cache[smr_name] = (dash.build_network_v6(smr_f().rated_mw)
                                if dash._PP_AVAILABLE else None)
    return _net_cache[smr_name]

# Windows forbids  \ / : * ? " < > |  in filenames.  The scenario short names
# contain a colon ("S1: AI Training Surge"), so the old builder produced
# `001__S1:_AI_Training_Surge.json`: on Windows that silently creates an NTFS
# alternate data stream instead of a file (and unzipping such a name fails with
# 0x80070057 / E_INVALIDARG), while WSL/OneDrive stores it as U+F03A.  Either
# way the resume check never matches and every run repeats.  Sanitise instead.
# H-4 (code audit, 16 Oct 2026): the one sanitiser lives in arch_v13; this
# driver used to carry its own copy (one of five, and one had drifted).
from arch_v13 import safe_run_name, _BAD_FS_CHARS   # noqa: E402


def _fp(combo_id, sc_name):
    return os.path.join(RUNS_DIR, safe_run_name(combo_id, sc_name))

def work(task):
    combo_id, sc_i = task
    smr_f, fast_f, ess_f = COMBOS[combo_id - 1]
    sc_fn = dash.ALL_SCENARIOS[sc_i]
    smr_name = dash._label(smr_f, dash.SMR_LABELS)
    fast_name = dash._label(fast_f, dash.FAST_LABELS)
    ess_name = dash._label(ess_f, dash.ESS_LABELS)
    try:
        rd = dash.collect_run_data(smr_f, fast_f, ess_f, sc_fn,
                                   _get_net(smr_f, smr_name), combo_id,
                                   smr_name, fast_name, ess_name)
        # H-5 (code audit, 16 Oct 2026): the sweep of record is architecture A,
        # and now says so -- readers no longer assume a missing label means A.
        import arch_v13
        rd["architecture"] = "A"
        rd["architecture_label"] = arch_v13.LABELS["A"]
        rd["run_config"] = RUN_CONFIG          # M-4: the conditions travel with the record
        return combo_id, sc_fn()["short_name"], rd, None
    except Exception as e:
        return combo_id, sc_fn()["short_name"], None, f"{type(e).__name__}: {e}"

def main():
    # 2026-09-25: this driver was module-level, which works on Linux (fork) but
    # raises RuntimeError on Windows (spawn): each child re-imports the module,
    # re-reaches mp.Pool and trips multiprocessing's bootstrap guard.  The sweep
    # had only ever run in a Linux sandbox, so nothing exercised it.  Everything
    # below is unchanged apart from indentation.
    todo = []
    done = 0
    for combo_id in range(1, len(COMBOS) + 1):
        for sc_i, sc_fn in enumerate(dash.ALL_SCENARIOS):
            sc_name = sc_fn()["short_name"]
            if arch_v13.resume_record_exists(_fp(combo_id, sc_name), combo_id,
                                             sc_name, "A", RUN_CONFIG):
                done += 1
            else:
                todo.append((combo_id, sc_i))

    _TOTAL = done + len(todo)      # F2-b: 8 scenarios x 81 combos = 648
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
                      f"{rd.get('weighted_score')} {rd.get('verdict')}", flush=True)
            if time.monotonic() - T0 > T_BUDGET:
                pool.terminate()
                print(f"BUDGET ({done} done)", flush=True)
                break
    print(f"\nsweep of record: {done}/{_TOTAL} written, {errs} errors", flush=True)
    # M-3 (code audit, 16 Oct 2026): an errored run is ABSENT from the store, and
    # the driver used to exit 0 regardless.  Exit non-zero so a script cannot
    # carry on to rankings over an incomplete grid.
    if errs:
        sys.exit(1)
    if done != _TOTAL:
        sys.exit(2)   # resumable budget stop, not a completed sweep


if __name__ == "__main__":
    mp.freeze_support()   # required for the Windows spawn start method
    main()
