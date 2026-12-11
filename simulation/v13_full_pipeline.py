#!/usr/bin/env python3
"""
v13_full_pipeline.py — wires v12 physics into the full v10 dispatch +
dashboard pipeline (63 combos x 7 scenarios = 441... 567 runs).

Key differences from run_v11_full_dashboard.py:
  * andes_frequency_pass is the v12 version (real droop, capped SCRAM,
    correct bases, convergence gating).
  * BESS sizing is taken from EACH RUN's actual ESS configuration
    (res["_ess_objs"] for the slow layer, the run's fast-layer objects for
    the fast layer) instead of fixed module constants — in v11's full
    dashboard every ESS combo shared identical dynamics.
  * ANDES results are memo-cached on (smr, kind, slow_mw, fast_mw, loads)
    in ./acache so duplicate ratings aren't re-simulated.
"""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, json, time, warnings, logging
import numpy as np

# 2026-09-23: dropped the archived "../version 10" and "../v11_complete"
# fallbacks; every dependency is co-located here.
for _p in (_HERE_,):
    if _os_.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)

import andes_base_v13
import andes_v13 as v12
from andes_v13 import TDSFailed
import campus_scale as _cs       # Track G, G1
import andes_dyn as dyn          # A4.0c — the third disturbance path
import andes_of as of_prot       # A4.0d — over-frequency protection

HERE = _HERE_          # [reorg fix 2026-08-30] HERE was referenced but never bound
ACACHE = os.path.join(HERE, "acache")
os.makedirs(ACACHE, exist_ok=True)

_sim_ref = {}   # set after sim import (circular-ish)

def _andes_version():
    """R-19: the ANDES version that produced a result (records and sidecars)."""
    try:
        import andes as _an
        return str(_an.__version__)
    except Exception:
        return "unknown"


def _cache_path(key):
    return os.path.join(ACACHE, "_".join(str(k) for k in key) + ".npz")

# ── A4-e (1 Oct 2026): ANDES relay events reach the scorer ─────────────────
# The S7 and dyn paths run UFLS (6-cycle definite time, bus-8 island signal)
# and the GPU undervoltage relay inside the TDS, but this function used to
# throw the events away and cache only the trace -- so a relay trip shed load
# in the physics and was never charged the D-4 penalty.  The events now ride
# in a sidecar beside the cached trace.  A cache entry on a relay path with no
# sidecar is a MISS (the events are unknown, not empty), and the rerun is
# checked against the cached trace: the relays were already in it.
A4E = os.environ.get("A4E", "1") != "0"

# ── C-1 (code audit 14 Oct 2026, fixed 15 Oct): WHERE the ANDES window lands ─
# The overlay below compared ANDES-local time (0-100 s, event at 5-10 s) with
# scenario time, so the transient was pasted into minute 0 whatever minute the
# event happened at, and EVERY other dispatch step was back-filled with the
# window's last sample -- a 40-100 s residual scored as a 3-hour deviation.
# Pass 2's stated design (smr_bess_sim_v13 "Pass 2"): ANDES replaces the droop
# placeholder AT the event window; non-event steps keep the dispatch layer.
#   ANDES_WINDOW_AT_EVENT = True   the window is shifted to the event minute
#                                  (t_scen = ev_s + t_a - t_dist), only its
#                                  post-event samples are used, and every step
#                                  they do not reach keeps pass 1's frequency
#                                  and voltage.
#   ANDES_WINDOW_AT_EVENT = False  the published behaviour, bit for bit
#                                  (proof: Track A/C1_andes_window_fix.md).
# DEFAULT ON from 15 Oct 2026 (decision C1-a, Nathan: option 1 -- 60.00 Hz
# while grid-tied, secondary restoration while islanded; proved on 24 runs in
# arm A and 21 in arm B first).  Set ANDES_WINDOW_AT_EVENT=0 for the published
# pre-C1 behaviour.  Pass 1's half of the decision is smr_bess_sim_v13.
# DISPATCH_FREQ_C1, read from the same variable.
ANDES_WINDOW_AT_EVENT = os.environ.get("ANDES_WINDOW_AT_EVENT", "1") != "0"
_UFLS_PICKUP = {n: p for n, p, _d, _f in v12.UFLS_STAGES}
_RELAY_KINDS = ("s7", "dyn")


def _relay_path(key):
    return _cache_path(key)[:-4] + ".relay.json"


# ── H-3 (code audit, fixed 16 Oct 2026): the physics is in the cache key ──────
# The key used to be (reactor, kind, storage MW, four loads, dyn signature,
# [campus], [gfm checkpoint]) and nothing else, so after a physics edit -- a UFLS
# stage, a relay setting, a ZIP load model, SEC_*, the solver step, SMR_PARAMS
# -- a warm cache returned the OLD trace, and an off-path proof (AGENTS.md rule
# 2) passed for the wrong reason, because "nothing moved" is exactly what a
# stale cache produces.  Now every upper-case scalar / tuple / dict constant of
# the ANDES-side modules is hashed into a fingerprint.  At the state the live
# stores were computed at (PUBLISHED_PHYSICS_FP) nothing is appended, so every
# existing cache entry still hits; any other state appends ("fp", <hash>) and
# misses.  ACACHE_MODEL_REV is for physics CODE changes the constants cannot
# see (a new equation, a changed tf): bump it with the change.
ACACHE_MODEL_REV = "R3-20261025"   # R-16a (25 Oct): reactive-balanced pre-island dispatch.  Was "R2-20261025": R-9b (25 Oct): the fast-layer cutoff ramps the P limit only (the R1 step cut made the solver diverge).  Was "R1-20261024".  Track R: the Natrium one-machine model, the NuScale two-machine trip, the headroom staircase, the fast-energy callback, BusFreq scoring.   Was "FP2-20261022": FP2 adds models and equations: PQR (FP-12), the cooling follower (FP-11), the second window (FP-9)   # FP-3 adds a model (REGF1L) -- new equations, not new constants
ACACHE_LOAD_DECIMALS = int(os.environ.get("ACACHE_LOAD_DECIMALS", "0"))   # L-2; 0 = published
PUBLISHED_PHYSICS_FP = "aee83053b6"   # R-16a (25 Oct, R3): reactive-balanced pre-island dispatch; R2 partial stores kept as full/*_R2stale_20261025.  Was "27c8742bf6": R-9b (25 Oct 2026): FAST_CUTOFF_RAMP_S and the Imaxr-only cutoff; the R1 stores (5048d542bc) are kept as full/*_R1stale_20261025.  Was "5048d542bc" -- Track R (24 Oct 2026): R-1, R-2, R-3, R-5, R-8, R-9, R-12, R-13 in the physics; ACACHE_MODEL_REV "R1-20261024".   Was "dd80bea525" (FP2, 22 Oct; kept in full/*_pre_R_20261024): Final processes batch 2 (22 Oct 2026): 124 constants + ACACHE_MODEL_REV "FP2-20261022"
# Was "1c847cb74c" (108 constants: the 19 Oct re-sweep, kept in full/*_pre_FP2_20261022).
# Was "232108d7cd" (95 constants: the physics of the 9,018 pre-FP records, now in
# full/*_pre_FP_20261017).  FP-1 adds the transformer / GSU / OLTC constants, FP-3
# GFM_ILIM_IN_LOOP and the regf1l module; ACACHE_MODEL_REV marks REGF1L's equations.
# History: "bcaa7b26e1" (H-3, 16 Oct 2026; 97 constants + ACACHE_MODEL_REV).  L-4
# deleted the dead andes_v13.TES_RATED_MWH and andes_dyn.QUIET (a logging flag)
# was excluded; re-adding the first to today's items reproduces "bcaa7b26e1"
# exactly, so the physics is unchanged and every cache key is the same.
_FP_MODULES = ("andes_v13", "andes_base_v13", "andes_dyn", "andes_of", "c2_1_former", "regf1l")
_FP_EXCLUDE = {
    # sized per run by v12_frequency_pass, and already in the key as MW
    "SLOW_BESS_RATED_MW", "SLOW_BESS_RATED_MWH", "FAST_BESS_RATED_MW", "FAST_BESS_RATED_MWH",
    "GFM_SLOW_DEFAULT_MW", "GFM_LAST",
    # R-9: sized per run from the fast-layer objects (the MW is in the key; one
    # fast layer has one energy), and the per-window record it writes
    "FAST_BESS_USABLE_MWH", "FAST_LAST", "Q_BAL_LAST",
    # not physics: parallelism, paths, plot styling, labels
    "ANDES_PARALLEL", "ANDES_WORKERS", "OUTPUT", "AX", "BG", "TC",
    "SMR_COLORS", "SMR_SHORT", "FREQ_THRESHOLDS", "QUIET"}
_FP_TYPES = (int, float, bool, str, tuple, list, dict, type(None))


def physics_items():
    import importlib
    out = {"ACACHE_MODEL_REV": ACACHE_MODEL_REV}
    for name in _FP_MODULES:
        # imported, not looked up: c2_1_former loads lazily on the grid-forming
        # path, and a module set that grows mid-process would change the key
        mod = importlib.import_module(name)
        for k in sorted(dir(mod)):
            if k.isupper() and not k.startswith("_") and k not in _FP_EXCLUDE:
                val = getattr(mod, k)
                if isinstance(val, _FP_TYPES):
                    out[f"{name}.{k}"] = val
    return out


def physics_fingerprint():
    import hashlib
    blob = json.dumps(physics_items(), sort_keys=True,
                      default=lambda o: f"<{type(o).__name__}>")
    return hashlib.sha1(blob.encode()).hexdigest()[:10]


# ── H-1 (code audit, fixed 16 Oct 2026): cache files are written ATOMICALLY ───
# np.savez_compressed / json.dump used to write the cache entry in place, so a
# worker killed mid-write (T_BUDGET -> pool.terminate) or two workers on one key
# (S7a and S7b share it) could leave a truncated file -- and the load error was
# then swallowed upstream and the run scored on the droop placeholder.  Now:
# write to a unique temp file, then os.replace (atomic on NTFS and POSIX); and
# a cache entry that will not load is a MISS, quarantined and recomputed.
def _atomic_write(path, writer, binary):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb" if binary else "w") as fh:
        writer(fh)
    import arch_v13 as _arch
    _arch.robust_replace(tmp, path)     # OneDrive-safe (17 Oct)


def _quarantine(path):
    try:
        os.replace(path, path + ".corrupt")
    except OSError:
        pass


def _load_npz(cp):
    # Read the bytes and CLOSE the file before parsing: on Windows a failed
    # np.load(path) keeps its handle alive in the traceback, and the quarantine
    # rename below is then refused.
    import io
    with open(cp, "rb") as fh:
        raw = fh.read()
    try:
        with np.load(io.BytesIO(raw), allow_pickle=False) as z:
            return {k: np.array(z[k]) for k in z.files}
    except Exception:                      # truncated / corrupt entry
        _quarantine(cp)
        return None


def _load_json(rp):
    try:
        with open(rp) as fh:
            return json.load(fh)
    except Exception:
        _quarantine(rp)
        return None


def _gfm_limit_verdict(relay, t_ev):
    """FP-3 follow-up (18 Oct 2026).  REGF1L bounds the current REFERENCES; the
    actual converter current is set by the network, and in an island the former
    cannot hold (a 25 MW unit, no fast layer) it ran away -- 6 to 150,000 pu --
    while the run did not trip any collapse check.  A real unit's overcurrent
    protection would trip it.  So when the limit did NOT hold (current above
    1.2 pu x 1.005 once the first 100 ms at the limit have passed) the old
    GFM_OVERCURRENT hard operation is charged, exactly as before FP-3.  Applied
    on every read, fresh or cached, so the cached windows need no re-run."""
    g = (relay or {}).get("gfm") or {}
    ia = g.get("i_after_100ms_pu")
    if not g.get("limit_in_loop") or ia is None or ia <= v12.GFM_I_LIMIT_PU * 1.005:
        return relay
    evs = list(relay.get("events") or [])
    if not any(e.get("name") == "GFM_OVERCURRENT" for e in evs):
        evs.append(dict(name="GFM_OVERCURRENT", t=float(t_ev), shed_mw=0.0))
    out = dict(relay); out["events"] = evs
    out["gfm"] = dict(g, limit_held=False)
    return out


def _gfm_event_t(kind, dyn_events):
    if kind == "dyn" and dyn_events:
        return float(min(float(e["t"]) for e in dyn_events))
    return 10.0 if kind == "s7" else 5.0


def _cache_entry_current(z):
    """FP (18 Oct 2026): a cache entry is used only if it was WRITTEN under the
    current physics.  The key carries the fingerprint only off the published
    state (H-3), so when PUBLISHED_PHYSICS_FP itself moves -- a re-sweep -- the
    new physics maps onto the very keys the OLD physics wrote, and the first FP
    re-sweep re-used pre-FP windows for every run whose loads matched (all but
    the 112 new inverter ratings).  Every entry now carries the fingerprint it
    was computed under, and an entry without one, or with another, is a miss."""
    if z is None or "fp" not in z:
        return False
    return str(np.asarray(z["fp"]).item()) == physics_fingerprint()


def _run_andes(key, kind, smr_key, loads, dyn_events=None, trip_event="reactor"):
    cp = _cache_path(key)
    rp = _relay_path(key)
    loop = kind in _RELAY_KINDS
    g5 = v12.gfm_on()                     # G5: the former's verdict lives in the sidecar
    z = _load_npz(cp) if os.path.isfile(cp) else None
    if z is not None and not _cache_entry_current(z):
        z = None                          # another physics wrote it: recompute (and overwrite)
    rj = (_load_json(rp) if ((loop or g5) and z is not None and os.path.isfile(rp))
          else None)
    # R-20 (26 Oct): the relay sidecar carries the physics fingerprint it was
    # computed on.  One stamped with another physics is not trusted (recomputed);
    # an unstamped one is accepted only beside a current cache entry (pre-R-20).
    if rj is not None and rj.get("physics_fp") not in (None, physics_fingerprint()):
        rj = None
    need_relay = (A4E and loop or g5) and rj is None
    if z is not None and not need_relay:
        relay = (rj if (loop or g5) and rj is not None
                 else dict(loop=loop, events=([] if not loop else None),
                           note=("no relay loop on this path" if not loop
                                 else "A4E=0: events not read")))
        if g5:
            relay = _gfm_limit_verdict(relay, _gfm_event_t(kind, dyn_events))
        return (z["t"], z["f"], z["v"], bool(z["rb"]), bool(z["ok"]),
                bool(z["collapsed"]) if "collapsed" in z else False,
                relay)
    cached = None
    if z is not None:
        cached = (np.array(z["t"]), np.array(z["f"]), np.array(z["v"]),
                  bool(z["ok"]))
    relay_ev = []; rinfo = {}
    rb = False
    # L-6 (code audit, 16 Oct 2026): GFM_LAST was cleared only inside run_tds when
    # a REGF1 exists, so a grid-forming path that built none would have read the
    # previous run's peak below.  Clear it for every computed window.
    v12.GFM_LAST.clear()
    try:
        if kind == "dyn":
            # A4.0c.  Evaluated ISLANDED by decision A4-a: grid-parallel load
            # steps of +25/+100/+200 MW all measured 6.45 mHz — the numerical
            # settling floor — because the infinite-bus slack absorbs them.
            # Running these events tied would reproduce the very inertness
            # this branch exists to remove.  Protection is in the loop.
            t, f, vb, relay_ev = dyn.run_dyn(smr_key, loads, dyn_events)
        elif kind == "s7":
            # try_reconnect=False: the blind-reclose probe is skipped — the
            # island settles outside any sync-check window (see validation
            # dashboard §9), so reconnection is blocked by physics; the
            # probe only confirmed it at the cost of an extra TDS per
            # relay iteration.
            (t, f, vb), info = v12.run_s7_scram(smr_key, load=loads,
                                                try_reconnect=False,
                                                trip_event=trip_event)
            relay_ev = list(info.get("relay_events") or [])
            rinfo = {k: info[k] for k in ("relay_signal", "relay_bus",
                                          "f_min_relay_hz", "f_min_rotor_hz",
                                          "iterations") if k in info}
            rb = True
        elif kind == "s2":
            t, f, vb = v12.run_s2_islanding(smr_key, load=loads)
        else:
            ss = v12.build_9bus(smr_key, loads["gpu_mw"], loads["cool_mw"],
                                loads["net_mw"], loads["bop_mw"],
                                design="improved", extra_shunts=[],
                                bess_dynamic=True,
                                tes_dynamic=True)
            t, f, vb = v12.run_tds(ss, tf=40.0)
        ok = True; collapsed = False
    except TDSFailed as _e:
        _collapse_detail = getattr(_e, "detail", None) or {"message": str(_e)}   # R-20
        # A5.3: this is an ISLAND COLLAPSE, not "ANDES didn't run".  The
        # substitute trace below is a flat 60 Hz placeholder purely so the
        # downstream array shapes hold -- it must never be mistaken for a
        # healthy result, which is why `collapsed` is carried separately and
        # forces a FAIL in scoring.
        t = np.array([0.0, 1.0]); f = np.array([60.0, 60.0])
        vb = np.ones((2, 9)); ok = False; collapsed = True
    else:
        _collapse_detail = None
    repro = None
    if cached is not None:
        if cached[3] == ok and len(cached[0]) == len(t):
            repro = dict(max_abs_df_hz=float(np.max(np.abs(cached[1] - f))),
                         max_abs_dv_pu=float(np.max(np.abs(cached[2] - vb))))
        else:
            repro = dict(mismatch=True, cached_ok=cached[3], ok=ok,
                         n_cached=int(len(cached[0])), n_new=int(len(t)))
    _fpw = physics_fingerprint()
    _atomic_write(cp, lambda fh: np.savez_compressed(fh, t=t, f=f, v=vb, rb=rb, ok=ok,
                                                     collapsed=collapsed, fp=np.array(_fpw)),
                  binary=True)
    relay = dict(loop=loop,
                 events=([dict(name=e["name"], t=float(e["t"]),
                               shed_mw=float(e["shed_mw"])) for e in relay_ev]
                         if loop else []),
                 delays_s={n: d for n, _p, d, _f in v12.UFLS_STAGES},
                 collapsed=bool(collapsed), reproduces_cache=repro, **rinfo)
    if collapsed and _collapse_detail:
        relay["collapse_detail"] = _collapse_detail               # R-20: what the solver saw
    if getattr(v12, "FAST_LAST", None):                       # R-9: the fast layer's energy
        relay["fast_energy"] = dict(v12.FAST_LAST)
    if not loop:
        relay["note"] = "no relay loop on this path"
    if collapsed:
        relay["note"] = ("island collapsed inside the relay loop; events of "
                         "the diverged iteration are not recoverable and the "
                         "collapse is already a hard FAIL (A5.3)")
    if g5:
        # G5 (C2.1): the former's 1.2 pu current limit is a VERDICT, not a
        # control (no REGF variant bounds Id/Iq).  Exceeding it is recorded as
        # a hard protection operation, so D-4 charges it like any other.
        pk = v12.GFM_LAST.get("peak_pu") if ok else None
        relay["gfm"] = dict(rating_mw=float(v12.GFM_SLOW_DEFAULT_MW),
                            peak_pu=(round(pk, 4) if pk is not None else None),
                            limit_pu=v12.GFM_I_LIMIT_PU,
                            signal=v12.GFM_LAST.get("signal"))
        if v12.GFM_LAST.get("limit_in_loop"):
            # FP-3: the limit is a control inside the simulation.  Its effect is
            # already in the trace (and in any relay operation or collapse that
            # follows), so it is recorded, not charged as a separate operation.
            relay["gfm"].update(limit_in_loop=True,
                                i_peak_pu=round(float(v12.GFM_LAST["i_peak_pu"]), 4),
                                i_after_100ms_pu=round(float(v12.GFM_LAST["i_after_100ms_pu"]), 4),
                                t_at_limit_s=round(float(v12.GFM_LAST["t_at_limit_s"]), 4))
        elif pk is not None and pk > v12.GFM_I_LIMIT_PU:
            relay.setdefault("events", [])
            # L-3: charged at the time of the peak.  It was t[0], which gave a
            # negative trip_min on the steady-state path (base 0, t_dist 5 s).
            # No stored record has this event, so nothing moves.
            relay["events"] = list(relay["events"]) + [dict(
                name="GFM_OVERCURRENT", t=float(v12.GFM_LAST["t_peak_s"]), shed_mw=0.0)]
    relay["physics_fp"] = _fpw                                 # R-20
    relay["andes_version"] = _andes_version()                  # R-19
    if loop or g5:
        _atomic_write(rp, lambda fh: json.dump(relay, fh, indent=1), binary=False)
    if g5:
        relay = _gfm_limit_verdict(relay, _gfm_event_t(kind, dyn_events))
    return t, f, vb, rb, ok, collapsed, relay


# ── v13: sub-second ANDES trace persistence ──────────────────────────────────
TRACE_NPTS = int(os.environ.get("TRACE_NPTS", "300"))
# FP-13 (21 Oct 2026): the 300-point trace keeps depths, not oscillation
# frequencies.  Under the switch each record also keeps the NATIVE-rate samples
# within +/-TRACE_NATIVE_HALF_S of the frequency minimum and maximum (f and the
# GPU bus voltage), and a period measured from them.  +/-2 s (the FP-13 exit as
# first written) holds under half a cycle of S1's 0.2 Hz collective oscillation
# (measured 21 Oct: one zero crossing), so the window is +/-6 s -- 2.4 cycles of
# the slowest mode in the set.  A record change only: no score reads it.
TRACE_NATIVE_NADIR = os.environ.get("TRACE_NATIVE_NADIR", "1") != "0"   # published from FP2 (22 Oct)
TRACE_NATIVE_HALF_S = 6.0


def _osc_hz(t, f):
    """Dominant oscillation frequency from zero crossings of the linearly
    detrended signal; None when fewer than three crossings."""
    if len(t) < 8:
        return None
    d = f - np.polyval(np.polyfit(t, f, 1), t)
    z = np.where(np.diff(np.sign(d)) != 0)[0]
    if len(z) < 3:
        return None
    return round(float(1.0 / (2.0 * np.mean(np.diff(t[z])))), 3)


def _decimate_trace(t, f, v, npts=None, t_event=None):
    """Peak-preserving decimation of an ANDES TDS trace.

    The worst-deviation envelope below collapses a 60-100 s transient into
    bin 0 of a 3-hour dispatch axis, so the trajectory itself is lost and
    nothing downstream can plot it or test it against a ride-through curve.
    This keeps a decimated copy of the REAL trace.

    Each output bin keeps the sample furthest from nominal (60 Hz / 1.0 pu),
    independently per series, so nadir depth and sag depth survive EXACTLY.
    What is approximated is duration: the bin width (~0.2 s at 300 points over
    a 60 s window, native step 1/60 s).  That is adequate to flag an ITIC /
    SEMI F47 excursion and conservative about its length, but it cannot
    resolve a 20 ms notch — say so before quoting durations from it.
    """
    npts = npts or TRACE_NPTS
    t = np.asarray(t, float); f = np.asarray(f, float); v = np.asarray(v, float)
    n = len(t)
    if n == 0:
        return None
    nb = int(min(npts, n))
    edges = np.linspace(0, n, nb + 1).astype(int)
    ti, fi = [], []
    nbus = int(min(9, v.shape[1])) if v.ndim == 2 else 0
    vb = {f"b{k+1}": [] for k in range(nbus)}
    for a, b in zip(edges[:-1], edges[1:]):
        b = max(b, a + 1)
        idx = np.arange(a, min(b, n))
        j = idx[int(np.argmax(np.abs(f[idx] - 60.0)))]
        ti.append(round(float(t[j]), 3))
        fi.append(round(float(f[j]), 4))
        for k in vb:
            seg = v[idx, int(k[1:]) - 1]
            vb[k].append(round(float(seg[int(np.argmax(np.abs(seg - 1.0)))]), 4))
    native = None
    if TRACE_NATIVE_NADIR and n > 1:
        native = {}
        for name, j0 in (("f_min", int(np.argmin(f))), ("f_max", int(np.argmax(f)))):
            m = np.abs(t - t[j0]) <= TRACE_NATIVE_HALF_S
            native[name] = {"t": [round(float(x), 4) for x in t[m]],
                            "f": [round(float(x), 5) for x in f[m]],
                            "v8": [round(float(x), 5) for x in v[m, 7]] if nbus >= 8 else None,
                            "osc_hz": _osc_hz(t[m], f[m])}
    return {
        "t": ti, "f": fi, "v": vb,
        **({"native": native} if native is not None else {}),
        "t_event": t_event,
        "dt_native": round(float(t[1] - t[0]), 5) if n > 1 else None,
        "npts": len(ti), "n_native": int(n),
        "method": "peak-preserving decimation (max |x-nominal| per bin, per series)",
    }


def v12_frequency_pass(res, scenario, smr, design="improved", **kwargs):
    """Drop-in replacement for andes_base_v13.andes_frequency_pass with v12
    physics and per-run ESS sizing."""
    sim = _sim_ref.get("sim")
    n = len(res["freq_hz"])
    t_arr = np.asarray(scenario["t"], dtype=float)
    if "v_buses" not in res:
        res["v_buses"] = np.ones((n, 9))

    smr_key = andes_base_v13._smr_key(smr)
    res["andes_events"] = andes_base_v13.detect_events(scenario, res)

    # --- per-run ESS sizing (the v11 full pipeline ignored this) ---
    slow_objs = res.get("_ess_objs") or []
    slow_mw = float(sum(getattr(e, "max_mw", 0.0) for e in slow_objs)) or 150.0
    slow_mwh = float(sum(getattr(e, "capacity_mwh", 0.0) for e in slow_objs)) or slow_mw
    fast_mw = 50.0
    if sim is not None:
        fsc, ffw = getattr(sim, "_LAST_FAST", (None, None))
        fm = sum(float(getattr(o, "max_mw", 0.0)) for o in (fsc, ffw) if o is not None)
        if fm > 0:
            fast_mw = fm
    # G5: the grid-forming catalogue option.  OFF unless the run's slow ESS
    # object says it is a former; the switch is cleared again on every call.
    gfm_mw = None
    if any(getattr(e, "gfm", False) for e in slow_objs):
        gfm_mw = slow_mw
        if sim is not None and getattr(sim, "_LAST_FAST", (None, None)) == (None, None):
            fast_mw = 0.0                 # the G2 design: no fast layer at all
    v12.GFM_SLOW_DEFAULT_MW = gfm_mw
    v12.SLOW_BESS_RATED_MW, v12.SLOW_BESS_RATED_MWH = slow_mw, slow_mwh
    v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = fast_mw, fast_mw * 0.1
    # R-9: the fast layer's usable discharge energy at the event, from the
    # objects the dispatch layer used (65 % initial SoC down to its floor,
    # through the discharge efficiency).  None = no limit (pre-R).
    v12.FAST_BESS_USABLE_MWH = None
    if v12.R_FAST_ENERGY_LIMIT and sim is not None and fast_mw > 0:
        _objs = [o for o in getattr(sim, "_LAST_FAST", (None, None)) if o is not None]
        if _objs:
            v12.FAST_BESS_USABLE_MWH = float(sum(
                o.capacity_mwh * max(0.0, 0.65 - o.min_soc) * float(np.sqrt(o.rte))
                for o in _objs))

    has_scram = scenario.get("scram_min") is not None
    has_island = scenario.get("island_min") is not None
    # A4.0c: a scenario may now declare what happens on the 40-90 s ANDES
    # timescale.  Without this branch the router had only two disturbances and
    # everything else ran flat — 405 of 567 runs (A4.0b).
    dyn_events = scenario.get("dyn_events") or None
    kind = ("s7" if has_scram else
            "s2" if has_island else
            "dyn" if dyn_events else "ss")

    # Snapshot the loads at the PRE-EVENT operating point, not the scenario
    # midpoint.  v11 used the midpoint, which for S7 lands in the post-shed
    # 'reduced ops' phase (GPU 120 MW) — understating the SCRAM (which hits
    # at GPU 160 MW) and double-counting the shed.
    if has_scram:
        ev_s = float(scenario["scram_min"]) * 60.0
    elif has_island:
        ev_s = float(scenario["island_min"]) * 60.0
    elif scenario.get("dyn_at_min") is not None:
        # A4.0c: the dyn event and the operating point it acts on must be the
        # same instant.  S4's cold-load inrush evaluated against the scenario
        # MIDPOINT would be a +100 MW pickup onto a fully-loaded campus — a
        # different event from the one S4 describes.
        ev_s = float(scenario["dyn_at_min"]) * 60.0
    else:
        ev_s = None
    if ev_s is not None:
        mid = int(np.clip(np.searchsorted(t_arr, ev_s) - 2, 0, n - 1))
    else:
        mid = n // 2

    # ── A4.0c: these fallback fractions were the FOURTH frozen copy of the
    # load model.  They read (0.60, 0.25, 0.08, 0.04) with a hard BOP floor of
    # 2.0 MW — the pre-A1.3 AIR-COOLED proportions, and a floor that silently
    # overrode FACILITY_BOP_MW = 0.3 by nearly 7x whenever a scenario left the
    # BOP array unset.  Derived from A1_LOAD_MODEL Rev 1.0's design-intent
    # campus.  A1.9 (2026-10-14): 199.9 / 19.99 / 17.10 / 0.3 MW of 237.29 MW,
    # the rack-count campus (was 211.4 / 21.14 / 17.13 / 0.3 of 250.0 =
    # 0.8456, 0.0846, 0.0685, 0.0012):
    _F_GPU, _F_COOL, _F_NET, _F_BOP = 0.8424, 0.0842, 0.0721, 0.0013

    def _ld(name, frac):
        arr = res.get(name)
        if arr is None or np.all(np.asarray(arr) == 0):
            return float(res["load"][mid]) * frac
        return float(np.asarray(arr)[mid])
    loads = dict(gpu_mw=_ld("gpu_mw", _F_GPU), cool_mw=_ld("cool_mw", _F_COOL),
                 net_mw=_ld("net_mw", _F_NET), bop_mw=_ld("bop_mw", _F_BOP))

    # The dyn signature MUST be in the cache key.  Adding a disturbance
    # without extending the key returns the cached FLAT trace and looks
    # exactly like "the change had no effect" — the failure this whole
    # branch exists to fix.  (andes_dyn.signature docstring.)
    #
    # L-2 (code audit, 16 Oct 2026): the loads enter the key rounded to whole MW,
    # so two runs whose pre-event loads differ by < 0.5 MW share one window, and
    # which run computes it first depends on the parallel schedule.  The
    # published stores were computed this way and ACACHE_LOAD_DECIMALS = 0 keeps
    # it.  A positive value keys (and so computes) each window on its loads to
    # that many decimals -- used to MEASURE the effect; making it the default
    # recomputes every window and is a re-sweep decision, not an audit fix.
    _lk = ((lambda x: int(round(x))) if ACACHE_LOAD_DECIMALS == 0
           else (lambda x: round(float(x), ACACHE_LOAD_DECIMALS)))
    key = (smr_key, kind, int(round(slow_mw)), int(round(fast_mw)),
           _lk(loads["gpu_mw"]), _lk(loads["cool_mw"]),
           _lk(loads["net_mw"]), _lk(loads["bop_mw"]),
           dyn.signature(dyn_events))
    # G1: campus size changes the network, so it must be in the key -- but only
    # off the 8-hall basis, so every published cache entry is still a hit.
    if not _cs.is_base():
        key = key + (_cs.tag(),)
    if gfm_mw is not None:
        # audit 14 Oct 2026: the retained checkpoint (C-P1) briefly moved 58.7 -> 62.1 MW
        # and was reverted to 58.7 the same day (A1.9-d).  It is in the key so an entry
        # cached on either basis can never be reused for the other.
        key = key + ("gfm", f"ck{v12.GFM_CKPT_RETAIN_MW:.1f}")
    # R-1: for Natrium the S7a and S7b windows are different events -- S7a loses
    # the largest generating UNIT (its one turbine-generator), S7b loses the
    # REACTOR (the turbine runs on in the tank).  For the other reactors the two
    # coincide, and the key is unchanged.
    trip_event = scenario.get("trip_event", "reactor") if kind == "s7" else "reactor"
    if kind == "s7" and trip_event != "reactor" and \
            v12.SMR_PARAMS[smr_key].get("scram_is_electrical_event", True) is False:
        key = key + ("trip", trip_event)
    else:
        trip_event = "reactor"
    _fp = physics_fingerprint()           # H-3: off the published physics -> a different key
    if _fp != PUBLISHED_PHYSICS_FP:
        key = key + ("fp", _fp)
    try:
        t_a, f_a, v_a, rb, ok, collapsed, relay = _run_andes(key, kind, smr_key,
                                                             loads, dyn_events,
                                                             trip_event=trip_event)
    finally:
        v12.GFM_SLOW_DEFAULT_MW = None    # never leaks into the next run
        v12.FAST_BESS_USABLE_MWH = None   # R-9: nor does the fast layer's energy
    res["andes_relay"] = relay
    if gfm_mw is not None:
        res["gfm_mw"] = gfm_mw
        res["gfm_peak_pu"] = (relay.get("gfm") or {}).get("peak_pu")

    if not ok:
        res.update(andes_collapsed=bool(collapsed),
                   collapse_reason=("island collapse: TDS diverged after the "
                                    "island lost its last synchronous source"
                                    if collapsed else None),
                   andes_validated=False, andes_nadir_hz=None,
                   andes_nadir_rocof=None, andes_n_tds_ok=0,
                   andes_n_tds_fail=1, andes_reconnect_blocked=rb,
                   andes_f_max_hz=None, andes_of_margin_hz=None,
                   andes_of_trips=None, andes_of_first_stage=None)
        return res

    # Map the fine ANDES trace onto the coarse dispatch grid with a
    # WORST-DEVIATION ENVELOPE per step, not pointwise interpolation.
    # Pointwise sampling at 60 s steps misses a nadir at t~14 s entirely
    # (v11's full pipeline had this flaw: its dashboard freq traces and
    # f_min scoring never saw the ANDES dip).  v10's original per-step
    # stitching preserved extremes; this restores that property.
    half = (t_arr[1] - t_arr[0]) / 2.0 if n > 1 else 30.0

    # Disturbance instant: SCRAM at 10 s, island at 5 s, and for a dyn run the
    # first declared event (the island at 5 s is setup, not the event).
    # (Moved above the overlay for C-1, which needs it; value unchanged.)
    if kind == "dyn":
        t_dist = float(min(float(e["t"]) for e in dyn_events))
    else:
        t_dist = 10.0 if has_scram else 5.0

    if ANDES_WINDOW_AT_EVENT and ev_s is not None:
        # C-1: start from pass 1 (the dispatch layer) and replace only the
        # steps the post-event ANDES window reaches, placed at the event
        # minute.  The pre-event part of the window is ANDES setup (the S7
        # island at 5 s is modelling, not the scenario), so it is not used.
        f_env = np.asarray(res["freq_hz"], dtype=float).copy()
        v_env = np.asarray(res["v_buses"][:, :9], dtype=float).copy()
        f_lo, f_hi = [], []                      # FP-4: both extremes of each replaced step
        post = t_a >= t_dist
        t_sc = (t_a[post] - t_dist) + ev_s
        f_p, v_p = f_a[post], v_a[post, :9]
        for k_i, tk in enumerate(t_arr):
            msk = (t_sc >= tk - half) & (t_sc < tk + half)
            if msk.any():
                seg = f_p[msk]
                f_env[k_i] = seg[np.argmax(np.abs(seg - 60.0))]
                f_lo.append(float(seg.min())); f_hi.append(float(seg.max()))
                vseg = v_p[msk]
                idx = np.argmax(np.abs(vseg - 1.0), axis=0)
                v_env[k_i, :] = vseg[idx, np.arange(9)]
        res["andes_window_min"] = [round(float(t_sc[0]) / 60.0, 4),
                                   round(float(t_sc[-1]) / 60.0, 4)] if len(t_sc) else None
    else:
        # Published behaviour (ANDES_WINDOW_AT_EVENT = False, or no event).
        f_env = np.full(n, f_a[-1])
        v_env = np.tile(v_a[-1, :9], (n, 1))
        f_lo, f_hi = [], []
        for k_i, tk in enumerate(t_arr):
            if tk > t_a[-1] + half:
                break
            msk = (t_a >= tk - half) & (t_a <= tk + half)
            if msk.any():
                seg = f_a[msk]
                f_env[k_i] = seg[np.argmax(np.abs(seg - 60.0))]
                f_lo.append(float(seg.min())); f_hi.append(float(seg.max()))
                vseg = v_a[msk, :9]
                idx = np.argmax(np.abs(vseg - 1.0), axis=0)
                v_env[k_i, :] = vseg[idx, np.arange(9)]
    res["freq_hz"] = f_env
    res["v_buses"][:, :9] = v_env
    # FP-4 (17 Oct 2026): the per-step envelope keeps ONE signed extreme per
    # 60 s step, so a step holding both a dip and an overshoot loses the smaller
    # one and f_min / f_max read the wrong number (an S5 dip of 59.864 Hz scored
    # as 60.000 because the 60.137 Hz overshoot fell in the same minute).  The
    # window's own extremes are kept beside it and the scorer reads both.
    res["andes_window_f_lo_hz"] = round(min(f_lo), 4) if f_lo else None
    res["andes_window_f_hi_hz"] = round(max(f_hi), 4) if f_hi else None

    # v13: keep the real trajectory, not just its envelope
    res["andes_trace"] = _decimate_trace(t_a, f_a, v_a, t_event=t_dist)

    m = v12.extract_metrics(t_a, f_a, v_a, t_dist=t_dist)

    # A4.0d: over-frequency protection.  The model had UFLS and a GPU
    # undervoltage element but NO over-frequency element of any kind, so a
    # load-rejection excursion was reported with nothing able to trip —
    # "never fires" and "cannot fire" were indistinguishable.  The two
    # largest excursions in the project are over-frequency (S6 61.38 Hz,
    # checkpoint rejection 61.62 Hz), both from ordinary load behaviour.
    _charge_relay_events(res, relay, kind, ev_s, t_dist)

    # FP-9: a second window, on the scenario's second fast event (S1 only; see
    # smr_bess_sim_v13.SECOND_WINDOW for the screen).  Own cache key, merged into
    # the same envelope by worst deviation, relay operations charged the same way.
    if (getattr(sim, "SECOND_WINDOW", False) and scenario.get("dyn_events_2")
            and scenario.get("dyn_at_min_2") is not None):
        ev2_s = float(scenario["dyn_at_min_2"]) * 60.0
        ev2 = scenario["dyn_events_2"]
        mid2 = int(np.clip(np.searchsorted(t_arr, ev2_s) - 2, 0, n - 1))
        def _ld2(name, frac):
            arr = res.get(name)
            if arr is None or np.all(np.asarray(arr) == 0):
                return float(res["load"][mid2]) * frac
            return float(np.asarray(arr)[mid2])
        loads2 = dict(gpu_mw=_ld2("gpu_mw", _F_GPU), cool_mw=_ld2("cool_mw", _F_COOL),
                      net_mw=_ld2("net_mw", _F_NET), bop_mw=_ld2("bop_mw", _F_BOP))
        key2 = (smr_key, "dyn", int(round(slow_mw)), int(round(fast_mw)),
                _lk(loads2["gpu_mw"]), _lk(loads2["cool_mw"]),
                _lk(loads2["net_mw"]), _lk(loads2["bop_mw"]),
                dyn.signature(ev2), "w2") + key[9:]
        v12.GFM_SLOW_DEFAULT_MW = gfm_mw
        try:
            t2, f2, vv2, rb2, ok2, coll2, relay2 = _run_andes(key2, "dyn", smr_key, loads2, ev2)
        finally:
            v12.GFM_SLOW_DEFAULT_MW = None
        w2 = dict(event_min=round(ev2_s / 60.0, 3), ok=bool(ok2), collapsed=bool(coll2),
                  loads=loads2, relay_events=(relay2 or {}).get("events"))
        if not ok2:
            res.update(andes_collapsed=bool(coll2), andes_validated=False,
                       collapse_reason=("island collapse in the second window (FP-9)"
                                        if coll2 else None),
                       andes_window2=w2)
            return res
        td2 = float(min(float(e["t"]) for e in ev2))
        post2 = t2 >= td2
        t_sc2 = (t2[post2] - td2) + ev2_s
        f_p2, v_p2 = f2[post2], vv2[post2, :9]
        lo2, hi2 = [], []
        f_env = np.asarray(res["freq_hz"], dtype=float)
        v_env = np.asarray(res["v_buses"][:, :9], dtype=float)
        for k_i, tk in enumerate(t_arr):
            msk = (t_sc2 >= tk - half) & (t_sc2 < tk + half)
            if msk.any():
                seg = f_p2[msk]
                cand = seg[np.argmax(np.abs(seg - 60.0))]
                if abs(cand - 60.0) > abs(f_env[k_i] - 60.0):
                    f_env[k_i] = cand
                lo2.append(float(seg.min())); hi2.append(float(seg.max()))
                vseg = v_p2[msk]
                idx = np.argmax(np.abs(vseg - 1.0), axis=0)
                cv = vseg[idx, np.arange(9)]
                worse = np.abs(cv - 1.0) > np.abs(v_env[k_i, :] - 1.0)
                v_env[k_i, worse] = cv[worse]
        res["freq_hz"] = f_env
        res["v_buses"][:, :9] = v_env
        if lo2:
            res["andes_window_f_lo_hz"] = round(min([x for x in (res.get("andes_window_f_lo_hz"), min(lo2)) if x is not None]), 4)
            res["andes_window_f_hi_hz"] = round(max([x for x in (res.get("andes_window_f_hi_hz"), max(hi2)) if x is not None]), 4)
        w2.update(f_lo_hz=round(min(lo2), 4) if lo2 else None, f_hi_hz=round(max(hi2), 4) if hi2 else None,
                  trace=_decimate_trace(t2, f2, vv2, t_event=td2))
        res["andes_window2"] = w2
        _charge_relay_events(res, relay2, "dyn", ev2_s, td2)

    of_ev, of_mg = of_prot.scan(t_a, f_a)
    res.update(andes_validated=True,
               andes_nadir_hz=m["nadir_hz"],
               andes_nadir_rocof=m["rocof_hz_s"],
               andes_f_max_hz=round(float(np.nanmax(f_a)), 4),
               andes_of_margin_hz=of_prot.worst_margin(of_mg),
               andes_of_trips=len(of_ev),
               andes_of_first_stage=(of_ev[0]["stage"] if of_ev else None),
               andes_n_tds_ok=1, andes_n_tds_fail=0,
               andes_reconnect_blocked=rb)
    return res


def _charge_relay_events(res, relay, kind, ev_s, t_dist):
    """A4-e: every ANDES relay operation becomes a HARD cb_event (D-4: no
    protection operation is planned, so each one carries the penalty)."""
    if not A4E or not relay or not relay.get("events"):
        return
    base_min = (ev_s / 60.0) if ev_s is not None else 0.0
    evs = list(res.get("cb_events") or [])
    for e in relay["events"]:
        trip_min = round(base_min + (e["t"] - t_dist) / 60.0, 4)
        evs.append({
            "trip_min": trip_min, "stage": e["name"], "breaker": None,
            "hard": True, "source": "ANDES relay loop (A4-e)",
            "t_andes_s": round(e["t"], 4), "t_after_event_s": round(e["t"] - t_dist, 4),
            "shed_mw": e["shed_mw"],
            # the relay-signal nadir where the loop reports it (S7); the dyn
            # runner does not, so the stage pickup stands in -- labelled.
            "freq_hz": relay.get("f_min_relay_hz",
                                 _UFLS_PICKUP.get(e["name"], 60.0)),
            "freq_basis": ("relay-signal nadir" if "f_min_relay_hz" in relay
                           else "stage pickup (dyn runner reports no nadir)"),
            "v_min_pu": 1.0, "load_mw": None, "unmet_mw": None,
        })
        if not res.get("cb_tripped") or res.get("cb_trip_min") is None \
                or trip_min < res["cb_trip_min"]:
            res["cb_trip_min"] = trip_min
        res["cb_tripped"] = True
    res["cb_events"] = evs


# ── Patch BEFORE first import of smr_bess_sim_v13 ──────────────────────
andes_base_v13.andes_frequency_pass = v12_frequency_pass
andes_base_v13.build_9bus = v12.build_9bus
andes_base_v13.run_tds = v12.run_tds

import smr_bess_sim_v13 as sim
_sim_ref["sim"] = sim
sim.andes_frequency_pass = v12_frequency_pass

# Stash each run's fast-layer objects so v12_frequency_pass can size them
_orig_flc_init = sim.FastLayerController.__init__
def _flc_init(self, fast_sc=None, fast_fw=None, *a, **k):
    sim._LAST_FAST = (fast_sc, fast_fw)
    _orig_flc_init(self, fast_sc, fast_fw, *a, **k)
sim.FastLayerController.__init__ = _flc_init

import generate_dashboard_v13 as dash
dash.DASHBOARD_VERSION = "v13"   # L-4: was "v12"; only the console banner reads it
dash.OUTPUT = os.path.join(HERE, "full")
os.makedirs(dash.OUTPUT, exist_ok=True)
if hasattr(dash, "andes_frequency_pass"):
    dash.andes_frequency_pass = v12_frequency_pass
