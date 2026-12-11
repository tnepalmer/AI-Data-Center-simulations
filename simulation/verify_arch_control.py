#!/usr/bin/env python3
"""
verify_arch_control.py — prove the architecture plumbing is inert in arm A.

THE POINT
    Arm B's numbers are only interpretable if we know the architecture wrapper
    did not itself change anything.  Arm A is designed to be the sweep of
    record re-run through the new code path, so:

        full/runs_A  ==  full/runs     (score-for-score)

    If that holds, `arch_v13.arch_scenario` is PROVEN inert for arm A and every
    difference measured in arm B is physics.  If it does not hold, arm B must
    not be quoted until the discrepancy is explained -- a plumbing artefact and
    an islanding penalty are indistinguishable without this check.

    Run it AFTER arm A finishes and BEFORE reading arm B.

WHAT IS COMPARED
    Per run: weighted_score, verdict, score_basis, and every `cat_*` / `ad_*`
    scoring term.  Time series are NOT compared -- they are downsampled for
    JSON and a 1-sample shift would produce noise that says nothing about the
    scoring.  The scores are what the rankings and every published figure rest
    on, so they are the right invariant.

TOLERANCE
    Scores are stored to 1 decimal.  Exact equality is required by default;
    --tol relaxes it.  A genuine floating-point difference across the SAME
    machine and the SAME code path should be zero -- the 0.1 mHz cross-platform
    drift recorded in 00_INDEX_V13.md section 8 was between Linux and Windows,
    which is not this comparison.
"""
import argparse, glob, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TERMS = ("cat_power", "cat_freq", "cat_volt", "cat_therm", "cat_ess",
         "cat_adequacy", "ad_unserved", "ad_import", "ad_endurance", "raw_score")


def load(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        r = json.load(open(f, encoding="utf-8"))
        out[(r["combo_id"], r["scenario"])] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", default=os.path.join(HERE, "full", "runs"),
                    help="the sweep of record")
    ap.add_argument("--control", default=os.path.join(HERE, "full", "runs_A"),
                    help="arm A re-run")
    ap.add_argument("--tol", type=float, default=0.0)
    a = ap.parse_args()

    rec, ctl = load(a.record), load(a.control)
    print(f"record  {os.path.basename(a.record):<10} {len(rec)} runs")
    print(f"control {os.path.basename(a.control):<10} {len(ctl)} runs")

    only_rec = sorted(set(rec) - set(ctl))
    only_ctl = sorted(set(ctl) - set(rec))
    if only_rec:
        print(f"\n  {len(only_rec)} run(s) in the record but NOT in the control"
              f" -- arm A may be incomplete. e.g. {only_rec[:3]}")
    if only_ctl:
        print(f"\n  {len(only_ctl)} run(s) in the control but not the record"
              f" -- unexpected. e.g. {only_ctl[:3]}")

    shared = sorted(set(rec) & set(ctl))
    if not shared:
        sys.exit("ABORT: no runs in common -- has arm A been run?")

    diffs = defaultdict(list)
    for k in shared:
        r, c = rec[k], ctl[k]
        for field in ("weighted_score", "verdict", "score_basis"):
            rv, cv = r.get(field), c.get(field)
            if isinstance(rv, (int, float)) and isinstance(cv, (int, float)):
                if abs(rv - cv) > a.tol:
                    diffs[field].append((k, rv, cv))
            elif rv != cv:
                diffs[field].append((k, rv, cv))
        rm, cm = r.get("metrics") or {}, c.get("metrics") or {}
        for t in TERMS:
            if t in rm or t in cm:
                rv, cv = rm.get(t), cm.get(t)
                if isinstance(rv, (int, float)) and isinstance(cv, (int, float)):
                    if abs(rv - cv) > a.tol:
                        diffs[t].append((k, rv, cv))
                elif rv != cv:
                    diffs[t].append((k, rv, cv))

    print(f"\ncompared {len(shared)} runs on "
          f"{3 + len(TERMS)} fields, tolerance {a.tol}")
    if not diffs:
        print("\n  ALL FIELDS IDENTICAL.")
        print("  => arch_v13.arch_scenario is PROVEN INERT for arm A.")
        print("  => every difference measured in arm B is physics, not plumbing.")
        print("  Arm B may now be read.")
        return 0

    print("\n  DIFFERENCES FOUND -- arm B must NOT be quoted until explained:")
    for field, rows in sorted(diffs.items(), key=lambda kv: -len(kv[1])):
        print(f"    {field:<14} {len(rows)} run(s)")
        for k, rv, cv in rows[:3]:
            print(f"        combo {k[0]:>3} {k[1]:<40} record={rv} control={cv}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
