#!/usr/bin/env python3
"""
A4.0b - Full audit: which scenarios actually produce an ANDES transient?

S3 was found to route to the pipeline's `ss` branch, which builds a 9-bus
system with NO disturbance and runs it flat for 40 s.  This checks all seven.

For each scenario it reports:
  - what the scenario's own dispatch array does (the intended disturbance)
  - which ANDES `kind` v13_full_pipeline routes it to
  - what the ANDES pass ACTUALLY simulates, measured

Author: Track A / A4.0b   Date: 2026-09-03
"""

# 2026-09-23 (V13 consolidation): the model modules live in the folder ROOT,
# not in Track A/.  These scripts only ever inserted their own directory, so
# they used to import only when launched from the model folder.
import os as _os13, sys as _sys13
_ROOT13 = _os13.path.dirname(_os13.path.dirname(_os13.path.abspath(__file__)))
if _ROOT13 not in _sys13.path:
    _sys13.path.insert(0, _ROOT13)
import os, sys, warnings, logging, time
os.environ.setdefault("MPLBACKEND", "Agg")
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import andes_base_v13 as v10
import andes_v13 as v12
import smr_bess_sim_v13 as sim

SMR = "natrium"


def route(sc):
    """Reproduce v13_full_pipeline.v12_frequency_pass's kind selection."""
    if sc.get("scram_min") is not None:
        return "s7"
    if sc.get("island_min") is not None:
        return "s2"
    return "ss"


def dispatch_disturbance(sc):
    """What the scenario's own load array does, on the 60 s dispatch grid."""
    load = np.asarray(sc["load"], dtype=float)
    d = np.abs(np.diff(load))
    return dict(lo=load.min(), hi=load.max(), rng=load.max() - load.min(),
                max_step=d.max() if len(d) else 0.0,
                n_over_thresh=int((d >= v10.LOAD_STEP_THRESHOLD_MW).sum()))


def loads_at_event(sc):
    """Mirror v12_frequency_pass's pre-event load snapshot."""
    t = np.asarray(sc["t"], dtype=float); n = len(t)
    if sc.get("scram_min") is not None:
        ev = sc["scram_min"] * 60.0
    elif sc.get("island_min") is not None:
        ev = sc["island_min"] * 60.0
    else:
        ev = None
    mid = int(np.clip(np.searchsorted(t, ev) - 2, 0, n - 1)) if ev is not None else n // 2

    def _ld(name, frac):
        a = sc.get(name)
        if a is None or np.all(np.asarray(a) == 0):
            return float(np.asarray(sc["load"])[mid]) * frac
        a = np.asarray(a, dtype=float)
        return float(a[mid]) if a.ndim else float(a)
    return dict(gpu_mw=_ld("gpu_mw", 0.60), cool_mw=_ld("cool_mw", 0.25),
                net_mw=_ld("net_mw", 0.08), bop_mw=max(_ld("bop_mw", 0.04), 2.0))


def run_kind(kind, loads):
    """Exactly what v13_full_pipeline._run_andes does for this kind."""
    if kind == "s7":
        (t, f, vb), _ = v12.run_s7_scram(SMR, load=loads, try_reconnect=False)
    elif kind == "s2":
        t, f, vb = v12.run_s2_islanding(SMR, load=loads)
    else:
        ss = v12.build_9bus(SMR, loads["gpu_mw"], loads["cool_mw"],
                            loads["net_mw"], loads["bop_mw"],
                            design="improved", extra_shunts=[],
                            bess_dynamic=True, tes_dynamic=True)
        t, f, vb = v12.run_tds(ss, tf=40.0)
    f = np.asarray(f, dtype=float)
    ok = np.isfinite(f) & (f > 40) & (f < 80)
    return dict(dev_mhz=float(np.abs(f[ok] - 60.0).max() * 1000) if ok.any() else None,
                nadir=float(f[ok].min()) if ok.any() else None,
                vmin=float(np.asarray(vb).min()))


BUILDERS = [
    ("S1", "AI training surge", sim.scenario_1_training_surge),
    ("S2", "Grid islanding", sim.scenario_2_islanding),
    ("S3", "Cooling failure", sim.scenario_3_cooling_failure),
    ("S4", "Black start", sim.scenario_4_black_start),
    ("S5", "Inference marathon", sim.scenario_5_inference_marathon),
    ("S6", "Training to inference", sim.scenario_6_train_to_inference),
    ("S7", "Partial SCRAM + reconnect", sim.scenario_7_partial_scram_reconnect),
]

INERT_MHZ = 50.0   # below this the ANDES pass simulated nothing meaningful

if __name__ == "__main__":
    W = 96
    print("=" * W)
    print("A4.0b  SCENARIO AUDIT  --  what does the ANDES pass actually simulate?")
    print("=" * W)
    print(f"\nLOAD_STEP_THRESHOLD_MW = {v10.LOAD_STEP_THRESHOLD_MW}"
          f"   LOAD_STEP_MAX_EVENTS = {v10.LOAD_STEP_MAX_EVENTS}"
          f"   EVENT_WINDOW_S = {v10.EVENT_WINDOW_S}")

    rows = []
    for tag, name, fn in BUILDERS:
        sc = fn()
        d = dispatch_disturbance(sc)
        k = route(sc)
        ld = loads_at_event(sc)
        t0 = time.time()
        try:
            r = run_kind(k, ld)
            err = None
        except Exception as e:
            r = dict(dev_mhz=None, nadir=None, vmin=None)
            err = f"{type(e).__name__}: {e}"[:60]
        rows.append(dict(tag=tag, name=name, kind=k, err=err,
                         secs=time.time() - t0, **d, **r,
                         markers=", ".join(m for m in
                             ("scram_min", "island_min", "reconnect_min", "black_start")
                             if sc.get(m) is not None) or "none"))
        print(f"  {tag} {name:<26} kind={k:<3} "
              f"dispatch range {d['rng']:6.1f} MW, max step {d['max_step']:5.1f} MW  "
              f"-> ANDES dev {('%8.1f mHz' % r['dev_mhz']) if r['dev_mhz'] is not None else '   ERROR'}"
              f"  ({time.time()-t0:.0f}s)", flush=True)

    print("\n" + "=" * W)
    print("VERDICT TABLE")
    print("=" * W)
    print(f"  {'':<4}{'scenario':<26}{'markers':<24}{'kind':<6}"
          f"{'dispatch':>12}{'ANDES dev':>12}{'':>4}")
    print(f"  {'':<4}{'':<26}{'':<24}{'':<6}{'range MW':>12}{'mHz':>12}")
    print("  " + "-" * (W - 4))
    inert = []
    for r in rows:
        flag = ""
        if r["dev_mhz"] is None:
            flag = " ERR"
        elif r["dev_mhz"] < INERT_MHZ:
            flag = " INERT"
            inert.append(r["tag"])
        print(f"  {r['tag']:<4}{r['name']:<26}{r['markers']:<24}{r['kind']:<6}"
              f"{r['rng']:>12.1f}"
              f"{(('%12.1f' % r['dev_mhz']) if r['dev_mhz'] is not None else '         err')}"
              f"{flag}")

    n_comb = 81
    print("\n" + "=" * W)
    print(f"  Scenarios whose ANDES pass simulates NOTHING: {', '.join(inert) if inert else 'none'}")
    print(f"  That is {len(inert)}/7 scenarios = {len(inert)*n_comb} of "
          f"{7*n_comb} runs = {len(inert)/7*100:.0f} % of the sweep.")
    print("=" * W)

    print("\n[WHY]  v13_full_pipeline.v12_frequency_pass selects the run kind as:")
    print("         kind = 's7' if scram_min else ('s2' if island_min else 'ss')")
    print("       and _run_andes's 'ss' branch is:")
    print("         build_9bus(..., extra_shunts=[]) ; run_tds(ss, tf=40)")
    print("       - no island, no scram, no shunt, no disturbance of any kind.")
    print("\n[AND]  detect_events() DOES find load steps >= "
          f"{v10.LOAD_STEP_THRESHOLD_MW:.0f} MW and stores them in")
    print("       res['andes_events'] - but v12_frequency_pass never reads them.")
    print("       The load-step detector is decorative in v12.  Even in the v10")
    print("       path, _build_event_window's 'load_step' branch builds a system")
    print("       and applies no disturbance either.")
    steps = [r for r in rows if r["n_over_thresh"] > 0]
    print(f"\n       Scenarios with a detectable >= {v10.LOAD_STEP_THRESHOLD_MW:.0f} MW dispatch step: "
          f"{', '.join(r['tag'] for r in steps) if steps else 'none'}")
