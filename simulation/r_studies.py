#!/usr/bin/env python3
"""
r_studies.py -- Track R (Refinement) studies that are NOT scored scenarios (24 Oct 2026).

The expert panel (Expert_Panel_Review_2026-10-23) asked for these as separate
studies, and Nathan scoped them that way: R-4 and R-6 do not add new scored
scenarios to the sweep of record.  Everything here runs on the Track R physics
(all R switches on, the same state the re-sweep publishes) and writes only to
"Track R/" -- never to a run store.

STUDIES  (each one answers one question)
  launch   R-4a  Does the island survive a full-campus job launch: the GPUs go from
                 the 20 % idle floor to 97 % (~+154 MW) in 2 s?  S1 runs +75 MW.
  ckpt     R-4b  Does it survive the emergency checkpoint drop -- 141.2 MW of load
                 rejected in seconds (A1.5 s.4) -- with over-frequency protection
                 ACTING (an inverter or generator over-frequency trip is applied
                 and the case re-run, like the UFLS loop), not only scanned?
  osc      R-4c  How deep do the frequency swings get as the collective oscillation
                 is swept: amplitude 0.30-0.80 of the 2 s swing, frequency
                 0.05-3 Hz (0.12 and 0.67 Hz are FP-13's measured modes)?
  nopfr    R-3   Sensitivity: the reactor gives NO frequency response at all (no
                 fast-valving band, no ramp) -- S7a and the launch, every reactor.
  tie      R-6a  S7-H: the S7a trip with the 138 kV tie still IN SERVICE (the real
                 design case for architecture A).  Output: the peak tie import --
                 the tie rating and firm-service requirement.
  n1       R-6b  N-1 on NET output: gross rating, less house load, less one unit,
                 less the 45 C dry-cooled design-day derate, against 237.3 MW of
                 load.  Arithmetic, no simulation.

Run on the PC from Current V13 (r_resweep.py calls it as its "studies" step):
    python r_studies.py              all studies, WORKERS processes (default 15)
    python r_studies.py osc tie      only those
Results: Track R/r_studies_20261024.json and Track R/R_studies_20261024.md.
Re-running skips any (study, case) already in the json.

MODEL LIMITS, stated
  * Load steps act through the dyn shunt (constant impedance) at the GPU bus, as
    every andes_dyn event does; the GPU load itself is constant power.  At the
    0.93-1.0 pu this island runs at, the difference is under 7 % of the step.
  * Storage is the build default (slow 150 MW, fast 75 MW), not every catalogue
    combination: these are mechanism studies, not a re-ranking.
  * The oscillation at 3 Hz is sampled at 12 points per cycle (28 ms) against a
    33 ms solver step, so it is aliased; its row is flagged step_limited.
"""
import os, sys, json, time, math
import multiprocessing as mp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TAG = "20261024"
OUT_DIR = os.path.join(HERE, "Track R")
OUT_JSON = os.path.join(OUT_DIR, f"r_studies_{TAG}.json")
OUT_MD = os.path.join(OUT_DIR, f"R_studies_{TAG}.md")
WORKERS = int(os.environ.get("WORKERS", str(max(1, mp.cpu_count() - 1))))

REACTORS = ["nuscale", "bwrx300", "natrium"]
GPU_MW = 199.9                     # A1.9 campus GPU load, 8 halls
COOL_MW, NET_MW, BOP_MW = 19.99, 17.1, 0.3
CAMPUS_MW = GPU_MW + COOL_MW + NET_MW + BOP_MW          # 237.29
IDLE_FRAC, LAUNCH_TO_FRAC = 0.20, 0.97                   # R-4: idle floor -> 97 %
LAUNCH_MW = round((LAUNCH_TO_FRAC - IDLE_FRAC) * GPU_MW, 1)   # ~154 MW
CKPT_DROP_MW = 141.2               # A1.5 s.4 emergency checkpoint
OSC_AMPS = [0.30, 0.50, 0.80]      # x the 2 s swing (AI_TRAIN_SWING_FRAC_2S x nameplate)
OSC_HZ = [0.05, 0.12, 0.20, 0.67, 1.5, 3.0]
OF_MAX_ITER = 4

# R-6b inputs.  ASSUMED values are marked; the range is the point.
N1 = {   # gross MWe, largest single unit MWe
    "nuscale": dict(gross=308.0, unit=77.0, label="NuScale 4x77"),
    "bwrx300": dict(gross=300.0, unit=300.0, label="BWRX-300"),
    "natrium": dict(gross=500.0, unit=500.0, label="Natrium (one 500 MW turbine)"),
}
HOUSE_FRAC = (0.04, 0.06)          # ASSUMED station service, fraction of gross
DESIGN_DAY_DERATE = (0.07, 0.14)   # ASSUMED 45 C dry-cooled derate (panel: 190-205 of ~220)


def _loads(gpu=GPU_MW):
    return dict(gpu_mw=gpu, cool_mw=COOL_MW, net_mw=NET_MW, bop_mw=BOP_MW)


def _set_pfr(no_pfr):
    import andes_v13 as A, andes_base_v13 as B
    A.R_NO_PFR = B.R_NO_PFR = bool(no_pfr)


def _summ(t, f, ev):
    import numpy as np
    f = np.asarray(f, float)
    ok = np.isfinite(f)
    return dict(f_min=round(float(f[ok].min()), 4), f_max=round(float(f[ok].max()), 4),
                relay_events=[(e.get("name"), round(float(e.get("t", 0)), 2)) for e in ev or []],
                ufls=any(str(e.get("name", "")).startswith("UFLS") for e in ev or []))


def _dyn(key, loads, events, of_acting=False):
    """run_dyn, with over-frequency protection optionally ACTING."""
    import andes_v13 as A, andes_dyn as D, andes_of as OF
    if not of_acting:
        t, f, vb, ev = D.run_dyn(key, loads, events)
        return dict(**_summ(t, f, ev), of_trips=[e["stage"] for e in OF.scan(t, f)[0]])
    # Fixed-point loop like the UFLS relays: apply the earliest OF trip, re-run.
    applied = []
    orig = A.build_9bus
    try:
        for it in range(OF_MAX_ITER):
            def _b(*a, **k):
                ss = orig(*a, **k)
                for (dev, model, tt, idx) in applied:
                    ss.add("Toggle", dict(idx=idx, model=model, dev=dev, t=tt))
                return ss
            A.build_9bus = _b
            t, f, vb, ev = D.run_dyn(key, loads, events)
            trips, _ = OF.scan(t, f)
            new = [e for e in trips if e["stage"] not in [a[3].split("|")[0] for a in applied]]
            if not new:
                break
            e = min(new, key=lambda x: x["t"])
            tt = round(e["t"] + max(e["required_s"], 0.05), 3)
            ss_probe = orig(key, loads["gpu_mw"], loads["cool_mw"], loads["net_mw"],
                            loads["bop_mw"])
            if e["device"] == "inverter":
                for r in list(ss_probe.REGCA1.idx.v):
                    applied.append((r, "REGCA1", tt, f"{e['stage']}|{r}"))
            else:
                for g in list(ss_probe.GENROU.idx.v):
                    applied.append((g, "GENROU", tt, f"{e['stage']}|{g}"))
        return dict(**_summ(t, f, ev), of_trips=[a[3] for a in applied], of_iterations=it + 1)
    finally:
        A.build_9bus = orig


def case_launch(key, no_pfr=False):
    _set_pfr(no_pfr)
    ev = [{"kind": "ramp", "t": 10.0, "dur_s": 2.0, "delta_mw": LAUNCH_MW}]
    return _dyn(key, _loads(round(IDLE_FRAC * GPU_MW, 2)), ev)


def case_ckpt(key):
    _set_pfr(False)
    ev = [{"kind": "ramp", "t": 10.0, "dur_s": 2.0, "delta_mw": -CKPT_DROP_MW}]
    return _dyn(key, _loads(), ev, of_acting=True)


def case_osc(key, amp, hz):
    _set_pfr(False)
    import smr_bess_sim_v13 as S
    swing = S.AI_TRAIN_SWING_FRAC_2S * S.CAMPUS_IT_NAMEPLATE_MW
    cyc = max(3, min(8, int(100.0 * hz)))
    ev = [{"kind": "osc", "t": 10.0, "amp_mw": round(amp * swing, 1),
           "period_s": round(1.0 / hz, 4), "cycles": cyc}]
    r = _dyn(key, _loads(), ev)
    r.update(amp_mw=round(amp * swing, 1), cycles=cyc,
             step_limited=(1.0 / hz / 12.0) < (1.0 / 30.0))
    return r


def case_s7a(key, no_pfr=False):
    _set_pfr(no_pfr)
    import andes_v13 as A
    trip = "unit" if key == "natrium" else "reactor"
    (t, f, vb), info = A.run_s7_scram(key, load=_loads(), try_reconnect=False, trip_event=trip)
    return _summ(t, f, info.get("relay_events"))


def case_tie(key):
    """S7-H: the S7a event with the tie in service; peak tie import."""
    _set_pfr(False)
    import numpy as np
    import andes_v13 as A
    ld = _loads()
    ss = A.build_9bus(key, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                      design="improved", extra_shunts=["Sh_GPU"])
    trip = "unit" if key == "natrium" else "reactor"
    A._apply_scram_v12(ss, key, sum(ld.values()) / A.BASE_MVA, "improved", t0=10.0,
                       total_load_mw=sum(ld.values()), gpu_mw=ld["gpu_mw"],
                       islanded=False, trip_event=trip)
    t, f, vb = A.run_tds(ss, tf=70.0, v_floor=-1.0)
    Y = np.asarray(ss.dae.ts.y)
    i3, i2 = ss.Bus.idx2uid(3), ss.Bus.idx2uid(2)
    va, aa = ss.Bus.v.a, ss.Bus.a.a
    V3 = Y[:, va[i3]] * np.exp(1j * Y[:, aa[i3]])
    V2 = Y[:, va[i2]] * np.exp(1j * Y[:, aa[i2]])
    ln = list(ss.Line.idx.v).index("L_Grid")
    z = complex(ss.Line.r.v[ln], ss.Line.x.v[ln])
    s = V3 * np.conj((V3 - V2) / z) * A.BASE_MVA        # import into the campus, MVA
    tt = np.asarray(ss.dae.ts.t)
    pre = float(np.real(s[tt < 9.9]).mean())
    return dict(**_summ(t, f, []), tie_pre_mw=round(pre, 1),
                tie_peak_mw=round(float(np.real(s).max()), 1),
                tie_end_mw=round(float(np.real(s)[-1]), 1),
                tie_peak_mva=round(float(np.abs(s).max()), 1))


def n1_table():
    rows = []
    for k, d in N1.items():
        lo_hi = []
        for house in HOUSE_FRAC:
            for der in DESIGN_DAY_DERATE:
                net = (d["gross"] - d["unit"]) * (1 - house)
                lo_hi.append((net, net * (1 - der)))
        rows.append(dict(reactor=d["label"], gross=d["gross"],
                         n1_net_mw=(round(min(a for a, _ in lo_hi)), round(max(a for a, _ in lo_hi))),
                         n1_design_day_mw=(round(min(b for _, b in lo_hi)), round(max(b for _, b in lo_hi))),
                         load_mw=round(CAMPUS_MW, 1),
                         tie_needed_mw=(round(max(0, CAMPUS_MW - max(b for _, b in lo_hi))),
                                        round(max(0, CAMPUS_MW - min(b for _, b in lo_hi))))))
    return rows


def tasks(which):
    T = []
    for k in REACTORS:
        if "launch" in which: T.append(("launch", k, (k,)))
        if "ckpt" in which: T.append(("ckpt", k, (k,)))
        if "nopfr" in which:
            T.append(("nopfr_launch", k, (k, True)))
            T.append(("nopfr_s7a", k, (k, True)))
            T.append(("s7a_ref", k, (k, False)))
        if "tie" in which: T.append(("tie", k, (k,)))
        if "osc" in which:
            for a in OSC_AMPS:
                for h in OSC_HZ:
                    T.append(("osc", f"{k}|{a}|{h}", (k, a, h)))
    return T


FN = {"launch": case_launch, "ckpt": case_ckpt, "osc": case_osc, "tie": case_tie,
      "nopfr_launch": case_launch, "nopfr_s7a": case_s7a, "s7a_ref": case_s7a}


def _work(task):
    study, case, args = task
    import logging, warnings
    logging.disable(logging.ERROR); warnings.filterwarnings("ignore")
    t0 = time.time()
    try:
        r = FN[study](*args)
        r["collapsed"] = False
    except Exception as e:
        import andes_v13 as A
        r = dict(collapsed=isinstance(e, A.TDSFailed), error=f"{type(e).__name__}: {e}")
    r["secs"] = round(time.time() - t0, 1)
    return study, case, r


def write_md(res):
    L = [f"# Track R studies ({TAG})", "",
         "Track R physics (all R switches on).  Storage at the build default (slow 150 MW, "
         "fast 75 MW).  Generated by r_studies.py; numbers are simulation outputs.", ""]
    def g(s, c): return res.get(s, {}).get(c, {})
    def fm(r):
        if not r: return "not run"
        if r.get("collapsed"): return "COLLAPSED"
        if r.get("error"): return "error: " + r["error"][:60]
        return f"{r['f_min']:.3f} / {r['f_max']:.3f}"
    L += ["## R-4a full-campus job launch (+%.0f MW in 2 s from 20 %% idle)" % LAUNCH_MW, "",
          "| Reactor | f min / max (Hz) | relays | no-PFR f min / max | no-PFR relays |", "|---|---|---|---|---|"]
    for k in REACTORS:
        a, b = g("launch", k), g("nopfr_launch", k)
        L.append(f"| {k} | {fm(a)} | {a.get('relay_events', '')} | {fm(b)} | {b.get('relay_events', '')} |")
    L += ["", "## R-3 sensitivity: S7a with and without reactor frequency response", "",
          "| Reactor | S7a f min / max | relays | no-PFR f min / max | no-PFR relays |", "|---|---|---|---|---|"]
    for k in REACTORS:
        a, b = g("s7a_ref", k), g("nopfr_s7a", k)
        L.append(f"| {k} | {fm(a)} | {a.get('relay_events', '')} | {fm(b)} | {b.get('relay_events', '')} |")
    L += ["", "## R-4b checkpoint drop (-%.1f MW), over-frequency protection acting" % CKPT_DROP_MW, "",
          "| Reactor | f min / max (Hz) | over-frequency trips applied | UFLS/UV events |", "|---|---|---|---|"]
    for k in REACTORS:
        a = g("ckpt", k)
        L.append(f"| {k} | {fm(a)} | {a.get('of_trips', '')} | {a.get('relay_events', '')} |")
    L += ["", "## R-4c oscillation sweep: worst deviation |f-60| (Hz), * = UFLS fired, ~ = step-limited", ""]
    for k in REACTORS:
        L += [f"**{k}**", "", "| amp \\ Hz | " + " | ".join(str(h) for h in OSC_HZ) + " |",
              "|---" * (len(OSC_HZ) + 1) + "|"]
        for a in OSC_AMPS:
            cells = []
            for h in OSC_HZ:
                r = g("osc", f"{k}|{a}|{h}")
                if not r: cells.append("-"); continue
                if r.get("collapsed") or r.get("error"): cells.append("X"); continue
                d = max(60 - r["f_min"], r["f_max"] - 60)
                cells.append(f"{d:.3f}{'*' if r.get('ufls') else ''}{'~' if r.get('step_limited') else ''}")
            L.append(f"| {a} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["## R-6a S7-H: S7a with the tie in service", "",
          "| Reactor | f min | tie before (MW) | tie peak (MW) | tie peak (MVA) | tie at 70 s (MW) |",
          "|---|---|---|---|---|---|"]
    for k in REACTORS:
        a = g("tie", k)
        if a.get("tie_peak_mw") is None:
            L.append(f"| {k} | {fm(a)} | | | | |"); continue
        L.append(f"| {k} | {a['f_min']:.3f} | {a['tie_pre_mw']} | {a['tie_peak_mw']} | "
                 f"{a['tie_peak_mva']} | {a['tie_end_mw']} |")
    L += ["", "## R-6b N-1 on net output (arithmetic; house load %d-%d %%, design-day derate %d-%d %%, ASSUMED)"
          % (HOUSE_FRAC[0] * 100, HOUSE_FRAC[1] * 100, DESIGN_DAY_DERATE[0] * 100, DESIGN_DAY_DERATE[1] * 100), "",
          "| Reactor | gross | N-1 net | N-1 design day | load | tie / firm service needed |", "|---|---|---|---|---|---|"]
    for r in n1_table():
        L.append(f"| {r['reactor']} | {r['gross']:.0f} | {r['n1_net_mw'][0]}-{r['n1_net_mw'][1]} | "
                 f"{r['n1_design_day_mw'][0]}-{r['n1_design_day_mw'][1]} | {r['load_mw']} | "
                 f"{r['tie_needed_mw'][0]}-{r['tie_needed_mw'][1]} |")
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    which = sys.argv[1:] or ["launch", "ckpt", "osc", "nopfr", "tie", "n1"]
    os.makedirs(OUT_DIR, exist_ok=True)
    res = json.load(open(OUT_JSON)) if os.path.isfile(OUT_JSON) else {}
    res["n1"] = {"table": n1_table()}
    todo = [t for t in tasks(which) if t[1] not in res.get(t[0], {})]
    print(f"r_studies: {len(todo)} cases, {WORKERS} workers", flush=True)
    t0 = time.time()
    with mp.Pool(min(WORKERS, max(1, len(todo)))) as pool:
        for i, (s, c, r) in enumerate(pool.imap_unordered(_work, todo), 1):
            res.setdefault(s, {})[c] = r
            json.dump(res, open(OUT_JSON, "w"), indent=1)
            print(f"[{i}/{len(todo)}] {s} {c}: "
                  f"{'COLLAPSED' if r.get('collapsed') else r.get('error') or (r.get('f_min'), r.get('f_max'))} "
                  f"({r['secs']} s, {time.time() - t0:.0f} s total)", flush=True)
    write_md(res)
    print("wrote", OUT_MD, flush=True)


if __name__ == "__main__":
    main()
