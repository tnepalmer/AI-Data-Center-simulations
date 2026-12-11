#!/usr/bin/env python3
"""
fp_battery_floor.py -- Final processes (17 Oct 2026): is the grid-forming
battery's state-of-charge floor ever binding INSIDE an ANDES transient window?

ANDES's REGF1 / REGF1L has no energy state: inside the window it can discharge
whatever the controls ask.  The dispatch layer does enforce the floor (ESS
min_soc 0.05), minute by minute.  So the window is only optimistic if the
battery could empty WITHIN it.  This bounds that from the stored records -- no
re-simulation:

  energy the window could draw  <=  inverter MW x window length after the event
                                    (the whole rating for the whole window: an
                                     upper bound, the real draw is far smaller)
  energy above the floor         =  (SoC at the event minute - floor) x MWh

  headroom ratio = available / bound.  > 1 means the floor cannot bind inside
  the window, whatever the inverter does there.

Reported against the model floor (0.05) and a stricter 0.20.

usage: python fp_battery_floor.py [stores glob, default full/runs_*_gfm]
       -> Track G/fp_battery_floor.json and a printed summary
"""
import os, sys, json, glob, re

HERE = os.path.dirname(os.path.abspath(__file__))
BANK = "Grid-forming inverter (G2 minimum)"
FLOORS = (0.05, 0.20)


def event_minute(r):
    for k in ("scram_min", "island_min"):
        if r.get(k) is not None:
            return float(r[k])
    tr = r.get("andes_trace") or {}
    w = r.get("andes_window_min")
    if w:
        return float(w[0])
    return None


def main():
    pat = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "full", "runs_*_gfm")
    rows = []
    for store in sorted(glob.glob(pat)):
        if "_pre_" in os.path.basename(store):
            continue
        for p in sorted(glob.glob(os.path.join(store, "*.json"))):
            r = json.load(open(p, encoding="utf-8"))
            soc = (r.get("ess_soc_banks") or {}).get(BANK)
            if not soc:
                continue
            m = re.search(r"([\d.]+) MW / ([\d.]+) MWh", r.get("ess", "") + " " + r.get("combo_label", ""))
            mw, mwh = float(m.group(1)), float(m.group(2))
            tr = r.get("andes_trace") or {}
            t = tr.get("t") or []
            win_s = (float(t[-1]) - float(tr.get("t_event", 0.0))) if t else 100.0
            tm = r.get("time_min") or list(range(len(soc)))
            ev = event_minute(r)
            if ev is None:      # dyn scenario with no stored window: take the LOWEST SoC
                s_ev, basis = min(soc), "minimum over the run"
            else:
                k = min(range(len(tm)), key=lambda i: abs(float(tm[i]) - ev))
                s_ev, basis = float(soc[k]), f"minute {ev:g}"
            bound = mw * win_s / 3600.0
            rows.append(dict(store=os.path.basename(store), run=os.path.basename(p)[:-5],
                             inverter_mw=mw, mwh=mwh, window_s=round(win_s, 1),
                             soc_event=round(s_ev, 4), soc_basis=basis,
                             draw_bound_mwh=round(bound, 3),
                             **{f"ratio_floor_{int(f * 100):02d}": round((s_ev - f) * mwh / bound, 2)
                                for f in FLOORS}))
    out = os.path.join(HERE, "Track G", "fp_battery_floor.json")
    json.dump(rows, open(out, "w"), indent=1)
    for f in FLOORS:
        key = f"ratio_floor_{int(f * 100):02d}"
        worst = sorted(rows, key=lambda x: x[key])[:5]
        nb = sum(x[key] <= 1.0 for x in rows)
        print(f"floor {f:.2f}: {len(rows)} runs; {nb} where the window could reach the floor; "
              f"worst ratios: " + "; ".join(f"{w['store']}/{w['run']} {w[key]} "
                                             f"(SoC {w['soc_event']} at {w['soc_basis']}, "
                                             f"{w['inverter_mw']:g} MW / {w['mwh']:g} MWh, "
                                             f"{w['window_s']} s)" for w in worst))
    print("->", out)


if __name__ == "__main__":
    main()
