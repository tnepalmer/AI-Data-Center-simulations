#!/usr/bin/env python3
"""f11_rescore.py -- apply decision F-11 to the stored S7b records.

S7b's score is a PURE FUNCTION of the stored record: `score_s7b_adequacy`
reads only s7b_adequacy, andes_collapsed, cb_tripped and load.  (The A2.6-d
section-8 constraint -- scoring reads ten unstored fields -- applies to the
TRANSIENT scorer, not this one.)  That claim is PROVEN here, not asserted:
MODE=proof re-scores every stored S7b record at region "none" and requires
bit-equality with the stored weighted_score, verdict, band and every ad_* term.

  MODE=proof   python f11_rescore.py            # off-path proof, all stores
  MODE=table   python f11_rescore.py            # per-region scores, no writes
  MODE=apply STORE=full/runs python f11_rescore.py   # rewrite S7b records
"""
import os, sys, json, glob, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE = os.environ.get("MODE", "proof")

def load_sim(region):
    os.environ["S7B_TIE_REGION"] = region
    import smr_bess_sim_v13 as sim
    sim = importlib.reload(sim)
    assert sim.S7B_TIE_REGION == region
    return sim

KEYS = ["weighted_score", "raw_score", "verdict", "ad_unserved", "ad_import",
        "ad_endurance", "adequacy_score_conservative", "weighted_score_optimistic",
        "adequacy_served_frac", "adequacy_required_import_mw"]

def rescore(sim, rec, arch):
    res = {"s7b_adequacy": rec["s7b_adequacy"], "andes_collapsed": rec.get("andes_collapsed", False),
           "cb_tripped": rec.get("cb_tripped", False), "load": rec["load"]}
    sc = {"architecture": arch}
    if arch == "B": sc["arch_islanded_always"] = True
    return sim.score_s7b_adequacy(res, sc)

STORES = {"full/runs": "A", "full/runs_A": "A", "full/runs_B": "B"}

def s7b_files(store):
    return sorted(glob.glob(os.path.join(HERE, store, "*S7b*.json")))

# The proof runs against the PRE-F-11 stores (kept beside the live ones) plus
# arm B, which F-11 never credits -- so at region "none" all three must match.
PROOF_STORES = {"full/runs_pre_F11_20260928": "A", "full/runs_A_pre_F11_20260928": "A",
                "full/runs_B": "B"}

if MODE == "proof":
    sim = load_sim("none")
    n = bad = 0
    for store, arch in PROOF_STORES.items():
        for f in s7b_files(store):
            rec = json.load(open(f, encoding="utf-8"))
            s = rescore(sim, rec, arch)
            m = rec["metrics"]
            for k in KEYS:
                if s.get(k) != m.get(k):
                    bad += 1; print("MISMATCH", store, os.path.basename(f), k, s.get(k), m.get(k))
            for k in ("weighted_score", "verdict"):
                if s[k] != rec[k]:
                    bad += 1; print("MISMATCH top", store, os.path.basename(f), k)
            if s["adequacy_score_band"] != rec["adequacy_score_band"]:
                bad += 1; print("MISMATCH band", f)
            n += 1
    print(f"proof: {n} records, {len(KEYS)+3} fields each, mismatches={bad}")
    assert bad == 0

elif MODE == "table":
    out = {}
    for region in ["none", "ERCOT", "PJM_interim", "PJM_firm", "Other_ISO"]:
        sim = load_sim(region)
        rows = {}
        for f in s7b_files("full/runs"):
            rec = json.load(open(f, encoding="utf-8"))
            s = rescore(sim, rec, "A")
            rows[rec["combo_label"]] = dict(ws=s["weighted_score"], verdict=s["verdict"],
                                            ad_unserved=s["ad_unserved"], ad_import=s["ad_import"],
                                            ad_endurance=s["ad_endurance"])
        out[region] = rows
    json.dump(out, open(os.path.join(HERE, "Track F", "f11_s7b_by_region.json"), "w"), indent=1)
    print("wrote Track F/f11_s7b_by_region.json")

elif MODE == "apply":
    store = os.environ["STORE"]; arch = STORES[store]
    region = os.environ.get("S7B_TIE_REGION_APPLY", "ERCOT")
    sim = load_sim(region)
    changed = 0
    for f in s7b_files(store):
        rec = json.load(open(f, encoding="utf-8"))
        s = rescore(sim, rec, arch)
        m = dict(rec["metrics"])
        for k, v in s.items():
            if k in ("avg_load_mw", "peak_load_mw"):   # keep full-resolution originals
                continue
            m[k] = v
        before = rec["weighted_score"]
        rec["metrics"] = m
        for k in ("weighted_score", "verdict", "adequacy_score_band",
                  "adequacy_score_conservative", "weighted_score_optimistic"):
            rec[k] = s[k]
        rec["s7b_tie_credit"] = s["s7b_tie_credit"]; rec["s7b_tie_region"] = s["s7b_tie_region"]
        rec["f11_applied"] = "2026-09-28, f11_rescore.py MODE=apply (proof: MODE=proof)"
        changed += int(before != rec["weighted_score"])
        json.dump(rec, open(f, "w", encoding="utf-8"))
    print(f"{store}: {changed} S7b records changed at {region}")
