#!/usr/bin/env python3
"""
fp25_cct.py -- Final processes FP-25 (23 Oct 2026): the fault / critical-clearing-time
study on the rectifier load (FP-12), with every solver failure classified.

WHY
  The batch-2 FP-7 re-run moved the fault study from constant impedance to the sweep's
  own load (PQR).  Several islanded cases then stopped with "TDS did not converge",
  some at the clearing instant itself, one on one ANDES version and not the other.
  fp7_studies.py counts every such stop as UNSTABLE, so the CCT it reports on this
  load is a statement about the solver, not the island.

WHAT WAS FOUND (diagnosis, 23 Oct)
  * The failures sit at the converter buses: at the stop the largest algebraic
    mismatches are the angle equations of bus 8 (GPU) and bus 11 (fast-layer plant).
  * With storage dynamics off the same case solves; a finer step (1/960 s), honest
    Newton, 50 iterations, and every ANDES Fault restore mode do not help.
  * The trigger is REECA1's voltage-dip logic (Vdip 0.8 / Vup 1.2): its dip flag is a
    hard switch inside the algebraic equations (Iqinj = Iqv * Volt_dip + ...), and when
    the bus voltage jumps back through 0.8 pu at clearance the Newton iteration flips
    it back and forth.  With the dip logic off (Vdip = 0) Natrium on the real bank at
    6 cycles solves; where both forms solve their nadirs agree within ~35 mHz.

METHOD (no change to the model or the physics fingerprint -- this driver only)
  Each case (reactor x network x clearing time, islanded, configurations of record)
  is run in two converter representations:
     dip_on   the model as published (REECA1 dip logic on)
     dip_off  REECA1 Vdip = 0 -- the converters stay under continuous control
  plus, when dip_on fails, dip_on at a 1/480 s step.  Every run that stops is kept
  with its stop time, the time since clearing and the island's state just before the
  stop (rotor speed, bus 4 voltage) so a numerical stop can be told from a physical
  one.  A case is
     STABLE      if a run solves and meets fp7's criteria (frequency back within 1 Hz,
                 bus 4 above 0.90 pu within 1 s of clearing);
     UNSTABLE    if a run solves and fails them, or every run stops with the island
                 already running away (rotor > 2 Hz off 60 -- stable cases
                 swing to 61.6 Hz and recover -- or bus 4 below 0.5 pu in the last 0.2 s
                 before a stop after clearing);
     UNRESOLVED  if every run stops with the island not running away.
  The verdicts, the dip_on / dip_off agreement and the UFLS-free window go to
  Track A/FP25/.

    python fp25_cct.py            # all cases (about 1 h on 2 cores)
    python fp25_cct.py smoke      # Natrium, real bank, 3 and 6 cycles
"""
import os, sys, time, csv, json, warnings, logging, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np

OUTDIR = os.path.join(HERE, "Track A", "FP25")
CSV = os.path.join(OUTDIR, "fp25_cct.csv")
COLS = ["config", "network", "cycles", "variant", "solved", "stable", "stop_t_s", "stop_after_clear_s",
        "f_last_hz", "v4_last_pu", "nadir_hz", "f_max_hz", "v4_recover_s", "gpu_below_uv_s", "uv_would_trip",
        "error", "elapsed_s"]
CONFIG_NAMES = ("nuscale", "natrium", "bwrx300")
NETS = ("real", "placeholder")
CYCLES = (3, 6, 9, 12, 15, 18, 24, 30, 36)
UFLS1, UFLS2 = 59.3, 58.5


def one(task):
    name, net, cyc, variant = task
    import fp7_studies as F
    import andes_v13 as v12
    t0 = time.monotonic()
    F.setup(F.CONFIGS[name], net, zip_=F.FAULT_LOAD_ZIP)
    ld = v12.v10.LOAD_S7
    ss = v12.build_9bus(F.CONFIGS[name]["smr"], ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=[], avr_enabled=True, bess_dynamic=True, tes_dynamic=True)
    v12.v10._apply_island(ss, t_island=1.0)
    tf, tc = v12.FAULT_T0, v12.FAULT_T0 + cyc / 60.0
    ss.add("Fault", dict(idx="F_S8", bus=4, tf=tf, tc=tc, xf=v12.FAULT_XF, rf=0.0))
    if variant.startswith("dip_off"):
        ss.REECA1.Vdip.v = [0.0] * len(ss.REECA1.Vdip.v)
    h = v12.S8_H / 2.0 if variant.endswith("h480") else v12.S8_H
    r = dict(config=name, network=net, cycles=cyc, variant=variant, solved=False, stable=False, error="")
    try:
        t, f, vb = v12.run_tds(ss, tf=v12.S8_TF, v_floor=-1.0, h=h)
        r["solved"] = True
        t, f, vb = np.asarray(t), np.asarray(f), np.asarray(vb)
        tail = f[t >= (v12.S8_TF - 3.0)]
        freq_ok = bool(np.all(np.isfinite(tail)) and np.max(np.abs(tail - 60.0)) < 1.0)
        rec = np.where((t >= tc) & (vb[:, 3] >= F.V_RECOVER_PU))[0]
        rec_s = float(t[rec[0]] - tc) if len(rec) else None
        gb = F.below(t, vb[:, F.GPU_BUS], F.UV_PICKUP_PU, tf)
        r.update(stable=bool(freq_ok and rec_s is not None and rec_s <= F.V_RECOVER_S),
                 nadir_hz=round(float(f.min()), 3), f_max_hz=round(float(f.max()), 3),
                 v4_recover_s=round(rec_s, 3) if rec_s is not None else "",
                 gpu_below_uv_s=round(gb, 3), uv_would_trip=bool(gb > F.UV_DELAY_S))
    except Exception as e:                      # TDSFailed or a solver exception
        r["error"] = str(e)[:120]
        try:
            ts = np.asarray(ss.dae.ts.t)
            r["stop_t_s"] = round(float(ss.dae.t), 4)
            r["stop_after_clear_s"] = round(float(ss.dae.t) - tc, 4)
            if len(ts) > 2:
                w = np.asarray(ss.dae.ts.get_data([ss.GENROU.omega])).reshape(len(ts), -1)[:, 0] * 60.0
                v4 = np.asarray(ss.dae.ts.get_data([ss.Bus.v])).reshape(len(ts), -1)[:, 3]
                last = ts >= (ts[-1] - 0.2)
                r["f_last_hz"] = round(float(w[last][np.argmax(np.abs(w[last] - 60.0))]), 3)
                r["v4_last_pu"] = round(float(v4[last].min()), 3)
        except Exception:
            pass
    r["elapsed_s"] = round(time.monotonic() - t0, 1)
    return r


def _num(x):
    return None if x in (None, "") else float(x)


def classify(runs):
    """Case verdict from its runs (see the module docstring).  Only a stop AFTER the
    clearing instant can show the island running away: a run that stops while the fault
    is still on has bus 4 at ~0.05 pu by construction, which is not evidence."""
    solved = [x for x in runs if x["solved"]]
    if solved:
        st = [x for x in solved if x["stable"]]
        return ("STABLE" if st else "UNSTABLE"), (st or solved)[0], ""
    post = [x for x in runs if (_num(x.get("stop_after_clear_s")) or -1) >= 0]
    runaway = any((_num(x.get("f_last_hz")) is not None and abs(_num(x["f_last_hz"]) - 60.0) > 2.0) or
                  (_num(x.get("v4_last_pu")) is not None and _num(x["v4_last_pu"]) < 0.5) for x in post)
    if runaway:
        return "UNSTABLE", runs[0], "runaway before the stop"
    why = []
    if any((_num(x.get("stop_after_clear_s")) or -1) < 0 for x in runs):
        why.append("dip_off stops while the fault is on")
    if any((_num(x.get("v4_last_pu")) or 0) > 1.10 for x in post):
        why.append("post-clearing overvoltage: the stop is at the converters' 1.2 pu thresholds")
    if any(abs(_num(x.get("stop_after_clear_s")) or 9) < 1e-3 for x in post):
        why.append("dip_on stops at the clearing instant")
    return "UNRESOLVED", runs[0], "; ".join(why)


def ov_one(task):
    """Post-clearing overvoltage on the GPU bus (bus 8), dip logic as published."""
    name, cyc = task
    import fp7_studies as F
    import andes_v13 as v12
    F.setup(F.CONFIGS[name], "real", zip_=F.FAULT_LOAD_ZIP)
    ld = v12.v10.LOAD_S7
    ss = v12.build_9bus(F.CONFIGS[name]["smr"], ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=[], avr_enabled=True, bess_dynamic=True, tes_dynamic=True)
    v12.v10._apply_island(ss, t_island=1.0)
    tc = v12.FAULT_T0 + cyc / 60.0
    ss.add("Fault", dict(idx="F_S8", bus=4, tf=v12.FAULT_T0, tc=tc, xf=v12.FAULT_XF, rf=0.0))
    r = dict(config=name, cycles=cyc)
    try:
        t, f, vb = v12.run_tds(ss, tf=v12.S8_TF, v_floor=-1.0, h=v12.S8_H)
        t, vb = np.asarray(t), np.asarray(vb)
        post = t >= tc
        dt = np.diff(t, append=t[-1])
        v8 = vb[:, 7]
        r.update(solved=True, v8_max_pu=round(float(v8[post].max()), 3),
                 v_any_max_pu=round(float(vb[post][:, :9].max()), 3),
                 s_v8_above_110=round(float(dt[post & (v8 > 1.10)].sum()), 3),
                 s_v8_above_120=round(float(dt[post & (v8 > 1.20)].sum()), 3))
        # ITIC (CBEMA) overvoltage envelope: 120 % for at most 0.5 s, 110 % thereafter
        r["itic_ok"] = bool(r["s_v8_above_120"] <= 0.0 + 1e-9 and r["s_v8_above_110"] <= 0.5)
    except Exception as e:
        r.update(solved=False, error=str(e)[:100])
    return r


def overvoltage():
    os.makedirs(OUTDIR, exist_ok=True)
    tasks = [(n, c) for n in CONFIG_NAMES for c in (3, 6, 9, 12, 15, 18, 24)]
    with mp.Pool(int(os.environ.get("WORKERS", max(1, mp.cpu_count())))) as pool:
        rows = sorted(pool.map(ov_one, tasks), key=lambda r: (r["config"], r["cycles"]))
    json.dump(rows, open(os.path.join(OUTDIR, "fp25_overvoltage.json"), "w"), indent=1)
    for r in rows:
        print(r, flush=True)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "ov":
        return overvoltage()
    smoke = len(sys.argv) > 1 and sys.argv[1] == "smoke"
    os.makedirs(OUTDIR, exist_ok=True)
    cases = ([("natrium", "real", c) for c in (3, 6)] if smoke else
             [(n, k, c) for n in CONFIG_NAMES for k in NETS for c in CYCLES])
    done = {}
    if os.path.isfile(CSV) and not smoke:
        for row in csv.DictReader(open(CSV)):
            for k in ("solved", "stable"):
                row[k] = row[k] == "True"
            row["cycles"] = int(row["cycles"])
            done[(row["config"], row["network"], row["cycles"], row["variant"])] = row
    workers = int(os.environ.get("WORKERS", max(1, mp.cpu_count())))
    t_start = time.time()

    def run_batch(tasks):
        todo = [t for t in tasks if t not in done]
        with mp.Pool(workers) as pool:
            for r in pool.imap_unordered(one, todo):
                done[(r["config"], r["network"], r["cycles"], r["variant"])] = r
                if not smoke:
                    new = not os.path.isfile(CSV)
                    with open(CSV, "a", newline="") as fh:
                        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
                        if new:
                            w.writeheader()
                        w.writerow({k: r.get(k, "") for k in COLS})
                print(f"[{(time.time() - t_start) / 60:5.1f} min] {r['config']:8s} {r['network']:11s} "
                      f"{r['cycles']:2d} cyc {r['variant']:12s} solved={r['solved']!s:5s} stable={r['stable']!s:5s} "
                      f"nadir {r.get('nadir_hz', '-')}  stop {r.get('stop_after_clear_s', '-')} s after clearing "
                      f"({r['elapsed_s']} s)", flush=True)

    run_batch([(n, k, c, v) for (n, k, c) in cases for v in ("dip_on", "dip_off")])
    run_batch([(n, k, c, "dip_on_h480") for (n, k, c) in cases if not done[(n, k, c, "dip_on")]["solved"]])

    summary = {}
    for (n, k, c) in cases:
        runs = [done[(n, k, c, v)] for v in ("dip_on", "dip_off", "dip_on_h480") if (n, k, c, v) in done]
        verdict, rep, why = classify(runs)
        on, off = done[(n, k, c, "dip_on")], done[(n, k, c, "dip_off")]
        agree = (round((float(on["nadir_hz"]) - float(off["nadir_hz"])) * 1000, 1)
                 if on["solved"] and off["solved"] else None)
        summary.setdefault(f"{n}|{k}", {})[c] = dict(
            verdict=verdict, why=why, solved_by=[x["variant"] for x in runs if x["solved"]],
            nadir_hz=rep.get("nadir_hz"), f_max_hz=rep.get("f_max_hz"),
            ufls1=(rep.get("nadir_hz") not in (None, "") and float(rep["nadir_hz"]) < UFLS1),
            ufls2=(rep.get("nadir_hz") not in (None, "") and float(rep["nadir_hz"]) < UFLS2),
            uv_trip=rep.get("uv_would_trip"), dip_on_minus_off_mhz=agree,
            stops=[(x["variant"], x.get("stop_after_clear_s"), x.get("f_last_hz"), x.get("v4_last_pu"))
                   for x in runs if not x["solved"]])
    out = {}
    for key, rows in summary.items():
        cyc = sorted(rows)
        last_stable = max([c for c in cyc if rows[c]["verdict"] == "STABLE"], default=None)
        first_unstable = min([c for c in cyc if rows[c]["verdict"] == "UNSTABLE"], default=None)
        no_ufls1 = max([c for c in cyc if rows[c]["verdict"] == "STABLE" and not rows[c]["ufls1"]
                        and all(rows[d]["verdict"] == "STABLE" and not rows[d]["ufls1"] for d in cyc if d <= c)],
                       default=None)
        out[key] = dict(rows=rows, last_stable=last_stable, first_unstable=first_unstable,
                        unresolved=[c for c in cyc if rows[c]["verdict"] == "UNRESOLVED"],
                        no_ufls1_up_to=no_ufls1)
    agrees = [r["dip_on_minus_off_mhz"] for v in summary.values() for r in v.values()
              if r["dip_on_minus_off_mhz"] is not None]
    out["_agreement_mhz"] = dict(n=len(agrees), max_abs=max([abs(a) for a in agrees], default=None),
                                 median_abs=float(np.median(np.abs(agrees))) if agrees else None)
    import andes
    out["_env"] = dict(andes=andes.__version__)
    if not smoke:
        json.dump(out, open(os.path.join(OUTDIR, "fp25_summary.json"), "w"), indent=1, default=str)
    for key in sorted(k for k in out if not k.startswith("_")):
        o = out[key]
        print(f"{key:22s} last stable {o['last_stable']}  first unstable {o['first_unstable']}  "
              f"unresolved {o['unresolved']}  no UFLS-1 up to {o['no_ufls1_up_to']}", flush=True)
    print("dip_on - dip_off nadir agreement:", out["_agreement_mhz"], "| ANDES", out["_env"]["andes"], flush=True)


if __name__ == "__main__":
    mp.freeze_support()
    main()
