# A1.6 — PUE / WUE Verification of the Load Model

**Track A · Deliverable A1, task A1.6**
**Date:** 2026-09-03 · **Status:** complete — **7/9 checks pass, 2 flagged, both A2 scope**
**Model:** `Track A/pue_wue_check.py` (imports `cooling_ratio_model`, so it moves if A1.3 moves)

---

## 1. Objective

This is a **check, not a derivation**. One question: taken as a whole, does the
A1.1–A1.5 load model produce a facility that looks like a real liquid-cooled AI
data center? If PUE lands outside the published direct-to-chip band, something
upstream is wrong and has to be found before the W5 freeze.

It also closes the **WUE** open item flagged in A1.3.

---

## 2. Facility breakdown

| | Design day | Annual avg |
|---|---:|---:|
| IT at rack PDU (T1) | 199.9 | 199.9 |
| Network + storage (T3) | 16.5 | 16.5 |
| Cooling (T2) | 21.0 | 13.4 |
| BOP (T4) | 0.3 | 0.3 |
| Distribution losses (T5) | 3.6 | 3.5 |
| **Facility total** | **240.8** | **233.6** |
| IT total (ISO 30134-2) | 216.4 | 216.4 |
| cooling ratio used | 0.0950 | 0.0620 |

*Note:* this uses the **raw derived** cooling ratio 0.0950, where A1.5 used the
rounded constant 0.10. That accounts for the 1.1 MW difference against A1.5's
241.9 MW. The rounded value stays as the patched constant — the rounding is
conservative and well inside the 0.055–0.188 band.

The annual case assumes the chiller duty share falls from 0.30 at design to
**0.05 annual average** — NVIDIA reports chillers needed "a few days a year" in
warm climates with 45 °C supply. Pending the bin-hours analysis.

---

## 3. PUE

| | |
|---|---:|
| **Design-day PUE** | **1.113** |
| **Annualised PUE** | **1.079** |
| Partial PUE, cooling only | 0.095 design / 0.062 annual |

---

## 4. The nine checks

### PASS — PUE inside the published direct-to-chip band
Annualised **1.079** against a published band of 1.05–1.15 (LLNL El Capitan
1.08, Microsoft Azure HBv4 1.11, DOE "better" benchmark 1.1).

### PASS — Cooling partial PUE plausible against ASHRAE
**0.062** annual. ASHRAE cites SuperMUC-NG below 0.07 using warm water with
absorption chillers; this design keeps a trim chiller, so landing just above the
best published case is the expected result rather than a suspicious one.

### PASS — IT denominator follows ISO 30134-2
IT = compute + network + storage = **216.4 MW**. Using the GPU/rack tier alone
would report **1.205**, which is the common misstatement — and is what makes a
good liquid-cooled design read as mediocre.

### PASS — Facility fits the nameplate with margin
**240.8 MW against 250 MW, 3.7% margin.** Design-day is the binding case for the
electrical system; the annual figure is not.

### PASS — The corrected model separates cleanly from the old one
Old constants gave PUE **1.356** on a 312.2 MW facility. That is an *air-cooled*
PUE sitting in a liquid-cooled design — the same conclusion A1.3 reached from
the cooling side, arrived at independently from the facility side.

### PASS — Electrical input reconciles with heat rejected
All 240.8 MW of input becomes heat, and the A1.3 cooling model was built to
reject IT + network + its own parasitics. No missing sink.

### FLAG — Electrical-room heat is not counted
**3.6 MW of transformer and feeder loss is rejected wherever that equipment
sits.** If the unit substations are indoors, that is 3.6 MW of cooling load the
model does not carry — about **17% of the cooling tier**. Outdoor pad-mounted
substations reject it to ambient for free.

**This is an A2.2 decision with a real thermal consequence**, and it is exactly
the kind of second-order effect the project instructions ask for: a distribution
architecture choice showing up as a cooling load.

### PASS — WUE beats published evaporative benchmarks
**0.240 L/kWh** against Equinix's 2023 portfolio figure of 1.07 and 1.63 for
their evaporative-cooled sites; evaporative designs reach 2.5. Air-cooled is 0.

### FLAG — Water demand is not a siting non-issue
**313 acre-feet per year** in a hot-dry basin is a permitting item, not a
rounding error. At 0.44 M gal/MW/yr this is ~6× better than the 2.6 M gal/MW/yr
NVIDIA quotes for conventional designs — **but it is not zero**, and "6× better
than conventional" is not an argument that wins a water right.

---

## 5. WUE — closing the A1.3 open item

Water is evaporated only while the adiabatic pre-cooler runs, and the mass
evaporated is what it takes to cool the *entering air* toward wet bulb — not to
reject the whole heat load, which is what a cooling tower does. That distinction
is the reason this design is an order of magnitude below tower-cooled practice.

```
ṁ_air   = Q / (cp · ΔT_coil)
ṁ_water = ṁ_air · cp · ΔT_adiabatic / h_fg
```

| | |
|---|---:|
| Adiabatic operating hours | 1,314 h/yr (15%) |
| Annual water consumption | 386,513 m³ |
| | 102.1 M gal |
| | **313 acre-feet** |
| **WUE** | **0.240 L/kWh** |

---

## 6. The water-versus-power trade — for Track D

Going fully dry removes the water entirely, but the dry coolers can no longer
hold 45 °C supply on the hottest hours, so chiller duty must rise to ~0.55.

| | Adiabatic | Dry-only |
|---|---:|---:|
| Cooling ratio | 0.0950 | 0.1281 |
| Facility | 240.8 MW | 248.1 MW |
| Design PUE | 1.113 | 1.146 |
| Annual energy | — | **+54,030 MWh/yr** |
| Water | 386,513 m³/yr | 0 |

**Implied cost of avoided water at $50/MWh: $6.99/m³.**

Industrial water in the Southwest is typically well under $2/m³, so **adiabatic
is the cheaper answer on price.** It is only the wrong answer if water cannot be
bought at any price — which in a hot-dry basin is a genuine possibility.

**This is therefore a site-selection question, not a cooling question**, and it
should be stated that way in the final package. The design carries a 7.3 MW
option to eliminate water entirely; whether to exercise it is decided by the
basin, not by the thermal engineer.

---

## 7. A category warning worth putting in the report

**PUE is an annual energy ratio. The microgrid is sized by instantaneous power
at the worst moment.**

The annualised 1.079 is the right number for a sustainability section and the
*wrong* number for generator, BESS or feeder sizing. Use the design-day 1.113
and the A1.5 tier table for anything electrical.

This matters because PUE is the number everyone reaches for, and using it as a
sizing shortcut would understate the facility by ~7 MW and — worse — would carry
no information at all about the fast/slow split, which is what actually governs
frequency behaviour.

---

## 8. Result

**7 of 9 checks pass. Both flags are A2 scope, neither is a load-model defect.**

The load model is internally consistent and lands where a real liquid-cooled AI
data center lands, by two independent routes: the cooling derivation (A1.3) and
the facility-level PUE (here). **No upstream defect found. A1 is verified.**

---

## 9. Open items this adds

1. **Electrical-room heat (3.6 MW)** — indoor vs outdoor unit substations →
   **A2.2**, with a cooling-load consequence.
2. **Bin-hours analysis** — replaces both the 0.30 design and 0.05 annual
   chiller duty assumptions, and the 15% adiabatic-hours assumption. One
   analysis closes three assumptions; it is now clearly worth the ~3 h.
3. **Water right / basin availability** — a site-selection input, and the
   binding constraint on the adiabatic decision → Track D and site selection.

---

## Sources

- Equinix, *What Is Water Usage Effectiveness (WUE) in Data Centers?* — WUE in m³/MWh; air cooling 0, evaporative up to 2.5; Equinix 2023 portfolio 1.07, evaporative-cooled sites 1.63.
- NVIDIA, *Hotter Than a Hot Tub: The 45 °C Breakthrough* — conventional designs ~2.6 M gal/MW/yr; dry-cooler closed loops approaching zero water; chillers needed "a few days a year" in warm climates.
- ASHRAE, *Emergence and Expansion of Liquid Cooling in Mainstream Data Centers* — liquid-cooled PUE below 1.1; SuperMUC-NG partial cooling PUE below 0.07.
- U.S. DOE, *Best Practices Guide for Energy-Efficient Data Center Design* — PUE benchmarks 1.6 standard / 1.4 good / 1.1 better.
- Introl, *Direct-to-Chip Cooling: PUE Below 1.2* — DTC PUE 1.05–1.15; El Capitan 1.08; Azure HBv4 1.11.
- ISO/IEC 30134-2 — PUE definition and the IT-equipment energy boundary.
