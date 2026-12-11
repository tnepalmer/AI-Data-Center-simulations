#!/usr/bin/env python3
"""
fp_resweep2.py -- Final processes, batch 2 re-sweep (22 Oct 2026): FP-9, 10, 11, 12,
13, 18, 19 on.  Same machinery as fp_resweep.py (17 Oct).  Run on the 16-thread PC
from the Current V13 folder:

    python fp_resweep2.py                (WORKERS defaults to 15)
    set WORKERS=12 & python fp_resweep2.py

WHAT IT DOES, IN ORDER  (each step logs to logs/fp_20261022_<step>.log;
re-running the script resumes -- a finished step leaves logs/fp_20261022_<step>.done)

  0. preflight   the published-configuration guard (all four Final-processes
                 switches on, physics fingerprint = PUBLISHED_PHYSICS_FP) and a
                 one-off REGF1L code generation before any worker pool exists
  1. regression  the full suite; the script stops if any check fails
  2. backup      every live store full/<store> is MOVED to
                 full/<store>_pre_FP_20261017 (kept, never deleted) and the
                 store starts empty -- every scenario changes (the OLTC acts on
                 every dispatch step), so nothing is kept
  3. ladders     fp_ladders.py: the Track G inverter minima under the new
                 physics -> Track G/g5_minima.json (read by g5_gfm, g4_economics
                 and gen_trackG_dash)
  4. sweeps      the 25 stores, 9,018 runs:
                   run_v13_full                 full/runs              648
                   run_v13_arch  A / B          full/runs_A, runs_B    648 / 567
                   g3_catalogue  A / B x 6,7,9,10,11 halls             648 / 567 each
                   g5_gfm        A / B x 6..11 halls (G2 minimum)      96 / 84 each
  5. count       every store complete, 0 error records
  6. regression  the suite again, on the new stores

Nothing here rebuilds a dashboard, a CSV or the map: that is done from the new
stores afterwards, and the old stores stay beside them for the comparison.
"""
import os, sys, json, glob, time, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
TAG = "20261022"
LOGS = os.path.join(HERE, "logs")
FULL = os.path.join(HERE, "full")
WORKERS = os.environ.get("WORKERS", "15")
PY = sys.executable

SWEEPS = ([("runs", "run_v13_full.py", {})]
          + [(f"runs_{a}", "run_v13_arch.py", {"ARCHITECTURE": a}) for a in "AB"]
          + [(f"runs_{a}_h{h}", "g3_catalogue.py", {"ARCHITECTURE": a, "CAMPUS_HALLS": str(h)})
             for a in "AB" for h in (6, 7, 9, 10, 11)]
          + [(f"runs_{a}_h{h}_gfm", "g5_gfm.py", {"ARCHITECTURE": a, "CAMPUS_HALLS": str(h)})
             for a in "AB" for h in (6, 7, 8, 9, 10, 11)])
EXPECTED = {s: (96 if s.endswith("_gfm") and "_A_" in s else
                84 if s.endswith("_gfm") else
                567 if s.startswith("runs_B") else 648) for s, _, _ in SWEEPS}


def done(step):
    return os.path.isfile(os.path.join(LOGS, f"fp_{TAG}_{step}.done"))


def mark(step):
    open(os.path.join(LOGS, f"fp_{TAG}_{step}.done"), "w").write(time.ctime())


def run(step, args, env=None):
    log = os.path.join(LOGS, f"fp_{TAG}_{step}.log")
    e = dict(os.environ, WORKERS=WORKERS, PYTHONUNBUFFERED="1", **(env or {}))
    print(f"[{time.strftime('%H:%M')}] {step}: {' '.join(args)}  -> {os.path.relpath(log)}", flush=True)
    with open(log, "a", encoding="utf-8") as fh:
        rc = subprocess.call([PY] + args, stdout=fh, stderr=subprocess.STDOUT, env=e, cwd=HERE)
    if rc != 0:
        raise SystemExit(f"{step} exited {rc}; see {log}.  Fix and re-run this script to resume.")


def main():
    os.makedirs(LOGS, exist_ok=True)
    t0 = time.time()

    # 0. preflight
    import arch_v13
    cfg = arch_v13.published_config_guard("fp_resweep", campus="any")
    print(f"published configuration: physics {cfg['physics_fp']}", flush=True)
    import fp_ladders
    fp_ladders.warm_up()
    print("REGF1L generated", flush=True)
    import rectload
    rectload.register()          # generates PQR's code before any worker pool exists
    print("PQR generated", flush=True)

    # 1. regression
    if not done("regression"):
        # the stores still hold the pre-FP records: store_integrity accepts their
        # run_config stamp only under this flag (and says so in its output)
        run("regression", ["run_v13_regression.py"], {"FP_RESWEEP_PENDING": "1"})
        mark("regression")

    # 2. backup
    if not done("backup"):
        for store, _, _ in SWEEPS:
            src = os.path.join(FULL, store)
            dst = os.path.join(FULL, f"{store}_pre_FP2_{TAG}")
            if os.path.isdir(src) and not os.path.isdir(dst):
                shutil.move(src, dst)
            os.makedirs(src, exist_ok=True)
        mark("backup")
        print(f"stores moved to *_pre_FP2_{TAG}", flush=True)

    # 3. ladders
    if not done("ladders"):
        run("ladders", ["fp_ladders.py", "--workers", WORKERS])
        mark("ladders")

    # 4. sweeps
    for store, driver, env in SWEEPS:
        step = f"sweep_{store}"
        if done(step):
            continue
        run(step, [driver], env)
        n = len(glob.glob(os.path.join(FULL, store, "*.json")))
        if n < EXPECTED[store]:
            raise SystemExit(f"{store}: {n} of {EXPECTED[store]} records -- re-run to resume")
        mark(step)
        print(f"   {store}: {n} records ({(time.time() - t0) / 3600:.1f} h)", flush=True)

    # 5. count
    bad = []
    for store, _, _ in SWEEPS:
        recs = glob.glob(os.path.join(FULL, store, "*.json"))
        errs = 0
        for p in recs:
            try:
                r = json.load(open(p, encoding="utf-8"))
                errs += r.get("weighted_score") is None
            except Exception:
                errs += 1
        if len(recs) != EXPECTED[store] or errs:
            bad.append(f"{store}: {len(recs)}/{EXPECTED[store]}, {errs} unreadable or unscored")
    total = sum(len(glob.glob(os.path.join(FULL, s, "*.json"))) for s, _, _ in SWEEPS)
    print(f"\n{total} records in {len(SWEEPS)} stores, {(time.time() - t0) / 3600:.1f} h", flush=True)
    if bad:
        print("INCOMPLETE:\n  " + "\n  ".join(bad), flush=True)
        sys.exit(3)
    mark("count")

    # 6. the suite again, on the NEW stores, with no allowance
    if not done("regression_after"):
        run("regression_after", ["run_v13_regression.py"])
        mark("regression_after")
    # 7. FP-7's fault / CCT and N-1 studies on the new physics (rectifier load on:
    #    the fault study now runs on the sweep's own constant-power basis)
    if not done("fp7"):
        run("fp7", ["fp7_studies.py"], {"FP7_TAG": "_FP2"})
        mark("fp7")
    print("Final-processes batch-2 re-sweep complete.", flush=True)


if __name__ == "__main__":
    main()
