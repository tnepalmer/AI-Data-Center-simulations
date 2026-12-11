#!/usr/bin/env python3
"""C2.4 deliverable chart — the retained-load boundary, in hall steps.

Form (dataviz step 1): the job is "where does each former rating cross the UFLS
pickup", i.e. a threshold crossing of an ordered quantity — a line chart with an
explicit threshold rule, not a bar chart of verdicts.

Colour (steps 2-3): former rating is a MAGNITUDE, so it takes one hue in ordinal
steps, NOT the categorical blue/red pair — red is already reserved for "fail" by
the verdict plane in the same artifact, and reusing it here would collide.
Validated with scripts/validate_palette.js --ordinal, both modes, ALL PASS:
  light  250 MW #6da7ec / 350 MW #184f95   on #FFFFFF
  dark   250 MW #2a78d6 / 350 MW #9ec5f4   on #15211C
Error bars are each point's OWN measured ripple (C2.2-a's standing rule).
"""
import json

D = json.load(open("c2_4_sweep.json"))
HALL = 24.99
PICKUP = 59.3

SER = [("250", "250 MW inverter", "r250"), ("350", "350 MW inverter", "r350")]
pts = {}
for mw, _, _ in SER:
    rows = sorted([v for k, v in D.items() if k.startswith(f"D_{mw}_")],
                  key=lambda x: x["retain"])
    pts[mw] = [(v["retain"], v["nadir"], v["ripple"], v["outcome"]) for v in rows]

# ── geometry ────────────────────────────────────────────────────────────────
W, H = 820, 470
L, R, T, B = 74, 150, 34, 54
X0, X1 = -3.0, 103.0
Y0, Y1 = 58.88, 59.72
sx = lambda x: L + (x - X0) / (X1 - X0) * (W - L - R)
sy = lambda y: T + (Y1 - y) / (Y1 - Y0) * (H - T - B)

o = []
a = o.append
a(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Island frequency nadir '
  f'against retained GPU load for a 250 MW and a 350 MW grid-forming inverter; '
  f'the UFLS stage 1 pickup at 59.3 Hz is crossed at about 57 MW and about 90 MW '
  f'respectively">')

# trip region
a(f'<rect x="{L}" y="{sy(PICKUP):.1f}" width="{W-L-R}" height="{H-B-sy(PICKUP):.1f}" class="zone-trip"/>')
a(f'<text x="{L+10}" y="{H-B-12:.1f}" class="zone-lbl-trip">UFLS STAGE 1 — A HALL IS SHED</text>')

# x grid at hall steps
for h in range(5):
    x = h * HALL
    a(f'<line x1="{sx(x):.1f}" y1="{T}" x2="{sx(x):.1f}" y2="{H-B}" class="grid"/>')
    a(f'<text x="{sx(x):.1f}" y="{H-B+18}" class="tick" text-anchor="middle">{x:.0f}</text>')
    a(f'<text x="{sx(x):.1f}" y="{H-B+32}" class="tick2" text-anchor="middle">'
      f'{h} hall{"" if h==1 else "s"}</text>')
# y grid
for i in range(5):
    y = 58.9 + i * 0.2
    a(f'<line x1="{L}" y1="{sy(y):.1f}" x2="{W-R}" y2="{sy(y):.1f}" class="grid"/>')
    a(f'<text x="{L-10}" y="{sy(y)+4:.1f}" class="tick" text-anchor="end">{y:.1f}</text>')

# threshold
a(f'<line x1="{L}" y1="{sy(PICKUP):.1f}" x2="{W-R}" y2="{sy(PICKUP):.1f}" class="thr"/>')
a(f'<text x="{W-R-6}" y="{sy(PICKUP)-8:.1f}" class="thr-lbl" text-anchor="end">59.3 Hz</text>')

# the A1.5 checkpoint floor
a(f'<line x1="{sx(58.7):.1f}" y1="{T}" x2="{sx(58.7):.1f}" y2="{H-B}" class="thr dash"/>')
a(f'<text x="{sx(58.7)+7:.1f}" y="{T+14}" class="thr-lbl">A1.5 checkpoint floor</text>')
a(f'<text x="{sx(58.7)+7:.1f}" y="{T+27}" class="thr-lbl">58.7 MW</text>')

# series
for mw, label, cls in SER:
    P = pts[mw]
    d = " ".join(("M" if i == 0 else "L") + f"{sx(x):.1f},{sy(y):.1f}"
                 for i, (x, y, _, _) in enumerate(P))
    a(f'<path d="{d}" class="ln {cls}"/>')
    for x, y, rip, out in P:
        half = rip / 2
        a(f'<line x1="{sx(x):.1f}" y1="{sy(y-half):.1f}" x2="{sx(x):.1f}" '
          f'y2="{sy(y+half):.1f}" class="err"/>')
        a(f'<g class="pt" tabindex="0"><title>{label} · retain {x:.1f} MW '
          f'({x/HALL:.2f} halls) — nadir {y:.4f} Hz, ripple {rip:.4f} Hz, '
          f'margin {(y-PICKUP)*1000:+.1f} mHz — {out}</title>')
        a(f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="6" class="mk {cls}"/></g>')
    lx, ly = sx(P[-1][0]) + 12, sy(P[-1][1])
    a(f'<text x="{lx:.1f}" y="{ly+4:.1f}" class="ser-lbl {cls}">{label}</text>')

# crossings
for mw, cls, xc in (("250", "r250", 57.1), ("350", "r350", 90.3)):
    a(f'<circle cx="{sx(xc):.1f}" cy="{sy(PICKUP):.1f}" r="4.5" class="cross {cls}"/>')
a(f'<text x="{sx(57.1)-11:.1f}" y="{sy(PICKUP)+21:.1f}" class="cross-lbl" '
  f'text-anchor="end">crosses at 57 MW</text>')
a(f'<text x="{sx(90.3)-11:.1f}" y="{sy(PICKUP)+21:.1f}" class="cross-lbl" '
  f'text-anchor="end">crosses at 90 MW</text>')

a(f'<text x="{(L+W-R)/2:.0f}" y="{H-6}" class="axis-title" text-anchor="middle">'
  f'GPU load retained through the shed (MW)</text>')
a(f'<text x="{(L+W-R)/2:.0f}" y="{H-20}" class="tick2" text-anchor="middle">'
  f'series = grid-forming INVERTER rating (the slow BESS). Reactor ratings are unchanged.</text>')
a(f'<text transform="translate(18,{(T+H-B)/2:.0f}) rotate(-90)" class="axis-title" '
  f'text-anchor="middle">Island frequency nadir (Hz)</text>')
a('</svg>')

svg = "\n".join(o)
open("boundary_snippet.svg", "w").write(svg)
print("wrote boundary_snippet.svg  (%d bytes)" % len(svg))
for mw, _, _ in SER:
    print(f"  {mw} MW:", [(f"{x:.1f}", f"{y:.4f}") for x, y, _, _ in pts[mw]])
