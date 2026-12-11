import os, sys, numpy as np
os.environ.setdefault("ARCHITECTURE","A"); os.environ.setdefault("CAMPUS_HALLS","9")
sys.path.insert(0, os.getcwd())
import arch_v13; arch_v13.published_config_guard = lambda *a, **k: {"h": True}
import andes_v13 as A, andes_dyn as D
pass
_orig = A.run_tds
def run_tds(ss, *a, **k):
    try:
        return _orig(ss, *a, **k)
    except Exception as e:
        ts = ss.dae.ts; tt = np.asarray(ts.t)
        Y = np.asarray(ts.y); X = np.asarray(ts.x)
        v = Y[:, ss.Bus.v.a]
        _p=lambda *a: print(*a, file=sys.stderr)
        _p("FAILED at t=%.3f" % tt[-1], type(e).__name__, str(e)[:200])
        for k in list(range(max(0, len(tt)-6), len(tt))):
            _p("  t %.3f vmin %.3f vmax %.3f omega %s" % (tt[k], v[k].min(), v[k].max(), X[k, ss.GENROU.omega.a].round(4)))
        _p("  pre-event v", v[0].round(3))
        _p("  fail v     ", v[-1].round(3), "bus idx", list(ss.Bus.idx.v))
        try:
            _p("  vf", X[-1, ss.SEXS.vout.a].round(3) if hasattr(ss.SEXS,'vout') else Y[-1, ss.SEXS.vf.a].round(3))
        except Exception as ee: _p("  vf err", ee)
        for nm in ("Pe","Qe"):
            try: _p("  GENROU", nm, Y[0, getattr(ss.GENROU,nm).a].round(3), Y[-1, getattr(ss.GENROU,nm).a].round(3))
            except Exception as ee: _p(nm, ee)
        try:
            _p("  REGC Pe", (Y[-1, ss.REGCA1.Pe.a]*500).round(1), "Qe", (Y[-1, ss.REGCA1.Qe.a]*500).round(1))
        except Exception as ee: _p("regc", ee)
        _p("  lines", list(ss.Line.idx.v), "u", list(ss.Line.u.v))
        _p("  FAST_LAST", A.FAST_LAST, "QBAL", A.Q_BAL_LAST)
        f_ = None
        try:
            bf = list(ss.BusFreq.idx.v); _p("  BusFreq", bf)
            for k in list(range(0, len(tt), max(1, len(tt)//25))) + [len(tt)-1]:
                _p("   t %.2f omega %s v8 %.3f vmin %.3f" % (tt[k], X[k, ss.GENROU.omega.a].round(4), v[k][7], v[k].min()))
        except Exception as ee: _p("trace err", ee)
        raise
A.run_tds = run_tds
_rd = D.run_dyn
def run_dyn(smr_key, loads, events, **kw):
    print("run_dyn", smr_key, {k: round(v, 2) for k, v in loads.items()}, events)
    print("  slow/fast MW", A.SLOW_BESS_RATED_MW, A.FAST_BESS_RATED_MW, "usable", A.FAST_BESS_USABLE_MWH)
    try:
        return _rd(smr_key, loads, events, **kw)
    except Exception:
        import traceback; traceback.print_exc(); raise
D.run_dyn = run_dyn
import tempfile, v13_full_pipeline as P
if os.environ.get("HSCALE"):
    import andes_base_v13 as _B; _B.SMR_PARAMS["nuscale"]["M"] *= float(os.environ["HSCALE"]); print("M", _B.SMR_PARAMS["nuscale"]["M"], file=sys.stderr)
if os.environ.get("TATB"): A.SEXS_DEFAULTS["TATB"] = float(os.environ["TATB"]); print("TATB", A.SEXS_DEFAULTS, file=sys.stderr)
P.ACACHE = tempfile.mkdtemp()
import importlib
G = importlib.import_module('run_v13_full' if os.environ.get('CAMPUS_HALLS') == '8' else 'g3_catalogue')
names = [fn()["short_name"].split(":")[0] for fn in G.dash.ALL_SCENARIOS]
cid, sc, rd, err = G.work((int(sys.argv[1]), names.index(sys.argv[2])))
print("RESULT", rd.get("weighted_score"), rd.get("andes_collapsed"), "fmin", (rd.get("metrics") or {}).get("f_min_hz"), "relay", (rd.get("andes_relay") or {}).get("events"))
