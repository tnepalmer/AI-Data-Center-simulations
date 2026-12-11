# The T6 transformer consequence, measured — and it is NOT a CAPEX delta

**Track F → Track D · 27 September 2026.** Closes the third item on Nathan's list.
Measured over all 1,215 paired T6 loading traces in `full/runs_A` and
`full/runs_B`, plus the device-49 replica driven over every one of them.

**Headline: I am withdrawing my own F6 claim.** F6 said the islanded transformer
finding was *"a CAPEX item for the islanded architecture — more or larger unit
substations."* **It is not.** That was inferred from a peak figure without
measuring either the duration or the thermal image, and both say the opposite.

---

## 1 · What was actually measured

`K` is T6 loading in % of nameplate; `E` is the device-49 **winding** image
(A2.6-c: τ_w 5 min, τ_o 150 min, **alarm at E = 1.00, trip at E = 1.69**).
Per-run figures, 81 configurations per cell, 180-minute dispatch windows:

| Scenario | arm | peak K | mean peak K | minutes above nameplate | worst E | runs that alarm |
|---|---|---|---|---|---|---|
| S1 AI training surge | A | 101.0 | 98.7 | 0.4 | 0.885 | **0 / 81** |
| | B | 102.3 | 99.9 | 0.7 | 0.907 | **0 / 81** |
| S3 Cooling failure | A / B | 67.4 / 67.9 | 67.4 / 67.9 | 0.0 | 0.427 / 0.433 | 0 / 81 |
| S4 Black start | A / B | 72.5 / 73.2 | 70.3 / 70.8 | 0.0 | 0.444 / 0.451 | 0 / 81 |
| S5 Inference marathon | A / B | 73.5 / 73.5 | 73.5 / 73.5 | 0.0 | 0.504 / 0.504 | 0 / 81 |
| S6 Training → inference | A | 108.6 | 101.0 | 1.6 | 0.946 | **0 / 81** |
| | B | 110.3 | 102.4 | 1.8 | 0.973 | **0 / 81** |
| **S7a Prompt restart** | A | 111.9 | 104.3 | 7.3 | **1.057** | **18 / 81** |
| | **B** | **115.1** | 106.1 | **12.7** | **1.099** | **81 / 81** |
| **S7b Extended outage** | A | 111.9 | 102.6 | 6.7 | **1.057** | **18 / 81** |
| | **B** | **115.1** | 104.2 | **12.0** | **1.099** | **81 / 81** |
| S2 Grid islanding | A only | 73.2 | 67.4 | 0.0 | 0.329 | 0 / 81 |

**Worst device-49 winding image anywhere in the project: E = 1.0986** (arm B,
BWRX-300 × S7a). Against a trip level of 1.6900 that is **1.54× of headroom**.

### Self-check on the instrument

The device-49 replica used above is a re-implementation, so it was checked against
the shipping element rather than trusted: driven over the stored traces it predicts
**36 alarming runs in arm A and 162 in arm B**, which is **exactly** the number of
`CB_T6_THERMAL_ALARM` events the run records already carry (36 and 162). It also
reproduces the regression suite's own figure — 1.086 pu for one 60 s step from
nameplate gives **E = 1.0358** against the suite's 1.0359. **The instrument agrees
with the shipping code on real data, in both arms, before any conclusion is drawn
from it.**

## 2 · Three things this settles

**(a) The alarm is NOT new to the islanded architecture.** It fires in **18 of 81
arm-A runs** as well — **36 T6 alarm events in arm A against 162 in arm B.** What
islanding changes is the *frequency* (18/81 → 81/81) and the depth (E 1.057 →
1.099). **It is not a new failure mode, it is more of an existing one.**

**(b) Nothing is close to tripping, in either arm.** Peak 115.1 % against
IEC 60076-7's **normal cyclic loading limit of 1.5 pu** — and A2.6-c set the trip
at **1.30 pu** *deliberately below* that, on the grounds that protection
guaranteed not to operate is decoration. Even the deliberately tight 1.30 pu level
is **1.54× away** on the worst trace in the study.

**(c) S6 does not alarm in either arm, and that is A2.6-c working.** Its 108.6 →
110.3 % peak for 1.6–1.8 minutes gives E = 0.946 → 0.973, *below* the alarm. The
instantaneous element A2.6-c removed would have **tripped a transformer** on
exactly this excursion — it is the one that cost A4.9 eighteen runs. **The replica
now correctly calls it a non-event, and the same replica correctly calls the 12.7
islanded minutes an alarm.** The element discriminates, which is the whole reason
to have built it.

## 3 · The tier-lumping caveat — and it is the same one A2.2-c already withdrew once

**T6 in the 9-bus model is the GPU *tier*, not a unit substation.** A2.2-c
withdrew the tier reading of *this exact number*: the 9-bus splits the bank by
tier, the real architecture splits it by **geography** — one 3000 kVA unit per 2
pods, mixed load — so the 108.6 % tier figure at the S6 peak is **95.3 %** on the
real bank, because the tiers do not peak together.

Carrying that single-point ratio (95.3 / 108.6 = **0.878**) across:

| | 9-bus tier-lumped | real geographic bank (scaled) |
|---|---|---|
| S6 peak, arm A | 108.6 % | **95.3 %** *(A2.2-c, by construction)* |
| S6 peak, arm B | 110.3 % | ~96.8 % |
| S7a peak, arm A | 111.9 % | ~98.2 % |
| **S7a peak, arm B** | **115.1 %** | **~101.0 %** |

**Labelled honestly: the 0.878 ratio is `derived` from a SINGLE operating point
(the S6 peak) and carried to a different one (S7a).** The tier mix differs between
them, so the scaled S7a figures are indicative, not measured. What survives the
caveat either way: **the islanded architecture is the one that crosses nameplate
on the real bank, and it does so by about a point, for about a quarter of an hour,
once per scram.**

## 4 · So what IS the D1 line item?

Not capacity. **Loss of life** — insulation ageing from operating above rated
hot-spot temperature — which is **OPEX over 60 years, not CAPEX on day one.**

**And the islanding delta on it is small while the absolute term may not be:**

| Exposure above nameplate, per event | arm A | arm B | islanding delta |
|---|---|---|---|
| S1 AI training surge | 0.4 min | 0.7 min | +0.3 min |
| S6 training → inference | 1.6 min | 1.8 min | **+0.2 min** |
| S7a / S7b scram | 7.3 / 6.7 min | 12.7 / 12.0 min | **+5.4 / +5.3 min** |

A scram is **0.40 per unit-year** (F0-a, 323 outages over 495 unit-years), so the
scram-driven exposure is **~5 min/yr in arm A and ~9 min/yr in arm B** — an
islanding delta of about **four minutes a year.** At *any* plausible ageing
multiplier that is negligible against a 60-year life.

**The S6 transition is the term that could matter, and it is architecture-
independent.** At 1.8 min/event, **how often the campus transitions from training
to inference is the whole of the answer** — daily puts ~11 hours a year above
nameplate, hourly puts ~260. **Nobody on this project has set that frequency**,
and the islanding delta on it is 12 %.

> **⇒ The transformer question is real, and it is NOT an architecture question.
> It is an operating-profile question that F6 mislabelled as an architecture one.**

## 5 · What D1 needs, and what it does not

**Does not need:** a second transformer bank, larger units, or any capacity
adder for the islanded architecture. **There is no CAPEX delta to price.**

**Needs, to close the ageing term** — two constants this project does not carry:

1. **Rated hot-spot rise** for the selected 3000 kVA ONAN/ONAF unit (IEC 60076-7
   uses 78 K over a 20 °C ambient as the reference 98 °C hot spot; the *unit's*
   figure is a vendor number and A2.2 never obtained one).
2. **The ageing doubling interval** — IEC 60076-7's relative ageing rate doubles
   per ~6 K above 98 °C for thermally-upgraded paper.

**Neither is sourced here, so no ageing number is quoted.** With those two and the
S6 transition frequency, the term is one line of arithmetic. **Without the
transition frequency it cannot be bounded usefully**, which makes that the input
to go and get.

## 6 · What would change the answer

* **A rack platform above 162.5 kW** (decision A3-a's trigger). Every figure here
  scales with pod loading, and A3.1 put the campus at 95 % of the CDU limit.
* **The real per-substation loading, measured rather than scaled.** §3's 0.878 is
  a single-point ratio. A2.2's geographic model can produce the true per-unit
  islanded peak, and that is ~2 hours of work that removes the only soft step in
  this note.
* **An S6 transition frequency.** See §4.
* **F-11.** If S7b starts crediting the grid tie, the S7b *dispatch* profile does
  not change — the adequacy layer is a separate calculation — so **these
  transformer figures are unaffected by F-11.** Stated because the two findings
  arrived together and should not be assumed to interact.

## 7 · What I got wrong, recorded

F6 read a peak of 102.7 % against a 1.00 alarm threshold and concluded *"the
transformer bank is marginal for islanded operation … a CAPEX item — more or
larger unit substations."* **Three errors in one sentence:** it used a peak
without a duration, it treated an alarm as if it implied a capacity shortfall, and
it called the finding architectural when arm A raises the same alarm in 18 of 81
runs. **The measurement that corrects it is the device-49 image itself** — the
same element that made the finding visible also bounds it at 1.54× from a trip.
