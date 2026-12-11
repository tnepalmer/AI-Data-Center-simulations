#!/usr/bin/env python3
"""
fp_fix_gfm_limit.py -- Final processes follow-up (18 Oct 2026).

The re-sweep found 18 grid-forming records (NuScale + the new 25 MW G2 minimum,
no fast layer -- combo 085 -- at 6, 7 and 8 halls, both architectures) where
REGF1L's limit did not hold: the converter current ran to 6-150,000 pu while
no collapse check fired.  v13_full_pipeline._gfm_limit_verdict now charges
GFM_OVERCURRENT (a hard operation, as before FP-3) whenever the current stays
above 1.2 pu x 1.005 after the first 100 ms at the limit.

This script
  1. finds every live grid-forming record whose limit did not hold,
  2. moves it to full/_fp_limit_not_held_20261018/<store>/ (kept, not deleted),
  3. re-runs g5_gfm for each affected store -- the driver writes only the
     missing records, and their ANDES windows are cache hits, so it is quick,
  4. prints old against new for each.

usage:  python fp_fix_gfm_limit.py          (WORKERS defaults to 15)
"""
import os, sys, json, glob, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
LIM = 1.2 * 1.005
Q = os.path.join("full", "_fp_limit_not_held_20261018")


def not_held(p):
    r = json.load(open(p, encoding="utf-8"))
    g = (r.get("andes_relay") or {}).get("gfm") or {}
    ia = g.get("i_after_100ms_pu")
    return r if (g.get("limit_in_loop") and ia is not None and ia > LIM
                 and not any(e.get("name") == "GFM_OVERCURRENT"
                             for e in (r.get("andes_relay") or {}).get("events") or [])) else None


def main():
    moved = {}
    for store in sorted(glob.glob(os.path.join("full", "runs_*_gfm"))):
        if "_pre_" in store:
            continue
        for p in sorted(glob.glob(os.path.join(store, "*.json"))):
            r = not_held(p)
            if r is None:
                continue
            dst = os.path.join(Q, os.path.basename(store))
            os.makedirs(dst, exist_ok=True)
            shutil.move(p, os.path.join(dst, os.path.basename(p)))
            moved.setdefault(os.path.basename(store), []).append(
                (os.path.basename(p), r["weighted_score"], r["verdict"]))
    print(f"{sum(len(v) for v in moved.values())} records moved to {Q}", flush=True)
    for store in moved:
        _, arch, h, _ = store.split("_")
        env = dict(os.environ, ARCHITECTURE=arch, CAMPUS_HALLS=h[1:],
                   WORKERS=os.environ.get("WORKERS", "15"), PYTHONUNBUFFERED="1")
        print(f"-- g5_gfm {arch} {h}", flush=True)
        rc = subprocess.call([sys.executable, "g5_gfm.py"], env=env, cwd=HERE)
        if rc:
            raise SystemExit(f"g5_gfm {store} exited {rc}")
    print("\nold -> new", flush=True)
    for store, rows in moved.items():
        for fn, s0, v0 in rows:
            r = json.load(open(os.path.join("full", store, fn), encoding="utf-8"))
            ev = [e.get("name") for e in (r.get("andes_relay") or {}).get("events") or []]
            print(f"  {store}/{fn[:40]}: {s0} {v0} -> {r['weighted_score']} {r['verdict']}  {ev}", flush=True)


if __name__ == "__main__":
    main()
