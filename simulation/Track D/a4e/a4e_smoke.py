"""A4-e smoke test: rerun 3 records through the patched pipeline and diff
against the stored arm-A records."""
import os, sys, json, time
os.environ.setdefault("ARCHITECTURE", "A")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.chdir(sys.path[0])
import run_v13_arch as ra
names = [n for _f, n in ra.SCENARIOS]
CB_KEYS = {"cb_events", "cb_tripped", "cb_trip_min", "weighted_score", "verdict",
           "metrics", "elapsed_s", "andes_relay", "weighted_score_optimistic"}
for cid, prefix in [(75, "S7a"), (30, "S1"), (28, "S1")]:
    sc_i = [i for i, n in enumerate(names) if n.startswith(prefix)][0]
    t0 = time.time()
    _, sc_name, rd, err = ra.work((cid, sc_i))
    assert err is None, err
    rd = json.loads(json.dumps(rd, default=ra._conv))
    old = json.load(open(os.path.join("full/runs_A", ra.safe_run_name(cid, sc_name))))
    diff = [k for k in set(rd) | set(old) if k not in CB_KEYS and rd.get(k) != old.get(k)]
    mdiff = [k for k in set(rd["metrics"]) | set(old["metrics"])
             if rd["metrics"].get(k) != old["metrics"].get(k)]
    rel = rd.get("andes_relay", {})
    print(f"{cid} {sc_name}: {time.time()-t0:.0f}s  score {old['weighted_score']} -> {rd['weighted_score']}"
          f"  verdict {old['verdict']} -> {rd['verdict']}")
    print("   relay events", rel.get("events"), "repro", rel.get("reproduces_cache"),
          "signal", rel.get("relay_signal"), rel.get("f_min_relay_hz"))
    print("   non-CB field diffs:", diff)
    print("   metric diffs:", {k: (old['metrics'].get(k), rd['metrics'].get(k)) for k in mdiff})
