#!/usr/bin/env python3
"""
export_csvs_v13.py — write batch_v13_full_results.csv and
batch_v13_full_rankings.csv from the run store (full/runs/*.json).

WHY THIS EXISTS
  The two CSVs used to be a side effect of whichever driver happened to run
  last, so after the 26 Sep 648-run sweep they still held the 567-run,
  7-scenario figures and disagreed with the dashboard.  Rankings are not
  re-derived here: build_rankings() / build_summary() are imported from
  generate_dashboard_v13, so the CSV and the HTML cannot drift apart.

SCHEMA NOTE (O-3: absent, not zeroed)
  S7b is scored on the ADEQUACY term set (unserved energy, required import,
  endurance) and carries none of the transient categories.  Those cells are
  written EMPTY, never 0 -- an empty cell means the term does not apply to
  that scenario, and `score_basis` says which term set produced the score.
  The original 19 columns are kept in their original order and position so
  anything reading the results CSV by name still works; the S7b columns are
  appended after them.

CONDITIONS (M-6, code audit 16 Oct 2026)
  Every row now says which architecture, campus size and S7b tie region it was
  computed under (rule 5), and a file holds ONE architecture and ONE campus
  size, or nothing is written.  The output name follows the store: full/runs
  writes the published batch_v13_full_*.csv; any other store writes
  batch_v13_<store>_*.csv, so pointing this at full/runs_B can no longer
  overwrite the sweep-of-record CSVs with arm-B data.

USAGE
  python export_csvs_v13.py
  python export_csvs_v13.py --runs full/runs_B --outdir .   # -> batch_v13_runs_B_*.csv
"""
import argparse, csv, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# original 19, order preserved
RESULT_COLS_LEGACY = [
    "run_id", "combo_id", "combo_label", "smr", "fast", "ess",
    "scenario", "title", "desc",
    "island_min", "scram_min", "reconnect_min",
    "cb_tripped", "cb_trip_min",
    "weighted_score", "verdict",
    "andes_collapsed", "collapse_reason", "elapsed_s",
]
# appended after the sweep split
RESULT_COLS_NEW = [
    "score_basis", "scenario_weight", "outage_mode",
    "cat_power", "cat_freq", "cat_volt", "cat_therm", "cat_ess",
    "cat_adequacy", "ad_unserved", "ad_import", "ad_endurance",
    "adequacy_served_frac", "adequacy_required_import_mw",
    "adequacy_endurance_h", "adequacy_branch",
    "weighted_score_optimistic", "andes_validated",
]
# M-6: the conditions each row was computed under, appended after the rest
RESULT_COLS_COND = ["architecture", "campus_halls", "s7b_tie_region"]
RESULT_COLS = RESULT_COLS_LEGACY + RESULT_COLS_NEW + RESULT_COLS_COND

RANK_COLS = [
    "rank", "combo_label", "smr", "fast", "ess",
    "avg_score", "min_score", "std_score",
    "n_scenarios", "n_pass", "n_degraded", "n_fail",
    "avg_power", "avg_freq", "avg_volt", "avg_therm", "avg_ess",
    "n_cat_scored", "n_adequacy_scored", "weight_total", "avg_score_basis",
    "architecture", "campus_halls",                                  # M-6
]

_METRIC_COLS = {
    "cat_power", "cat_freq", "cat_volt", "cat_therm", "cat_ess",
    "cat_adequacy", "ad_unserved", "ad_import", "ad_endurance",
    "adequacy_served_frac", "adequacy_required_import_mw",
    "adequacy_endurance_h", "andes_validated",
}


def load_runs(runs_dir):
    files = sorted(glob.glob(os.path.join(runs_dir, "*.json")))
    if not files:
        raise SystemExit(f"no run files under {runs_dir}")
    runs = [json.load(open(f, encoding="utf-8")) for f in files]
    runs.sort(key=lambda r: (r["combo_id"], r["scenario"]))
    return runs


def cell(run, col):
    if col in _METRIC_COLS:
        v = (run.get("metrics") or {}).get(col)
    else:
        v = run.get(col)
    return "" if v is None else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(HERE, "full", "runs"))
    ap.add_argument("--outdir", default=HERE)
    a = ap.parse_args()

    import generate_dashboard_v13 as dash

    runs = load_runs(a.runs)
    combos = sorted({r["combo_label"] for r in runs})
    scens = sorted({r["scenario"] for r in runs})
    print(f"loaded {len(runs)} runs  |  {len(combos)} combos x {len(scens)} scenarios")
    # M-3 (code audit, 16 Oct 2026): this printed a NOTE and carried on, so an
    # errored run dropped silently out of its combo's mean.
    if len(combos) * len(scens) != len(runs):
        raise SystemExit(f"grid is not complete: {len(runs)} runs, "
                         f"{len(combos)}x{len(scens)}={len(combos)*len(scens)} expected")
    # M-6: one architecture and one campus size per file, each stated on every row
    arch = {r.get("architecture") for r in runs}
    halls = {r.get("campus_halls") for r in runs}
    if None in arch or len(arch) != 1:
        raise SystemExit(f"architecture labels {sorted(map(str, arch))}: a file holds one "
                         "architecture, and every record must carry its label")
    if None in halls or len(halls) != 1:
        raise SystemExit(f"campus sizes {sorted(map(str, halls))}: a file holds one campus "
                         "size, and every record must carry it")
    arch, halls = arch.pop(), halls.pop()

    rankings = dash.build_rankings(runs)      # M-3: refuses unequal scenario sets

    store = os.path.basename(os.path.normpath(a.runs))
    stem = "batch_v13_full" if store == "runs" else f"batch_v13_{store}"
    rp = os.path.join(a.outdir, f"{stem}_results.csv")
    with open(rp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=RESULT_COLS, extrasaction="ignore")
        w.writeheader()
        for r in runs:
            w.writerow({c: cell(r, c) for c in RESULT_COLS})
    print(f"wrote {rp}  ({len(runs)} rows, {len(RESULT_COLS)} cols)")

    kp = os.path.join(a.outdir, f"{stem}_rankings.csv")
    with open(kp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=RANK_COLS, extrasaction="ignore")
        w.writeheader()
        for rk in rankings:
            row = {c: ("" if rk.get(c) is None else rk.get(c)) for c in RANK_COLS}
            ncs = rk.get("n_category_scored") or {}
            vals = sorted(set(ncs.values()))
            row["n_cat_scored"] = vals[0] if len(vals) == 1 else ";".join(
                f"{k}={v}" for k, v in sorted(ncs.items()))
            row["architecture"], row["campus_halls"] = arch, halls
            w.writerow(row)
    print(f"wrote {kp}  ({len(rankings)} rows)")

    top = rankings[0]
    print(f"\n  #1  {top['avg_score']}  {top['combo_label']}")
    by_smr = {}
    for rk in rankings:
        by_smr.setdefault(rk["smr"], []).append(rk["avg_score"])
    for smr, ss in sorted(by_smr.items(), key=lambda kv: -max(kv[1])):
        print(f"  {smr:<24} best {max(ss):5.2f}  mean {sum(ss)/len(ss):5.2f}  n={len(ss)}")


if __name__ == "__main__":
    main()
