#!/usr/bin/env python3
"""
fp_ladders.py -- Final processes (17 Oct 2026): the Track G inverter minima
re-derived with the three Final-processes fixes in the physics.

WHY
  FP-3 puts the grid-forming current limit inside the simulation (REGF1L).  The
  G2 ladder's current test used to read OUTPUT POWER against 1.2 pu; the limit
  now acts on converter CURRENT, which includes reactive current, and an
  undersized former that reaches it can collapse instead of failing a verdict
  (BWRX-300, 8 halls: unlimited 250 MW carried 1.217 pu of current at 0.967 pu of
  power).  FP-1 changes the island network (main transformer and GSU at their
  derived impedances).  So every minimum is re-derived, not assumed.

WHAT IT RUNS  (the A1.9 procedure, Track G/a19_ladders, with the FP physics)
  1. the inverter ladder, g2_ladder.run, at every (reactor, halls) point:
       BWRX-300            150 ... 400 MW
       NuScale, Natrium    0, 25 ... 125, then 150 ... 400 MW (they keep a machine)
     scram minimum = g2_ladder.minimum (the smallest passing rung with nothing
     failing above it)
  2. the training-surge / job-drain check, g2_fast.run, S1 and S6, ascending
     fast-layer ladder 0 ... 150 MW, stopping at the first pass: starting at the
     scram minimum, the inverter steps up the ladder until both S1 and S6 pass
     at some fast-layer rating.  That inverter is the overall minimum.
     (A1.9 checked 0 and 50 at NuScale 9-10; this checks every rung in order,
     so a 25 MW minimum would be found if it exists.)
  3. writes Track G/fp_ladders/{ladder,fast}_<reactor>_<halls>.json per point,
     scram_minima.json and overall_minima.json, and Track G/g5_minima.json with
     all 18 points (the file g5_gfm, g4_economics and gen_trackG_dash read),
     keeping the previous file as g5_minima_pre_FP_20261017.json.

  Resumable: a rung already in its point file is not re-run -- but only if it
  was computed on the CURRENT physics.  FP-24 (23 Oct 2026): every rung is
  stamped with the physics fingerprint it ran on (v13_full_pipeline.
  physics_fingerprint()); a rung from other physics, or unstamped, is ignored
  and re-run.  On 22 Oct the unstamped 17 Oct rungs were re-read in 28 s and
  the batch-2 grid-forming stores ran on the old minima.

usage:  python fp_ladders.py [--workers 15] [--halls 6,7,8,9,10,11]
                             [--reactors bwrx300,natrium,nuscale]
"""
import os, sys, json, time, argparse, shutil, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUTD = os.path.join(HERE, "Track G", "fp_ladders")
MAKE = {"bwrx300": "make_bwrx300", "natrium": "make_natrium", "nuscale": "make_nuscale_set1"}


def _rungs(smr):
    import g2_ladder as L
    return (tuple(L.LOW_RUNGS) if smr != "bwrx300" else ()) + tuple(L.LADDER)


def _load(p):
    return json.load(open(p)) if os.path.isfile(p) else {}


# R-9b (25 Oct 2026): the fast-layer cutoff ramp changed the fingerprint
# 5048d542bc -> the R2 value, but it acts only inside `_attach_fast_energy_limit`,
# which no ladder run attaches (the ladders never set FAST_BESS_USABLE_MWH; it is
# None unless v13_full_pipeline sets it).  So R1 rungs ARE R2 rungs, bit for bit,
# and are kept rather than re-run (3.7 h).  Extend only with that argument.
FP_EQUIV = set()     # R-16a (R3, 25 Oct): the reactive balance acts on every ladder
                     # build (the tie is open at t = 5 s), so no earlier rung carries over


def _same(v, fp):
    return v.get("physics_fp") == fp or v.get("physics_fp") in FP_EQUIV


def _current(d, fp):
    """FP-24: only the rungs computed on this physics (or one proven equivalent)."""
    return {k: v for k, v in d.items() if isinstance(v, dict) and _same(v, fp)}


def _save(p, d):
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w") as fh:
        json.dump(d, fh, indent=1)
    import arch_v13
    arch_v13.robust_replace(tmp, p)     # OneDrive holds a file it is uploading


def warm_up():
    """Generate REGF1L's numerical code ONCE, before any pool exists: two
    processes generating it at the same time corrupt it (KeyError 'fxc')."""
    import andes_v13 as v12
    ss = v12.build_9bus("bwrx300", 199.9, 21.6, 16.5, 0.3, design="improved",
                        extra_shunts=[], bess_dynamic=True, tes_dynamic=True,
                        gfm_slow_mw=275.0)
    ss.setup()
    assert v12.former_model(ss) is not None and v12.former_model(ss).class_name == "REGF1L", \
        "the published state has the current limit in the loop (GFM_ILIM_IN_LOOP=1)"


def ladder_rung(task):
    smr, h, mw = task
    import campus_scale as cs
    import g2_ladder as L
    cs.set_halls(h)
    ts = time.time()
    r = L.run(smr, mw)
    r["secs"] = round(time.time() - ts, 1)
    return smr, h, mw, r


def fast_point(task):
    """Step the inverter up from the scram minimum until S1 and S6 both pass."""
    smr, h, start, rungs, fp = task
    import campus_scale as cs
    import g2_fast as F
    cs.set_halls(h)
    p = os.path.join(OUTD, f"fast_{smr}_{h}.json")
    res = _load(p)
    for g in [x for x in rungs if x >= start]:
        ok_all = True
        for scen in ("S1", "S6"):
            passed = False
            for fm in F.FAST_LADDER:
                k = f"{smr}|{h}|{scen}|{g:.0f}|{fm:.0f}"
                if k not in res or not _same(res[k], fp):
                    ts = time.time()
                    r = F.run(smr, scen, g, fm)
                    r["secs"] = round(time.time() - ts, 1)
                    r["physics_fp"] = fp
                    res[k] = r
                    _save(p, res)
                    print(f"  {k:28s} {r['outcome']:10s} relay={r.get('relay_events')} "
                          f"margin={r.get('margin_mhz')} {r['secs']}s", flush=True)
                if res[k]["passed"]:
                    passed = True
                    break
            ok_all &= passed
            if not passed:
                break
        if ok_all:
            return smr, h, g
    return smr, h, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=int(os.environ.get("WORKERS", max(1, mp.cpu_count() - 1))))
    ap.add_argument("--halls", default="6,7,8,9,10,11")
    ap.add_argument("--reactors", default="bwrx300,natrium,nuscale")
    a = ap.parse_args()
    os.makedirs(OUTD, exist_ok=True)
    halls = [int(x) for x in a.halls.split(",")]
    reactors = a.reactors.split(",")

    import arch_v13
    FP = arch_v13.published_config_guard("fp_ladders", campus="any")["physics_fp"]
    print(f"physics {FP}: rungs from any other physics are re-run", flush=True)
    print("warming up REGF1L code generation ...", flush=True)
    warm_up()

    # 1. inverter ladders
    tasks = []
    for smr in reactors:
        for h in halls:
            have = _current(_load(os.path.join(OUTD, f"ladder_{smr}_{h}.json")), FP)
            tasks += [(smr, h, float(mw)) for mw in _rungs(smr) if f"{smr}|{h}|{mw:.0f}" not in have]
    # the slowest (largest campus, BWRX-300) first, so the pool drains evenly
    tasks.sort(key=lambda t: (-t[1], t[0] != "bwrx300"))
    print(f"inverter ladder: {len(tasks)} rungs to run, workers {a.workers}", flush=True)
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        for i, (smr, h, mw, r) in enumerate(pool.imap_unordered(ladder_rung, tasks), 1):
            p = os.path.join(OUTD, f"ladder_{smr}_{h}.json")
            r["physics_fp"] = FP
            d = _load(p); d[f"{smr}|{h}|{mw:.0f}"] = r; _save(p, d)
            print(f"[{i}/{len(tasks)}] {smr}|{h}|{mw:.0f}: {r['outcome']} margin={r.get('margin_mhz')} "
                  f"+-{r.get('ripple_half_mhz')} i_peak={r.get('i_peak_pu')} "
                  f"i_after={r.get('i_after_100ms_pu')} t_lim={r.get('t_at_limit_s')} "
                  f"{r.get('error', '')} ({(time.time() - t0) / 60:.0f} min)", flush=True)

    import g2_ladder as L
    scram = {}
    for smr in reactors:
        for h in halls:
            rows = list(_current(_load(os.path.join(OUTD, f"ladder_{smr}_{h}.json")), FP).values())
            scram[f"{smr}|{h}"] = L.minimum(rows)
    _save(os.path.join(OUTD, "scram_minima.json"), scram)
    print("scram minima:", scram, flush=True)

    # 2. S1 / S6 at the minimum, stepping up if needed
    ftasks = [(smr, h, scram[f"{smr}|{h}"], _rungs(smr), FP) for smr in reactors for h in halls
              if scram[f"{smr}|{h}"] is not None]
    overall = {f"{smr}|{h}": None for smr in reactors for h in halls}
    with mp.Pool(min(a.workers, len(ftasks))) as pool:
        for smr, h, g in pool.imap_unordered(fast_point, ftasks):
            overall[f"{smr}|{h}"] = g
            print(f"overall minimum {smr}|{h}: {g}", flush=True)
    _save(os.path.join(OUTD, "overall_minima.json"), overall)

    # 3. the minima of record
    g5 = os.path.join(HERE, "Track G", "g5_minima.json")
    bak = os.path.join(HERE, "Track G", "g5_minima_pre_FP_20261017.json")
    if os.path.isfile(g5) and not os.path.isfile(bak):
        shutil.copy2(g5, bak)
    # FP-24: keep the minima the batch-2 grid-forming stores first ran on
    bak2 = os.path.join(HERE, "Track G", "g5_minima_pre_FP2_20261022.json")
    if os.path.isfile(g5) and not os.path.isfile(bak2):
        shutil.copy2(g5, bak2)
    prev = _load(g5)
    old = {f"{smr}|{h}": prev.get(f"{MAKE[smr]}|{h}") for smr in reactors for h in halls}
    new = {f"{MAKE[k.split('|')[0]]}|{k.split('|')[1]}": v for k, v in overall.items()}
    missing = [k for k, v in overall.items() if v is None]
    if missing:
        print(f"!! no passing inverter on the ladder at {missing}: g5_minima.json NOT written; "
              "extend the ladder before the G5 sweep", flush=True)
        sys.exit(2)
    _save(g5, new)
    print("\nminimum grid-forming inverter, MW (previous g5_minima -> this physics):", flush=True)
    for smr in reactors:
        print(f"  {smr:8s} " + "  ".join(f"{h}: {old.get(f'{smr}|{h}')} -> {overall[f'{smr}|{h}']}"
                                          for h in halls), flush=True)
    print(f"done in {(time.time() - t0) / 60:.0f} min", flush=True)


if __name__ == "__main__":
    mp.freeze_support()
    main()
