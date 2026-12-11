#!/usr/bin/env python3
"""
r_rescore.py -- Track R re-scores that need no re-run (26 Oct 2026): R-10, R-11 and
R-6c, computed from the stored records of the Track R re-sweep (physics aee83053b6).

Input:  Track R/ext_r3.json -- one compact row per stored run, extracted on the PC
        from all 25 stores (score, verdict, collapse, relay operations with the MW
        each shed, dispatch unserved energy, the S7b adequacy result re-scored on
        both demand bases).
Output: Track R/r_rescore.json and Track R/R_rescore_20261026.md

WHAT EACH PART ANSWERS
  R-10  Ties.  Are the rankings separated by more than the model can resolve?
        A tie band of 0.5 points: how many configurations sit within 0.5 of the
        top at each size; whether the slow-storage product changes any verdict.
  R-11  Availability, the operator's measure.  Per configuration:
          interruptions per year  = sum over scenarios of (events per year) x
                                    (1 if the run sheds any IT load, trips, or
                                    collapses -- in synchronous training any shed
                                    stops the whole job)
          unserved IT energy, MWh per year = events/yr x MWh lost per event
          a standards gate: no UFLS operation, no over-frequency trip, no collapse,
                                    in any scenario
        Event rates and restoration times are ASSUMED (listed below and in the
        output); they are the inputs a reviewer should argue with.
  R-6c  S7b scored against the FULL campus load instead of the reduced-operations
        load it curtails to, on both cause branches.

usage:  python r_rescore.py [path/to/ext_r3.json]
"""
import json, os, sys, re, collections, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "Track R", "ext_r3.json")
OUT_DIR = os.path.dirname(SRC)
TIE_BAND = 0.5
W = {"S7a": 0.75, "S7b": 0.75}

# ── R-11 inputs, ASSUMED (events per year, per campus) ───────────────────────
# Reactor trips: F0-a measured 323 scram-like outages over 495 US unit-years
# (2021-2025) = 0.65 per unit-year, split S7a (prompt restart) 13.3 % ceiling /
# S7b (extended) 86.7 %.  Applied PER UNIT: NuScale has four modules, each of
# which can trip; BWRX-300 and Natrium one unit.  For Natrium S7a is its turbine
# trip; the same rate is assumed (no SFR turbine-trip statistics).
TRIP_RATE = 0.65
S7A_SHARE, S7B_SHARE = 0.133, 0.867
UNITS = {"NuScale": 4, "BWRX-300": 1, "Natrium": 1}
RATES = {          # events / yr, ASSUMED
    "S1": 52.0,    # a full-scale training job (re)launch about weekly
    "S2": 1.0,     # unplanned loss of the 138 kV tie (architecture A only)
    "S3": 1.0,     # loss of cooling to one hall
    "S4": 0.1,     # a campus-wide black start
    "S5": 365.0,   # one inference day -- a shed in S5 recurs daily
    "S6": 52.0,    # training-to-inference switch about weekly
}
# MWh lost per protection operation: the shed block stays off until restored.
RESTORE_H_SHED = 0.5      # ASSUMED: UFLS-shed GPU blocks restored in 30 min
RESTORE_H_COLLAPSE = 4.0  # ASSUMED: a collapsed island is a black start, ~4 h to full load
S7B_HORIZON = "48h"       # the middle of the 24-72 h range


def arch_halls(store):
    a = "B" if "_B" in store else "A"
    m = re.search(r"_h(\d+)", store)
    return a, (int(m.group(1)) if m else 8), store.endswith("_gfm")


def campus_mw(h):
    return 237.29 * h / 8.0


def rate(smr, sc):
    if sc == "S7a":
        return TRIP_RATE * S7A_SHARE * UNITS[smr]
    if sc == "S7b":
        return TRIP_RATE * S7B_SHARE * UNITS[smr]
    return RATES[sc]


def per_event_mwh(row, h, arch):
    """IT energy lost in one occurrence of this scenario."""
    if row["col"]:
        return campus_mw(h) * RESTORE_H_COLLAPSE
    shed = sum(mw for _, mw in row["ev"])
    e = shed * RESTORE_H_SHED + float(row.get("unmet_mwh") or 0.0)
    if row["sc"] == "S7b" and row.get("s7b"):
        br = row["s7b"].get("independent|reduced_ops") or {}
        um = (br.get("unserved_mwh") or {}).get(S7B_HORIZON, 0.0)
        tie = float(row.get("s7b_tie") or 0.0)
        e += (1.0 - tie) * float(um)
    return e


def interrupt_prob(row):
    """Probability that one occurrence of this scenario interrupts the IT load.
    1 for any shed, trip, collapse or dispatch shortfall in the run; for S7b's
    24-72 h adequacy shortfall, the share the tie does not cover (1 - c)."""
    if row["col"] or row["ev"] or (row.get("of") or 0) > 0 or (row.get("unmet_mwh") or 0) > 0.05:
        return 1.0
    if row["sc"] == "S7b" and row.get("s7b"):
        um = (row["s7b"].get("independent|reduced_ops") or {}).get("unserved_mwh", {}).get(S7B_HORIZON, 0.0)
        if float(um) > 0.05:
            return 1.0 - float(row.get("s7b_tie") or 0.0)
    return 0.0


def interrupts(row):
    return interrupt_prob(row) > 0


def main():
    D = json.load(open(SRC))
    stores = [s for s in D if not s.startswith("runs_A") or "_h" in s]   # drop the A control copy
    configs = {}
    for s in stores:
        arch, h, gfm = arch_halls(s)
        by = collections.defaultdict(list)
        for r in D[s]:
            by[r["c"]].append(r)
        for c, rows in by.items():
            smr = rows[0]["smr"]
            sc = {r["sc"]: r for r in rows}
            score = sum(W.get(k, 1) * (r["s"] or 0) for k, r in sc.items()) / sum(W.get(k, 1) for k in sc)
            n_int = sum(rate(smr, k) * interrupt_prob(r) for k, r in sc.items())
            n_int_no_s1 = sum(rate(smr, k) * interrupt_prob(r) for k, r in sc.items() if k != "S1")
            mwh = sum(rate(smr, k) * per_event_mwh(r, h, arch) for k, r in sc.items())
            gate = not any(r["col"] or r["ev"] or (r.get("of") or 0) > 0 for r in sc.values())
            fails = sorted(k for k, r in sc.items() if r["v"] == "FAIL")
            configs[(s, c)] = dict(store=s, arch=arch, halls=h, gfm=gfm, combo=c, smr=smr,
                                   fast=rows[0]["fast"], ess=rows[0]["ess"], score=round(score, 2),
                                   fails=fails, interruptions_per_yr=round(n_int, 2),
                                   interruptions_no_s1=round(n_int_no_s1, 2),
                                   unserved_mwh_per_yr=round(mwh, 1),
                                   unserved_frac=round(mwh / (campus_mw(h) * 8760.0), 6),
                                   standards_gate=gate,
                                   drivers={k: round(rate(smr, k) * interrupt_prob(r), 3) for k, r in sc.items() if interrupts(r)})
    C = list(configs.values())

    # ── R-10 ties ──
    ties = {}
    for (a, h) in sorted({(c["arch"], c["halls"]) for c in C}):
        pool = sorted([c for c in C if c["arch"] == a and c["halls"] == h], key=lambda c: -c["score"])
        top = pool[0]
        band = [c for c in pool if top["score"] - c["score"] <= TIE_BAND]
        ties[f"{a}|{h}"] = dict(top=f'{top["smr"]} | {top["fast"]} | {top["ess"]}', top_score=top["score"],
                                in_band=len(band), reactors_in_band=sorted({c["smr"] for c in band}),
                                gfm_in_band=sum(c["gfm"] for c in band))
    # slow storage: does changing ONLY the slow fleet ever change the fail set?
    grp = collections.defaultdict(list)
    for c in C:
        if not c["gfm"]:
            grp[(c["store"], c["smr"], c["fast"])].append(c)
    ess_changes_verdict = sum(1 for g in grp.values() if len({tuple(x["fails"]) for x in g}) > 1)
    ess_spread = [max(x["score"] for x in g) - min(x["score"] for x in g) for g in grp.values()]

    # ── R-11 availability ──
    def best(pool, key, rev=False):
        return sorted(pool, key=lambda c: (c[key], -c["score"]) if not rev else (-c[key], -c["score"]))[0]
    avail = {}
    for (a, h) in sorted({(c["arch"], c["halls"]) for c in C}):
        for smr in ("NuScale", "Natrium", "BWRX-300"):
            pool = [c for c in C if c["arch"] == a and c["halls"] == h and c["smr"] == smr]
            if not pool:
                continue
            b = best(pool, "interruptions_per_yr")
            avail[f"{a}|{h}|{smr}"] = dict(
                min_interruptions=b["interruptions_per_yr"],
                min_int_config=f'{b["fast"]} | {b["ess"]}',
                min_int_drivers=b["drivers"],
                min_unserved_mwh=min(c["unserved_mwh_per_yr"] for c in pool),
                min_int_no_s1=min(c["interruptions_no_s1"] for c in pool),
                median_interruptions=round(st.median(c["interruptions_per_yr"] for c in pool), 2),
                gate_pass=sum(c["standards_gate"] for c in pool), n=len(pool),
                best_score_config_interruptions=sorted(pool, key=lambda c: -c["score"])[0]["interruptions_per_yr"])
    # rank agreement: score order vs interruption order, per (arch, halls)
    disagree = 0; total = 0
    for (a, h) in sorted({(c["arch"], c["halls"]) for c in C}):
        pool = [c for c in C if c["arch"] == a and c["halls"] == h]
        by_score = max(pool, key=lambda c: c["score"])
        by_int = min(pool, key=lambda c: (c["interruptions_per_yr"], c["unserved_mwh_per_yr"]))
        total += 1
        disagree += by_score["smr"] != by_int["smr"]

    # ── R-6c S7b on full load ──
    s7b = {}
    for s in stores:
        arch, h, gfm = arch_halls(s)
        for r in D[s]:
            if r["sc"] != "S7b" or not r.get("s7b"):
                continue
            k = f"{arch}|{h}|{r['smr']}"
            e = s7b.setdefault(k, dict(n=0, red=[], full=[], full_cc=[], imp_full=[]))
            e["n"] += 1
            e["red"].append(r["s7b"]["independent|reduced_ops"]["total"])
            e["full"].append(r["s7b"]["independent|full_campus"]["total"])
            e["full_cc"].append(r["s7b"]["common_cause|full_campus"]["total"])
            e["imp_full"].append(r["s7b"]["independent|full_campus"]["import_before_tie_mw"])
    s7b = {k: dict(n=v["n"], reduced_mean=round(st.mean(v["red"]), 1), full_mean=round(st.mean(v["full"]), 1),
                   full_common_cause_mean=round(st.mean(v["full_cc"]), 1),
                   import_needed_full_mw=round(st.mean(v["imp_full"]), 1)) for k, v in s7b.items()}

    res = dict(inputs=dict(tie_band=TIE_BAND, trip_rate=TRIP_RATE, s7a_share=S7A_SHARE,
                           units=UNITS, rates=RATES, restore_h_shed=RESTORE_H_SHED,
                           restore_h_collapse=RESTORE_H_COLLAPSE, s7b_horizon=S7B_HORIZON,
                           provenance="ASSUMED except the trip rate (F0-a, NRC 2021-2025)"),
               ties=ties, ess_changes_verdict_groups=ess_changes_verdict, n_ess_groups=len(grp),
               ess_spread_median=round(st.median(ess_spread), 2), ess_spread_max=round(max(ess_spread), 2),
               availability=avail, score_vs_interruptions_disagree=f"{disagree} of {total}",
               s7b_full_load=s7b, configs=C)
    json.dump(res, open(os.path.join(OUT_DIR, "r_rescore.json"), "w"), indent=1)

    L = ["# Track R re-scores (R-10, R-11, R-6c) — 26 Oct 2026", "",
         "From the stored runs of the Track R re-sweep (physics aee83053b6); nothing re-run. "
         "Generated by `r_rescore.py`. Event rates and restoration times are ASSUMED (below).", "",
         "## R-10 ties (band 0.5 points)", "",
         "| Arch | Halls | Top configuration | Score | Within 0.5 | Reactors in band |", "|---|---|---|---|---|---|"]
    for k, t in ties.items():
        a, h = k.split("|")
        L.append(f"| {a} | {h} | {t['top']} | {t['top_score']} | {t['in_band']} | {', '.join(t['reactors_in_band'])} |")
    L += ["", f"Changing only the slow-storage fleet changes the set of failed scenarios in {ess_changes_verdict} of "
          f"{len(grp)} groups; score spread within a group: median {res['ess_spread_median']}, max {res['ess_spread_max']} points.", "",
          "## R-11 availability (per configuration; best and median per reactor)", "",
          "| Arch | Halls | Reactor | Fewest interruptions / yr | Its configuration | Driven by | Fewest, launches staged (no S1) | Least unserved MWh / yr | Median interruptions | Standards gate passed |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in avail.items():
        a, h, smr = k.split("|")
        L.append(f"| {a} | {h} | {smr} | {v['min_interruptions']} | {v['min_int_config']} | "
                 f"{', '.join(f'{s} {r}' for s, r in v['min_int_drivers'].items()) or 'none'} | {v['min_int_no_s1']} | {v['min_unserved_mwh']} | "
                 f"{v['median_interruptions']} | {v['gate_pass']} of {v['n']} |")
    L += ["", f"Best-by-score and fewest-interruptions pick a different reactor in {res['score_vs_interruptions_disagree']} (architecture, size) points.", "",
          "## R-6c S7b on the full campus load (independent branch; common-cause beside it)", "",
          "| Arch | Halls | Reactor | Reduced-ops score | Full-load score | Full load, common cause | Import needed at full load, MW (before tie credit) |",
          "|---|---|---|---|---|---|---|"]
    for k, v in sorted(s7b.items(), key=lambda kv: (kv[0].split('|')[0], int(kv[0].split('|')[1]), kv[0].split('|')[2])):
        a, h, smr = k.split("|")
        L.append(f"| {a} | {h} | {smr} | {v['reduced_mean']} | {v['full_mean']} | {v['full_common_cause_mean']} | {v['import_needed_full_mw']} |")
    L += ["", "## Inputs (ASSUMED unless stated)", "",
          f"- Reactor trips {TRIP_RATE}/unit-yr (F0-a, measured), S7a {S7A_SHARE:.1%} / S7b {S7B_SHARE:.1%}; units {UNITS}.",
          f"- Other scenarios, events/yr: {RATES}.",
          f"- A UFLS-shed block restored in {RESTORE_H_SHED} h; a collapse costs {RESTORE_H_COLLAPSE} h of the full campus; "
          f"S7b unserved energy at {S7B_HORIZON} after the tie credit.",
          "- An interruption = any IT shed, over-frequency trip, collapse or dispatch unserved energy in that scenario's run "
          "(in synchronous training any shed stops the whole job).", ""]
    open(os.path.join(OUT_DIR, "R_rescore_20261026.md"), "w", encoding="utf-8").write("\n".join(L))
    print("wrote", os.path.join(OUT_DIR, "R_rescore_20261026.md"))


if __name__ == "__main__":
    main()
