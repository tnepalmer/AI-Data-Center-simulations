#!/usr/bin/env python3
"""
a4e_recon_test.py -- A4-e reconciliation (7 Oct 2026): what does aligning the
dispatch layer's UFLS block sizes with the ANDES relay layer change?

    ARCHITECTURE=A CAMPUS_HALLS=9 python "Track A/a4e_recon_test.py" OUT.json combo,scenario_index ...

For each (combo, scenario) it runs the catalogue run twice through the unmodified
pipeline:
    base  UFLS_DISPATCH_SHED = (0.07, 0.14)   -- the published value; must reproduce
                                                the stored record (harness check)
    recon UFLS_DISPATCH_SHED = (0.10, 0.25)   -- the ANDES relay layer's 10 % + 15 %
and writes the score, verdict and unmet energy of each.  Nothing is written to a store.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import g3_catalogue as g3
import smr_bess_sim_v13 as S


def one(task, shed):
    S.UFLS_DISPATCH_SHED = shed
    try:
        cid, name, rd, err = g3.work(task)
    finally:
        S.UFLS_DISPATCH_SHED = (0.07, 0.14)
    if err:
        return dict(err=err)
    um, tm = rd.get("unmet_mw") or [], rd.get("time_min") or []
    dt = (tm[-1] - tm[0]) / (len(tm) - 1) / 60.0 if len(tm) > 1 else 0
    return dict(score=rd["weighted_score"], verdict=rd["verdict"],
                raw=(rd.get("metrics") or {}).get("raw_score"),
                unmet_mwh=round(sum(max(0.0, float(u or 0)) for u in um) * dt, 2),
                stages=[e.get("stage") for e in rd.get("cb_events") or []])


def main():
    out = sys.argv[1]
    res = []
    for a in sys.argv[2:]:
        cid, si = map(int, a.split(","))
        name = g3.SCENARIOS[si][1]
        stored = json.load(open(g3._fp(cid, name)))
        b = one((cid, si), (0.07, 0.14))
        r = one((cid, si), (0.10, 0.25))
        res.append(dict(combo=cid, scenario=name, stored=stored["weighted_score"],
                        stored_verdict=stored["verdict"], base=b, recon=r))
        print(cid, name[:4], stored["weighted_score"], b.get("score"), r.get("score"),
              b.get("verdict"), r.get("verdict"), flush=True)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
