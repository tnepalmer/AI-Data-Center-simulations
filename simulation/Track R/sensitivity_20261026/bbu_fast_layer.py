import sys, numpy as np, logging
logging.disable(logging.ERROR)
import andes_v13 as A, andes_dyn as D, smr_bess_sim_v13 as S
sc = S.scenario_1_training_surge()
ev = sc["dyn_events"]; m = int(sc["dyn_at_min"])
ld = dict(gpu_mw=float(sc["gpu_mw"][m]), cool_mw=float(S.COOLING_RATIO_BASE*sc["gpu_mw"][m]), net_mw=17.1, bop_mw=0.3)
print("loads", {k: round(v,1) for k,v in ld.items()}, "events", ev, flush=True)
for key in sys.argv[1:] or ["nuscale"]:
    for name, fmw, emwh in [("supercap 24 MW", 24.0, 0.0027), ("flywheel 42.5 MW", 42.5, 0.105),
                            ("rack BBU 217 MW / 90 s", 217.0, 217*90/3600)]:
        A.SLOW_BESS_RATED_MW, A.SLOW_BESS_RATED_MWH = 117.0, 468.0
        A.FAST_BESS_RATED_MW, A.FAST_BESS_RATED_MWH = fmw, fmw*0.1
        A.FAST_BESS_USABLE_MWH = emwh
        try:
            t, f, vb, rel = D.run_dyn(key, ld, ev)
            print(key, name, "fmin %.3f fmax %.3f" % (np.min(f), np.max(f)), "relays", [(e["name"], round(e["t"],2)) for e in rel], "fast", A.FAST_LAST, flush=True)
        except Exception as e:
            print(key, name, "FAILED", e, flush=True)
