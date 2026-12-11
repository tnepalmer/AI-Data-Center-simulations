"""A4-e result: control check, relay set vs prediction, score impact.
Compares full/runs_{A,B} (re-swept) against full/runs_{A,B}_pre_A4e_20261001."""
import os, sys, json, glob, collections
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(HERE); sys.path.insert(0, HERE)
import numpy as np
import smr_bess_sim_v13 as sim

CB_KEYS = {"cb_events", "cb_tripped", "cb_trip_min", "weighted_score", "verdict",
           "metrics", "elapsed_s", "andes_relay", "weighted_score_optimistic",
           "cb_alarmed", "architecture", "architecture_label", "f11_applied"}
M_SKIP = {"cb_events", "cb_tripped", "cb_trip_min", "weighted_score", "verdict",
          "line_items", "cb_alarmed"}

def close(a, b, tol):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): return False
        try:
            return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol, rtol=0, equal_nan=True))
        except (TypeError, ValueError):
            return all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    return a == b

def tag(r): return (r["scenario"].split(":")[0], r["smr"].split()[0])

out = {}
for arm in os.environ.get("ARMS", "A,B").split(","):
    new = {os.path.basename(f): json.load(open(f)) for f in glob.glob(f"full/runs_{arm}/*.json")}
    old = {os.path.basename(f): json.load(open(f)) for f in glob.glob(f"full/runs_{arm}_pre_A4e_20261001/*.json")}
    assert new.keys() == old.keys(), (arm, len(new), len(old))
    ctrl_bad = []; relay = collections.Counter(); stage = collections.Counter()
    charged_new = collections.Counter(); predicted = collections.Counter()
    added, removed = [], []; repro = []; changed = 0
    raw_diff = []; deltas = collections.Counter()
    for fn, n in new.items():
        o = old[fn]
        for k in set(n) | set(o):
            if k in CB_KEYS: continue
            if k == "andes_trace" and n.get(k) and o.get(k):
                # peak-preserving decimation: a ~1e-11 Hz float difference can
                # move the per-bin argmax to another sample of the same bin, so
                # t may shift by up to one bin width (<= 0.3 s); f and v must hold.
                a, b = n[k], o[k]
                ok = (close(a["f"], b["f"], 2e-3) and close(a["v"], b["v"], 2e-3)
                      and close(a["t"], b["t"], 0.31))
                if not ok: ctrl_bad.append((fn, k))
                continue
            if not close(n.get(k), o.get(k), 1e-6): ctrl_bad.append((fn, k))
        for k in set(n["metrics"]) | set(o["metrics"]):
            if k in M_SKIP: continue
            if k == "collapse_reason" and o["metrics"].get(k) is None and n.get("andes_collapsed"):
                continue   # the F-11 rewrite had dropped this text; the sweep restores it
            if not close(n["metrics"].get(k), o["metrics"].get(k), 1e-6): ctrl_bad.append((fn, "metrics." + k))
        rel = n.get("andes_relay") or {}
        rr = rel.get("reproduces_cache")
        if rr: repro.append(rr.get("max_abs_df_hz", np.inf) if not rr.get("mismatch") else np.inf)
        evs = [e for e in n["cb_events"] if e.get("source") == "ANDES relay loop (A4-e)"]
        for e in evs: stage[(tag(n), e["stage"])] += 1
        trans = n["metrics"].get("score_basis", "transient") == "transient"
        was = sim.hard_cb_trip(o)
        pred = trans and not was and bool(o["metrics"].get("ufls_stage1"))
        got = trans and not was and bool(evs)
        if evs: relay[tag(n)] += 1
        if pred: predicted[tag(n)] += 1
        if got: charged_new[tag(n)] += 1
        if pred and not got: removed.append(fn)
        if got and not pred: added.append(fn)
        if n["weighted_score"] != o["weighted_score"]: changed += 1
        if n["metrics"].get("raw_score") != o["metrics"].get("raw_score"): raw_diff.append(fn)
        dlt = round(n["weighted_score"] - o["weighted_score"], 2)
        if dlt: deltas[dlt] += 1
    # rankings
    def best(store):
        g = collections.defaultdict(list)
        for r in store.values(): g[r["combo_label"]].append(r)
        rows = []
        for lab, rs in g.items():
            rows.append((lab, rs[0]["smr"].split()[0],
                         sim.weighted_avg_score([r["scenario"] for r in rs], [r["weighted_score"] for r in rs])))
        rows.sort(key=lambda x: -x[2])
        b = {}
        for lab, smr, v in rows:
            b.setdefault(smr, (lab, round(v, 2)))
        return b, [x[0] for x in rows], np.mean([x[2] for x in rows])
    bo, ordo, mo = best(old); bn, ordn, mn = best(new)
    out[arm] = dict(
        n=len(new), control_mismatches=len(ctrl_bad), control_examples=ctrl_bad[:10],
        repro_n=len(repro), repro_max_df_hz=(max(repro) if repro else None),
        runs_with_relay_events={f"{a} {b}": v for (a, b), v in sorted(relay.items())},
        relay_stage_counts={f"{a} {b} {s}": v for ((a, b), s), v in sorted(stage.items())},
        newly_charged={f"{a} {b}": v for (a, b), v in sorted(charged_new.items())},
        predicted_charged={f"{a} {b}": v for (a, b), v in sorted(predicted.items())},
        raw_score_diffs=raw_diff, score_deltas={str(k): v for k, v in deltas.items()},
        added_vs_prediction=added, removed_vs_prediction=removed, scores_changed=changed,
        best_before=bo, best_after=bn, mean_shift=round(mn - mo, 3),
        order_top10_before=ordo[:10], order_top10_after=ordn[:10])
json.dump(out, open("Track D/a4e/a4e_result.json", "w"), indent=1, default=str)
for arm, v in out.items():
    print(f"== arm {arm}: {v['n']} runs, control mismatches {v['control_mismatches']}, "
          f"repro {v['repro_n']} windows max |df| {v['repro_max_df_hz']}")
    print("  relay events:", v["relay_stage_counts"])
    print("  newly charged:", v["newly_charged"])
    print("  predicted    :", v["predicted_charged"])
    print("  raw_score diffs:", len(v["raw_score_diffs"]), " score deltas:", v["score_deltas"])
    print("  added:", len(v["added_vs_prediction"]), " removed:", len(v["removed_vs_prediction"]),
          " scores changed:", v["scores_changed"], " mean shift:", v["mean_shift"])
    for s in ("NuScale", "Natrium", "BWRX-300"):
        print(f"  {s}: {v['best_before'][s][1]} -> {v['best_after'][s][1]}  same config: {v['best_before'][s][0] == v['best_after'][s][0]}")
