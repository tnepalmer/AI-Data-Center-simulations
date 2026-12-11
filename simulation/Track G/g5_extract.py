#!/usr/bin/env python3
"""
g5_extract.py -- Track G, G5: one compact row per stored run, for analysis.

    python "Track G/g5_extract.py" OUT.json STORE [STORE ...]

STORE is a folder name under full/ (runs, runs_B, runs_A_h6, runs_B_h9_gfm, ...).
Reads stored records only; nothing is simulated.  Keeps the scalar fields plus
the relay/breaker stages that explain a score (hard events, UFLS stages,
grid-forming overcurrent) and the unmet-energy total.
"""
import json, os, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KEEP = ("combo_id", "combo_label", "smr", "fast", "ess", "scenario", "weighted_score",
        "verdict", "score_basis", "andes_collapsed", "collapse_reason", "cb_tripped",
        "cb_alarmed", "architecture", "campus_halls", "campus_mw", "gfm_mw", "gfm_peak_pu",
        "scenario_weight", "adequacy_score_band", "weighted_score_optimistic")


def store_meta(store):
    """Architecture and halls from the store name (the 8-hall record has neither field)."""
    arch = "B" if store.startswith("runs_B") else "A"
    halls = 8
    for part in store.split("_"):
        if part.startswith("h") and part[1:].isdigit():
            halls = int(part[1:])
    return arch, halls, store.endswith("_gfm")


def row(r, store):
    arch, halls, gfm = store_meta(store)
    o = {k: r.get(k) for k in KEEP}
    o["architecture"] = o["architecture"] or arch
    o["campus_halls"] = o["campus_halls"] or halls
    o["gfm"] = gfm
    o["store"] = store
    stages = []
    hard = []
    for e in r.get("cb_events") or []:
        s = e.get("stage") if isinstance(e, dict) else None
        if s:
            stages.append(str(s))
            if e.get("hard"):
                hard.append(str(s))
    rel = r.get("andes_relay") or {}
    for e in rel.get("events") or []:
        s = (e.get("stage") or e.get("relay")) if isinstance(e, dict) else None
        if s:
            stages.append("relay:" + str(s))
    o["stages"] = sorted(set(stages))
    o["hard"] = sorted(set(hard))
    um = r.get("unmet_mw") or []
    tm = r.get("time_min") or []
    if um and len(tm) == len(um) and len(tm) > 1:
        dt = (tm[-1] - tm[0]) / (len(tm) - 1) / 60.0
        o["unmet_mwh"] = round(sum(max(0.0, float(u or 0)) for u in um) * dt, 2)
    else:
        o["unmet_mwh"] = None
    m = r.get("metrics") or {}
    for k in ("raw_score", "f_min_hz", "f_max_hz", "peak_rocof_hz_s", "min_soc", "avg_unmet_pct",
              "max_unmet_mw", "unmet_minutes", "v_min_pu", "andes_of_margin_hz", "andes_of_trips"):
        if k in m and not isinstance(m[k], (list, dict)):
            o["m_" + k] = m[k]
    return o


def main():
    out, stores = sys.argv[1], sys.argv[2:]
    rows = []
    for st in stores:
        for f in sorted(glob.glob(os.path.join(ROOT, "full", st, "*.json"))):
            try:
                rows.append(row(json.load(open(f, encoding="utf-8")), st))
            except Exception as e:
                print("skip", f, e)
        print(st, "->", sum(1 for x in rows if x["store"] == st), flush=True)
    json.dump(rows, open(out, "w"), separators=(",", ":"))
    print("wrote", out, len(rows))


if __name__ == "__main__":
    main()
