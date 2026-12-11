#!/usr/bin/env python3
"""
fp_harness.py -- Final processes proof harness (17 Oct 2026).

Re-runs stored cases through the production drivers' own work() functions and
returns the records WITHOUT writing to any run store, so the same case can be
run with the Final-processes switches off (must reproduce the stored record)
and on (the prediction for the re-sweep).

The drivers' published_config_guard is bypassed here on purpose: the harness
writes nothing, and the guard exists to stop a non-published state writing a
store.

usage:  python3 fp_harness.py DRIVER STORE OUT.json CASE [CASE ...]
  DRIVER  run_v13_full | run_v13_arch | g3_catalogue | g5_gfm
  STORE   the live store the records come from (for the comparison)
  CASE    combo,S-tag   e.g. 87,S7a
Environment as for the driver (ARCHITECTURE, CAMPUS_HALLS) plus the switches
(UPSTREAM_Z_DERIVED, FS_SETTLE_CONTINUOUS, UFLS_DISPATCH_ALIGNED, GFM_ILIM_IN_LOOP,
FREQ_ENVELOPE_BOTH); all "0" is the published pre-FP state and must reproduce
the stored records.
"""
import os, sys, json, importlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arch_v13
arch_v13.published_config_guard = lambda *a, **k: {"harness": True}

driver, store, out = sys.argv[1], sys.argv[2], sys.argv[3]
cases = [c.split(",") for c in sys.argv[4:]]
D = importlib.import_module(driver)
scen = getattr(D, "SCENARIOS", None)

def sc_index(tag):
    if scen is not None:
        for i, (_fn, name) in enumerate(scen):
            if name.split(":")[0] == tag:
                return i
    for i, fn in enumerate(D.dash.ALL_SCENARIOS):
        if fn()["short_name"].split(":")[0] == tag:
            return i
    raise KeyError(tag)

res = []
for cid, tag in cases:
    t0 = time.time()
    combo_id, sc_name, rd, err = D.work((int(cid), sc_index(tag)))
    rec = None
    fn = arch_v13.safe_run_name(int(cid), sc_name)
    p = os.path.join(HERE, "full_ref", store, fn)
    if os.path.isfile(p):
        rec = json.load(open(p))
    res.append(dict(combo=int(cid), scen=tag, file=fn, err=err, secs=round(time.time() - t0, 1),
                    new=rd, stored=rec))
    m = rd or {}
    sm = rec or {}
    print(f"{cid} {tag}: new {m.get('weighted_score')} {m.get('verdict')}  "
          f"stored {sm.get('weighted_score')} {sm.get('verdict')}  {err or ''}", flush=True)
json.dump(res, open(out, "w"), default=arch_v13._conv)
