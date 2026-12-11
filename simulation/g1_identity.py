#!/usr/bin/env python3
"""Track G, G1 -- prove the 8-hall basis is the published model bit for bit.

Part A (structural, seconds): every scenario builder is returned untouched by
  campus_scale.scale_scenario; the pandapower network and every ANDES branch
  built by the G1 modules equal those built by the pre-G1 backups.
Part B (runs, minutes) -- SUPERSEDED, use Track G/g1_dump.py + g1_cmp.py: it
  compares against stored records produced by run_v13_arch + f11_rescore, so
  architecture / F-11 stamps and fresh-cache relay bookkeeping always differ.
  Original description: a sample of full runs re-executed at 8 halls with a
  FRESH, EMPTY ANDES cache -- so ANDES really runs -- and compared field by
  field against the stored sweep-of-record JSON in full/runs.
Writes Track G/g1_identity.json.  Exit code = number of failures.
"""
import os, sys, json, time, tempfile, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("CAMPUS_HALLS", "8")
import numpy as np
import campus_scale as cs
assert cs.is_base(), "identity must run at the 8-hall basis"

out = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "partA": {}, "partB": []}
fails = 0

def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

PART = sys.argv[1] if len(sys.argv) > 1 else "AB"

if "A" in PART:
    import smr_bess_sim_v13 as S
    import andes_v13 as A
    BK = os.path.join(HERE, "Track G", "pre_G1_backup")
    S0 = _load("smr_bess_sim_pre_g1", os.path.join(BK, "smr_bess_sim_v13.py"))
    A0 = _load("andes_v13_pre_g1", os.path.join(BK, "andes_v13.py"))
    r = {}
    fns = [getattr(S, k) for k in dir(S) if k.startswith("scenario_")
           and k[9:10].isdigit()]
    same = [cs.scale_scenario(sc) is sc for sc in (f() for f in fns)]
    r["scenarios_untouched"] = f"{sum(same)}/{len(same)}"
    fails += (not all(same))
    import pandas as pd
    pp_ok = []
    for mw in (308.0, 300.0, 345.0):
        n1 = S.build_network_v6(mw)["net"]; n0 = S0.build_network_v6(mw)["net"]
        for tbl in ("bus", "line", "trafo", "load", "sgen", "gen", "ext_grid"):
            pp_ok.append(getattr(n1, tbl).equals(getattr(n0, tbl)))
    r["pandapower_tables_equal"] = f"{sum(pp_ok)}/{len(pp_ok)}"
    fails += (not all(pp_ok))
    an_ok = []; n_par = 0
    for key in A.SMR_PARAMS:
        for ld in ((211.4, 21.14, 17.13, 0.3), (100.0, 10.0, 16.8, 0.3)):
            s1 = A.build_9bus(key, *ld); s0 = A0.build_9bus(key, *ld)
            for mdl in ("Line", "PQ", "PV", "GENROU", "TGOV1N"):
                m1 = getattr(s1, mdl); m0 = getattr(s0, mdl)
                for p in m1.params:
                    v1 = np.asarray(getattr(m1, p).v); v0 = np.asarray(getattr(m0, p).v)
                    n_par += 1
                    an_ok.append(v1.shape == v0.shape and
                                 (v1.dtype.kind not in "fc" or np.array_equal(v1, v0)))
    r["andes_params_equal"] = f"{sum(an_ok)}/{len(an_ok)}"
    fails += (not all(an_ok))
    out["partA"] = r
    print("PART A", r, flush=True)

if "B" in PART:
    import v13_full_pipeline as P
    P.ACACHE = tempfile.mkdtemp(prefix="g1_acache_")      # force ANDES to run
    import run_v13_full as R
    SAMPLE = json.loads(os.environ.get("G1_SAMPLE", "null")) or [
        (1, 0), (1, 6), (1, 7), (28, 6), (28, 3), (55, 6), (55, 0)]
    for combo_id, sc_i in SAMPLE:
        t0 = time.time()
        cid, name, rd, err = R.work((combo_id, sc_i))
        rec = {"combo": combo_id, "scenario": name, "secs": round(time.time() - t0, 1)}
        if err:
            rec.update(ok=False, error=err); fails += 1
        else:
            new = json.loads(json.dumps(rd, default=R._conv))
            old = json.load(open(R._fp(combo_id, name)))
            diff = sorted(k for k in set(new) | set(old) if new.get(k) != old.get(k))
            rec.update(ok=not diff, n_fields=len(old), differing=diff[:20],
                       score=(old.get("weighted_score"), new.get("weighted_score")),
                       verdict=(old.get("verdict"), new.get("verdict")))
            fails += bool(diff)
        out["partB"].append(rec)
        print("PART B", rec, flush=True)
        json.dump(out, open(os.path.join(HERE, "Track G", "g1_identity.json"), "w"), indent=1)

out["failures"] = fails
out["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
json.dump(out, open(os.path.join(HERE, "Track G", "g1_identity.json"), "w"), indent=1)
print("FAILURES", fails)
sys.exit(fails)
