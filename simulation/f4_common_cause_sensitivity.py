#!/usr/bin/env python3
"""
f4_common_cause_sensitivity.py — does the reactor ranking survive its own
largest assumption?

THE QUESTION
  S7b's NuScale score rests on decision A-W5-f, which is ASSUMED, not sourced:
  that a scram on one NuScale module leaves the other three running, so
  3 x 77 = 231 MWe remains available through a 24-72 h outage.  On that branch
  NuScale serves the campus outright and scores 100.0.  The opposing branch is
  common cause -- whatever took one module down takes all four -- which leaves
  0 MWe.  Every S7b record already carries BOTH ends in
  `adequacy_score_band`, so the sensitivity needs no re-simulation: it is a
  re-scoring of the weighted O-7 mean with the other end of the band
  substituted for S7b, holding S1-S7a fixed.

  This is the first thing an experienced reviewer will attack, because it is
  an assumption that single-handedly produces the project's headline result.

THREE BRANCHES ARE REPORTED, AND THE MIDDLE ONE IS THE HONEST WORST CASE
  A  independent    S7b = band['independent_231mw']   -- the published sweep
  B1 common cause,  S7b = band['common_cause_0mw']    -- the raw band end as
     raw                                                 stored
  B2 common cause,  S7b = 0.0 for any reactor whose island cannot hold        
     consistent                                          -- see below

  B2 exists because B1 is NOT like-for-like.  The band's own note states both
  ends are the RAW adequacy score, taken BEFORE the A5.3 island-collapse
  override.  BWRX-300 is a single unit at 0 MWe in S7b: its raw adequacy is
  1.7-7.4 but its stored weighted_score is 0.0, because A5.3 fires.  A
  common-cause NuScale is in exactly that state -- 0 MWe against a 250 MW
  campus -- so applying A5.3 to BWRX and not to NuScale would score the same
  physical situation two different ways.  B2 applies it to both.  B1 is kept
  because it is what the stored band literally says, and the gap between B1
  and B2 is itself worth seeing.

BREAK-EVEN
  Neither endpoint is a forecast.  What a design review actually wants is the
  probability weight p on the independent branch at which the reactor order
  changes, so the assumption can be argued about on its own terms:

      S7b(p) = p * independent + (1 - p) * common_cause

  solved per reactor pair.  A break-even far below any defensible module-
  independence probability means the ranking is robust; one up near 1.0 means
  the ranking IS the assumption.

NOT RE-SIMULATED, AND THAT IS THE POINT
  S1-S6 and S7a are untouched -- module independence is an adequacy question
  over 24-72 h, not a transient one, so no trace changes.  Only the S7b term
  moves.
"""
import argparse, glob, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

S7B = "S7b: Extended Outage (cause unknown)"


def load(runs_dir):
    runs = [json.load(open(f, encoding="utf-8"))
            for f in sorted(glob.glob(os.path.join(runs_dir, "*.json")))]
    runs.sort(key=lambda r: (r["combo_id"], r["scenario"]))
    return runs


def band_of(r):
    b = r.get("adequacy_score_band") or (r.get("metrics") or {}).get("adequacy_score_band")
    if not b or "independent_231mw" not in b or "common_cause_0mw" not in b:
        raise SystemExit(f"run {r['run_id']} carries no adequacy_score_band")
    return float(b["independent_231mw"]), float(b["common_cause_0mw"])


def collapses(r):
    """Did A5.3 zero this run?  The stored evidence is weighted_score == 0
    while the raw adequacy score is not -- i.e. the energy balance gave it
    something and the island-collapse override took it away."""
    raw = (r.get("metrics") or {}).get("cat_adequacy")
    return r["weighted_score"] == 0.0 and isinstance(raw, (int, float)) and raw > 0.0


def branch_applies(r):
    """Does module independence actually decide this reactor's S7b score?

    Only if the band is non-degenerate.  Natrium and BWRX-300 are SINGLE units:
    a scram takes the whole reactor whichever branch you believe, so both ends
    of their band are the same number and neither branch may touch their score.
    Substituting `common_cause_0mw` for them regardless -- which the first cut
    of this script did -- silently UNDOES the A5.3 override on BWRX-300,
    because the band ends are raw adequacy and BWRX's published score is the
    post-override 0.0.  That inflated BWRX from 60.61 to 61.04 for a reason
    that was bookkeeping, not physics.  Only NuScale's band is non-degenerate,
    so only NuScale's term moves.
    """
    indep, common = band_of(r)
    return abs(indep - common) > 1e-9


def s7b_under(r, branch, p=None):
    """The S7b term for one run under one branch.  Runs the branch does not
    apply to keep their PUBLISHED score, A5.3 override included."""
    published = r["weighted_score"]
    if branch == "A" or not branch_applies(r):
        return published
    indep, common = band_of(r)
    if branch == "B1":
        return common                      # raw band end, pre-override
    if branch == "B2":
        # A5.3 applied consistently.  The common-cause branch puts this reactor
        # at 0 MWe against a 250 MW campus -- physically BWRX-300's situation in
        # S7b, where the override fires and the stored score is 0.0.  Scoring
        # the same state two ways because one reactor is multi-module would be
        # an inconsistency, not a conservatism.
        return 0.0
    if branch == "B1p":
        return p * indep + (1.0 - p) * common
    if branch == "B2p":
        return p * indep
    raise ValueError(branch)


def rankings(runs, branch, p=None, weights=None, wfn=None):
    groups = defaultdict(list)
    for r in runs:
        groups[r["combo_label"]].append(r)
    out = []
    for label, rr in groups.items():
        names, scores = [], []
        for r in rr:
            names.append(r["scenario"])
            scores.append(s7b_under(r, branch, p) if r["scenario"] == S7B
                          else r["weighted_score"])
        out.append({"combo_label": label, "smr": rr[0]["smr"],
                    "fast": rr[0]["fast"], "ess": rr[0]["ess"],
                    "avg_score": round(wfn(names, scores), 2)})
    out.sort(key=lambda x: x["avg_score"], reverse=True)
    for i, x in enumerate(out):
        x["rank"] = i + 1
    return out


def bests(rk):
    b = {}
    for x in rk:
        if x["smr"] not in b or x["avg_score"] > b[x["smr"]]["avg_score"]:
            b[x["smr"]] = x
    return b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(HERE, "full", "runs"))
    ap.add_argument("--out", default=os.path.join(HERE, "Track F",
                                                  "f4_common_cause_sensitivity.json"))
    a = ap.parse_args()

    from smr_bess_sim_v13 import weighted_avg_score, SCENARIO_WEIGHTS
    runs = load(a.runs)
    print(f"loaded {len(runs)} runs, "
          f"{len({r['combo_label'] for r in runs})} combos, "
          f"{len({r['scenario'] for r in runs})} scenarios")
    print(f"weights: {dict(SCENARIO_WEIGHTS)}  total {sum(SCENARIO_WEIGHTS.values()):.2f}")

    s7b = [r for r in runs if r["scenario"] == S7B]
    print(f"\nS7b records: {len(s7b)}   A5.3 collapsed as published: "
          f"{sum(1 for r in s7b if collapses(r))}")
    for smr in sorted({r['smr'] for r in s7b}):
        rr = [r for r in s7b if r["smr"] == smr]
        i = sorted({round(band_of(r)[0], 1) for r in rr})
        c = sorted({round(band_of(r)[1], 1) for r in rr})
        def f(v): return f"{v[0]}" if len(v) == 1 else f"{v[0]}-{v[-1]}"
        print(f"  {smr:<24} independent {f(i):>10}   common cause {f(c):>10}   "
              f"band width {max(i)-min(c):.1f} pts")

    res = {"n_runs": len(runs), "branches": {}}
    for br, name in (("A", "independent (published)"),
                     ("B1", "common cause, raw band end"),
                     ("B2", "common cause, A5.3 applied")):
        rk = rankings(runs, br, wfn=weighted_avg_score)
        bb = bests(rk)
        top = rk[0]
        print(f"\n{'='*78}\nBRANCH {br} — {name}")
        print(f"  #1  {top['avg_score']:.2f}   {top['combo_label']}")
        for smr in sorted(bb, key=lambda s: -bb[s]["avg_score"]):
            x = bb[smr]
            print(f"      {smr:<24} best {x['avg_score']:>6.2f}   rank {x['rank']:>2}")
        order = sorted(bb, key=lambda s: -bb[s]["avg_score"])
        lead = bb[order[0]]["avg_score"] - bb[order[1]]["avg_score"]
        print(f"  order: {' > '.join(s.split()[0] for s in order)}"
              f"   lead {lead:.2f} pts")
        res["branches"][br] = {
            "name": name, "top": top,
            "best_by_reactor": {k: v["avg_score"] for k, v in bb.items()},
            "order": order, "lead_pts": round(lead, 2)}

    # ── break-even on p = P(independent) ──────────────────────────────────
    print(f"\n{'='*78}\nBREAK-EVEN on p = P(module independence holds)")
    leader_A = res["branches"]["A"]["order"][0]
    for br, blend in (("B1", "B1p"), ("B2", "B2p")):
        if res["branches"][br]["order"][0] == leader_A:
            print(f"  vs {br}: {leader_A.split()[0]} leads at BOTH p=1 and p=0 — "
                  f"the order never changes, so no break-even exists")
            res["branches"][br]["break_even_p"] = None
            continue
        lo, hi = 0.0, 1.0
        for _ in range(64):
            mid = (lo + hi) / 2
            bb = bests(rankings(runs, blend, p=mid, wfn=weighted_avg_score))
            order = sorted(bb, key=lambda t: -bb[t]["avg_score"])
            if order[0] == leader_A:
                hi = mid
            else:
                lo = mid
        p = (lo + hi) / 2
        bb = bests(rankings(runs, blend, p=p, wfn=weighted_avg_score))
        print(f"  vs {br}: the order flips at p = {p:.4f} "
              f"({p*100:.2f} % weight on module independence)")
        print(f"        p > {p:.4f}  NuScale leads"
              f"   |   p < {p:.4f}  Natrium leads")
        print(f"        at the tie: " + "   ".join(
            f"{k.split()[0]} {v['avg_score']:.2f}" for k, v in
            sorted(bb.items(), key=lambda kv: -kv[1]["avg_score"])))
        res["branches"][br]["break_even_p"] = round(p, 4)

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=2)
    print(f"\nwrote {a.out}")


if __name__ == "__main__":
    main()
