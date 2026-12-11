#!/usr/bin/env python3
"""F2-c FIX 3 — measure the relay-signal re-baseline, one case per call.

FOUR ARMS, so that three separate effects are separated rather than lumped:

  A  PRE    byte copy of andes_v13 taken before F2-c, no island meters,
            relays scanned on GENROU.omega.  THIS IS THE PUBLISHED BEHAVIOUR.
  B  POST   relay_signal="rotor", no meters.  Isolates the CODE CHANGE: B must
            equal A bit for bit, or the refactor moved something on its own.
  C  POST   relay_signal="rotor", meters ADDED.  Isolates the METER
            PERTURBATION: does putting two BusFreq observers on the system
            move the trace at all?
  D  POST   relay_signal="island" (the fix).  C -> D is then the SIGNAL
            change alone, with the meter effect already accounted for.

Usage:  python f2c_relay_arms.py s7_natrium
"""
import os, sys, json, time, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import numpy as np
import andes_v13 as POST
import andes_v13_pre_f2c as PRE
import andes_base_v13 as v10
import andes_dyn as dyn


def _summ(t, f, vb, ev, extra=None):
    d = dict(n=len(t),
             f_min_rotor_hz=round(float(np.nanmin(f)), 6),
             f_end_hz=round(float(f[-1]), 6),
             v_min_pu=round(float(np.nanmin(vb)), 6),
             events=[dict(name=e["name"], t=round(e["t"], 4),
                          shed_mw=e["shed_mw"]) for e in ev],
             ufls=[e["name"] for e in ev if "UFLS" in e["name"]])
    if extra:
        d.update(extra)
    return d


def _with_meters(mod):
    """Force island meters on without changing the relay signal (arm C)."""
    orig = mod.run_tds
    def patched(ss, *a, **k):
        mod._ensure_island_meters(ss)
        return orig(ss, *a, **k)
    return orig, patched


def run_s7(smr, load_name="LOAD_S7"):
    ld = getattr(v10, load_name)
    out = {}
    t0 = time.time()
    # ---- arm A : PRE module, published behaviour -------------------------
    try:
        (t, f, vb), info = PRE.run_s7_scram(smr, load=ld, try_reconnect=False,
                                            relays=True)
        out["A_pre_rotor_nometers"] = _summ(t, f, vb, info.get("relay_events") or [])
        fA = np.asarray(f)
    except PRE.TDSFailed as e:
        out["A_pre_rotor_nometers"] = dict(collapsed=True, err=str(e)); fA = None
    # ---- arm B : POST module, rotor, no meters ---------------------------
    POST.RELAY_SIGNAL = "rotor"
    try:
        (t, f, vb), info = POST.run_s7_scram(smr, load=ld, try_reconnect=False,
                                            relays=True)
        out["B_post_rotor_nometers"] = _summ(t, f, vb, info.get("relay_events") or [],
                                             {k: info.get(k) for k in
                                              ("relay_signal", "signal_divergence_mhz")})
        fB = np.asarray(f)
    except POST.TDSFailed as e:
        out["B_post_rotor_nometers"] = dict(collapsed=True, err=str(e)); fB = None
    # ---- arm C : POST module, rotor, meters forced on --------------------
    orig, patched = _with_meters(POST)
    POST.run_tds = patched
    try:
        (t, f, vb), info = POST.run_s7_scram(smr, load=ld, try_reconnect=False,
                                            relays=True)
        out["C_post_rotor_meters"] = _summ(t, f, vb, info.get("relay_events") or [])
        fC = np.asarray(f)
    except POST.TDSFailed as e:
        out["C_post_rotor_meters"] = dict(collapsed=True, err=str(e)); fC = None
    finally:
        POST.run_tds = orig
    # ---- arm D : POST module, island signal (THE FIX) --------------------
    POST.RELAY_SIGNAL = "island"
    try:
        (t, f, vb), info = POST.run_s7_scram(smr, load=ld, try_reconnect=False,
                                            relays=True)
        out["D_post_island"] = _summ(t, f, vb, info.get("relay_events") or [],
                                     {k: info.get(k) for k in
                                      ("relay_signal", "f_min_relay_hz",
                                       "f_min_rotor_hz", "signal_divergence_mhz",
                                       "iterations")})
        fD = np.asarray(f)
    except POST.TDSFailed as e:
        out["D_post_island"] = dict(collapsed=True, err=str(e)); fD = None

    # ---- the three deltas, measured --------------------------------------
    def cmp(x, y, la, lb):
        if x is None or y is None:
            return dict(comparable=False, note=f"{la} or {lb} collapsed")
        if x.shape != y.shape:
            return dict(identical=False, note=f"shape {x.shape} vs {y.shape}")
        return dict(identical=bool(np.array_equal(x, y)),
                    max_abs_delta_mhz=round(float(np.max(np.abs(x - y))) * 1e3, 6))
    out["delta_A_to_B_code_change"] = cmp(fA, fB, "A", "B")
    out["delta_B_to_C_meter_effect"] = cmp(fB, fC, "B", "C")
    out["delta_C_to_D_signal_change"] = cmp(fC, fD, "C", "D")
    out["delta_A_to_D_total"] = cmp(fA, fD, "A", "D")
    out["ufls_changed"] = (out.get("A_pre_rotor_nometers", {}).get("ufls")
                           != out.get("D_post_island", {}).get("ufls"))
    out["elapsed_s"] = round(time.time() - t0, 1)
    return out


def run_dyn_case(smr, sc_tag):
    """A dyn scenario through the SAME path the sweep uses."""
    import smr_bess_sim_v13 as sim
    fn = next(f for f in sim.ALL_SCENARIOS if f()["short_name"].startswith(sc_tag))
    sc = fn()
    t_arr = np.asarray(sc["t"], float); n = len(t_arr)
    ev_s = float(sc["dyn_at_min"]) * 60.0 if sc.get("dyn_at_min") is not None else None
    mid = int(np.clip(np.searchsorted(t_arr, ev_s) - 2, 0, n - 1)) if ev_s else n // 2
    F = (0.8456, 0.0846, 0.0685, 0.0012)
    def _ld(name, frac):
        a = sc.get(name)
        if a is None or np.all(np.asarray(a) == 0):
            return float(np.asarray(sc["load"])[mid]) * frac
        a = np.asarray(a, float)
        return float(a) if a.ndim == 0 else float(a[mid])
    loads = dict(gpu_mw=_ld("gpu_mw", F[0]), cool_mw=_ld("cool_mw", F[1]),
                 net_mw=_ld("net_mw", F[2]), bop_mw=_ld("bop_mw", F[3]))
    events = sc["dyn_events"]
    out = {"scenario": sc["short_name"], "loads": loads}
    tr = {}
    for arm, mod, signal, meters in (("A_pre_rotor_nometers", PRE, None, False),
                                     ("B_post_rotor_nometers", POST, "rotor", False),
                                     ("C_post_rotor_meters", POST, "rotor", True),
                                     ("D_post_island", POST, "island", False)):
        orig = None
        try:
            if signal:
                POST.RELAY_SIGNAL = signal
            if meters:
                orig, patched = _with_meters(POST)
                POST.run_tds = patched
            t, f, vb, ev = _run_dyn_with(mod, smr, loads, events)
            out[arm] = _summ(t, f, vb, ev)
            tr[arm] = np.asarray(f)
        except Exception as e:
            out[arm] = dict(collapsed=True, err=f"{type(e).__name__}: {e}")
            tr[arm] = None
        finally:
            if orig is not None:
                POST.run_tds = orig
    def cmp(la, lb):
        x, y = tr.get(la), tr.get(lb)
        if x is None or y is None:
            return dict(comparable=False)
        if x.shape != y.shape:
            return dict(identical=False, note=f"shape {x.shape} vs {y.shape}")
        return dict(identical=bool(np.array_equal(x, y)),
                    max_abs_delta_mhz=round(float(np.max(np.abs(x - y))) * 1e3, 6))
    out["delta_A_to_B_code_change"] = cmp("A_pre_rotor_nometers", "B_post_rotor_nometers")
    out["delta_B_to_C_meter_effect"] = cmp("B_post_rotor_nometers", "C_post_rotor_meters")
    out["delta_C_to_D_signal_change"] = cmp("C_post_rotor_meters", "D_post_island")
    out["delta_A_to_D_total"] = cmp("A_pre_rotor_nometers", "D_post_island")
    out["ufls_changed"] = (out["A_pre_rotor_nometers"].get("ufls")
                           != out["D_post_island"].get("ufls"))
    return out


def _run_dyn_with(mod, smr_key, loads, events):
    """Reproduce andes_dyn.run_dyn against a CHOSEN andes module."""
    tf = dyn.horizon(events, mod.BASE_MVA)
    total_mw = float(sum(loads.values()))
    def _build(extra):
        ss = mod.build_9bus(smr_key, loads["gpu_mw"], loads["cool_mw"],
                            loads["net_mw"], loads["bop_mw"], design="improved",
                            extra_shunts=list(extra) + [dyn.DYN_SHUNT],
                            bess_dynamic=True, tes_dynamic=True)
        mod.v10._apply_island(ss, t_island=dyn.ISLAND_T_S)
        n = dyn.apply_dyn_events(ss, events, mod.BASE_MVA)
        if n == 0:
            raise RuntimeError("dyn events expanded to zero Alters")
        return ss
    return mod.run_with_relays(_build, tf, total_mw, loads["gpu_mw"])


if __name__ == "__main__":
    case = sys.argv[1]
    if case.startswith("s7_"):
        res = run_s7(case[3:])
    elif case.startswith("dyn_"):
        _, smr, tag = case.split("_", 2)
        res = run_dyn_case(smr, tag.upper())
    else:
        raise SystemExit(f"unknown case {case}")
    fp = os.path.join(HERE, f"f2c_arms_{case}.json")
    json.dump(res, open(fp, "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))
