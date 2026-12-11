# A2.2 — Unit Substation Sizing and the Real ANDES Impedances

**Track A · Deliverable A2, task A2.2** · **Date:** 2026-09-08 · **Status:** complete
**Model:** `Track A/a22_unit_substation.py` · **Raw:** `A2_2_output.txt`
**Closes inherited items 1, 3 and 6.** Depends on decision A2.1-a (34.5 kV).

---

## Objective

Size the unit substations feeding each hall, produce the real transformer and
feeder impedances the ANDES model has been missing, and settle whether the
electrical equipment sits indoors or outdoors.

Three of the six items A1 handed A2 land here. **Item 3 is the important one** —
the same `r` and `x` set voltage regulation, available fault current, breaker
AIC, the source impedance behind `UV_TRIP_V_PU = 0.70`, and the v12 S8/CCT
results. A2.3 is blocked until these exist.

---

## Assumptions

| # | Parameter | Value | Class |
|---|---|---:|---|
| T1 | Hall block | 27.05 MW = 27.60 MVA; ×1.09 → **30.09 MVA** | Derived (A1.2, A1.4) |
| T2 | Transformer %Z | 6.5 % typical, **6.0–7.5 % band** | Industry standard for the size class. ANSI C57.12.00 allows ±7.5 % on nameplate, so the band is real. **Assumption until vendor test reports** |
| T3 | Transformer X/R | 7 typical, 6–8 band | **Assumption** → swept |
| T4 | No-load / load loss, 3000 kVA | 2.9 kW / 20.0 kW at rated | **Assumption** from the size class |
| T5 | LV section ceiling | 5,000 A | **Assumption** — standard LV switchgear practice |
| T6 | LV busway | 40 m at 8 µΩ/m | **Assumption** |
| T7 | MV feeder | 1000 kcmil Cu, 2 circuits/hall, 350 m avg | From A2.1 (Southwire, sourced) |

---

## Analysis

### 1 · Transformer rating is capped by the LV side, not the MV side

This is the finding that shapes the whole architecture.

| kVA | LV amps at 415 V | LV amps at 480 V | Per hall (work + N+1) | Pods per transformer |
|---:|---:|---:|---:|---:|
| 1500 | 2,087 | 1,804 | 21 + 1 | 1.05 |
| 2000 | 2,782 | 2,406 | 16 + 1 | 1.38 |
| 2500 | 3,478 | 3,007 | 13 + 1 | 1.69 |
| **3000** | **4,174** | **3,608** | **11 + 1** | **2.00** |
| 3750 | 5,217 **over** | 4,511 | 9 + 1 | 2.44 |
| 5000 | 6,956 **over** | 6,014 **over** | 7 + 1 | 3.14 |

At 34.5 kV the *primary* current of even a 5000 kVA unit is only 84 A — trivial.
What limits the transformer is the **secondary**: at 415 V a 3750 kVA unit needs
more than 5,000 A of LV bus, and above that you leave standard switchgear.

**That is the real reason the industry is moving to 800 VDC at this rack
density** — not efficiency, but the fact that 142 kW racks at 415 V produce LV
currents that standard gear cannot carry economically. It also means **A2.4's
LV decision changes this table**, and the transformer count with it: at 480 V a
3750 kVA unit fits, dropping the campus from 96 transformers to 80.

### 2 · Selection — 3000 kVA, 11 working + 1 standby per hall

Chosen over 2500 kVA because **it maps exactly to 2 pods (16 racks) per
transformer** — 22 pods ÷ 11 units. 2500 kVA gives 1.69 pods per unit, which is
a rounding artefact rather than an architecture. 3750 kVA would be cleaner still
on count but does not fit the 415 V LV ceiling, and A2.4 has not yet ruled.

| | |
|---|---|
| Loading at design | **91.2 %** of 11 units |
| Granularity | 2 pods = 16 racks = 2.27 MW per transformer |
| Campus | **96 units** (88 working + 8 standby) |
| LV secondary | 4,174 A at 415 V · 3,608 A at 480 V |

**Item 6 is closed and confirmed:** the 25 MW hall *is* the natural block, and
it subdivides cleanly at the pod level. A1.3's τ = 130 s loop constant needs no
re-check.

### 3 · The real ANDES impedances — item 3, and A2.3's unblock

Per-unit on `BASE_MVA = 500`, transformer bank plus MV feeder in series:

| Line | Bus | MW | Units | MVA | **r_pu** | **x_pu** | Currently in the model | Understated by |
|---|---|---:|---:|---:|---:|---:|---|---:|
| `L_GPU` | 4→8 | 216.4 | 88 | 264.0 | **0.0180** | **0.1230** | r=0.001, x=0.006 | **×21** |
| `L_Cool` | 4→6 | 21.1 | 8 | 24.0 | **0.1961** | **1.3497** | r=0.002, x=0.010 | **×135** |
| `L_BOP` | 4→9 | 0.3 | 1 | 0.5 | 9.1970 | 64.3559 | r=0.004, x=0.015 | ×4290 |

**A1's "18× understated" finding is confirmed and sharpened to ×21 on the GPU
line** — and it is far worse on the smaller tiers, because the modelled values
were roughly uniform while the real impedance scales inversely with the
transformer capacity behind each bus.

The values look large in per-unit because a 500 MVA base is large relative to a
distribution transformer. They are correct: current through the branch scales
down by the same factor, so the voltage drop lands where it should — a bank at
6.5 %Z loaded to 91 % gives ~5.9 % drop, which is what these numbers produce.

**Sensitivity of `L_GPU` x_pu** to the two assumed inputs — the answer is
insensitive to X/R and moves only with %Z, which is the value to chase with
vendors:

| %Z | X/R 6.0 | X/R 7.0 | X/R 8.0 |
|---:|---:|---:|---:|
| 6.0 % | 0.1150 | 0.1154 | 0.1156 |
| 6.5 % | 0.1244 | **0.1249** | 0.1252 |
| 7.5 % | 0.1434 | 0.1439 | 0.1443 |

#### Two modelling problems these numbers expose

**(a) Bus 7 is an artefact.** A1.4 established that the network switches sit
*inside* the halls, so their load is already behind the hall transformers and is
included in `L_GPU` above. The 9-bus model's separate network bus is
double-counting the path. A2.3 must either merge bus 7 into bus 8 or split the
hall transformer bank between them — **flagged, not silently resolved**, because
either choice changes the model's topology and that is A2.3's call.

**(b) `L_BOP` is numerically hostile.** A 0.3 MW load on a 500 MVA base gives a
branch impedance in the tens of per-unit. Physically correct, but a 64 pu branch
can ill-condition the power flow. A2.3 should consider folding BOP into another
bus rather than carrying it.

**These values are produced here and deliberately NOT applied.** Same discipline
as A4.5's plant-controller gains: dropping a ×21 impedance change into the model
would invalidate every stored result, and it belongs with A2.3's fault study
where its consequences can be checked in one pass.

### 4 · Losses — A1's 3.6 MW re-derived from the equipment list

| Source | Detail | MW |
|---|---|---:|
| Transformers | 96 units at 91 % load, 2.9 kW no-load + 20.0 kW load | 1.87 |
| LV busway | 40 m at 8 µΩ/m, 3,805 A | 1.33 |
| MV cable | from A2.1 at 34.5 kV | 0.08 |
| | **Total** | **3.29** |

A1 derived **3.60 MW** (1.51 % of load) as a planning estimate. A2.2 re-derives
**3.29 MW** (1.36 %) from the actual equipment list — a −0.31 MW difference,
**consistent**. Rack-level PDU and tap losses are not in this figure; they sit
inside the 142 kW rack number per A1.1's boundary convention.

Worth noting: **the LV busway is 40 % of the loss**, nearly as much as all 96
transformers combined. That is a direct consequence of 415 V at this density,
and it is another figure A2.4 moves.

### 5 · Indoor versus outdoor — item 1, a failed A1.6 check

If the equipment sits indoors, **3.29 MW of loss becomes electrical-room cooling
load**. What it costs is not the 3.29 MW — that is already counted as loss — but
the cooling *power* to reject it, on the residual-air path at roughly 3× the
kW/MW of the liquid path:

| Path | Cooling power |
|---|---:|
| Liquid path (ratio 0.10) | 0.33 MW |
| **Residual air, ~3×** | **0.99 MW** |

**PUE 1.113 → ~1.118 if indoors.** A1.6 guessed "toward ~1.13"; **A2.2 refines
that estimate downward**, because the guess treated the whole 3.6 MW as added
facility load when the loss was already in the total and only the rejection
power is new.

**Recommendation: outdoor pads, with one carve-out.** Four reasons:

1. **Removes 0.99 MW of cooling load and the PUE penalty entirely.**
2. **Removes the 48-inch arc-resistant exhaust clearance** that A2.1 put on
   electrical-room ceiling height at 38 kV — a building-cost item, not just an
   electrical one.
3. **Removes a critical-load gap.** Indoors, electrical-room cooling is
   *critical* — losing it cooks the switchgear carrying the island — and it
   would have to enter the A1.5 critical-load curve, which does not contain it.
   Outdoors the problem does not exist.
4. Standard practice for MV/LV unit substations at this scale.

**The carve-out, and it is a real counter-argument.** The site is hot-dry
Southwest (A1.3 assumption A12). IEEE C57.12.00 rates transformers at 30 °C
average / 40 °C maximum ambient; a 45 °C design ambient **derates an outdoor
unit**, and the derate could consume the standby. The 11+1 selection leaves one
unit of margin, but **the derating curve must be confirmed against vendor data
before this is locked** — and if the derate is worse than one unit, either the
count rises or the LV switchgear and controls go into a conditioned enclosure
while the transformers stay outside. That hybrid is the likely real answer and
is normal practice.

---

## Recommendation

1. **3000 kVA unit substations, 34.5 kV primary, 11 working + 1 standby per
   hall**, one transformer per 2 pods (16 racks). 96 units campus-wide.
2. **Outdoor pad-mounted**, subject to confirming the high-ambient derating.
   Conditioned enclosure for LV switchgear and controls if required.
3. **Hand `L_GPU` r = 0.0180, x = 0.1230 to A2.3**, with `L_Cool` and `L_BOP`
   as tabulated, and the two modelling problems (bus 7, `L_BOP` conditioning)
   as decisions A2.3 must take rather than inherit.

---

## Project impact

- **A2.3 is unblocked.** It now has real impedances, and it owns applying them.
  Expect the fault study and the S8/CCT results to move materially — a ×21
  change in `x` on the GPU path is not a refinement, it is a different network.
  `UV_TRIP_V_PU = 0.70` will see a different voltage.
- **A2.4 changes this deliverable.** 480 V allows 3750 kVA and drops the campus
  to 80 transformers; 800 VDC removes the LV ampacity ceiling that set the
  rating in the first place. **A2.2 should be re-run after A2.4 decides**, not
  treated as final.
- **A1.5's critical-load curve** is unaffected *if* outdoor is confirmed. If the
  hybrid enclosure is needed, its cooling enters the curve.
- **A1.6's `pue_wue_check.py`** does not need re-running under the outdoor
  recommendation. It does if indoor or hybrid is selected.

---

## Next engineering step

**A2.3 — fault current and GPU-bus source impedance.** It has what it needs now.
It should apply the impedances, re-run the fault duty against A2.1's screen
(which assumed a simple series source and predicted 34.3 kA at 34.5 kV), re-run
the S8/CCT study, and take the two modelling decisions above.

---

## Design Decision Log — A2.2-a and A2.2-b

### A2.2-a · Unit substation rating and count

| | |
|---|---|
| **Decision** | 3000 kVA, 34.5 kV primary, **11 working + 1 standby per hall**, 96 campus-wide, one transformer per 2 pods (16 racks). |
| **Alternatives** | 2500 kVA (13+1 — rejected, 1.69 pods/unit is a rounding artefact). 3750 kVA (9+1, cleaner count — **rejected only because it exceeds the 5,000 A LV ceiling at 415 V**; revisit if A2.4 selects 480 V). 5000 kVA (rejected — over the ceiling at both LV options). |
| **Key assumptions** | %Z 6.5 % (band 6.0–7.5); X/R 7; LV section ceiling 5,000 A; hall block 30.09 MVA with peaking. |
| **Reason selected** | Exact pod-level granularity, 91 % loading on the working set, and the largest rating that fits standard LV switchgear at 415 V. |
| **Risks** | (1) %Z is assumed, not from vendor test reports — it is the only input the impedance result is sensitive to. (2) A2.4 may move the LV plane and invalidate the rating choice. (3) High-ambient derate may consume the standby. |
| **Revisit if** | A2.4 selects 480 V or 800 VDC; vendor %Z lands outside 6.0–7.5 %; the ambient derate exceeds one unit. |

### A2.2-b · Indoor versus outdoor

| | |
|---|---|
| **Decision** | **Outdoor pad-mounted** unit substations and MV switchgear, subject to confirming high-ambient derating. Conditioned enclosure for LV switchgear/controls if the derate requires it. |
| **Alternatives** | Fully indoor (rejected — adds 0.99 MW of cooling on the expensive residual-air path, PUE 1.113 → 1.118, imports a critical-load gap, and carries the 48-inch arc-resistant exhaust clearance into building height). Fully conditioned enclosure (rejected as the base case for the same reasons at smaller scale). |
| **Key assumptions** | 3.29 MW of distribution loss; residual-air cooling at ~3× the liquid path; hot-dry Southwest site at 45 °C design ambient; IEEE C57.12.00 ratings at 30 °C avg / 40 °C max. |
| **Reason selected** | Removes the cooling load, the PUE penalty, the critical-load gap and the ceiling-height constraint at once. It is also standard practice at this scale. |
| **Risks** | The ambient derate is the real one — 45 °C is well above the C57.12.00 rating basis and the derating curve has not been confirmed. Dust and security are secondary but non-zero at a desert site. |
| **Revisit if** | Vendor derating data shows more than one unit of capacity lost; or site selection moves somewhere with a materially different ambient. |

---

## Sources and their strength

**Weak, and it matters.** Transformer %Z, X/R and loss figures are
industry-standard values for the size class, not vendor data. A search returned
only secondary reproductions: the size-class band (2500–5000 kVA → 6.0–7.5 %,
6.5 % typical) comes from a knowledge-base article that explicitly declines to
attribute it to a specific IEEE C57.12 standard, while confirming that **ANSI
C57.12.00 specifies a ±7.5 % tolerance** on nameplate impedance. **No X/R value
was found in any retrievable source** — the 6–8 band is engineering judgement,
and the sensitivity table exists because of that.

The impedance result is **insensitive to X/R and sensitive to %Z**, so the
number worth chasing is %Z, from vendor test reports or budgetary quotations —
the same gap A2.1 hit on cost, and closable the same way.

- [Transformer Impedance Ranges for Short-Circuit Calculations](https://industrialmonitordirect.com/blogs/knowledgebase/transformer-impedance-ranges-for-short-circuit-calculations) — size-class %Z band; ANSI C57.12.00 ±7.5 % tolerance; explicitly not attributed to a specific product standard.
- [IEEE C57.12.24](https://standards.ieee.org/ieee/C57.12.24/2698/) — underground three-phase distribution transformers, 2500 kVA and smaller, 34 500 GrdY/19 920 V and below, LV 480 V and below. Confirms 34.5 kV primary with 480 V secondary is a standardised product class. *Paywalled; pull through ASU's IEEE Xplore before the final package.*
- [IEEE C57.12.26](https://ieeexplore.ieee.org/iel1/4588/12924/00588546.pdf) — pad-mounted compartmental-type, same voltage class.

Cable and MV feeder constants carry through from A2.1 (Southwire SPEC 46702,
NEC 310.60(C)(77)) and are sourced.

---

## Inherited-items status after A2.2

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | Electrical-room heat, indoor vs outdoor | A2.2 | **CLOSED** — outdoor (A2.2-b), pending ambient derate confirmation. Quantified at 0.99 MW / PUE +0.005 if indoors. |
| 2 | Water availability vs dry-only | Site / Track D | OPEN — not A2.2's |
| 3 | Line impedances 18× understated | A2.2 → A2.3 | **A2.2 PART CLOSED** — values produced (×21 on `L_GPU`). A2.3 applies them. |
| 4 | `RECTIFIER_EFF` plane, 415 VAC vs 800 VDC | A2.4 | OPEN — and it will re-open A2.2-a |
| 5 | Power-shelf redundancy topology | A2.4 | OPEN |
| 6 | 25 MW hall as the substation block | A2.2 | **CLOSED** — confirmed; subdivides cleanly at 2 pods per transformer. |
