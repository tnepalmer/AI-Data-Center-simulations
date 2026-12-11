#!/usr/bin/env python3
"""
r_resweep.py -- Track R (Refinement) re-sweep, 24 Oct 2026: the expert panel's model
fixes on -- R-1 Natrium one tank-fed turbine, R-2 like-for-like trips, R-3 reactor
headroom, R-5 PSU dropout, R-7 honest power flow, R-8 BusFreq + 500 ms ROCOF, R-9
supercapacitor energy and the fast-layer energy limit, R-12 one Q/P table, R-13 ERCOT.
Same machinery as fp_resweep2.py (22 Oct).  Run on the 16-thread PC from the
Current V13 folder, AFTER fp_presentation.py:

    python r_resweep.py                  (WORKERS defaults to 15)
    set WORKERS=12 & python r_resweep.py

WHAT IT DOES, IN ORDER  (each step logs to logs/r_<TAG>_<step>.log;
re-running the script resumes -- a finished step leaves logs/r_<TAG>_<step>.done)

R-9b RE-RUN (25 Oct 2026, TAG 20261025): the 24 Oct run (TAG 20261024, physics 5048d542bc)
finished, but 12 NuScale S7a/S7b runs per 8-hall store were solver failures scored as
collapses: the fast-layer energy cutoff lowered Imax as well as Imaxr, making
Iqmax = sqrt(Imax^2 - Ipcmd^2) NaN.  Fixed (physics 27c8742bf6); every store is
re-run, the R1 stores are moved to full/<store>_R1stale_20261025, the inverter
ladders are kept (fp_ladders.FP_EQUIV: the ladders never attach the cutoff).

R3 RE-RUN (25 Oct, TAG 20261025b, physics aee83053b6): R-16a, reactive-balanced
pre-island dispatch.  With R-12's GPU Q the tie was importing ~30-40 Mvar when it
opened, and at 9-11 halls the island's voltage collapsed in 0.3 s (scored as
collapses).  The R2 run was stopped; its stores go to full/<store>_R2stale_20261025;
the ladders are re-derived (the balance acts on every ladder build).

  0. preflight   the published-configuration guard (all four Final-processes
                 switches on, physics fingerprint = PUBLISHED_PHYSICS_FP) and a
                 one-off REGF1L code generation before any worker pool exists
  1. regression  the full suite; the script stops if any check fails
  2. backup      every live store full/<store> is MOVED to
                 full/<store>_R1stale_20261025 (kept, never deleted; the FP2
                 stores of record stay in full/<store>_pre_R_20261024) and the
                 store starts empty -- every scenario changes (BusFreq scoring
                 and the Q/P table act on every run), so nothing is kept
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
  7. studies     r_studies.py: the Track R studies that are not scored scenarios
                 (Natrium turbine trip with a grid-forming inverter, the 154 MW
                 job launch, the 141 MW post-trip checkpoint drop, the oscillation
                 sweep, the scram with a healthy tie, no-PFR and design-day
                 sensitivities) and FP-7's fault study on the new physics

Nothing here rebuilds a dashboard, a CSV or the map: that is done from the new
stores afterwards, and the old stores stay beside them for the comparison.
"""
import os, sys, json, glob, time, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
TAG = "20261025b"         # R3 re-run (25 Oct, R-16a).  Earlier runs: r_20261024_* (R1), r_20261025_* (R2, stopped).
BACKUP_SUFFIX = "_R2stale_20261025"   # the R2 stores (27c8742bf6, partial), kept; R1 in *_R1stale_20261025; the FP2 stores of
                                    # record stay in *_pre_R_20261024 for r_rebuild.py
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
    return os.path.isfile(os.path.join(LOGS, f"r_{TAG}_{step}.done"))


def mark(step):
    open(os.path.join(LOGS, f"r_{TAG}_{step}.done"), "w").write(time.ctime())


def run(step, args, env=None):
    log = os.path.join(LOGS, f"r_{TAG}_{step}.log")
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
    cfg = arch_v13.published_config_guard("r_resweep", campus="any")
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
            dst = os.path.join(FULL, f"{store}{BACKUP_SUFFIX}")
            if os.path.isdir(src) and not os.path.isdir(dst):
                shutil.move(src, dst)
            os.makedirs(src, exist_ok=True)
        mark("backup")
        print(f"stores moved to *{BACKUP_SUFFIX}", flush=True)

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
    # 7. Track R studies, then FP-7's fault / CCT and N-1 on the new physics
    if not done("studies"):
        run("studies", ["r_studies.py"])
        mark("studies")
    if not done("fp7"):
        run("fp7", ["fp7_studies.py"], {"FP7_TAG": "_R"})
        mark("fp7")
    print("Track R re-sweep complete.  Next: python r_rebuild.py", flush=True)


if __name__ == "__main__":
    main()
