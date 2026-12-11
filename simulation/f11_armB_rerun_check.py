"""Arm-B re-run (28 Sep) vs the stored 27 Sep arm B.  The ONLY scoring change
between them is A2.6-d (alarm is not a trip), so the prediction -- stated before
the comparison -- is: exactly the 54 alarm-only S7a runs (NuScale + Natrium)
move, each by exactly +30.0, and nothing else moves at all.  Any other
difference is a defect or an unnamed change."""
import os, sys, json, glob
HERE = os.path.dirname(os.path.abspath(__file__))
new = {os.path.basename(f): json.load(open(f)) for f in glob.glob(os.path.join(HERE, "full/runs_B/*.json"))}
old = {os.path.basename(f): json.load(open(f)) for f in glob.glob(os.path.join(HERE, "full/runs_B_pre_A2_6_d_stored_20260927/*.json"))}
assert set(new) == set(old) and len(new) == 567, (len(new), len(old))
moved, other = [], []
FIELDS = ["cat_power", "cat_freq", "cat_volt", "cat_therm", "cat_ess", "raw_score"]
for k in sorted(new):
    a, b = old[k], new[k]
    d = round(b["weighted_score"] - a["weighted_score"], 6)
    sub = [f for f in FIELDS if a["metrics"].get(f) != b["metrics"].get(f)]
    if d != 0 or sub or a["verdict"] != b["verdict"]:
        (moved if (d == 30.0 and b["scenario"].startswith("S7a") and not sub) else other).append(
            (k, a["weighted_score"], b["weighted_score"], a["verdict"], b["verdict"], sub))
out = dict(n=len(new), moved_plus30_S7a=len(moved), other_changes=len(other),
           other=[list(map(str, o)) for o in other[:20]],
           moved_by_reactor={s: sum(1 for m in moved if new[m[0]]["combo_label"].startswith(s))
                             for s in ("NuScale", "Natrium", "BWRX")},
           verdicts_S7a_new={v: sum(1 for x in new.values() if x["scenario"].startswith("S7a") and x["verdict"] == v)
                             for v in ("PASS", "DEGRADED", "FAIL")})
json.dump(out, open(os.path.join(HERE, "Track F", "armB_rerun_check.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
assert len(moved) == 54 and not other
print("PREDICTION HELD")
