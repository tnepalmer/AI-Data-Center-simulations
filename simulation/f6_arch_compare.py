#!/usr/bin/env python3
"""
f6_arch_compare.py — the grid-parallel vs permanently-islanded comparison.

THE COMPARABILITY RULE, AND WHY IT IS NOT OPTIONAL
    Arm A has 8 scenarios, arm B has 7: S2 Grid Islanding does not exist in a
    plant with no tie (Nathan's call, 27 Sep -- running it as a null event would
    inflate arm B, because a null event scores WELL).

    So the HEADLINE comparison is computed on the SEVEN COMMON SCENARIOS, at
    weight 6.50, for BOTH arms.  Each arm's full-set mean is reported separately
    and is NOT compared across arms.  Averaging a scenario that exists in one arm
    and not the other is the same non-comparability trap as reading S7a against
    S7b, and this project has already spent a day labelling that one.

WHAT THE COMPARISON MEANS
    A  grid-parallel BTM, islanding capable -- the sweep of record
    B  permanently islanded, no tie

    The difference is the DISPATCH layer only.  The ANDES transient layer has
    never had a utility (A4-a), so for any scenario with no islanding event the
    transient is identical between arms by construction -- confirmed: S4's
    f_min, ROCOF, UFLS count and cat_freq are bit-identical across arms.  What
    moves is voltage support, reactive sourcing, transformer loading, and -- in
    the scram scenarios -- whether there is anything to fall back on.

SIGN CONVENTION SANITY CHECK, ASSERTED NOT PRINTED
    Removing the tie can only REMOVE support.  No scenario may score HIGHER in
    arm B.  A positive delta means a modelling defect, not a finding -- the
    first arm B run showed S4 at +7.6 because a spurious island event at t=0
    displaced the black_start window.  The assertion below is what would have
    caught it.
"""
import argparse, glob, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TOL_IMPROVE = 0.05      # pts; below this a positive delta is rounding


def load(arm):
    d = os.path.join(HERE, "full", f"runs_{arm}")
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        r = json.load(open(f, encoding="utf-8"))
        out[(r["combo_label"], r["scenario"])] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "Track F",
                                                  "f6_arch_compare.json"))
    a_ = ap.parse_args()

    from smr_bess_sim_v13 import weighted_avg_score, SCENARIO_WEIGHTS
    import arch_v13

    A, B = load("A"), load("B")
    scA = sorted({s for _, s in A}); scB = sorted({s for _, s in B})
    common = [s for s in scA if s in scB]
    only_a = [s for s in scA if s not in scB]
    combos = sorted({c for c, _ in A})

    print("=" * 80)
    print("F6 — grid-parallel (A) vs permanently islanded (B)")
    print("=" * 80)
    print(f"  arm A  {len(A):>4} runs  {len(scA)} scenarios   "
          f"{arch_v13.LABELS['A']}")
    print(f"  arm B  {len(B):>4} runs  {len(scB)} scenarios   "
          f"{arch_v13.LABELS['B']}")
    print(f"  common scenario set: {len(common)}   arm-A-only: {only_a}")
    w_common = sum(SCENARIO_WEIGHTS.get(s.split(":")[0], 1.0) for s in common)
    w_full_a = sum(SCENARIO_WEIGHTS.get(s.split(":")[0], 1.0) for s in scA)
    print(f"  weight, common set {w_common:.2f}   arm A full set {w_full_a:.2f}")

    # ── per scenario ───────────────────────────────────────────────────────
    print("\n" + "-" * 80)
    print("PER SCENARIO — mean over 81 combos")
    print("-" * 80)
    print(f"  {'scenario':<40}{'A':>8}{'B':>8}{'delta':>9}   verdict shift")
    rows = []
    improved = []
    for s in scA:
        aa = [A[(c, s)]["weighted_score"] for c in combos if (c, s) in A]
        va = defaultdict(int)
        for c in combos:
            if (c, s) in A: va[A[(c, s)]["verdict"]] += 1
        ma = sum(aa) / len(aa)
        if s in scB:
            bb = [B[(c, s)]["weighted_score"] for c in combos if (c, s) in B]
            vb = defaultdict(int)
            for c in combos:
                if (c, s) in B: vb[B[(c, s)]["verdict"]] += 1
            mb = sum(bb) / len(bb)
            d = mb - ma
            if d > TOL_IMPROVE:
                improved.append((s, round(d, 2)))
            shift = (f"{dict(va)} -> {dict(vb)}" if dict(va) != dict(vb)
                     else "unchanged")
            print(f"  {s:<40}{ma:>8.1f}{mb:>8.1f}{d:>+9.1f}   {shift}")
            rows.append({"scenario": s, "A": round(ma, 2), "B": round(mb, 2),
                         "delta": round(d, 2),
                         "verdicts_A": dict(va), "verdicts_B": dict(vb)})
        else:
            print(f"  {s:<40}{ma:>8.1f}{'N/A':>8}{'—':>9}   arm A only")
            rows.append({"scenario": s, "A": round(ma, 2), "B": None,
                         "delta": None, "verdicts_A": dict(va)})

    # ── the sign-convention assertion ──────────────────────────────────────
    assert not improved, (
        "A scenario scored HIGHER with the tie removed: "
        f"{improved}. Removing the tie cannot add support, so this is a "
        "modelling defect, not a finding. Do not report arm B until it is "
        "explained. (The 26 Sep arm B run failed exactly here: S4 at +7.6, "
        "caused by a spurious island event at t=0 displacing black_start.)")
    print("\n  SIGN CHECK (assertion): no scenario improved when the tie was "
          "removed. PASS")

    # ── per combo, common set ──────────────────────────────────────────────
    def arm_mean(store, combo, scens):
        names, scores = [], []
        for s in scens:
            if (combo, s) in store:
                names.append(s); scores.append(store[(combo, s)]["weighted_score"])
        return weighted_avg_score(names, scores) if names else None

    per = []
    for c in combos:
        ca = arm_mean(A, c, common); cb = arm_mean(B, c, common)
        fa = arm_mean(A, c, scA)
        per.append({"combo_label": c, "smr": A[(c, scA[0])]["smr"],
                    "A_common": round(ca, 2), "B_common": round(cb, 2),
                    "delta": round(cb - ca, 2), "A_full": round(fa, 2)})

    print("\n" + "-" * 80)
    print(f"HEADLINE — weighted mean on the {len(common)} COMMON scenarios "
          f"(weight {w_common:.2f})")
    print("-" * 80)
    bya = defaultdict(list)
    for p in per: bya[p["smr"]].append(p)
    print(f"  {'reactor':<26}{'A best':>9}{'B best':>9}{'penalty':>10}"
          f"{'A mean':>9}{'B mean':>9}")
    fam = {}
    for smr in sorted(bya, key=lambda k: -max(x["A_common"] for x in bya[k])):
        g = bya[smr]
        ab = max(x["A_common"] for x in g); bb = max(x["B_common"] for x in g)
        am = sum(x["A_common"] for x in g) / len(g)
        bm = sum(x["B_common"] for x in g) / len(g)
        print(f"  {smr:<26}{ab:>9.2f}{bb:>9.2f}{bb-ab:>+10.2f}"
              f"{am:>9.2f}{bm:>9.2f}")
        fam[smr] = {"A_best": round(ab, 2), "B_best": round(bb, 2),
                    "penalty": round(bb - ab, 2),
                    "A_mean": round(am, 2), "B_mean": round(bm, 2)}

    def rank(key):
        return sorted(per, key=lambda p: -p[key])
    ra, rb = rank("A_common"), rank("B_common")
    print(f"\n  #1 arm A   {ra[0]['A_common']:.2f}   {ra[0]['combo_label']}")
    print(f"  #1 arm B   {rb[0]['B_common']:.2f}   {rb[0]['combo_label']}")
    same_winner = ra[0]["combo_label"] == rb[0]["combo_label"]
    print(f"  winner unchanged by architecture: {same_winner}")
    oa = sorted(fam, key=lambda k: -fam[k]["A_best"])
    ob = sorted(fam, key=lambda k: -fam[k]["B_best"])
    print(f"  reactor order A: {' > '.join(s.split()[0] for s in oa)}")
    print(f"  reactor order B: {' > '.join(s.split()[0] for s in ob)}")
    print(f"  reactor order unchanged: {oa == ob}")

    print("\n  arm A full-set mean (8 scenarios, weight "
          f"{w_full_a:.2f}) top: {max(p['A_full'] for p in per):.2f}"
          "   — NOT comparable to any arm B figure")

    # ── the islanding penalty ──────────────────────────────────────────────
    pens = [p["delta"] for p in per]
    print("\n" + "-" * 80)
    print("THE ISLANDING PENALTY, in score points on the common set")
    print("-" * 80)
    print(f"  across all {len(per)} configurations: "
          f"min {min(pens):+.2f}  mean {sum(pens)/len(pens):+.2f}  "
          f"max {max(pens):+.2f}")
    worst = min(per, key=lambda p: p["delta"])
    best = max(per, key=lambda p: p["delta"])
    print(f"  most penalised  {worst['delta']:+.2f}  {worst['combo_label']}")
    print(f"  least penalised {best['delta']:+.2f}  {best['combo_label']}")

    out = {"record": "f6_arch_compare",
           "arms": {"A": arch_v13.LABELS["A"], "B": arch_v13.LABELS["B"]},
           "n_runs": {"A": len(A), "B": len(B)},
           "common_scenarios": common, "arm_A_only": only_a,
           "weight_common": round(w_common, 2),
           "weight_full_A": round(w_full_a, 2),
           "per_scenario": rows, "per_reactor": fam, "per_combo": per,
           "winner_A": ra[0]["combo_label"], "winner_B": rb[0]["combo_label"],
           "winner_unchanged": same_winner,
           "reactor_order_A": oa, "reactor_order_B": ob,
           "reactor_order_unchanged": oa == ob,
           "penalty_pts": {"min": round(min(pens), 2),
                           "mean": round(sum(pens)/len(pens), 2),
                           "max": round(max(pens), 2)},
           "comparability_rule": ("headline on the common scenario set only; "
                                  "each arm's full-set mean is not cross-arm "
                                  "comparable"),
           }
    os.makedirs(os.path.dirname(a_.out), exist_ok=True)
    json.dump(out, open(a_.out, "w"), indent=2)
    print(f"\nwrote {a_.out}")


if __name__ == "__main__":
    main()
