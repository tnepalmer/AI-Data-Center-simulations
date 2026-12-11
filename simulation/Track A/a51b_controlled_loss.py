#!/usr/bin/env python3
"""
a51b_controlled_loss.py -- A5.1-b (7 Oct 2026): the controlled generation-loss case.

A5.1 R3: give all three reactors the SAME fractional generation loss so the
dynamic response (inertia, governor, droop, storage) is compared with
architecture held out.  S7a is each reactor's own N-1 and is the right SELECTION
study (A5.1 Rev B, F4/F5); this is the decomposition a reviewer may ask for.

Case: 8-hall campus (LOAD_S7, 249.97 MW), islanded at t = 5 s, at t = 10 s the
turbine is capped to 75 % of its pre-event output (a 62.5 MW loss -- one NuScale
module's share) with the machine kept online for every reactor, no post-scram
shed (so nothing but the dynamics arrests it), Natrium's TES held static (so the
salt turbine does not hand Natrium extra generation), relays off and on.
Storage is the record fleet the S7 runner builds by default.

Restores every parameter it touches.  Writes Track A/a51b_controlled_loss.json.
"""
import os, sys, json, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import andes_v13 as v


def run(key, relays):
    p = v.SMR_PARAMS[key]
    saved = copy.deepcopy(p)
    shed_saved = v._shed_deficit_mw
    try:
        p["turbine_survives_scram"] = True
        p["post_scram_frac"] = 0.75
        v._shed_deficit_mw = lambda *a, **k: 0.0
        out = v.run_s7_scram(key, design="improved", tes_dynamic=False,
                             try_reconnect=False, relays=relays)
    finally:
        p.clear(); p.update(saved)
        v._shed_deficit_mw = shed_saved
    res, info = out
    t = np.asarray(res[0]); f = np.asarray(res[1])
    k10 = np.searchsorted(t, 10.0)
    nadir = float(f[k10:].min()); tn = float(t[k10 + int(np.argmin(f[k10:]))] - 10.0)
    roc = np.gradient(f[k10:k10 + 40], t[k10:k10 + 40])
    settle = float(f[np.searchsorted(t, min(t[-1], 60.0)) - 1])
    return dict(reactor=key, relays=relays, nadir_hz=round(nadir, 4), t_nadir_s=round(tn, 2),
                rocof_hz_s=round(float(roc.min()), 3), settle_hz=round(settle, 4),
                relay_events=[e.get("name") for e in (info.get("relay_events") or [])] if isinstance(info, dict) else None)


def main():
    rows = []
    for key in ("nuscale", "bwrx300", "natrium"):
        for rel in (False, True):
            r = run(key, rel); rows.append(r); print(r, flush=True)
    json.dump(rows, open(os.path.join(HERE, "a51b_controlled_loss.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
