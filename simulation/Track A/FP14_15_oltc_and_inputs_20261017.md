# FP-14 and FP-15 — OLTC timing sensitivity and the assumed inputs (17 Oct 2026)

Final processes workbench rows FP-14 (OLTC timing) and FP-15 (inputs with no primary
source). Worked while the FP re-sweep runs on the PC; **no code in Current V13 was
changed**. The study script `fp14_oltc.py` re-runs stored cases without writing a store.

## FP-14 — how much rides on the OLTC timing setting

**Question.** FP-1 lets the main-transformer OLTC move at most 3 positions per 60 s
dispatch step (an assumed setting). Before FP-4, an instant OLTC had moved the NuScale
reference configuration's S1 across the PASS line (75.4 vs 74.9). Does the setting
decide any verdict with all four fixes in?

**Run.** Catalogue combos 1 / 28 / 55 (NuScale / BWRX-300 / Natrium) × S1, S2, S6, S7a,
8 halls, architecture A, all four FP fixes on, at 0 / 1 / 3 / unlimited tap moves per
minute. 0 = the tap settled at the start of the scenario and then held (no automatic
control).

| Case | held (0) | 1 / min | 3 / min (published) | unlimited |
|---|---|---|---|---|
| NuScale S1 | 69.1 DEG | 70.9 DEG | 70.9 DEG | 70.9 DEG |
| NuScale S2 | 77.6 PASS | 79.2 PASS | 79.2 PASS | 79.2 PASS |
| NuScale S6 | **74.1 DEG** | 75.8 PASS | 76.0 PASS | 76.0 PASS |
| NuScale S7a | 71.6 DEG | 72.5 DEG | 72.5 DEG | 72.5 DEG |
| BWRX-300 S1 | 36.8 FAIL | 38.6 FAIL | 38.6 FAIL | 38.6 FAIL |
| BWRX-300 S2 | 75.0 PASS | 77.2 PASS | 77.2 PASS | 77.2 PASS |
| BWRX-300 S6 | 70.1 DEG | 72.2 DEG | 72.4 DEG | 72.4 DEG |
| BWRX-300 S7a | 0.0 FAIL | 0.0 FAIL | 0.0 FAIL | 0.0 FAIL |
| Natrium S1 | 69.7 DEG | 71.4 DEG | 71.4 DEG | 71.4 DEG |
| Natrium S2 | 78.2 PASS | 79.6 PASS | 79.6 PASS | 79.6 PASS |
| Natrium S6 | 75.7 PASS | 77.2 PASS | 77.4 PASS | 77.4 PASS |
| Natrium S7a | 39.3 FAIL | 40.4 FAIL | 40.4 FAIL | 40.4 FAIL |

**Finding.**
- **Any OLTC in automatic control gives the same answer**: 1, 3 and unlimited moves per
  minute agree to ≤ 0.2 points, and no verdict changes between them. The tracking speed
  is not a design driver.
- **An OLTC held at its starting tap costs 0.9–2.3 points** in every scenario with a large
  load change, and flips one verdict (NuScale S6, 76.0 PASS → 74.1 DEGRADED).
- The pre-FP-4 sensitivity (75.4 vs 74.9 on NuScale S1) no longer exists: with both
  frequency extremes scored, S1 is 70.9 at every tracking speed.

**Decision it supports (recorded, not taken by Claude):** the requirement is *automatic
voltage control on the OLTC, able to make at least one tap move per minute* — any
standard tap-changer control meets it (the GE KVGC 202 inter-tap delay is user-set,
0–120 s). The transformer-vendor question about timing can be dropped; whether the tap
is in automatic control is the requirement to carry into the A2.3-d specification.

**Exit:** FP-14 closed.

## FP-15 — the assumed inputs, sourced where a public source exists

| Input | Value in the model | What a public source says | Result |
|---|---|---|---|
| OLTC timing | ≤ 3 moves / 60 s | Tap-changer control relays set the inter-tap delay by the user, 0–120 s (GE KVGC 202). | **Setting, not physics.** FP-14 shows it does not matter at ≥ 1 move/min. |
| BWRX-300 house load after a scram | 7 MW, band 5–10 | 316 MWe gross, 300 MWe net (WNA, Darlington SMR 1), so **≈ 16 MW of auxiliary load at full power**. Post-trip load is lower (main feedwater and condensate pumps stop) but no published figure exists. | **Band widened to 5–16 MW** (at-power auxiliary as the upper bound). Still a vendor item for the post-trip figure. |
| Main transformer impedance (15 %Z, vkr 0.5 %) | adopted design, A2.3-d | 15 %Z is the project's own decision. The standard ranges are in IEEE C57.12.10 Table 3 (paywalled). | Design value, not an assumption. vkr 0.5 % (X/R ≈ 30) stays an assumption; it moves resistance only. |
| GSU impedance (8 %Z, 1.3 MVA/MWe) | assumed | No free primary source found. GSUs of this size are commonly specified around 10–14 %Z (manufacturer practice, not cited). | **Carry as a band, 8–14 %Z.** Run at 14 % (below): no change for NuScale or Natrium; **BWRX-300 S1 flips** — see the GSU sensitivity. **Vendor item.** |
| S4 cold-load inrush (+100 MW decaying over 30 s) | assumed | Cold-load pickup is loss of diversity plus inrush (utility literature, e.g. Power Monitors); IT power supplies limit inrush to milliseconds; the 30 s component is cooling restart. No AI-campus figure is published. | Stays an assumption. Vendor item (CDU / chiller restart profile). |
| Reactor availability | vendor projections | None of the three has operated. | Stays an assumption — cannot be sourced until one runs. |

### GSU impedance sensitivity — 8 %Z (published) against 14 %Z (top of the band)

All four FP fixes on; both layers patched in-process (`fp15_gsu.py`), nothing written.

| Case | 8 %Z | 14 %Z | Note |
|---|---|---|---|
| NuScale S1 | 70.9 DEG | 71.0 DEG | |
| NuScale S6 | 76.0 PASS | 76.0 PASS | |
| NuScale S7a | 72.5 DEG | 72.5 DEG | |
| Natrium S1 | 71.4 DEG | 71.5 DEG | |
| Natrium S7a | 40.4 FAIL | 40.4 FAIL | |
| **BWRX-300 S1** | **38.6 FAIL** | **68.6 DEGRADED** | nadir 59.2920 → 59.2984 Hz; UFLS stage 1 operates at 8 % and not at 14 % |

**Finding.** NuScale and Natrium are insensitive to the GSU (≤ 0.1 point). The BWRX-300
catalogue configuration's S1 nadir sits **within 8 mHz of the 59.3 Hz stage-1 pickup**:
a 6 mHz change in the nadir decides whether the relay operates, and with it the 30-point
protection penalty. Any input that moves that nadir by a few mHz (GSU impedance, governor
data, the load model) can flip it. So the GSU impedance is a verdict-relevant vendor item
for BWRX-300 — and, more usefully, **BWRX-300 S1 on the catalogue is a knife-edge result
that should be reported as one**, not as a firm FAIL. (BWRX-300's catalogue ranking does
not move: its S7a scores 0 either way.)

**Exit:** FP-15 stays open for the post-trip BWRX-300 house load, the GSU impedance and
the S4 inrush (vendor items); the OLTC timing and the BWRX-300 at-power auxiliary load
are now sourced.

## Sources

- GE Vernova, *KVGC 202 Voltage Regulating Relay*, brochure (inter-tap delay 0–120 s, definite/inverse initial delay): https://www.gevernova.com/grid-solutions/products/brochures/KVGC_202-Brochure-EN-2020_07-Grid-GA-1703.pdf
- World Nuclear Association, Darlington SMR 1 (BWRX-300): 316 MWe gross, 300 MWe net, 870 MWt: https://world-nuclear.org/nuclear-reactor-database/details/Darlington-SMR-1
- GE Vernova, *BWRX-300 General Description* (005N9751): ~316 MWe gross, ramp limits: https://www.gevernova.com/content/dam/gevernova-nuclear/global/en_us/documents/carbon-free-power/005N9751-BWRX-300-General-Description.pdf
- EasyPower reference — transformer impedance defaults from IEEE C57.12.10-2017 Table 3: https://help.easypower.com/ezp/25.0/Content/13_Database_Technical_Ref/Two_Winding_Transformer/Impedance_Tab.htm
- Power Monitors, *Cold Load Pickup* white paper: https://powermonitors.com/whitepapers/cold-load-pickup/
