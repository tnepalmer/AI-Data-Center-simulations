#!/usr/bin/env python3
"""
andes_of.py — over-frequency protection (A4.0d, 2026-09-03).

WHY THIS EXISTS
---------------
The model has `UFLS_STAGES` (59.3 / 58.5 Hz) and a GPU undervoltage element.
It has **no over-frequency element of any kind** — the only over-frequency
artefact in the codebase is a 60.5 Hz plot gridline in `andes_base_v13`, beside a
comment saying over-frequency response "only matters for surplus-gen
scenarios."

It matters now.  Once the A4.0c disturbance path let load-rejection events be
simulated, the two largest excursions in the whole project turned out to be
over-frequency, both caused by ordinary load behaviour rather than by a plant
fault:

    S6 training -> inference, -120 MW        61.38 Hz
    A1.5 checkpoint rejection, -141 MW       61.69 Hz

Both exceed the S7 SCRAM (751 mHz below nominal).  The model would have
reported them with nothing tripping — the same "never fires vs cannot fire"
ambiguity the breaker layer already had to be falsified against.

WHICH STANDARD APPLIES TO WHAT
------------------------------
Two different devices, two different standards:

  * The SMR synchronous generator -> **NERC PRC-024-3 Attachment 1**.  This is
    a *ride-through* standard: inside the no-trip zone the generator must stay
    connected; above the boundary it is permitted to trip.
  * The BESS / storage inverters -> **IEEE 1547-2018**, Category III (the
    bulk-system category), OF1 and OF2.

Note the settings do NOT change when the campus islands.  The relays are set
for grid-connected compliance and remain in service islanded, so these are the
thresholds the plant actually carries into an island.

Author: Track A / A4.0d
"""
import numpy as np

# ── PRC-024-3 Attachment 1, generator high-frequency boundary ────────────────
# Site is hot-dry Southwest (A1.3 assumption A12) -> WECC.  ERCOT carried for
# comparison because several SMR + AI proposals target it.
PRC024 = {
    "WECC":    [(61.7, 0.0), (61.6, 30.0), (60.6, 180.0)],
    "ERCOT":   [(61.8, 0.0), (61.6, 30.0), (60.6, 540.0)],
    "EASTERN": [(61.8, 0.0), (60.5, 10.0)],
}
INTERCONNECTION = "WECC"
# R-13 (Track R, 24 Oct 2026): the site of record is Texas (ERCOT) -- decided by
# the team to align the tie credit (F-11), the Track D economics and the
# protection-rule citations, which were already ERCOT.  The ERCOT boundary's
# 60.6 Hz stage allows 540 s where WECC's allows 180 s.
import os as _os_of
R_SITE_ERCOT = _os_of.environ.get("R_SITE_ERCOT", "1") != "0"
if R_SITE_ERCOT:
    INTERCONNECTION = "ERCOT"

# ── IEEE 1547-2018 Category III, inverter-based DER ──────────────────────────
IEEE1547_OF = [("OF1", 61.2, 300.0), ("OF2", 62.0, 0.16)]
IEEE1547_UF = [("UF1", 58.5, 300.0), ("UF2", 56.5, 0.16)]

# PRC-024 forbids trip decisions on an instantaneously calculated frequency;
# a 50-100 ms measurement window is required.  Use the conservative end.
MEAS_WINDOW_S = 0.050


def _stages(interconnection=INTERCONNECTION):
    out = [(f"GEN_{interconnection}_{hz}", hz, dly, "generator")
           for hz, dly in PRC024[interconnection]]
    out += [(f"{n}_1547", hz, dly, "inverter") for n, hz, dly in IEEE1547_OF]
    return sorted(out, key=lambda s: -s[1])


def scan(t, f, interconnection=INTERCONNECTION):
    """Scan a finished trace for over-frequency pickups.

    Returns (events, margins).  An event fires only if f stays above the
    pickup for at least max(delay, MEAS_WINDOW_S) — so a one-sample numerical
    spike cannot trip anything.
    """
    t = np.asarray(t, dtype=float); f = np.asarray(f, dtype=float)
    ok = np.isfinite(f) & (f > 40) & (f < 80)
    t, f = t[ok], f[ok]
    events, margins = [], []
    if len(f) == 0:
        return events, margins

    fmax = float(f.max())
    for name, hz, dly, device in _stages(interconnection):
        need = max(dly, MEAS_WINDOW_S)
        margins.append(dict(stage=name, pickup_hz=hz, device=device,
                            f_max=fmax, margin_hz=round(hz - fmax, 4),
                            exceeded=bool(fmax >= hz)))
        above = f >= hz
        if not above.any():
            continue
        i = 0
        while i < len(above):
            if not above[i]:
                i += 1
                continue
            j = i
            while j < len(above) and above[j]:
                j += 1
            dur = float(t[min(j, len(t) - 1)] - t[i])
            if dur >= need:
                events.append(dict(stage=name, device=device, pickup_hz=hz,
                                   t=float(t[i]), duration_s=round(dur, 3),
                                   required_s=need,
                                   f_peak=float(f[i:j].max())))
                break
            i = j
    return events, margins


def worst_margin(margins):
    """Smallest headroom to any threshold, in Hz. Negative = exceeded."""
    return min((m["margin_hz"] for m in margins), default=float("nan"))


def report(t, f, label="", interconnection=INTERCONNECTION):
    ev, mg = scan(t, f, interconnection)
    fmax = max((m["f_max"] for m in mg), default=float("nan"))
    lines = [f"  {label:<34} f_max {fmax:7.4f} Hz"]
    for m in sorted(mg, key=lambda x: x["pickup_hz"]):
        mark = "EXCEEDED" if m["exceeded"] else f"margin {m['margin_hz']:+.3f} Hz"
        lines.append(f"      {m['stage']:<18} {m['pickup_hz']:5.2f} Hz "
                     f"({m['device']:<9}) {mark}")
    for e in ev:
        lines.append(f"      >> TRIP {e['stage']} at t={e['t']:.2f}s, "
                     f"held {e['duration_s']}s >= {e['required_s']}s")
    if not ev:
        lines.append("      >> no over-frequency trip")
    return "\n".join(lines), ev, mg
