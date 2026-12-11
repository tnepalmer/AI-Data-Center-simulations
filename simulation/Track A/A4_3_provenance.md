# A4.1 / A4.2 / A4.3 — Scenario Parameter Sourcing and Provenance

**Track A · Deliverable A4** · **Date:** 2026-09-03
**Implements:** `Current V12/smr_bess_sim_v10.py` constants block + all seven scenario builders
**Depends on:** `A4_0c_disturbance_path.md` (the mechanism these numbers feed)

Every number the transient scenarios use is listed here with its class. The
classes are the ones the project brief asks for, and they are used strictly:

| Class | Meaning |
|---|---|
| **[SOURCED]** | Stated directly in a named primary source, at a stated location in it |
| **[DERIVED]** | Computed by us from one or more [SOURCED] values, or from A1 |
| **[ASSUMPTION]** | Our engineering judgement. **A search was run and no source exists** |
| **[SIM INPUT]** | Appears in a published paper, but as that paper's *model input*, not a measurement |

The distinction between [SOURCED] and [SIM INPUT] is the most important one in
this document, and it cost the project a citation — see §1.

---

## 1 · A correction to A1: the "0.5–1.5 Hz published band" is not a measurement

This project has been citing *"the published 0.5–1.5 Hz AI collective
oscillation band"* since A1. The range is real and the citation is traceable,
but **it is a sampled simulation input, not measured data.**

> Ko & Zhu, *Wide-Area Power System Oscillations from Large-Scale AI Workloads*,
> arXiv:2508.16457, **Table I** — training f₀ ∈ [0.5, 1.5] Hz, fine-tuning
> f₁ ∈ [0.3, 0.7] Hz, phase power differential μ_Δ = 0.3, as **sampled input
> parameters** to a WECC 179-bus / NPCC 140-bus simulation. The authors state:
> *"real measurement data for next-generation datacenters are not yet publicly
> available."*

The **measured** band is:

> Choukse et al. (Microsoft + OpenAI + NVIDIA, ~50 authors), *Power
> Stabilization for AI Training Datacenters*, arXiv:2508.14318, 20 Aug 2025,
> **§III-A and Fig. 3** — FFT energy concentrated in **0.2–3 Hz**, from
> **DGX-H100 at-scale training traces**. Utility band of concern **0.1–20 Hz**.

**Action:** every A1 and A4 document, the report and the map must stop calling
0.5–1.5 Hz "published" or "measured". Where the band matters, cite 0.2–3 Hz to
Choukse et al.; where Ko & Zhu's figures are used, mark them [SIM INPUT].

This does not weaken the project's bandwidth conclusion — it strengthens it. The
measured band is *wider* at the low end (0.2 Hz vs 0.5 Hz), and the project's own
sweep found deviation **rising** as oscillation frequency falls (410 / 182 /
126 mHz at 0.5 / 1.0 / 1.5 Hz for equal amplitude). The damaging corner is
therefore worse than A1 assumed, not better.

A second casualty: the project's reference **"Chen et al."** on AI data centre
power quality **could not be identified** by a systematic search. It should be
dropped or re-derived rather than carried.

---

## 2 · The provenance table

Campus reference quantity throughout: **`CAMPUS_IT_NAMEPLATE_MW = 199.9`**
(A1.2: 8 halls × 176 racks × 142 kW). The ASPLOS fractions below are expressed
against *provisioned capacity*, which is what this figure is.

| # | Parameter | Value | Class | Source and location |
|---|---|---:|---|---|
| 1 | `AI_TRAIN_SWING_FRAC_2S` | 0.375 | **[SOURCED]** | Patel et al. (Microsoft Azure), *Characterizing Power Management Opportunities for LLMs in the Cloud*, **ASPLOS '24**, **Table 4** — training power changes by up to **37.5 % of provisioned capacity within 2 s** |
| 2 | `AI_INFER_SWING_FRAC_2S` | 0.09 | **[SOURCED]** | Same, **Table 4** — same metric for inference. ~4× smoother |
| 3 | `AI_GPU_IDLE_FRAC` | 0.20 | **[SOURCED]** | Same, **§4.1 Insight 2** — power falls "all the way to 20 %, which corresponds to the idle power of the GPUs" |
| 4 | `AI_TRAIN_PEAK_UTIL` | 0.97 | **[SOURCED]** | Same, **Table 4** — training peak power utilisation |
| 5 | `AI_OSC_BAND_HZ` | (0.2, 3.0) | **[SOURCED]** | Choukse et al., arXiv:2508.14318, **§III-A / Fig. 3** — measured FFT band, DGX-H100 |
| 6 | `AI_OSC_WORST_HZ` | 0.2 | **[DERIVED]** | Low end of #5, selected because the project's own sweep measured deviation rising as frequency falls |
| 7 | `AI_OSC_AMP_FRAC` | 0.30 | **[SIM INPUT]** | Ko & Zhu, arXiv:2508.16457, **Table I**, μ_Δ. Bounding case is ~0.80 (Choukse §II-C: compute phase "close to the TDP", communication phase "close to the idle power") |
| 8 | `DTC_TIME_TO_THROTTLE_S` | 19.0 | **[DERIVED]** | Project cold-plate calc: 0.5 kg Cu + 0.1 kg coolant = 585 J/K; 1400 W ÷ 585 J/K = 2.39 K/s; 45 → 90 °C = 45 K → **18.8 s** |
| 8b | — upper bound | 30 s | **[SOURCED]** | **ASHRAE 1972-TRP** RFP (TC 9.9) — "time-to-throttle … upon loss of liquid flow **on the order of 30 seconds at 100 % CPU utilisation**". *CPU-class parts ≤160 W;* the RFP exists because ASHRAE concedes the number must be redone for 1000 W+ chips, where it will be shorter. 19 < 30 ✓ |
| 8c | — air-cooled comparison | 5–10 min | [SOURCED] | Same RFP |
| 9 | `N_HALLS`, `HALL_GPU_NAMEPLATE_MW` | 8, 24.99 MW | [DERIVED] | `A1_LOAD_MODEL.md` Rev 1.0 |
| 10 | S4 cold-load inrush | +100 MW, τ = 30 s | **[ASSUMPTION]** | **NO SOURCE EXISTS** — see §4 |
| 11 | S6 job-drain magnitude | 77 points of provisioned | **[DERIVED]** | #4 minus #3 (97 % → 20 %) |
| 12 | S6 job-drain rate | ≤ 18.75 %/s | **[SOURCED]** | #1 restated as a rate |

### Per-scenario events as built

| | Event | Magnitude | Shape | Class |
|---|---|---:|---|---|
| **S1** | job launch | +75.0 MW | 2 s ramp (#1 × 199.9) | [SOURCED] |
| | collective oscillation | ±22.5 MW @ 0.2 Hz | sinusoid, 8 cycles (#7 × #1 × 199.9) | [SIM INPUT] amp / [SOURCED] freq |
| **S3** | CDU trip | −1.75 MW | step at t=10 | [DERIVED] |
| | hall throttle to idle | −12.5 MW | 5 s ramp at t = 10 + **19** | [DERIVED], bounded [SOURCED] |
| **S4** | cold-load inrush | +100 MW, −86 over 30 s | step + decay ramp | **[ASSUMPTION]** |
| **S5** | serving-fleet oscillation | ±9.0 MW @ 0.25 Hz | sinusoid, half-period = 2 s so peak-to-peak *is* #2 | [SOURCED] |
| **S6** | job drain | −153.9 MW over **4.1 s** | 20-step ramp (#11 at rate #12) | [DERIVED] from [SOURCED] |
| **S2**, **S7** | island / SCRAM | unchanged | existing `s2` / `s7` branches | — |

---

## 3 · Effect of the sourcing on the results

Same machine, natrium, islanded, protection in the loop. "A4.0c" is the
assumption-based parameterisation; "A4.2" is this one.

| | Scenario | A4.0b (inert) | A4.0c (assumed) | **A4.2 (sourced)** | Nadir | f max |
|---|---|---:|---:|---:|---:|---:|
| S1 | training surge | 7.9 | 443.5 | **484.0** | 59.5160 | 60.087 |
| S2 | islanding | 300.3 | 297.4 | 297.4 | 59.7320 | 60.297 |
| S3 | cooling failure | 7.0 | 217.2 | **116.5** | 59.9960 | 60.117 |
| S4 | black start | 7.0 | 898.0 | 898.0 | 59.1020 | 60.003 |
| S5 | inference marathon | 6.9 | 51.6 | **134.9** | 59.8679 | 60.135 |
| S6 | train → inference | 7.2 | 1038.9 | **1347.7** | 59.9950 | **61.348** |
| S7 | SCRAM + reconnect | 751.5 | 673.6 | 673.6 | 59.3264 | 60.076 |

Three moved materially, and each move is a case of the sourced number being
*more informative* than the guess — in both directions:

- **S3 fell, 217 → 117 mHz.** Two honest corrections, both making the event
  milder. Detect-to-throttle went from an assumed 3 s to a calculated 19 s; and
  the racks **throttle to the 20 % idle floor rather than tripping to zero** —
  thermal protection clocks a GPU down, it does not open a breaker. The
  assumption had been flattering the scenario's severity.
- **S5 rose, 52 → 135 mHz.** The assumed ±12 MW was too small; ASPLOS's
  measured 9 %-in-2 s is ±9.0 MW at a 4 s period, which delivers more energy
  into the plant's response band. S5 is no longer a borderline-inert case.
- **S6 rose, 1039 → 1348 mHz.** The scenario's own 60 s ramp was slower than the
  fastest published rate. At 18.75 %/s the drain takes **4.1 s, not 60 s**, and
  the excursion reaches **61.348 Hz**.

---

## 4 · Three genuine gaps in the public literature

A systematic search found **no primary source** for these. That is a result, not
a search failure, and each is a candidate original contribution.

**(a) Checkpoint / job-drain magnitude *and* duration together.** Llama 3
(arXiv:2407.21783, **§3.3.4**) names checkpointing and job start/shutdown as
causes of *"instant fluctuations of power consumption across the data center on
the order of tens of megawatts, stretching the limits of the power grid"* — the
canonical citation, and **entirely qualitative**. Choukse et al. treat
checkpointing only as network/IO overhead. ASPLOS'24 does not cover it. Our S6
event is a **composition of two ASPLOS measurements**, and is labelled as such.

**(b) Data-centre-specific cold-load pickup.** No IEEE paper, no Uptime
Institute publication, no utility practice document. The canonical CLPU
reference — IEEE PES PSRC Working Group D1, *Cold Load Pickup Issues*, report
075 (4.8× initial decaying to 2.2× at 15 min; 3.4–6.7× measured on real feeders)
— is **the wrong load class and must not be presented as a data-centre number.**
Feeder CLPU is dominated by loss of *thermostatic* diversity, which a data
centre does not have. A data centre's restoration inrush is transformer
magnetising inrush + UPS battery recharge + chiller and pump motor starting: a
different composition with a much shorter tail. S4's +100 MW / τ = 30 s is
therefore **[ASSUMPTION]**, and closing it means deriving it from the A1
equipment list.

**(c) GB200/GB300-class time-to-throttle.** No public NVIDIA figure; no CDU
vendor (Vertiv, Boyd, CoolIT, Motivair) published loss-of-flow ride-through
spec. ASHRAE's own 30 s number is CPU-class. Our 19 s is calculated, and the
calculation is the citable object.

Also worth recording: **MLPerf Inference is not a source for power
*variability***. It reports energy-per-inference and system efficiency, not
time-series variability. Do not cite it for that.

---

## 5 · The regulatory finding — and a compliance problem in our own model

This was outside A4's brief and is the most consequential thing the sourcing
turned up.

### ERCOT has already codified numeric ride-through for loads like ours

**NOGRR 282 / NPRR 1308, "Large Electronic Load Ride-Through Requirements"**
(presented to SPWG 24 Feb 2026). Applies to a **Large Electronic Load**: one or
more facilities at a single site, **aggregate peak demand ≥ 75 MW**, **≥50 %
power-electronic-based load.** A 250 MW AI campus is squarely inside this.

| Frequency | Required | | Voltage (pu) | Required |
|---|---|---|---|---|
| > 61.8 Hz | may trip | | > 1.20 | may trip |
| 61.2 – 61.8 | 299 s | | 1.10 – 1.20 | 2.0 s |
| **58.8 – 61.2** | **continuous** | | **0.90 – 1.10** | **continuous** |
| 57.0 – 58.8 | 299 s | | 0.80 – 0.90 | 2.0 s |
| < 57.0 | may trip | | 0.50 – 0.80 | **0.5 s** |
| | | | 0.20 – 0.50 | 0.25 s |
| | | | < 0.20 | 0.15 s |

Also: must keep consuming during frequency deviations requiring ride-through;
must not exceed 125 % of maximum normal current during the disturbance; must
return to **≥90 % of pre-disturbance consumption within 2 s** of voltage
recovering above 0.90 pu. Initial compliance **14 Nov 2025**; enhanced
requirements **1 Jan 2028**.

### ⚠ Our GPU undervoltage element would not comply

The model carries **`UV_TRIP_V_PU = 0.70`** — the GPU load trips below 0.70 pu.
ERCOT requires an LEL to **ride through 0.50–0.80 pu for 0.5 s**. An
instantaneous trip at 0.70 pu sits inside the mandatory ride-through zone.

This is a **new A2 item** and it inverts the element's design intent: the 0.70 pu
trip was modelled as *protection*, and under the emerging rules it is
*non-compliance*. Resolving it means either a time delay that clears the 0.5 s
requirement, or an argument that a behind-the-meter load behind an islanded
microgrid is outside the LEL definition — which needs checking, not assuming.

### Why this is being written now rather than after the standard lands

**FERC Docket RD26-7-000, order issued 16 July 2026**, directs NERC to develop
**mandatory** reliability standards for data centre and other computational
loads. NERC Phase I standards filing is due **31 Dec 2026**; Phase II work plan
**1 Mar 2027**. *(Retrieved via secondary coverage — POWER Magazine. **Pull the
order from FERC eLibrary before citing it formally.**)*

The triggering event is worth the report's space on its own:

> **NERC Event Analysis, *Incident Review — Considering Simultaneous
> Voltage-Sensitive Load Reductions*, 8 January 2025.** On 10 July 2024 a 230 kV
> fault in the Eastern Interconnection triggered six successive faults;
> **~1,500 MW of voltage-sensitive load was lost** and was "not anticipated by
> the BES operators" — refined to *"approximately 1,260 MW of load dropped off
> the electric grid and did not return for hours."* Fault voltages **0.25–0.40
> pu**; frequency rose to **60.047 Hz**.

That is precisely the failure mode a behind-the-meter AI campus must not
present: transferring to UPS on a shallow, correctly-cleared transmission fault,
and appearing to the grid as instantaneous load rejection. It is also the direct
real-world justification for this project's whole ride-through emphasis, and it
should be cited in the report's introduction.

**NERC Large Loads Working Group**, *Assessment of Gaps in Existing Practices,
Requirements, and Reliability Standards for Emerging Large Loads*, March 2026 —
identifies ride-through as a critical gap and references the ITIC curve, IEEE
1668 and IEEE 2800; proposes no new numeric thresholds. It is a gap inventory,
not a standard.

---

## 6 · One decision NOT taken, deliberately

The A4 task list carried *"`LOAD_S7.gpu_mw` must go 160 → 211.4"*. **Not done,
and it should not be done as a blind edit.**

`LOAD_S7` = 160 MW GPU is *correct for the S7 scenario as written* — it matches
the scenario's own dispatch array. `LOAD_S7_DESIGN_INTENT` = 211.4 MW is the
separate full-campus island case A1.8 added. Changing `LOAD_S7` alone would
desynchronise it from the S7 array and reintroduce exactly the frozen-copy
defect the `load_model_sync` guard exists to prevent.

Doing it properly means **re-parameterising the S7 scenario array to the full
campus**, which changes every S7 result in the project — including the headline
finding that all S7 runs trip UFLS stage 1, the 25 MW shed, and the S8/CCT
margins. That is a decision for Nathan, not a mechanical edit, and it is close
enough to the W5 load-input freeze to need deciding explicitly.

**Open decision A4-b:** re-scope S7 to the full 250 MW campus island, or keep it
at 193.3 MW and carry the design-intent case as a separate study?

---

## 7 · Next engineering step

1. **Decide A4-b** (above) before the W5 freeze.
2. **One clean 567-run sweep.** Every cached ANDES result is stale twice over —
   the cache key gained the dyn signature, and the parameters changed. Recompute
   the design-axis statistics from it.
3. **New A2 items:** secondary frequency restoration (from A4.0c's S6 result);
   `UV_TRIP_V_PU` vs the ERCOT LEL ride-through envelope (§5).
4. **Pull the primary FERC order** (RD26-7-000) and the **NERC Level 2 Alert**
   *Large Load Interconnection, Study, Commissioning, and Operations* (2025)
   before either is cited formally.
5. Re-word the "0.5–1.5 Hz published band" wherever it appears (§1).

---

## Sources

**Measurements**
- Patel, Choukse, Zhang, Goiri, Warrier, Mahalingam, Bianchini, *Characterizing Power Management Opportunities for LLMs in the Cloud*, ASPLOS '24, Apr 2024. https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf
- Choukse et al., *Power Stabilization for AI Training Datacenters*, arXiv:2508.14318, 20 Aug 2025. https://arxiv.org/html/2508.14318v1
- Grattafiori et al., *The Llama 3 Herd of Models*, arXiv:2407.21783, §3.3.4. https://ar5iv.labs.arxiv.org/html/2407.21783
- NVIDIA, *How New GB300 NVL72 Features Provide Steady Power for AI*, 28 Jul 2025 — 65 J/GPU capacitor storage; 30 % peak-demand reduction with smoothing. https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/

**Simulation studies (cite as such)**
- Ko & Zhu, *Wide-Area Power System Oscillations from Large-Scale AI Workloads*, arXiv:2508.16457, Table I. https://arxiv.org/html/2508.16457v1

**Thermal**
- ASHRAE 1972-TRP RFP (TC 9.9), *Data Center Direct-to-Chip Liquid Cooling Resiliency*. https://www.ashrae.org/file%20library/technical%20resources/research/research%20project%20bidding/1972-rfp.pdf
- Torres Arango, Avelar, Lena, McGlocklin (Schneider Electric), *Direct Liquid Cooling System Challenges in Data Centers*, White Paper 210 v1, 2025 — GPUs peak to ≥150 % of TDP ~4×/s for ≤50 ms. **A distinct mechanism from the ~1 Hz collective oscillation; do not conflate.**

**Regulatory**
- ERCOT NOGRR 282 / NPRR 1308, *Large Electronic Load Ride-Through Requirements*, SPWG Feb 2026. https://www.ercot.com/files/docs/2026/03/02/04_LEL-RT-Requirements_SPWG_Feb2026.pdf
- NERC, *Incident Review — Considering Simultaneous Voltage-Sensitive Load Reductions*, 8 Jan 2025. https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_large_load_loss.pdf
- NERC Large Loads Working Group, *Assessment of Gaps … for Emerging Large Loads*, Mar 2026. https://www.nerc.com/globalassets/our-work/guidelines/reliability/white-paper---assessment-of-gaps.pdf
- FERC Docket RD26-7-000, 16 Jul 2026 — **secondary coverage only; retrieve the order before formal citation.**

**Wrong load class — recorded so it is not misused**
- IEEE PES PSRC WG D1, *Cold Load Pickup Issues*, report 075. https://www.pes-psrc.org/kb/report/075.pdf
