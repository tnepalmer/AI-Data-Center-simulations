"""F-11 end-to-end check: run S7b through the REAL pipeline (arm A, region ERCOT)
for one combo per reactor, and compare against the stored record re-scored by
f11_rescore.py.  Proves the run path and the re-score path agree."""
import os, sys, json, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["S7B_TIE_REGION"] = "ERCOT"
import arch_v13
from v13_full_pipeline import sim, dash
tab = json.load(open(os.path.join(HERE, "Track F", "f11_s7b_by_region.json")))["ERCOT"]
COMBOS = [(s, f, e) for s in dash.ALL_SMR_FACTORIES for f in dash.ALL_FAST_FACTORIES for e in dash.ALL_ESS_FACTORIES]
sc_fn = [fn for fn in dash.ALL_SCENARIOS if fn()["short_name"].startswith("S7b")][0]
sc_fn = arch_v13.arch_scenario(sc_fn, "A")
out = []
for cid in (1, 28, 55):
    smr_f, fast_f, ess_f = COMBOS[cid - 1]
    names = (dash._label(smr_f, dash.SMR_LABELS), dash._label(fast_f, dash.FAST_LABELS), dash._label(ess_f, dash.ESS_LABELS))
    net = dash.build_network_v6(smr_f().rated_mw) if dash._PP_AVAILABLE else None
    rd = dash.collect_run_data(smr_f, fast_f, ess_f, sc_fn, net, cid, *names)
    exp = tab[rd["combo_label"]]
    ok = (rd["weighted_score"] == exp["ws"] and rd["verdict"] == exp["verdict"]
          and rd["metrics"]["ad_import"] == exp["ad_import"] and rd["metrics"]["ad_unserved"] == exp["ad_unserved"])
    out.append(dict(combo_id=cid, label=rd["combo_label"], run=rd["weighted_score"], rescore=exp["ws"],
                    tie_credit=rd["metrics"].get("s7b_tie_credit"), region=rd["metrics"].get("s7b_tie_region"), equal=ok))
    print(out[-1], flush=True)
json.dump(out, open(os.path.join(HERE, "Track F", "f11_e2e_check.json"), "w"), indent=1)
assert all(o["equal"] for o in out)
print("E2E PASS")
