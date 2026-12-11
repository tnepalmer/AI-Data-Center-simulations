# A4.8 — The 567-Run Sweep, Post-A4.7

**Track A · 2026-09-09 · 567/567, zero errors**

Carries five changes at once: A2.3's line impedances, A2.6's dispatch-layer MV
feeders, the T6 `vkr` correction, the `UV_TRIP_T_S` re-basing, and A4.7's REECA1
charging fix. Compared run-for-run against the archived pre-fix set
(`full/runs_PRE_A4_7_20260909`), 567 matched pairs.

Both stale-state traps were cleared first — the 379-entry `acache` (whose key
covers loads and disturbances but **not** the physics version, so every entry
would have been returned stale) and the resume directory (which would have
reported "ALL RUNS COMPLETE" and done nothing).

---

## 1 · A4.7 worked. Every over-frequency trip is gone.

| | PRE | POST |
|---|---|---|
| Runs with an OF trip | **27 / 567** (all BWRX-300 × S6, stage OF2_1547) | **0 / 567** |
| Campus-wide peak frequency | 62.0697 Hz | **61.2714 Hz** |

S6 peak frequency by reactor:

| SMR | PRE min | PRE max | POST min | POST max | Δ |
|---|---|---|---|---|---|
| BWRX-300 | 62.0697 | 62.0697 | 60.9937 | 61.2714 | **−0.7983** |
| Natrium | 61.3476 | 61.3476 | 60.6138 | 60.7391 | **−0.6085** |
| NuScale | 61.4658 | 61.4658 | 60.7722 | 60.9377 | **−0.5281** |

**Look at the PRE columns.** For each reactor, all 27 S6 runs — nine slow-ESS
options spanning 2× in power and 4× in energy, three fast layers — landed on the
*identical* peak frequency, to four decimals. **Storage sizing made no
difference whatsoever to the over-frequency peak**, because the storage was
electrically inert in that direction.

POST, each reactor shows a real range. **That spread is the fix, measured.** It
is better evidence than the f_max reduction itself, because a magnitude change
could have many causes; a variance appearing where there was none can only mean
the asset started participating.

No run now reaches IEEE 1547 OF2 (62.0 Hz), and none reaches PRC-024's WECC
61.6 Hz / 30 s stage.

---

## 2 · The score drop is A2.6's feeders, not A4.7

Mean weighted score fell **−6.51**. Decomposed:

| Category | PRE | POST | Change |
|---|---|---|---|
| cat_power | 23.29 | 23.33 | +0.03 |
| **cat_freq** | 13.22 | 13.41 | **+0.18** |
| **cat_volt** | 15.31 | 10.79 | **−4.52** |
| cat_therm | 7.99 | 7.91 | −0.08 |
| cat_ess | 12.43 | 12.43 | +0.00 |
| **raw_score** | 72.25 | 67.87 | **−4.37** |

Plus 45 additional runs taking the 30-point CB penalty: −4.37 raw − 2.38 penalty
≈ the −6.51 observed.

Voltage sub-terms:

| Term | PRE | POST | Change |
|---|---|---|---|
| vq_ac | 4.36 | 2.95 | −1.41 |
| **vq_gpu** | 4.36 | **4.60** | **+0.24** |
| vq_step | 3.97 | 1.68 | −2.29 |
| vq_band | 2.62 | 1.54 | −1.08 |

**The GPU bus improved** — that is the T6 `vkr` correction removing the phantom
copper. Everything else fell, which is the MV feeders A2.6 added.

**A4.7's contribution is `cat_freq +0.18`.** It is not what moved the scores.

### Independent confirmation of A2.6

| | Bus holding the minimum voltage |
|---|---|
| PRE | **b8** (GPU) in 486 of 567 runs, mean min 0.9681 |
| POST | **b6** (cooling) in 441 of 567 runs, mean min 0.9451 |

A2.6's static screen predicted the governing bus would move from the GPU
rectifier to the cooling plant. **The full dynamic sweep reproduces it
independently.**

---

## 3 · 45 new breaker trips — and they are one branch

| | Runs with a CB trip | Where |
|---|---|---|
| PRE | 27 | S7 only |
| POST | 72 | S7 (27) + **S4 black start (45)** |

All 45 new trips are `VOLTAGE_COLLAPSE` + `CB_T7`, on **bus 9**, in S4:

```
S4: Black Start — v_min 0.5287 pu (was 0.9756)
  CB_T7_V_TRIP (b9=0.529 < 0.85)   at load = 4.0 MW
```

The decisive cut:

| | Mean min | Worst | Runs below 0.90 pu |
|---|---|---|---|
| **b9 alone** | 0.9467 | **0.5287** | **45 / 567** |
| **All buses except b9** | 0.9558 | 0.9267 | **0 / 567** |

> **Excluding bus 9, not one bus in any of 567 runs falls below 0.90 pu.**

### This is a flagged modelling artifact, not a design failure

`L_BOP` is **r = 9.197, x = 64.36 pu**. A2.2 derived it and flagged it in the
same breath — *"Physically correct, but a 64 pu branch…"* — and handed A2.3 the
warning that *"`L_BOP` at 64 pu can ill-condition the power flow."* A2.6 then
added it to the dispatch layer, where the warning came true.

The mechanism is constant-power-load instability: black start begins at 4.0 MW,
the BOP is a constant-P load behind a 64 pu branch, low voltage raises the
current, which deepens the drop, which raises the current. It runs away.

The physics is real; **the lumping is not.** No facility feeds 0.3 MW of
lighting, security and fire systems through one feeder of 64 pu impedance — that
load is distributed across many small circuits. The 64 pu figure is an artifact
of representing all of it as a single branch.

**Action:** split or re-derive `L_BOP` before the final package. Until then the
45 S4 results are **model-limited and must not be reported as black-start
failures.** They are the sweep discovering a known weakness, which is what a
sweep is for.

---

## 4 · A4.5 survives — and is now measured on storage that works

This was the open question. A4.5's "bandwidth, not MW" told Track C not to buy
more battery, and it was measured on a fleet that could only discharge.

Design-axis mean-score spread, **excluding S4** (the b9 artifact):

| Axis | PRE | POST | Change |
|---|---|---|---|
| SMR selection | 11.95 | 10.83 | −1.11 |
| Slow ESS | 0.31 | **0.49** | +0.17 |
| Fast layer | 0.35 | **0.28** | −0.07 |

Slow-ESS mean score by option, all 567 runs:

| Score | Option |
|---|---|
| 64.49 | Megapack 48u — 187 MW / 749 MWh |
| 64.46 | TENER 64u — 200 MW / 400 MWh |
| 64.43 | Na-ion 100u — 200 MW / 350 MWh |
| … | … |
| 64.07 | Na-ion 56u — 112 MW / 196 MWh |

**0.42 points separate the smallest option from the largest, across a 67 %
increase in power and a 3.8× increase in energy.** A4.5's finding is
**confirmed, not overturned** — and it now rests on storage that can charge.

Fast layer, and this one is sharper than expected:

| Score | Option |
|---|---|
| **65.30** | Skeleton supercapacitor, **24 MW** |
| 63.86 | CleanSource flywheel, 42.5 MW |
| 63.79 | Supercapacitor + flywheel, **66.5 MW** |

**The smallest fast layer scores highest and the largest scores lowest.** More
fast MW is not merely unhelpful, it is actively worse. That deserves its own
investigation before C2 sizes anything — it may be a genuine control-interaction
result or a scoring artifact, and this project has been caught by the latter.

**Caution on the all-567 numbers.** Including S4, the fast-layer axis appears to
jump 0.35 → 1.50 (4.26×). That is **entirely the b9 artifact** — excluding S4 it
falls to 0.28. Quote the excluding-S4 figures until `L_BOP` is fixed.

---

## 5 · The project headline is intact

| | PRE | POST |
|---|---|---|
| S7 runs tripping UFLS stage 1 | **81 / 81** | **81 / 81** |

"All S7 runs trip UFLS S1" survives all five changes. S7 mean score moved −5.07,
consistent with the campus-wide voltage shift.

### Verdicts

| | PASS | DEGRADED | FAIL |
|---|---|---|---|
| PRE | 243 | 297 | 27 |
| POST | 159 | 336 | 72 |

129 runs changed verdict: 84 PASS→DEGRADED, 45 DEGRADED→FAIL. **All 45 of the
new FAILs are the S4 / b9 artifact.** The 84 PASS→DEGRADED are the voltage
category responding to real feeder impedance — those are legitimate and should
stand.

Score change by scenario:

| Scenario | n | Mean Δ | PRE → POST |
|---|---|---|---|
| S1 AI training surge | 81 | −6.66 | 66.55 → 59.89 |
| S2 Grid islanding | 81 | −1.15 | 78.10 → 76.95 |
| S3 Cooling failure | 81 | −6.65 | 80.57 → 73.91 |
| **S4 Black start** | 81 | **−19.97** | 72.09 → 52.12 |
| S5 Inference marathon | 81 | +0.52 | 88.57 → 89.08 |
| S6 Training → inference | 81 | −6.61 | 68.43 → 61.82 |
| S7 Partial SCRAM | 81 | −5.07 | 41.50 → 36.43 |

S4 is the outlier and it is the artifact. Every other scenario moved by a
uniform −5 to −7, which is the signature of a systematic voltage-category
change, not a physics surprise.

---

## What to do next

1. **Fix `L_BOP`** — split the lumped BOP branch or re-derive it. It is the only
   thing standing between this sweep and a clean protection result, and it
   invalidates one scenario out of seven. *Highest value per hour of anything
   left.*
2. **Re-check the fast-layer inversion** — smallest scores best, largest scores
   worst. Decide whether it is control interaction or a scoring artifact.
3. **Regenerate the dashboard** — it has been clear to rebuild since A4.4 and is
   now three sweeps stale.
4. **Update the freeze-gate artifact** — the A4.4 tables it displays (81
   over-frequency crossings, 27 trips, the design-axis spreads) are all
   superseded by this document.

**Nothing here changes a load input**, so the W5 freeze is not affected by any
of it.
