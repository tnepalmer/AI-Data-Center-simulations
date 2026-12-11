# A8: Harmonic study of the campus (7 Oct 2026)

**Closes A8, A8-a and A8-b** (open questions layer 8, power quality). Scoped 28 Sep in `A8_power_quality_scoping.md`, run here.

- **Model:** `Track A/a8_harmonics.py`, plain Python on project data: A2.2 unit substation, A2.3 Zbus, A1 rack and campus. No new tool.
- **Outputs:** `a8_results.json`, `a8_scan.png`.
- **Nothing published moves:** no score, ranking or sweep.
- **Input tags:** `SRC` sourced, `DER` derived, `ASM` assumption.

## 1 · What was assumed, and what dominates

| Input | Value | Tag |
|---|---|---|
| Rack front ends | 11,264 three-phase active-PFC shelves on a 3-wire 480 V delta plane, 128 per 3000 kVA unit substation | SRC A2.7, DER |
| Shelf iTHD at full load | **6 % typical, 14.2 % bound.** The bound is implied by the published PF > 0.99; the vendor publishes no THD | ASM / DER |
| Spectrum shape | 6k ± 1 orders, roughly 1/h decay; no triplens (3-wire delta) and no evens | ASM |
| Summation of many units | **coherent (α = 1, worst case)** vs **IEC/TR 61000-3-6 indicative** (α = 1.4 for h 5–10, α = 2 above) | ASM, the dominant one |
| Unit substation | 6.5 %Z, X/R 7; 480 V I_sc 55.5 kA | SRC A2.2, A2.3 |
| MV bus 4 | Z_kk 0.218 pu on 500 MVA (38.4 kA); islanded 30.5 kA | SRC A2.3 |
| Source split at bus 4 | utility **1.0 pu** (500 MVA, swept to 2 and 5 GVA); SMR via GSU **0.40 pu**; grid-forming inverter fleet **0.92 pu** (the remainder Zbus implies) | ASM / DER |
| PCC | the utility tie, carried at **138 kV and at 230 kV** (A2.1 and A2.3 use different values; both are reported). I_L = the full campus import while the reactor is out (D-5 import-only) | DER |
| Shelf EMI / DC-link capacitance | 2–10 µF equivalent per shelf | ASM: one vendor question removes it |
| Low-load iTHD | 2–4× the full-load value at ~16 % shelf load | ASM |

**The verdict rests on one number nobody publishes: how coherently 11,264 identical front ends add.**
- With IEC diversity, everything passes by a wide margin.
- With coherent addition, almost nothing passes.

Both ends are reported below. The design response (§5) does not depend on which end is true.

## 2 · IEEE 519-2022 compliance

**IEEE 519 binds at the PCC, the utility tie, and nowhere else.**
- The 480 V secondaries and MV bus 4 are internal. Their numbers are equipment-compatibility checks, against IEC 61000-2-4 class 2 / IEC 61000-2-12 compatibility levels (8 % THD_V).
- At the PCC, the customer's obligation is the **current** limit (Tables 2–4). Voltage distortion there is the utility's to manage.

### 2.1 Internal buses (coherent / IEC)

| Bus | iTHD | Current distortion | V_THD | Read |
|---|---|---|---|---|
| 480 V secondary | 6 % | 6.0 % / 1.3 % | **3.2 % / 0.5 %** | fine (8 % compatibility) |
| 480 V secondary | 14.2 % | 14.2 % / 3.1 % | **7.5 % / 1.2 %** | at the edge when coherent |
| MV bus 4, grid-parallel | 6 % | | **5.1 % / 0.2 %** | fine |
| MV bus 4, grid-parallel | 14.2 % | | **12.2 % / 0.5 %** | too high when coherent |
| MV bus 4, islanded | 6 % / 14.2 % | | **6.5 % / 15.3 %** (coherent) | the islanded bus is softer |

### 2.2 The PCC: current limits, which are the obligation

The share of campus harmonic current that reaches the utility is a current divider between three paths:
- the utility;
- the SMR, through its GSU;
- the inverter fleet.

The divider is set by the source impedances:
- **22 % of the campus harmonic current with the reactor online** and a 500 MVA utility;
- **48 % with the reactor out**;
- **53–90 % against a 2–5 GVA utility**. A stronger grid takes more of it.

I_sc/I_L is about 2–20 in every case, so every case falls in the strictest bracket.

| Case | Coherent, 6 % | Coherent, 14.2 % | IEC, either |
|---|---|---|---|
| 138 kV, 500 MVA, reactor online | TDD 1.1 % (limit 2.5): **pass** | 2.7 %: **fail** | **pass** (≤ 0.2 %) |
| 138 kV, 500 MVA, reactor out | 2.5 %: on the line; h11 at 0.92× its limit | **fail** | pass |
| 138 kV, 2–5 GVA utility | 2.7–4.6 %: **fail** | **fail** | pass |
| 230 kV (TDD limit 1.5 %) | **fail** except the weakest-grid, reactor-online case | **fail** | pass (≤ 0.7 %) |

**Read:** under coherent addition the campus **fails IEEE 519 at the PCC for any realistic grid strength.** It is set by h11 and h13, not h5 and h7.

**IEEE 519 limits by voltage class:**
- Table 2 (≤ 69 kV) is sourced.
- Table 3 (69–161 kV) is Table 2 halved.
- Table 4 (> 161 kV) was entered as recalled.
- ~~**Verify Tables 3 and 4 against the standard before quoting.**~~ **Verified 7 Oct:** every value the model uses matches published reproductions (`sourced`, secondary). The IEEE standard itself was not accessed.
  - Table 2 and the voltage table: the 2022 edition, reproduced by Comsys/powerquality.blog.
  - Tables 3 and 4: the 2014 edition, reproduced by Elspec. Table 3 is Table 2 halved exactly. Table 4's rows break at Isc/IL 25 and 50, as coded.
  - **Two footnotes now apply:**
    - **(c) Power-generation facilities are held to the strictest row regardless of Isc/IL.** A campus with a reactor behind the PCC is arguably one. The study already evaluates the PCC on the strictest row, so no result moves.
    - **(a) In 2022, even harmonics h ≤ 6 are limited to 50 % of the values shown** (25 % in the 2014 reproduction). Even harmonics are absent from the modelled spectrum (a symmetrical 6-pulse-equivalent front end), so nothing moves. A DC offset is not permitted; the active-PFC shelves are full-wave.

### 2.3 The free mitigation: phase-shift the unit substations

**Wind half the 3000 kVA unit substations Dyn1 and half Dyn11.**
- The two 480 V groups are then 30° apart.
- Seen from MV, the 5th, 7th, 17th and 19th cancel (quasi-12-pulse; 15 % residual assumed for imbalance).
- **The cost is a nameplate choice at procurement.**

| Coherent, 6 % iTHD | Without | With |
|---|---|---|
| MV bus 4 V_THD | 5.1 % | **3.6 %** |
| PCC 138 kV TDD, reactor online, 500 MVA | 1.1 % | **0.6 %** |
| PCC 138 kV TDD, 5 GVA, reactor out | 4.6 % | **2.3 %** (but h11 still at 1.7× its limit) |

**Phase-shifting halves TDD but leaves h11 and h13.** Those need either diversity or a filter.

## 3 · A8-a: the 480 V resonance (`a8_scan.png`)

Unit-substation leakage (13 µH) in parallel with the rack capacitance (256–1,280 µF per substation) resonates at **1.23–2.75 kHz, the 20th to 46th harmonic**. This confirms the scoping estimate.

**What the resonance does depends on damping:**

| Load state | Amplification at resonance | Read |
|---|---|---|
| Full load, shelves emulating a resistor | **≤ 1.1×** | over-damped, benign |
| Checkpoint, ~16 % shelf load | **1.5–3.0×**; at 10 µF/shelf the 17th–23rd are amplified 2.2–3.0× | the damping goes away with the load |
| No load damping (above the PFC current-loop bandwidth) | **32–47×** | a bound, not a prediction |

V_THD at the 480 V bus, using the scanned impedance:
- 2.8–3.2 % at full load;
- **3.1–4.7 % at the checkpoint, 4.7–7.6 % undamped.** That is below the 8 % compatibility level, but the margin is gone in the undamped 10 µF case.

**Finding:** the resonance is benign exactly when the campus is busy, and becomes live at the checkpoint, when the shelves unload.

## 4 · A8-b: the checkpoint is the worst harmonic condition

During the ride-through:
- IT drops to 58.7 MW, 29 % of full load;
- shelf iTHD rises 2–4×, so absolute harmonic amps stay at **0.6–1.2× normal**;
- for BWRX-300 the **grid-forming inverter is the only source** (0.18–0.36 pu on the 500 MVA base, against 0.218 normally).

| Coherent | MV bus 4 V_THD | With phase-shifting |
|---|---|---|
| Normal operation, 6 % | 5.1 % | 3.6 % |
| Checkpoint, 6 % × 2, X_gfm 0.10 | 2.5 % | 1.8 % |
| Checkpoint, 6 % × 4, X_gfm 0.20 | **10.1 %** | 7.1 % |
| Checkpoint, 14.2 % × 4, X_gfm 0.20 | **23.8 %** | 16.7 % |

**The inverter's own harmonic impedance decides it.** A grid-forming inverter can be specified with a **low virtual harmonic impedance (active harmonic damping)**. It is the largest converter on the campus and it is already at MV, so this is a controls requirement, not new hardware.

The scoping also flagged the 61.69 Hz frequency excursion that coincides with the checkpoint. It does not change these magnitudes.

## 5 · Equipment: no K-rated transformer; a small derating

IEEE C57.110 with a 15 % eddy-loss fraction (ASM):

| iTHD | F_HL / K | Campus eddy-loss penalty (96 units) | Unit-sub derating |
|---|---|---|---|
| 6 % | 1.29 | **+68 kW** | 0.98 |
| 14.2 % | 2.58 | **+377 kW** (PUE +0.0015) | **0.91** |

**Standard K-1 units are adequate.** At the bound, the 9 % derating lands on T6, which already alarms at E = 1.0 in islanded S7a.
- **This adds to Track D's T6 loss-of-life term.** It is still OPEX, not CAPEX.

## 6 · The verdict, and what goes into the design

**A8 closes as a specification, not as "compliant".** The published data cannot place the campus on either side of IEEE 519. The design therefore carries the four measures below, which together make the outcome robust at either end.

1. **Procurement clause on the rack power shelf:**
   - **iTHD ≤ 5 % at ≥ 25 % load**;
   - the vendor declares the EMI/DC-link capacitance per shelf.

   This one RFI collapses both dominant uncertainties.
2. **Unit substations split Dyn1 / Dyn11.** Free; halves TDD at the PCC.
3. **Grid-forming inverter specification:**
   - active harmonic damping (virtual harmonic impedance), which bounds the checkpoint case (A8-b);
   - damping of the 480 V resonance band.
4. **Reserve, don't buy, an MV filter position:**
   - **6 MVA of active filtering at 6 % iTHD** (11th/13th, coherent case), **15 MVA at 14.2 %**; **13–31 MVA** to cover every order;
   - about **$1–4 M** at $100–200/kVA (ASM);
   - built only if commissioning measurements on hall 1 show coherent addition.

**Measure on hall 1 at commissioning:**
- the summation exponent;
- iTHD against load;
- the 480 V scan.

**Portfolio Deliverable:** a harmonic study of a 250 MW load. It has a stated spectrum assumption, a driving-point impedance scan, the internal-vs-PCC distinction, a current-divider PCC case, a C57.110 derating, and a design response that does not depend on the parameter nobody publishes.

## 7 · What is still unsourced

| Item | Status |
|---|---|
| Shelf iTHD vs load and capacitance | **vendor RFI** (Flex / Delta) |
| Summation exponent for identical active-PFC fleets | **commissioning measurement** |
| PCC voltage | 138 vs 230 kV inconsistency between A2.1 and A2.3. **Recorded; both cases carried** |
| IEEE 519 Tables 3 and 4 | **verified 7 Oct** against published reproductions (2022 Table 2 and voltage table; 2014 Tables 3 and 4). The primary standard was not accessed |
| Utility short-circuit level | the A2.1 swept assumption (500 MVA). 2 and 5 GVA are carried |

Traceability item from the scoping: the A1 / A3.1 GPU count. **A1's 101,376 (1,408 racks × 72) is the figure of record.** A3.1's 101,358 differs by 18 and should be corrected to it in A3.1. Nothing downstream uses A3.1's figure.


**Sources added 7 Oct (table verification):** [Comsys / powerquality.blog: IEEE 519-2022](https://powerquality.blog/2023/06/01/power-quality-ieee-519-2022/) · [Elspec: Understanding IEEE 519-2014](https://www.elspec-ltd.com/ieee-519-2014-standard-for-harmonics/)
