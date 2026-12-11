#!/usr/bin/env python3
"""
F2-b — PROOF THAT SPLITTING S7 DID NOT MOVE S1 THROUGH S6.

The S7 split amends a FROZEN input (W5 freeze memo section 5).  567 published
runs, two dashboards and the A6.0-a ranking rest on S1-S6, and the burden is on
the change to prove it did not touch them.  So this script does not inspect the
diff -- it builds the SAME scenarios from the pre-change module and the
post-change module and compares every array and every field.

  arm PRE  = `smr_bess_sim_pre_f2b.py`, a byte copy of `smr_bess_sim_v13.py`
             taken before the edit (`cmp` against
             `Track F/smr_bess_sim_v13_pre_f2b_reference.py`)
  arm POST = `smr_bess_sim_v13.py` as patched

Layer 1  every S1-S6 scenario dict: arrays BIT-IDENTICAL, scalars equal.
Layer 2  the routing decision and the pre-event operating point the pipeline
         snapshots for each -- structural equality of a dict does not by itself
         prove the pipeline sees the same problem.
Layer 3  a full dispatch run of an S1-S6 scenario on both arms, compared bit
         for bit.  This is the layer that would catch a shared-helper edit
         leaking into a scenario that only LOOKS untouched.
Layer 4  the NEW scenarios are not inert -- the half of the burden that points
         the other way.  S7a and S7b share an ANDES cache key ON PURPOSE (same
         trip), so this layer proves the transient is shared AND the dispatch
         layer is not, which is what distinguishes correct sharing from the
         silent no-op this project keeps finding.
"""
import os, sys, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np
import smr_bess_sim_v13 as POST
import smr_bess_sim_pre_f2b as PRE

S1_S6 = ("S1", "S2", "S3", "S4", "S5", "S6")


def by_tag(mod):
    d = {}
    for fn in mod.ALL_SCENARIOS:
        sc = fn()
        d[sc["short_name"].split(":")[0]] = sc
    return d


def cmp_scen(a, b, tag):
    ka, kb = set(a), set(b)
    if ka != kb:
        return f"{tag}: field set differs {sorted(ka ^ kb)}"
    n_arr = n_sca = 0
    for k in sorted(ka):
        va, vb = a[k], b[k]
        if isinstance(va, np.ndarray) or isinstance(vb, np.ndarray):
            va, vb = np.asarray(va), np.asarray(vb)
            n_arr += 1
            if va.shape != vb.shape or not np.array_equal(va, vb):
                return f"{tag}.{k}: ARRAY DIFFERS (shape {va.shape} vs {vb.shape})"
        else:
            n_sca += 1
            if va != vb:
                return f"{tag}.{k}: {va!r} vs {vb!r}"
    return None, n_arr, n_sca


def route(sc):
    """Reproduce v13_full_pipeline's routing + operating-point snapshot."""
    t_arr = np.asarray(sc["t"], float); n = len(t_arr)
    has_scram = sc.get("scram_min") is not None
    has_island = sc.get("island_min") is not None
    dyn_events = sc.get("dyn_events") or None
    kind = ("s7" if has_scram else "s2" if has_island else
            "dyn" if dyn_events else "ss")
    if has_scram:
        ev_s = float(sc["scram_min"]) * 60.0
    elif has_island:
        ev_s = float(sc["island_min"]) * 60.0
    elif sc.get("dyn_at_min") is not None:
        ev_s = float(sc["dyn_at_min"]) * 60.0
    else:
        ev_s = None
    mid = (int(np.clip(np.searchsorted(t_arr, ev_s) - 2, 0, n - 1))
           if ev_s is not None else n // 2)
    F = (0.8424, 0.0842, 0.0721, 0.0013)   # = v13_full_pipeline fallback (A1.9; was 0.8456, 0.0846, 0.0685, 0.0012)
    def _ld(name, frac):
        arr = sc.get(name)
        if arr is None or np.all(np.asarray(arr) == 0):
            return float(np.asarray(sc["load"])[mid]) * frac
        a = np.asarray(arr, dtype=float)
        # A scenario may declare a SCALAR for a flat channel (bop_mw is
        # FACILITY_BOP_MW in six of eight).  The pipeline sees the run RESULT,
        # where it has already been broadcast to an array; here it has not.
        return float(a) if a.ndim == 0 else float(a[mid])
    loads = dict(gpu_mw=_ld("gpu_mw", F[0]), cool_mw=_ld("cool_mw", F[1]),
                 net_mw=_ld("net_mw", F[2]), bop_mw=_ld("bop_mw", F[3]))
    key = (kind, int(round(loads["gpu_mw"])), int(round(loads["cool_mw"])),
           int(round(loads["net_mw"])), int(round(loads["bop_mw"])))
    return kind, mid, loads, key


def main():
    pre, post = by_tag(PRE), by_tag(POST)
    rc = 0

    # ── Layer 1 ────────────────────────────────────────────────────────────
    tot_a = tot_s = 0
    for tag in S1_S6:
        if tag not in pre or tag not in post:
            print(f"FAIL layer 1: {tag} missing"); return 1
        r = cmp_scen(pre[tag], post[tag], tag)
        if isinstance(r, str):
            print("FAIL layer 1", r); return 1
        _, na, ns = r
        tot_a += na; tot_s += ns
    print(f"LAYER 1  S1-S6 scenario dicts: 6 scenarios, {tot_a} arrays, "
          f"{tot_s} scalar fields — ALL BIT-IDENTICAL")

    # ── Layer 2 ────────────────────────────────────────────────────────────
    for tag in S1_S6:
        ra, rb = route(pre[tag]), route(post[tag])
        if ra != rb:
            print(f"FAIL layer 2 {tag}: routing/operating point differs\n"
                  f"  PRE  {ra}\n  POST {rb}")
            return 1
    print("LAYER 2  S1-S6 routing + pre-event operating point + ANDES cache "
          "key — IDENTICAL for all six")

    # ── Layer 3 ────────────────────────────────────────────────────────────
    if not getattr(POST, "_PP_AVAILABLE", False):
        print("LAYER 3  SKIPPED (pandapower unavailable)")
    else:
        which = os.environ.get("F2B_L3", "S3")
        for mod, lbl in ((PRE, "PRE"), (POST, "POST")):
            pass
        outs = {}
        for mod, lbl in ((PRE, "PRE"), (POST, "POST")):
            fn = next(f for f in mod.ALL_SCENARIOS
                      if f()["short_name"].startswith(which))
            net = mod.build_network_v6(mod.make_natrium().rated_mw)
            res = mod.run_scenario(mod.make_natrium, mod.make_ess_megapack_md,
                                   fn(), net, fast_factory=mod.make_fast_sc_only)
            outs[lbl] = res
        bad = []
        nchk = 0
        for k in sorted(set(outs["PRE"]) & set(outs["POST"])):
            a, b = outs["PRE"][k], outs["POST"][k]
            if isinstance(a, np.ndarray) and isinstance(b, np.ndarray):
                nchk += 1
                if a.shape != b.shape or not np.array_equal(a, b):
                    bad.append(k)
        if bad:
            print(f"FAIL layer 3 {which}: arrays differ -> {bad}"); return 1
        sa = PRE.score_result_weighted(outs["PRE"])
        sb = POST.score_result_weighted(outs["POST"])
        dif = [k for k in sa if k in sb and sa[k] != sb[k]]
        if dif:
            print(f"FAIL layer 3 {which}: score terms differ -> {dif}"); return 1
        print(f"LAYER 3  {which} full dispatch run, Natrium/MegapackMD/SC: "
              f"{nchk} result arrays and all {len(sa)} score terms "
              f"BIT-IDENTICAL (weighted_score {sa['weighted_score']} both arms)")

    # ── Layer 4 ────────────────────────────────────────────────────────────
    s7_old = pre["S7"]
    s7a, s7b = post["S7a"], post["S7b"]

    ka, kb = route(s7a)[3], route(s7b)[3]
    ko = route(s7_old)[3]
    print(f"LAYER 4a S7a ANDES cache key {ka}")
    print(f"         S7b ANDES cache key {kb}")
    print(f"         old S7 cache key    {ko}")
    if ka != kb:
        print("FAIL layer 4a: S7a and S7b must share the cache key — they are "
              "the same trip at the same operating point"); rc = 1
    if ka != ko:
        print("FAIL layer 4a: S7a's operating point moved from published S7 — "
              "the transient results were supposed to be unaffected"); rc = 1
    else:
        print("         -> S7a's transient is UNCHANGED from published S7, and "
              "S7b shares it (same trip). Correct, and now measured.")

    ga, gb = np.asarray(s7a["load"]), np.asarray(s7b["load"])
    ndiff = int(np.sum(ga != gb))
    first = int(np.argmax(ga != gb)) if ndiff else -1
    print(f"LAYER 4b S7a vs S7b dispatch load arrays: {ndiff}/{len(ga)} samples "
          f"differ, first at t={first} min; max |delta| = "
          f"{np.abs(ga - gb).max():.2f} MW")
    if ndiff == 0:
        print("FAIL layer 4b: S7b is INERT — identical dispatch array to S7a")
        rc = 1
    if s7a.get("reconnect_min") is None or s7b.get("reconnect_min") is not None:
        print("FAIL layer 4b: the island flag does not differ "
              f"(S7a rec={s7a.get('reconnect_min')}, S7b rec={s7b.get('reconnect_min')})")
        rc = 1
    else:
        print(f"         island flag: S7a reconnects at "
              f"{s7a['reconnect_min']:.0f} min, S7b reconnect_min is None so "
              f"`is_islanded` stays True to the end of the run")

    old_isl = float(s7_old["reconnect_min"]) - float(s7_old["island_min"])
    new_isl = float(s7a["reconnect_min"]) - float(s7a["island_min"])
    d_old, d_new = np.asarray(s7_old["load"]), ga
    print(f"LAYER 4c S7a island duration {old_isl:.0f} -> {new_isl:.0f} min "
          f"(the frozen-input amendment). Dispatch load array vs published S7: "
          f"{int(np.sum(d_old != d_new))}/{len(d_new)} samples differ, "
          f"mean |delta| {np.abs(d_old - d_new).mean():.3f} MW, "
          f"energy {np.trapz(d_old)/60:.2f} -> {np.trapz(d_new)/60:.2f} MWh")

    print("PASS — S1-S6 untouched; S7a transient unchanged; S7b is live."
          if rc == 0 else "FAILURES ABOVE")
    return rc


if __name__ == "__main__":
    sys.exit(main())
