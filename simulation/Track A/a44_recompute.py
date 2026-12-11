#!/usr/bin/env python3
"""
A4.4 — recompute the design-axis statistic from the post-A4 sweep.

WHY THIS EXISTS
---------------
The fast-layer trade study reported a mean-score spread of 14.2 / 2.8 / 0.27
across all 567 runs (SMR / slow ESS / fast layer).  A4.0b found that 405 of
those 567 runs had an ANDES pass that simulated nothing — so the statistic was
computed over a majority of runs in which no storage device could have
influenced anything, because there was nothing to respond to.  It understated
every storage axis by construction.

A4.0b recommended dropping or re-scoping it.  **That recommendation is now
wrong**: those 405 runs are no longer inert, so the number must be RECOMPUTED,
not dropped.  This script does that, and reports the before/after side by side
so the correction is visible rather than silent.

It also reports the over-frequency margin distribution, which the sweep could
not produce at all before A4.0d.

Usage:  python3 a44_recompute.py [full/runs]
Author: Track A / A4.4
"""
import json
import os
import sys
import glob
from collections import defaultdict

RUNS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "full", "runs")

# The trade study's headline was computed over the DYNAMIC scenarios only —
# S2 and S7, the two that actually simulated something.  After A4.0c all seven
# are dynamic, so that subset is no longer special.  Both are reported.
OLD_DYNAMIC = ("S2", "S7")

# What the pre-A4 sweep reported, for side-by-side comparison.
PRIOR = {"all567": {"smr": 14.2, "ess": 2.8, "fast": 0.27},
         "dynamic": {"smr": 35.0, "ess": 3.0, "fast": 0.35}}


def load():
    rows = []
    for f in sorted(glob.glob(os.path.join(RUNS, "*.json"))):
        try:
            d = json.load(open(f))
        except Exception as e:
            print(f"  [skip] {os.path.basename(f)}: {type(e).__name__}")
            continue
        m = d.get("metrics") or {}
        rows.append(dict(
            smr=d.get("smr"), fast=d.get("fast"), ess=d.get("ess"),
            scenario=d.get("scenario", ""),
            tag=(d.get("scenario") or "").split(":")[0].strip(),
            score=d.get("weighted_score"), verdict=d.get("verdict"),
            f_max=m.get("andes_f_max_hz"),
            of_margin=m.get("andes_of_margin_hz"),
            of_trips=m.get("andes_of_trips"),
            of_stage=m.get("andes_of_first_stage"),
            f_min=m.get("f_min_hz"), dev=m.get("max_f_dev_hz"),
            validated=m.get("andes_validated"),
        ))
    return rows


def spread(rows, axis):
    """Mean weighted_score per level of `axis`; spread = max - min.

    This is the trade study's own statistic, reproduced exactly so the old and
    new numbers are comparable.  It answers: how many points of final score
    does moving along this design axis buy you, averaged over everything else?
    """
    by = defaultdict(list)
    for r in rows:
        if r["score"] is not None and r[axis]:
            by[r[axis]].append(r["score"])
    if len(by) < 2:
        return None, {}
    means = {k: sum(v) / len(v) for k, v in by.items()}
    return max(means.values()) - min(means.values()), means


def band(rows, key, lo, hi, n=12):
    vals = [r[key] for r in rows if r[key] is not None]
    if not vals:
        return "  (no data)"
    out = []
    for i in range(n):
        a = lo + (hi - lo) * i / n
        b = lo + (hi - lo) * (i + 1) / n
        c = sum(1 for v in vals if a <= v < b)
        out.append((a, b, c))
    mx = max(c for _, _, c in out) or 1
    return "\n".join(f"    {a:+7.3f} .. {b:+7.3f}  {'#' * int(38 * c / mx):<38} {c:4d}"
                     for a, b, c in out)


def main():
    rows = load()
    W = 92
    print("=" * W)
    print("A4.4  DESIGN-AXIS STATISTIC  --  recomputed on the post-A4 sweep")
    print("=" * W)
    print(f"\n  runs loaded: {len(rows)} of 567")
    if len(rows) < 567:
        print("  ⚠ INCOMPLETE SWEEP — the numbers below are provisional.")
    inert = [r for r in rows if (r["dev"] or 0) < 0.050]
    print(f"  runs with peak deviation < 50 mHz (the old 'inert' test): "
          f"{len(inert)} ({len(inert)/max(1,len(rows))*100:.0f} %)")
    print("    before A4.0c this was 405 of 567 = 71 %")

    for label, subset in (("ALL RUNS", rows),
                          ("S2 + S7 only (the pre-A4 'dynamic' subset)",
                           [r for r in rows if r["tag"] in OLD_DYNAMIC])):
        print("\n" + "-" * W)
        print(f"  {label}   n = {len(subset)}")
        print("-" * W)
        key = "all567" if label == "ALL RUNS" else "dynamic"
        print(f"  {'axis':<10}{'levels':>8}{'spread now':>13}{'spread before':>15}"
              f"{'change':>12}")
        for axis, nice in (("smr", "SMR"), ("ess", "slow ESS"), ("fast", "fast layer")):
            sp, means = spread(subset, axis)
            was = PRIOR[key][axis]
            if sp is None:
                print(f"  {nice:<10}{'—':>8}{'insufficient levels':>28}")
                continue
            print(f"  {nice:<10}{len(means):>8}{sp:>13.2f}{was:>15.2f}"
                  f"{sp - was:>+12.2f}")
        sp_smr = spread(subset, "smr")[0]
        sp_fast = spread(subset, "fast")[0]
        if sp_smr and sp_fast:
            print(f"\n  SMR selection dominates the fast layer by "
                  f"{sp_smr / sp_fast:.0f}:1"
                  f"   (was {PRIOR[key]['smr'] / PRIOR[key]['fast']:.0f}:1)")

    # per-axis means, so the direction of the effect is visible, not just its size
    print("\n" + "-" * W)
    print("  MEAN SCORE BY LEVEL  (all runs)")
    print("-" * W)
    for axis, nice in (("smr", "SMR"), ("ess", "slow ESS"), ("fast", "fast layer")):
        _, means = spread(rows, axis)
        for k in sorted(means, key=lambda x: -means[x]):
            print(f"  {nice:<11}{k[:52]:<54}{means[k]:8.2f}")
        print()

    # ── over-frequency, which the sweep could not report at all before A4.0d ──
    print("-" * W)
    print("  OVER-FREQUENCY MARGIN  (A4.0d — new; negative = a stage was crossed)")
    print("-" * W)
    ofm = [r for r in rows if r["of_margin"] is not None]
    neg = [r for r in ofm if r["of_margin"] < 0]
    trips = [r for r in ofm if (r["of_trips"] or 0) > 0]
    print(f"  runs with an over-frequency margin: {len(ofm)}")
    print(f"  runs that CROSSED a threshold (margin < 0): {len(neg)} "
          f"({len(neg)/max(1,len(ofm))*100:.1f} %)")
    print(f"  runs where a stage actually TRIPPED inside the window: {len(trips)}")
    print("    A trip needs the stage's timer to expire; the crossed stages carry")
    print("    180 s / 300 s and the ANDES window is 40-120 s.  A negative margin")
    print("    with no trip means the plant is PARKED above a stage that would")
    print("    fire if nothing restored frequency — which is the S6 finding.")
    if neg:
        byscen = defaultdict(int)
        for r in neg:
            byscen[r["tag"]] += 1
        print("\n  crossings by scenario: "
              + ", ".join(f"{k} {v}" for k, v in sorted(byscen.items())))
        worst = min(neg, key=lambda r: r["of_margin"])
        print(f"  worst margin: {worst['of_margin']:+.3f} Hz  "
              f"(f_max {worst['f_max']:.4f})  {worst['tag']} · {worst['smr']}")
    print("\n  margin distribution (Hz):")
    print(band(rows, "of_margin", -1.5, 1.0, 12))

    print("\n" + "-" * W)
    print("  VERDICTS")
    print("-" * W)
    v = defaultdict(int)
    for r in rows:
        v[r["verdict"]] += 1
    for k in sorted(v, key=lambda x: -v[x]):
        print(f"    {str(k):<12}{v[k]:5d}  ({v[k]/max(1,len(rows))*100:5.1f} %)")

    print("\n" + "=" * W)


if __name__ == "__main__":
    main()
